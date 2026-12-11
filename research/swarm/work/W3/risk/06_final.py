"""W3-RISK measurement 6: residual numbers for the constitution —
event census (gap-through frequencies per leverage), time-under-water, daily/weekly stop
frequencies, Kelly stability, 2025-03-02 / 2025-04-09 / 2025-10-10 event anatomy,
3-concurrent-pair verification. SIMULATION ONLY.
"""
import zipfile, json, io
import pandas as pd, numpy as np

BASE = "/home/roshan/Downloads/Algotrading"
OUT = f"{BASE}/research/swarm/work/W3/out"
PAIRS = ["SOL", "XRP", "SUI"]

m = {p: pd.read_feather(f"{OUT}/{p}_1h_merged.feather") for p in PAIRS}

print("A. GAP-THROUGH LIQUIDATION FREQUENCIES (short book, up-gaps vs liq distance 1/L - 1%)")
tot_bars = 0
for L in (2, 3, 4, 6, 12):
    d = (1.0 / L - 0.01) * 100
    n = 0
    for p in PAIRS:
        n += (m[p].hi_gap_pct >= d).sum()
        tot_bars = len(m[p])
    per_year = n / (15840 / 24 / 365 * 3)
    print(f"  L={L:2d}: liq_dist {d:5.2f}%  bars over it: {n:3d} of 47,520 pair-hours "
          f"(~1 per {365/per_year*3/12:.0f} months across book)" if per_year > 0 else
          f"  L={L:2d}: liq_dist {d:5.2f}%  bars over it: {n}")

print("\nB. EVENT ANATOMY (worst short-adverse hours, all pairs)")
for d0, d1 in [("2025-03-02 14:00", "2025-03-02 18:00"), ("2025-04-09 16:00", "2025-04-09 20:00"),
               ("2025-10-10 20:00", "2025-10-10 23:00")]:
    print(f"\nwindow {d0} -> {d1}:")
    for p in PAIRS:
        w = m[p][(m[p].date >= d0) & (m[p].date <= d1)]
        print(f"  {p}: " + " | ".join(f"{str(r.date)[11:16]} hi{r.hi_gap_pct:+.2f}% lo{-r.lo_gap_pct:+.2f}%"
              for _, r in w.iterrows()))

print("\nC. TIME UNDER WATER on OOS book equity (from 05 validation: maxDD -18.05%)")
z = zipfile.ZipFile(f"{BASE}/research/swarm/work/W2A/runs/W2A_BOSV1_CAUSAL_STACK/backtest-result-2026-11-23_15-14-17.zip")
wf = pd.read_feather(io.BytesIO(z.read([n for n in z.namelist() if n.endswith("wallet.feather")][0])))
wf["date"] = pd.to_datetime(wf["date"], utc=True)
eq = wf.drop_duplicates("date").set_index("date")["total_quote"]
dd = eq / eq.cummax() - 1
for thr in (-0.02, -0.05, -0.08, -0.10, -0.15):
    h = (dd <= thr).sum()
    print(f"  hours at DD <= {thr*100:.0f}%: {h} ({h/len(dd)*100:.1f}% of {len(dd)} h)")
print(f"  longest underwater stretch: ")
in_dd = dd < 0
grp = (in_dd != in_dd.shift()).cumsum()
dur = in_dd.groupby(grp).sum()
print(f"    max {dur.max()} h ({dur.max()/24:.1f} days)")

print("\nD. DAILY / WEEKLY LOSS-STOP FIRE FREQUENCY (wallet equity)")
eqd = eq.resample("1D").last()
dr = eqd.pct_change().dropna()
for thr in (-0.02, -0.03, -0.04):
    print(f"  days <= {thr*100:.0f}%: {(dr<=thr).sum()} of {len(dr)} ({(dr<=thr).mean()*100:.2f}%) "
          f"~ {(dr<=thr).sum()/(len(dr)/30.4):.1f}/month")
eqw = eq.resample("1W").last()
wr = eqw.pct_change().dropna()
for thr in (-0.04, -0.05, -0.06):
    print(f"  weeks <= {thr*100:.0f}%: {(wr<=thr).sum()} of {len(wr)} ({(wr<=thr).mean()*100:.2f}%)")

print("\nE. KELLY STABILITY / SHARPE (from 04: mean 0.0499% eq/trade, sd 0.8183%)")
mean, sd = 0.000499, 0.008183
print(f"  per-trade Sharpe = {mean/sd:.4f}; full Kelly = mean/sd^2 = {mean/sd**2:.2f} of equity/trade")
print(f"  -> Kelly is not identifiable at this Sharpe (bootstrap CI spans 0; 04 log). Fixed fraction only.")

print("\nF. 3-CONCURRENT = 3 DISTINCT PAIRS?")
name = [n for n in z.namelist() if n.endswith(".json") and "config" not in n][0]
tr = pd.DataFrame(json.loads(z.read(name))["strategy"]["W2A_BOSV1_CAUSAL_STACK"]["trades"])
tr["open_date"] = pd.to_datetime(tr.open_date, utc=True)
tr["close_date"] = pd.to_datetime(tr.close_date, utc=True)
hours = pd.date_range(tr.open_date.min().floor("h"), tr.close_date.max().floor("h"), freq="1h")
occ = {p: np.zeros(len(hours), dtype=int) for p in PAIRS}
hi = {h: i for i, h in enumerate(hours)}
for _, t in tr.iterrows():
    p = t.pair.split("/")[0]
    for h in pd.date_range(t.open_date.floor("h"), t.close_date.floor("h") - pd.Timedelta(hours=1), freq="1h"):
        if h in hi:
            occ[p][hi[h]] += 1
n3 = sum(1 for i in range(len(hours)) if sum(occ[p][i] for p in PAIRS) >= 3)
n3d = sum(1 for i in range(len(hours)) if sum(occ[p][i] for p in PAIRS) >= 3
          and all(occ[p][i] >= 1 for p in PAIRS))
n2same = sum(1 for i in range(len(hours)) if max(occ[p][i] for p in PAIRS) >= 2)
print(f"  hours with >=3 positions: {n3} ({n3/len(hours)*100:.1f}%); of those, all-3-distinct-pairs: {n3d}")
print(f"  hours with >=2 positions in the SAME pair: {n2same}")
npos = pd.Series([sum(occ[p][i] for p in PAIRS) for i in range(len(hours))], index=hours)
print("  concurrency: ", {k: f"{v*100:.1f}%" for k, v in npos.value_counts(normalize=True).sort_index().items()})

print("\nG. VOL-SPIKE CONDITIONAL: short-adverse gap frequency inside vs outside vol spikes")
for p in PAIRS:
    mm = m[p]
    q90 = mm.ewma_vol.quantile(0.90)
    insp = mm[mm.ewma_vol > q90]
    out = mm[mm.ewma_vol <= q90]
    print(f"  {p}: P(1h up-gap >= 4%) | vol>q90: {100*(insp.hi_gap_pct>=4).mean():.2f}% "
          f"(n={len(insp)})  | else: {100*(out.hi_gap_pct>=4).mean():.2f}%  lift "
          f"{(insp.hi_gap_pct>=4).mean()/max((out.hi_gap_pct>=4).mean(),1e-9):.1f}x")

print("\nH. FUNDING-EXTREME HOURS: how many OOS entry-hours would the funding gate have blocked?")
thr = -0.0003
cnt = 0
for _, t in tr.iterrows():
    p = t.pair.split("/")[0]
    f8 = pd.read_feather(f"{BASE}/user_data/data/binance/futures/{p}_USDT_USDT-8h-funding_rate.feather")
    f1 = pd.read_feather(f"{BASE}/user_data/data/binance/futures/{p}_USDT_USDT-1h-funding_rate.feather")
    break
# (single read above is slow-ish; skip per-trade and use the merged hourly funding series)
for thr in (-0.0003, -0.0005):
    blocked = 0
    for p in PAIRS:
        f = m[p].set_index("date").funding
        entry_hours = pd.DatetimeIndex(pd.to_datetime(tr[tr.pair.str.startswith(p)].open_date, utc=True)).floor("h")
        vals = f.reindex(entry_hours).dropna()
        blocked += int((vals <= thr).sum())
    print(f"  entries with pair funding <= {thr*1e4:.0f}bp at entry: {blocked} of {len(tr)}")
