"""QA1: threshold sweeps + combined filters on deduped family (SIMULATION ONLY)."""
import pandas as pd, numpy as np, os
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ROOT = os.path.expanduser("~/Downloads/Algotrading")
d = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_unique.csv")

def pf(s):
    return s[s > 0].sum() / abs(s[s <= 0].sum()) if (s <= 0).any() else np.inf

def stats(sub):
    return dict(n=len(sub), nwin=int(sub.win.sum()), wr=round(sub.win.mean(), 3),
                pf=round(pf(sub.profit_ratio), 3), avg=round(sub.profit_ratio.mean(), 4),
                tot=round(sub.profit_ratio.sum(), 4))

print("base", stats(d))

for f in ["rsi14", "ret_24h_pct", "adx14", "dist_ema50_pct", "vol_z20"]:
    print(f"\n--- sweep {f} (keep <= cut) ---")
    qs = np.round(d[f].quantile([0.15, 0.25, 0.35, 0.5, 0.65, 0.75, 0.85]).values, 3)
    for c in qs:
        keep = d[d[f] <= c]; drop = d[d[f] > c]
        ks = stats(keep)
        print(f"cut<={c:>8}: n={ks['n']:3d} nwin={ks['nwin']:3d} wr={ks['wr']:.3f} pf={ks['pf']:.2f} "
              f"avg={ks['avg']:+.4f} tot={ks['tot']:+.3f} | dropped n={len(drop):3d} "
              f"drop_avg={drop.profit_ratio.mean():+.4f}")

print("\n--- sweep adx (keep >= cut) ---")
for c in [20, 22, 25, 28, 30, 35]:
    keep = d[d.adx14 >= c]; print(f"adx>={c}: {stats(keep)}")

print("\n--- combined rsi<=45 & adx>=22 ---")
for r, a in [(45, 20), (45, 22), (45, 25), (45, 28), (42, 22), (48, 22), (45, 18)]:
    keep = d[(d.rsi14 <= r) & (d.adx14 >= a)]
    revoked = d[~((d.rsi14 <= r) & (d.adx14 >= a))]
    print(f"rsi<={r} adx>={a}: {stats(keep)} | removed avg={revoked.profit_ratio.mean():+.4f} removed_wins={int(revoked.win.sum())}")

print("\n--- combined rsi<=45 & ret24<=-1 ---")
for r, m in [(45, -1.0), (45, -1.5), (44, -1.0), (46, -0.5), (45, -0.5)]:
    keep = d[(d.rsi14 <= r) & (d.ret_24h_pct <= m)]
    print(f"rsi<={r} ret24<={m}: {stats(keep)}")

print("\n--- rsi<=45 & adx>=22 & vol_z<=1 ---")
keep = d[(d.rsi14 <= 45) & (d.adx14 >= 22) & (d.vol_z20 <= 1.0)]
print(stats(keep), "removed", stats(d[~d.index.isin(keep.index)]))

print("\n--- per-variant effect of rsi<=45 & adx>=22 ---")
for s, g in d.groupby("strategy"):
    k = g[(g.rsi14 <= 45) & (g.adx14 >= 22)]
    print(f"{s:32s} all n={len(g):2d} wr={g.win.mean():.3f} | kept n={len(k):2d} wr={k.win.mean():.3f} avg={k.profit_ratio.mean():+.4f}")

print("\n--- logistic: win ~ rsi + adx + vol_z + ret24 ---")
X = d[["rsi14", "adx14", "vol_z20", "ret_24h_pct"]].dropna()
y = d.loc[X.index, "win"]
Xs = StandardScaler().fit_transform(X)
lr = LogisticRegression(C=1.0, max_iter=1000).fit(Xs, y)
for name, coef in zip(X.columns, lr.coef_[0]):
    print(f"{name:14s} coef={coef:+.3f} (per 1 SD)")
print("train acc", round(lr.score(Xs, y), 3), "n", len(y))
