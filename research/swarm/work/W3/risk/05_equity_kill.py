"""W3-RISK measurement 5: mark-to-market equity reconstruction of the OOS causal book,
validation against the wallet feather, then situation-rule backtests:
  - drawdown kill (block new entries at DD>cap, hysteresis re-arm)
  - daily loss stop (block 24h after a -X% day)
  - funding-extreme reduction (skip entries when pair funding <= -3bp)
  - vol-spike reduction (half stake when pair ewma_vol > q90)
SIMULATION ONLY: reads one existing backtest zip + local feathers; writes nothing.
"""
import zipfile, json, io
import pandas as pd, numpy as np

BASE = "/home/roshan/Downloads/Algotrading"
OUT = f"{BASE}/research/swarm/work/W3/out"
Z = f"{BASE}/research/swarm/work/W2A/runs/W2A_BOSV1_CAUSAL_STACK/backtest-result-2026-11-23_15-14-17.zip"

z = zipfile.ZipFile(Z)
name = [n for n in z.namelist() if n.endswith(".json") and "config" not in n][0]
trades = pd.DataFrame(json.loads(z.read(name))["strategy"]["W2A_BOSV1_CAUSAL_STACK"]["trades"])
trades["open_date"] = pd.to_datetime(trades["open_date"], utc=True)
trades["close_date"] = pd.to_datetime(trades["close_date"], utc=True)
trades = trades.sort_values("open_date").reset_index(drop=True)

prices = {}
for p in ["SOL", "XRP", "SUI"]:
    m = pd.read_feather(f"{OUT}/{p}_1h_merged.feather")
    prices[p] = m.set_index("date")["close"]
    prices[(p, "ewma_vol")] = m.set_index("date")["ewma_vol"]
    f8 = pd.read_feather(f"{BASE}/user_data/data/binance/futures/{p}_USDT_USDT-8h-funding_rate.feather")
    f1 = pd.read_feather(f"{BASE}/user_data/data/binance/futures/{p}_USDT_USDT-1h-funding_rate.feather")
    for df in (f8, f1):
        df.rename(columns={df.columns[0]: "date"}, inplace=True)
        df["date"] = pd.to_datetime(df["date"], utc=True)
    pr = pd.concat([f8[["date", "open"]], f1[["date", "open"]]]).sort_values("date").drop_duplicates("date") \
          .rename(columns={"open": "rate"}).set_index("date")["rate"]
    prices[(p, "fund")] = pr

hours = pd.date_range(trades.open_date.min().floor("h"), trades.close_date.max().floor("h"), freq="1h")
SYM = {"SOL/USDT:USDT": "SOL", "XRP/USDT:USDT": "XRP", "SUI/USDT:USDT": "SUI"}

def simulate(rule, **kw):
    """Event sim on hourly grid. Equity = realized cash + mark-to-market of open shorts.
    rule(hour, sym, state) -> stake multiplier in {0 (block), 0.5 (reduce), 1}."""
    cash = 1000.0
    open_pos = []           # dicts: sym, stake, open_rate, close_date, profit_ratio(realized), blocked?
    eq = pd.Series(index=hours, dtype=float)
    blocked_hours = 0
    stake_scale_log = []
    t_by_open = {h: [] for h in hours}
    for _, t in trades.iterrows():
        t_by_open[t.open_date.floor("h")].append(t)
    peak = 1000.0
    dd_arm = True
    daily_stop_until = None
    last_day = None
    day_start_eq = 1000.0
    for h in hours:
        px = {p: prices[p].get(h, np.nan) for p in ["SOL", "XRP", "SUI"]}
        # realize closes due this hour
        still = []
        for pos in open_pos:
            if h >= pos["close_date"].floor("h"):
                cash += pos["stake"] * (1.0 + pos["profit_ratio"])
            else:
                still.append(pos)
        open_pos = still
        # daily loss stop bookkeeping at day boundary
        if last_day is not None and h.date() != last_day:
            dayret = cash / day_start_eq - 1      # realized-only day P&L (approx; uses cash)
            if kw.get("daily_stop") is not None and dayret < -kw["daily_stop"]:
                daily_stop_until = h + pd.Timedelta(hours=24)
            day_start_eq = cash
        last_day = h.date()
        # equity mark
        mark = 0.0
        for pos in open_pos:
            c = px[pos["sym"]]
            if np.isnan(c):
                c = pos["open_rate"]
            unreal = (pos["open_rate"] - c) / pos["open_rate"] * pos["stake"]  # short 1x
            mark += pos["stake"] + unreal
        equity = cash + mark
        eq[h] = equity
        peak = max(peak, equity)
        dd = equity / peak - 1
        # process entries this hour
        for t in t_by_open.get(h, []):
            sym = SYM[t["pair"]]
            mult = rule(h, sym, equity, dd, daily_stop_until, open_pos)
            if mult <= 0:
                blocked_hours += 1
                continue
            if mult != 1.0:
                stake_scale_log.append(mult)
            stake = t["stake_amount"] * mult
            cash -= stake                                   # margin/collateral moves out of cash
            open_pos.append(dict(sym=sym, stake=stake,
                                 open_rate=t["open_rate"], close_date=t["close_date"],
                                 profit_ratio=t["profit_ratio"]))
    # close remaining marks at the end
    final = eq.iloc[-1]
    dd_series = eq / eq.cummax() - 1
    daily = eq.resample("1D").last().pct_change().dropna()
    return dict(final=final, maxdd=dd_series.min(), hours_flat=blocked_hours,
                n_reduced=len(stake_scale_log), daily_worst=daily.min(), eq=eq)

def rule_none(h, sym, eq_, dd, dstop, op):
    return 1.0

# validate reconstruction against wallet feather
base = simulate(rule_none)
wf = pd.read_feather(io.BytesIO(z.read([n for n in z.namelist() if n.endswith("wallet.feather")][0])))
wf["date"] = pd.to_datetime(wf["date"], utc=True)
w = wf.drop_duplicates("date").set_index("date")["total_quote"].reindex(hours).ffill()
print(f"VALIDATION  my final equity {base['final']:.1f} vs wallet final {w.iloc[-1]:.1f}")
print(f"            my maxDD {base['maxdd']*100:.2f}% vs wallet maxDD {(w/w.cummax()-1).min()*100:.2f}% "
      f"(freqtrade reports 13.40% account DD)")
print(f"            my worst day {base['daily_worst']*100:.2f}% vs wallet {(w.resample('1D').last().pct_change().dropna()).min()*100:.2f}%")

print("\n" + "=" * 100)
print("RULE A: drawdown kill — block new entries while DD-from-peak <= -cap (re-arm only when DD")
print("        recovers above -cap; note this rule blocks RE-ENTRIES, existing positions keep their stops)")
for cap in (0.05, 0.08, 0.10, 0.15):
    def rule(h, sym, eq_, dd, dstop, op, cap=cap):
        return 0.0 if dd < -cap else 1.0
    r = simulate(rule)
    print(f"  DD-cap {cap*100:4.0f}%: final {r['final']:7.1f} (base {base['final']:.1f}) "
          f"maxDD {r['maxdd']*100:5.2f}%  entries blocked in {r['hours_flat']:3d} hours")

print("\n" + "=" * 100)
print("RULE B: daily loss stop — after a realized day <= -X%, block all entries for 24h")
for dst in (0.02, 0.03, 0.04):
    def rule(h, sym, eq_, dd, dstop, op, dst=dst):
        return 0.0 if (dstop is not None and h < dstop) else 1.0
    r = simulate(rule, daily_stop=dst)
    print(f"  day-stop {dst*100:4.1f}%: final {r['final']:7.1f} maxDD {r['maxdd']*100:5.2f}% "
          f"worst day {r['daily_worst']*100:5.2f}%  entries blocked in {r['hours_flat']:3d} hours")

print("\n" + "=" * 100)
print("RULE C: funding extreme — block new shorts on a pair while its latest funding print <= -3bp / -5bp")
for thr in (-0.0003, -0.0005):
    def rule(h, sym, eq_, dd, dstop, op, thr=thr):
        f = prices[(sym, "fund")].asof(h)
        return 0.0 if (f is not None and f <= thr) else 1.0
    r = simulate(rule)
    print(f"  funding <= {thr*1e4:.0f}bp: final {r['final']:7.1f} maxDD {r['maxdd']*100:5.2f}% "
          f"entries blocked in {r['hours_flat']:3d} hours")

print("\n" + "=" * 100)
print("RULE D: vol spike — halve stake when pair ewma_vol > its full-sample q90")
q90 = {p: prices[(p, "ewma_vol")].quantile(0.90) for p in ["SOL", "XRP", "SUI"]}
print("  q90 thresholds:", {k: round(v, 3) for k, v in q90.items()})
def rule(h, sym, eq_, dd, dstop, op):
    v = prices[(sym, "ewma_vol")].asof(h)
    if v is not None and not np.isnan(v) and v > q90[sym]:
        return 0.5
    return 1.0
r = simulate(rule)
print(f"  vol-spike half-stake: final {r['final']:7.1f} maxDD {r['maxdd']*100:5.2f}% "
      f"worst day {r['daily_worst']*100:5.2f}%  reduced entries {r['n_reduced']}")

print("\n" + "=" * 100)
print("RULE E: correlation spike — block the THIRD pair when rolling-24h corr of the two open pairs > 0.90")
rets = pd.DataFrame({p: prices[p].pct_change() for p in ["SOL", "XRP", "SUI"]})
c24 = {("SOL", "XRP"): rets["SOL"].rolling(24).corr(rets["XRP"]),
       ("SOL", "SUI"): rets["SOL"].rolling(24).corr(rets["SUI"]),
       ("XRP", "SUI"): rets["XRP"].rolling(24).corr(rets["SUI"])}
def rule(h, sym, eq_, dd, dstop, op, thr=0.90):
    open_syms = [p["sym"] for p in op]
    if len(open_syms) >= 2:
        c = c24.get((open_syms[0], open_syms[1]))
        if c is not None:
            cv = c.asof(h)
            if cv is not None and not np.isnan(cv) and cv > thr:
                return 0.0
    return 1.0
r = simulate(rule)
print(f"  corr>0.90 third-pair block: final {r['final']:7.1f} maxDD {r['maxdd']*100:5.2f}% "
      f"entries blocked {r['hours_flat']:3d} hours")
print("\n24h-corr > 0.90 frequency (hours):")
for k, s in c24.items():
    print(f"  {k}: {(s>0.90).mean()*100:.1f}% of hours")

print("\n" + "=" * 100)
print("F. funding actually paid by the OOS book")
ff = trades.funding_fees
st = trades.stake_amount
print(f"total funding fees {ff.sum():+.2f} USDT on {len(ff)} trades; mean per trade "
      f"{(ff/st).mean()*100:+.4f}% of stake; negative (short pays) on {(ff<0).mean()*100:.1f}% of trades")
print(f"vs mean trade edge {trades.profit_ratio.mean()*100:+.3f}% of stake -> funding is "
      f"{abs((ff/st).mean()/trades.profit_ratio.mean())*100:.0f}% of edge")
