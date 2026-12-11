"""W3-RISK measurement 4: expectancy & fractional Kelly from the OOS causal book
(W2A_BOSV1_CAUSAL_STACK, 2025-02-01 -> 2026-10-23, 618 trades) + equity DD distribution +
concurrency + funding paid + drawdown-kill backtest (time stops) on the OOS equity curve.
SIMULATION ONLY: reads existing backtest zips; no freqtrade run, no live data.
"""
import zipfile, json, io
import pandas as pd, numpy as np

BASE = "/home/roshan/Downloads/Algotrading"
Z = f"{BASE}/research/swarm/work/W2A/runs/W2A_BOSV1_CAUSAL_STACK/backtest-result-2026-11-23_15-14-17.zip"
z = zipfile.ZipFile(Z)
name = [n for n in z.namelist() if n.endswith(".json") and "config" not in n and "wallet" not in n][0]
j = json.loads(z.read(name))
st = j["strategy"]["W2A_BOSV1_CAUSAL_STACK"]
trades = pd.DataFrame(st["trades"])
trades["open_date"] = pd.to_datetime(trades["open_date"], utc=True)
trades["close_date"] = pd.to_datetime(trades["close_date"], utc=True)
print(f"trades={len(trades)} wins={st['wins']} profit_total={st['profit_total']*100:.2f}% "
      f"maxDD={st['max_drawdown_account']*100:.2f}% start={st['backtest_start']} end={st['backtest_end']} "
      f"stoploss={st['stoploss']} trailing={st['trailing_stop']}")

print("\n" + "=" * 100)
print("A. PER-trade profit_ratio distribution (shorts only, fee+funding included)")
pr = trades.profit_ratio * 100
print(f"n={len(pr)} mean={pr.mean():.3f}% sd={pr.std():.3f}% skew={pr.skew():.2f} "
      f"min={pr.min():.2f}% max={pr.max():.2f}%")
for qq in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99):
    print(f"  q{int(qq*100)}: {pr.quantile(qq):+.3f}%")
w = (trades.profit_ratio > 0)
print(f"win rate={w.mean()*100:.1f}%  mean win={pr[w].mean():.3f}%  mean loss={pr[~w].mean():.3f}%")

print("\n" + "=" * 100)
print("B. FRACTIONAL KELLY (per-trade, on profit_ratio of equity per trade at ~20% stake)")
# W2A config: stake_amount unlimited, max_open_trades 5, dry_run_wallet 1000 -> ~20% equity/trade
stake_frac = 0.20
r = trades.profit_ratio          # fraction of stake, but stake is ~1/5 wallet -> per-equity return = r/5? No:
# profit_ratio in freqtrade is on stake; equity-level per-trade return = profit_ratio * stake_frac
req = trades.profit_ratio * stake_frac
mean, var = req.mean(), req.var()
kelly = mean / var
print(f"per-equity per-trade: mean={mean*100:.4f}%  sd={np.sqrt(var)*100:.4f}%  n={len(req)}")
print(f"FULL Kelly fraction of equity per trade = mean/var = {kelly:.4f} ({kelly*100:.2f}% of equity)")
for frac in (1.0, 0.5, 0.25, 0.10):
    k = kelly * frac
    # expected log growth per trade g = k*m - 0.5*k^2*var
    g = k * mean - 0.5 * k * k * var
    print(f"  Kelly x {frac:.2f}: bet {k*100:.3f}% of equity/trade, expected log growth {g*1e4:.4f}e-4/trade, "
          f"{g*618*100:.2f}% over 618 trades")

print("\nsensitivity: Kelly at half/full stake and on win-rate variation (bootstrap CI)")
rng = np.random.default_rng(20261123)
bs = []
for _ in range(2000):
    smp = req.sample(len(req), replace=True, random_state=int(rng.integers(1e9)))
    bs.append(smp.mean() / smp.var())
bs = np.array(bs)
print(f"Kelly 95% CI: [{np.percentile(bs,2.5)*100:.2f}%, {np.percentile(bs,97.5)*100:.2f}%] of equity/trade")

print("\n" + "=" * 100)
print("C. EQUITY CURVE (wallet feather), DD distribution, DD time stops")
wf = z.read([n for n in z.namelist() if n.endswith("wallet.feather")][0])
wallet = pd.read_feather(io.BytesIO(wf))
wallet["date"] = pd.to_datetime(wallet["date"], utc=True)
eq = wallet[["date", "total_quote"]].drop_duplicates("date").sort_values("date").set_index("date")["total_quote"]
print(f"wallet points={len(eq)} {eq.index.min()} -> {eq.index.max()}; start {eq.iloc[0]:.1f} end {eq.iloc[-1]:.1f}")
roll_max = eq.cummax()
dd = eq / roll_max - 1
print(f"max DD={dd.min()*100:.2f}% at {dd.idxmin()}")
print("DD quantiles (only hours in DD>0):", {f"q{int(qq*100)}": round(float(dd[dd<0].quantile(qq))*100,2)
      for qq in (0.5, 0.9, 0.99, 1.0)})
# daily drawdown series
eqd = eq.resample("1D").last()
ddd = eqd / eqd.cummax() - 1
print(f"daily max DD={ddd.min()*100:.2f}%")
print("worst 5 daily DD:", [f"{v*100:.2f}%" for v in ddd.nsmallest(5)])
# daily returns distribution
dr = eqd.pct_change().dropna()
print(f"daily ret: mean={dr.mean()*100:.3f}% sd={dr.std()*100:.3f}% skew={dr.skew():.2f} "
      f"min={dr.min()*100:.2f}% (n={len(dr)} days)")
print("worst 10 daily rets:", [f"{v*100:.2f}%" for v in dr.nsmallest(10)])
neg_days = (dr < 0).sum()
print(f"losing days={neg_days} of {len(dr)} ({neg_days/len(dr)*100:.1f}%)")
# weekly
eqw = eq.resample("1W").last()
wr = eqw.pct_change().dropna()
print(f"weekly ret: mean={wr.mean()*100:.3f}% worst={wr.min()*100:.2f}% (n={len(wr)})")
# worst rolling 5-day and 7-day returns
r5 = eq.pct_change(24*5).dropna()
print(f"worst 5-day equity move: {r5.min()*100:.2f}%   worst 7-day: {eq.pct_change(24*7).min()*100:.2f}%")

print("\n" + "=" * 100)
print("D. DRAWDOWN KILL-BUTTON BACKTEST on the OOS equity (does halting at X% DD help?)")
for cap in (0.05, 0.10, 0.15, 0.20, 0.25):
    # walk the equity; if DD from peak exceeds cap, stay flat until recovered to peak*0.98
    eqv = eq.values
    peak = eqv[0]
    flat = False
    ret_mult = []
    n_flat = 0
    for i in range(1, len(eqv)):
        r__ = eqv[i] / eqv[i-1] - 1
        if flat:
            if eqv[i] >= peak * 0.98:
                flat = False
            else:
                ret_mult.append(0.0)
                n_flat += 1
                peak = max(peak, eqv[i])
                continue
        peak = max(peak, eqv[i])
        if eqv[i] / peak - 1 < -cap:
            flat = True
        ret_mult.append(r__)
    tot = np.prod([1 + r for r in ret_mult]) - 1
    dd_series = pd.Series(eqv).cummax()
    dd_after = (pd.Series(eqv) / dd_series - 1).min()
    print(f"DD-cap {cap*100:.0f}%: final equity {100*(1+tot):.1f}% of start; hours flat {n_flat} "
          f"({n_flat/len(eqv)*100:.1f}%); final DD of traded curve {dd_after*100:.1f}%")

print("\n" + "=" * 100)
print("E. CONCURRENCY / HEAT in the OOS book")
trades["close_ord"] = trades.sort_values("close_date").close_date
open_ev = []
for _, t in trades.iterrows():
    open_ev.append((t.open_date, 1))
    open_ev.append((t.close_date, -1))
ev = pd.DataFrame(open_ev, columns=["date", "d"]).sort_values("date")
conc = ev.d.cumsum()
conc.index = ev.date
conc = conc[~conc.index.duplicated(keep="last")]
hours = pd.date_range(trades.open_date.min(), trades.close_date.max(), freq="1h", tz="UTC")
ch = conc.reindex(hours).ffill().fillna(0)
ch = ch.astype(int)
vc = ch.value_counts(normalize=True).sort_index()
print("concurrent-position distribution (% of hours):")
for k, v in vc.items():
    print(f"  {k} positions: {v*100:.1f}%")
print(f"max concurrent={ch.max()}")
print("\nfunding paid by the OOS book: total {trades.funding_fees.sum():.2f} USDT "
      f"(mean {trades.funding_fees.mean()*100:.4f}% of stake/trade); "
      f"neg (cost to short) share: {(trades.funding_fees<0).mean()*100:.1f}%")

print("\n" + "=" * 100)
print("F. HISTORICAL STRESS ON THE BOOK: what the worst measured co-moves would do to a 2-pair book")
# from 01_vol: worst 4h short-adverse: SOL 27.9%, XRP 35.1%, SUI 22.1%
# gross book = 2 positions x 20% stake at 1x -> 40% notional; adverse up-move hits shorts
for name, adv in [("SOL 27.9% (Aug-2025-ish worst 4h)", 27.9), ("XRP 35.1%", 35.1), ("SUI 22.1%", 22.1)]:
    loss_pct_of_eq = adv / 100 * 0.20
    print(f"worst 4h short-adverse {name} on one 20%-stake position: -{loss_pct_of_eq*100:.1f}% of equity, "
          f"before stop (8% stop caps at -1.6% eq)")
