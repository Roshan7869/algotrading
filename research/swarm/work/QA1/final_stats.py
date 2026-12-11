"""QA1: final robustness details (SIMULATION ONLY)."""
import pandas as pd, numpy as np, os
from math import sqrt

ROOT = os.path.expanduser("~/Downloads/Algotrading")
fam = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_rows.csv")
ded = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_unique.csv")
rng = np.random.default_rng(11)

def pf(s):
    s = np.asarray(s, float)
    return s[s > 0].sum() / abs(s[s <= 0].sum()) if (s <= 0).any() else np.inf

def wilson(k, n, z=1.96):
    ph = k / n; d = 1 + z*z/n
    c = (ph + z*z/(2*n)) / d; h = z*sqrt(ph*(1-ph)/n + z*z/(4*n*n)) / d
    return c-h, c+h

print("=== per-variant: filter rsi<=45 & adx>=22 (on each variant's own rows) ===")
for s, g in fam.groupby("strategy"):
    k = g[(g.rsi14 <= 45) & (g.adx14 >= 22)]
    other = g[~g.index.isin(k.index)]
    print(f"{s:32s} all n={len(g):2d} nwin={int(g.win.sum()):2d} wr={g.win.mean():.3f} pf={pf(g.profit_ratio):.2f} | "
          f"kept n={len(k):2d} nwin={int(k.win.sum()):2d} wr={(k.win.mean() if len(k) else np.nan):.3f} "
          f"pf={(pf(k.profit_ratio) if len(k) else np.nan):.2f} | dropped avg={other.profit_ratio.mean():+.4f} dropped_wins={int(other.win.sum())}")

print("\n=== pair detail with Wilson CI (family unique) ===")
for p, g in ded.groupby("pair"):
    k = int(g.win.sum()); lo, hi = wilson(k, len(g))
    print(f"{p:15s} n={len(g):2d} nwin={k:2d} wr={g.win.mean():.3f} CI[{lo:.3f},{hi:.3f}] avg={g.profit_ratio.mean():+.4f} tot={g.profit_ratio.sum():+.3f} pf={pf(g.profit_ratio):.2f}")
nod = ded[ded.pair != "SUI/USDT:USDT"]
print(f"drop SUI: n={len(nod)} nwin={int(nod.win.sum())} wr={nod.win.mean():.3f} pf={pf(nod.profit_ratio):.2f} tot={nod.profit_ratio.sum():+.3f}")

print("\n=== hour buckets with CI and baseline contrast ===")
ded["hb"] = pd.cut(ded.hour_utc, [-1, 5, 11, 17, 23], labels=["00-05", "06-11", "12-17", "18-23"])
for h, g in ded.groupby("hb", observed=True):
    k = int(g.win.sum()); lo, hi = wilson(k, len(g))
    print(f"{h}: n={len(g):2d} nwin={k:2d} wr={g.win.mean():.3f} CI[{lo:.3f},{hi:.3f}] avg={g.profit_ratio.mean():+.4f} tot={g.profit_ratio.sum():+.3f}")

print("\n=== bar_dir at entry (bullish vs bearish entry candle) ===")
for b, g in ded.groupby("bar_dir"):
    print(f"bar_dir={b:+.0f}: n={len(g)} nwin={int(g.win.sum())} wr={g.win.mean():.3f} avg={g.profit_ratio.mean():+.4f} tot={g.profit_ratio.sum():+.3f}")

print("\n=== bootstrap: PF(filter) vs PF(base), paired resampling of trades ===")
base = ded.profit_ratio.values
keep = ((ded.rsi14 <= 45) & (ded.adx14 >= 22)).values
diffs, pfs_k, pfs_b = [], [], []
for _ in range(5000):
    idx = rng.integers(0, len(base), len(base))
    b = base[idx]; k = b[keep[idx]]
    if len(k) < 5 or (b <= 0).sum() == 0 or (k <= 0).sum() == 0: continue
    pfs_b.append(pf(b)); pfs_k.append(pf(k)); diffs.append(pf(k) - pf(b))
print("PF base median %.2f CI[%.2f,%.2f]" % (np.median(pfs_b), *np.percentile(pfs_b, [2.5, 97.5])))
print("PF filter median %.2f CI[%.2f,%.2f]" % (np.median(pfs_k), *np.percentile(pfs_k, [2.5, 97.5])))
print("delta PF median %.2f CI[%.2f,%.2f]  P(delta>0)=%.3f" % (np.median(diffs), *np.percentile(diffs, [2.5, 97.5]), np.mean(np.array(diffs) > 0)))

print("\n=== entry time distribution (family unique) vs window ===")
ded["open_date"] = pd.to_datetime(ded.open_date, utc=True)
print(ded.open_date.dt.to_period("W").value_counts().sort_index().to_string())
print("first/last", ded.open_date.min(), ded.open_date.max())

print("\n=== how many winners does each candidate filter cost? ===")
for label, mask in [
    ("rsi<=45&adx>=22", (ded.rsi14 <= 45) & (ded.adx14 >= 22)),
    ("adx>=22", ded.adx14 >= 22),
    ("rsi<=45", ded.rsi14 <= 45),
    ("drop SUI", ded.pair != "SUI/USDT:USDT"),
    ("drop 06-11h", ~ded.hour_utc.between(6, 11)),
    ("rsi<=45&adx>=22&dropSUI&drop06-11", (ded.rsi14 <= 45) & (ded.adx14 >= 22) & (ded.pair != "SUI/USDT:USDT") & ~ded.hour_utc.between(6, 11)),
]:
    k = ded[mask]; lost = ded[~mask]
    print(f"{label:36s} keep n={len(k):3d} nwin={int(k.win.sum()):3d} wr={k.win.mean():.3f} pf={pf(k.profit_ratio):.2f} tot={k.profit_ratio.sum():+.3f} | lost_wins={int(lost.win.sum())} lost_tot={lost.profit_ratio.sum():+.3f}")
