"""REG part 4: rule evaluation on the actual rank book + split-half stability."""
import os
import numpy as np, pandas as pd
ROOT = "/home/roshan/Downloads/Algotrading"
OUT = f"{ROOT}/research/swarm/work/REG"
RNG = np.random.default_rng(3)

m = pd.read_csv(f"{OUT}/trades_regime.csv", parse_dates=["open_date"])
m["half"] = np.where(m.open_date < m.open_date.quantile(0.5), "h1", "h2")


def pf(a):
    a = np.asarray(a, float); neg = -a[a < 0].sum()
    return (a[a > 0].sum() / neg) if neg > 0 else np.inf


def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def boot(a, B=2000):
    a = np.asarray(a, float); n = len(a)
    v = np.array([pf(a[RNG.integers(0, n, n)]) for _ in range(B)])
    v = v[np.isfinite(v)]
    return (np.percentile(v, 2.5), np.percentile(v, 97.5)) if len(v) > B * .9 else (np.nan, np.nan)


rules = {
    "no filter (whole book)":        lambda d: d.index == d.index,
    "shorts only":                   lambda d: d.is_short,
    "longs only":                    lambda d: ~d.is_short,
    "shorts & trend_down":           lambda d: d.is_short & (d.trend == "trend_down"),
    "shorts & range":                lambda d: d.is_short & (d.trend == "range"),
    "shorts & high_vol":             lambda d: d.is_short & (d.vol == "high_vol"),
    "shorts & fund_neg":             lambda d: d.is_short & (d.funding == "fund_neg"),
    "shorts & trend_down & hi_vol":  lambda d: d.is_short & (d.trend == "trend_down") & (d.vol == "high_vol"),
    "shorts & trend_down & fund_neg": lambda d: d.is_short & (d.trend == "trend_down") & (d.funding == "fund_neg"),
    "shorts & NOT trend_up":         lambda d: d.is_short & (d.trend != "trend_up"),
}
rows = []
for name, fn in rules.items():
    g = m[fn(m)]
    a = g.profit_ratio.to_numpy(float)
    if len(g) == 0:
        continue
    lo, hi = wilson(int((a > 0).sum()), len(a))
    pl, ph = boot(a)
    rows.append(dict(rule=name, n=len(g), wr=(a > 0).mean(), wr_lo=lo, wr_hi=hi,
                     pf=pf(a), pf_lo=pl, pf_hi=ph, tot_pr=a.sum(),
                     mean_pr=a.mean(), kept=len(g) / len(m)))
R = pd.DataFrame(rows).sort_values("pf", ascending=False)
print("=== RULE EVALUATION on all 749 rank trades (1x) ===")
print(R.to_string(index=False, float_format=lambda v: f"{v:,.3f}"))
R.to_csv(f"{OUT}/rules_eval.csv", index=False)

print("\n=== split-half stability by trend regime (all trades) ===")
for (tv, hf), g in m.groupby(["regime_trend_vol", "half"]):
    a = g.profit_ratio.to_numpy(float)
    print(f"  {tv:22s} {hf} n={len(g):3d} wr={(a>0).mean():.3f} pf={pf(a):6.2f} mean={a.mean():+.4f}")

print("\n=== monthly/10-day blocks: hours per trend regime + short PF ===")
m["blk"] = pd.cut(m.open_date, bins=3, labels=False)
for (tr, blk), g in m.groupby(["trend", "blk"]):
    if len(g) < 3:
        continue
    a = g.profit_ratio.to_numpy(float)
    print(f"  block{blk} {tr:11s} n={len(g):3d} share_short={g.is_short.mean():.2f} "
          f"pf={pf(a):6.2f} mean={a.mean():+.4f}")

print("\n=== per-strategy best/worst regime (n>=10 cells only) ===")
d = m.drop_duplicates(subset=["sym", "open_date", "is_short"])  # not used for cells
cells = []
for (st, rg), g in m.groupby(["strategy", "regime"]):
    if len(g) < 10:
        continue
    a = g.profit_ratio.to_numpy(float)
    cells.append(dict(strategy=st, regime=rg, n=len(g), pf=pf(a), mean=a.mean()))
C = pd.DataFrame(cells)
for st, g in C.groupby("strategy"):
    g = g.sort_values("mean", ascending=False)
    print(f"  {st:48s} best={g.iloc[0].regime:32s} n={g.iloc[0].n:3d} "
          f"pf={g.iloc[0].pf:5.2f} | worst={g.iloc[-1].regime:32s} n={g.iloc[-1].n:3d} "
          f"pf={g.iloc[-1].pf:5.2f}")
