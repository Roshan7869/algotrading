"""QA1: win-vs-loss entry-feature screen, deduped family (SIMULATION ONLY)."""
import pandas as pd, numpy as np, os
from scipy import stats

ROOT = os.path.expanduser("~/Downloads/Algotrading")
ded = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_unique.csv")
rng = np.random.default_rng(7)

NUM = ["rsi14", "adx14", "atr_pct", "dist_ema50_pct", "ret_24h_pct", "ret_4h_pct",
       "vol_z20", "funding_rate", "hour_utc", "body_frac", "upper_wick_frac",
       "lower_wick_frac", "prev_volume"]

def auc(x, y):
    """P(x_win > x_loss) via Mann-Whitney U / (n1*n2)."""
    xw = x[y == 1].dropna(); xl = x[y == 0].dropna()
    if len(xw) < 3 or len(xl) < 3: return np.nan
    u = stats.mannwhitneyu(xw, xl, alternative="two-sided").statistic
    return u / (len(xw) * len(xl))

def boot_ci_diff(x, y, n=3000):
    xw = x[y == 1].dropna().values; xl = x[y == 0].dropna().values
    if len(xw) < 3 or len(xl) < 3: return (np.nan, np.nan)
    d = np.array([rng.choice(xw, len(xw)).mean() - rng.choice(xl, len(xl)).mean() for _ in range(n)])
    return tuple(np.percentile(d, [2.5, 97.5]))

rows = []
for f in NUM:
    x = ded[f]; y = ded["win"]
    xw = x[y == 1].dropna(); xl = x[y == 0].dropna()
    if len(xw) < 3 or len(xl) < 3: continue
    p = stats.mannwhitneyu(xw, xl, alternative="two-sided").pvalue
    lo, hi = boot_ci_diff(x, y)
    rows.append(dict(feature=f, n_win=len(xw), n_loss=len(xl),
                     mean_win=xw.mean(), mean_loss=xl.mean(),
                     med_win=xw.median(), med_loss=xl.median(),
                     auc=auc(x, y), p=p, diff=xw.mean() - xl.mean(),
                     ci_lo=lo, ci_hi=hi))
res = pd.DataFrame(rows)
# Benjamini-Hochberg
m = len(res); order = res.p.rank(method="first")
res["bh"] = (res.p * m / order).clip(upper=1.0)
res = res.sort_values("p")
pd.set_option("display.width", 200)
print(res.round(4).to_string(index=False))

print("\n--- categorical ---")
for f in ["pair", "ema50_gt_200", "bar_dir"]:
    t = ded.groupby(f).agg(n=("win", "size"), wr=("win", "mean"), avg=("profit_ratio", "mean"),
                           tot=("profit_ratio", "sum"))
    print("\n", f); print(t.round(4).to_string())

print("\n--- hour buckets (UTC) ---")
ded["hb"] = pd.cut(ded.hour_utc, [-1, 5, 11, 17, 23], labels=["00-05", "06-11", "12-17", "18-23"])
print(ded.groupby("hb", observed=True).agg(n=("win", "size"), wr=("win", "mean"),
      avg=("profit_ratio", "mean"), tot=("profit_ratio", "sum")).round(4).to_string())
print("\nchi2 hourxwin", stats.chi2_contingency(pd.crosstab(ded.hour_utc, ded.win))[1],
      "pairxwin", stats.chi2_contingency(pd.crosstab(ded.pair, ded.win))[1])

print("\n--- aligned candle patterns (only nonzero) ---")
for c in [x for x in ded.columns if x.endswith("_aligned")]:
    nz = ded[ded[c] != 0]
    if len(nz) >= 8:
        print(f"{c:28s} n={len(nz):3d} wr={nz.win.mean():.3f} avg={nz.profit_ratio.mean():+.4f} "
              f"dev={(nz[c]>0).sum()}/{len(nz)} aligned")
