"""W3-RISK measurement 1: volatility, ATR, gap/adverse-move distributions, regime hours,
data-gap (outage) census. SIMULATION ONLY. Reads user_data read-only; writes nothing outside
research/swarm/work/W3/.
"""
import pandas as pd, numpy as np

OUT = "/home/roshan/Downloads/Algotrading/research/swarm/work/W3/out"
PAIRS = ["SOL", "XRP", "SUI"]

def q(s, qs=(0.05, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 1.0)):
    return {f"q{int(round(q_*100)) if q_<1 else 'max'}": round(float(s.quantile(q_)), 3) for q_ in qs}

print("=" * 100)
print("A. REALIZED VOL (1h returns, %): ewm halflife 42h; also 21h and 63h rolling")
vol = {}
for p in PAIRS:
    m = pd.read_feather(f"{OUT}/{p}_1h_merged.feather")
    vol[p] = m
    print(f"\n{p} ewma_vol% : {q(m.ewma_vol.dropna())}")
    print(f"{p} vol21%    : {q(m.vol21.dropna())}")
    print(f"{p} vol63%    : {q(m.vol63.dropna())}")
    print(f"{p} ATR% (range/close): {q(m.range_pct)}")
    print(f"{p} 21h-mean range%: {q(m.range21.dropna())}")

print("\n" + "=" * 100)
print("B. 1h GAP / ADVERSE-MOVE DISTRIBUTIONS (vs prior close, %)")
for p in PAIRS:
    m = vol[p]
    up = m.hi_gap_pct.dropna()   # worst up-jump within the bar vs prior close (adverse to short)
    dn = m.lo_gap_pct.dropna()   # worst down-jump (adverse to long)
    print(f"\n{p} up-gap%  (short-adverse):  {q(up)}  mean={up.mean():.3f}")
    print(f"{p} dn-gap%  (long-adverse):   {q(-dn)}")
    for thr in (1.0, 2.0, 3.0, 4.0, 5.0, 7.33, 8.0):
        n = (up >= thr).sum()
        print(f"   bars with up-gap >= {thr:5.2f}%: {n:5d}  ({n/len(up)*100:.3f}% of {len(up)} bars) "
              f"~ {n/ (len(up)/24/365):.1f}/yr")

print("\n" + "=" * 100)
print("C. 4h FORWARD ADVERSE EXCURSION from a bar close (short = up-move, %)")
for p in PAIRS:
    m = vol[p]
    a = m.adv4h_short_pct.dropna()
    print(f"{p} short-adv 4h%: {q(a)}  count>{0:5} {(a>0).sum()}")
    for thr in (2, 4, 8, 16, 32.3, 49):
        print(f"   4h windows with short-adverse move >= {thr:5.1f}%: {(a >= thr).sum()} "
              f"({(a >= thr).mean()*100:.2f}%)")

print("\n" + "=" * 100)
print("D. REGIME HOURS (1h close vs EMA50/EMA200 of 1h closes; causal, current bar)")
reg = {}
for p in PAIRS:
    m = vol[p].copy()
    m["ema50"] = m.close.ewm(span=50, adjust=False).mean()
    m["ema200"] = m.close.ewm(span=200, adjust=False).mean()
    m["regime"] = np.where((m.ema50 > m.ema200) & (m.close > m.ema50), "trend_up",
                  np.where((m.ema50 < m.ema200) & (m.close < m.ema50), "trend_down", "range"))
    # vol state on ewma_vol quantiles per pair
    q90 = m.ewma_vol.quantile(0.90)
    m["vol_spike"] = m.ewma_vol > q90
    m["funding_ext"] = m.funding.abs() >= 0.0005
    reg[p] = m
    vc = m.regime.value_counts(normalize=True) * 100
    print(f"\n{p}: trend_up {vc.get('trend_up',0):.1f}%  trend_down {vc.get('trend_down',0):.1f}%  "
          f"range {vc.get('range',0):.1f}%   vol_spike(q90={q90:.3f}%) {m.vol_spike.mean()*100:.1f}% of hours "
          f" funding|>=5bp| {m.funding_ext.mean()*100:.2f}% of funded hours")

print("\nvol_spike co-occurrence across pairs (hour-aligned):")
mat = pd.DataFrame({p: reg[p].set_index("date").vol_spike for p in PAIRS}).fillna(False)
print("  all-3 vol spike same hour:", (mat.all(axis=1)).mean() * 100, "% of hours")
print("  >=2 of 3:", (mat.sum(axis=1) >= 2).mean() * 100, "% of hours")

print("\n" + "=" * 100)
print("E. SELL-OFF CONDITIONAL VOL (worst 24h windows)")
rets = pd.DataFrame({p: vol[p].set_index("date").ret for p in PAIRS})
rets = rets.dropna()
idx_ret = rets.mean(axis=1)  # equal-weight index of the 3
worst = idx_ret.nsmallest(24)  # 24 worst hours
print("24 worst index hours:", [str(t) for t in worst.index[:6]], "...")
sel = rets.loc[worst.index]
print(f"mean |ret| in worst-24h: {sel.abs().mean().mean()*100:.2f}%/h vs all-sample {rets.abs().mean().mean()*100:.2f}%/h")
for p in PAIRS:
    m = vol[p].set_index("date")
    v_in = m.loc[worst.index, "ewma_vol"]
    print(f"{p}: ewma_vol in worst-24h mean {v_in.mean():.2f}% vs all {m.ewma_vol.mean():.2f}% "
          f"({v_in.mean()/m.ewma_vol.mean():.1f}x)")

print("\n" + "=" * 100)
print("F. DATA-GAP CENSUS (outage proxy: missing 1h bars within each feather's own span)")
for p in PAIRS:
    m = vol[p]
    dt = m.date.diff().dt.total_seconds() / 3600
    gaps = dt[dt > 1.0]
    print(f"{p}: {len(gaps)} gaps > 1h; longest {gaps.max() if len(gaps) else 0:.0f}h; "
          f"total missing {gaps.sum() - len(gaps):.0f} bars; "
          f"gaps list: {[(str(m.date.iloc[i-1]), int(g)) for i, g in gaps.items()][:12]}")

print("\n" + "=" * 100)
print("G. SUI 2025-10-10 flash-crash bar (from 1h futures feather)")
sui = vol["SUI"]
b = sui[(sui.date >= "2025-10-10 20:00") & (sui.date <= "2025-10-10 22:00")]
print(b[["date", "open", "high", "low", "close", "range_pct", "volume"]].to_string(index=False))
pre = sui[sui.date == "2025-10-10 20:00"].iloc[0]
print(f"wick drop vs prev close: {(b.low.min()/pre.open-1)*100:.1f}% ; recovery within 3h to "
      f"{sui[sui.date=='2025-10-10 23:00'].close.values[0]:.4f}")
