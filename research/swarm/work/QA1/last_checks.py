"""QA1: last checks — CIs, filtered TP grid, duration, baseline bar_dir (SIMULATION ONLY)."""
import pandas as pd, numpy as np, os
ROOT = os.path.expanduser("~/Downloads/Algotrading")
ded = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_unique.csv")
df = pd.read_csv(f"{ROOT}/research/swarm/data/trades.csv")
rng = np.random.default_rng(3)

def pf(s):
    s = np.asarray(s, float); return s[s > 0].sum() / abs(s[s <= 0].sum()) if (s <= 0).any() else np.inf
def boot_pf(g, n=4000):
    v = g.profit_ratio.values; out = []
    for _ in range(n):
        b = v[rng.integers(0, len(v), len(v))]
        if (b <= 0).any(): out.append(pf(b))
    return np.median(out), *np.percentile(out, [2.5, 97.5])

print("=== PF bootstrap CIs ===")
cands = {
 "base": ded,
 "rsi<=45&adx>=22": ded[(ded.rsi14 <= 45) & (ded.adx14 >= 22)],
 "adx>=22": ded[ded.adx14 >= 22],
 "drop 06-11h": ded[~ded.hour_utc.between(6, 11)],
 "drop SUI": ded[ded.pair != "SUI/USDT:USDT"],
}
for k, g in cands.items():
    m, lo, hi = boot_pf(g)
    print(f"{k:18s} n={len(g):3d} nwin={int(g.win.sum()):3d} wr={g.win.mean():.3f} pf={pf(g.profit_ratio):.2f} CI[{lo:.2f},{hi:.2f}] tot={g.profit_ratio.sum():+.3f}")

print("\n=== TP replay on filtered subset (rsi<=45 & adx>=22), exact MFE ===")
for T in [2, 2.5, 3, 3.5, 4, 5, 6, 7]:
    g = cands["rsi<=45&adx>=22"]
    o = g.open_rate.values; mfe = g.mfe_price_pct.values
    exitp = np.where(mfe >= T, o * (1 - T / 100), g.close_rate.values)
    pr = (o - exitp) / o - g.fee_drag.values
    print(f"TP={T:>3}%: nwin={int((pr>0).sum())} wr={(pr>0).mean():.3f} pf={pf(pr):.2f} tot={pr.sum():+.3f}")

print("\n=== duration: winners vs losers (family unique) ===")
print(ded.groupby('win').trade_duration.describe(percentiles=[.25,.5,.75]).round(1).to_string())
print("spearman duration~profit", round(ded[['trade_duration','profit_ratio']].corr(method='spearman').iloc[0,1], 3))

print("\n=== baseline all rank shorts: bar_dir effect ===")
sh = df[(df.phase == 'rank') & (df.is_short == 1)]
print(sh.groupby('bar_dir').agg(n=('win','size'), wr=('win','mean'), avg=('profit_ratio','mean')).round(4).to_string())

print("\n=== family: hour 06-11 detail by pair ===")
g = ded[ded.hour_utc.between(6, 11)]
print(g.groupby('pair').agg(n=('win','size'), nwin=('win','sum'), avg=('profit_ratio','mean'), tot=('profit_ratio','sum')).round(4).to_string())
print("\n=== family: SUI detail by exit/variant ===")
sui = ded[ded.pair == 'SUI/USDT:USDT']
print("SUI n", len(sui), "wr", round(sui.win.mean(), 3), "pf", round(pf(sui.profit_ratio), 2))
print(sui[['rsi14','adx14','ret_24h_pct']].describe().round(2).to_string())

print("\n=== sanity: winners' realized vs MFE by entry-RSI bucket ===")
ded['rb'] = pd.cut(ded.rsi14, [0, 38, 45, 55, 70])
print(ded.groupby('rb', observed=True).agg(n=('win','size'), wr=('win','mean'), mfe=('mfe_price_pct','median'), realized=('px_ret', lambda s: (s*100).median())).round(3).to_string())
