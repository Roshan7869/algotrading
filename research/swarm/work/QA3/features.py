import pandas as pd, numpy as np
from scipy import stats
pd.set_option('display.width', 250)
F = '/home/roshan/Downloads/Algotrading/research/swarm/data/trades.csv'
df = pd.read_csv(F)
r = df[df.phase == 'rank'].copy()

def bh(pvals, alpha=0.05):
    p = np.array(pvals); n = len(p); order = np.argsort(p)
    thr = alpha * (np.arange(1, n + 1)) / n
    passed = p[order] <= thr
    k = passed.sum()
    return k, (thr[0] if n else np.nan)

def scan(sub, feats, label):
    print(f'\n=== {label} (n={len(sub)}, win={sub.win.mean():.3f}, mean={sub.profit_ratio.mean()*100:.2f}%) ===')
    out = []
    for f in feats:
        if f not in sub: continue
        v = pd.to_numeric(sub[f], errors='coerce')
        if v.notna().sum() < 30 or v.nunique() < 3: continue
        m = v.notna()
        if m.sum() < 30: continue
        rho, p = stats.spearmanr(v[m], sub.profit_ratio[m])
        # also test top/bottom tercile mean
        try:
            q = pd.qcut(v[m], 3, labels=False, duplicates='drop')
            lo = sub.profit_ratio[m][q == 0]; hi = sub.profit_ratio[m][q == q.max()]
            u, p2 = stats.mannwhitneyu(lo, hi)
        except Exception:
            lo = hi = None; p2 = 1
        out.append(dict(feat=f, rho=round(rho, 3), p_spearman=round(p, 4), p_tercile=round(p2, 4),
                        mean_lo=round(lo.mean() * 100, 2), mean_hi=round(hi.mean() * 100, 2), n=int(m.sum())))
    t = pd.DataFrame(out).sort_values('p_spearman')
    print(t.head(10).to_string(index=False))
    k, thr = bh(t['p_spearman'].values)
    print(f'BH: {k} of {len(t)} features pass at alpha=0.05 (first threshold {thr:.4f})')
    return t

FE = ['rsi14', 'atr_pct', 'adx14', 'dist_ema50_pct', 'ema50_gt_200', 'ret_24h_pct', 'ret_4h_pct', 'vol_z20',
      'body_frac', 'upper_wick_frac', 'lower_wick_frac', 'bar_dir', 'funding_rate', 'mae_price_pct', 'mfe_price_pct',
      'prev_volume']

longs = r[~r.is_short]
shorts = r[r.is_short]
scan(longs, FE, 'ALL RANK LONGS')
scan(shorts, FE, 'ALL RANK SHORTS')
scan(r[r.strategy == 'AroonMomentumEngine_V2_L'], FE, 'AROON V2 (all long)')

print('\n=== long book: simple filter candidates (mean %, n, win%) ===')
cands = {
    'rsi14 < 30': longs.rsi14 < 30,
    'rsi14 > 55': longs.rsi14 > 55,
    'ret_24h < -3': longs.ret_24h_pct < -3,
    'ret_24h > 0': longs.ret_24h_pct > 0,
    'dist_ema50 < -2': longs.dist_ema50_pct < -2,
    'dist_ema50 > 0': longs.dist_ema50_pct > 0,
    'ema50_gt_200': longs.ema50_gt_200 == 1,
    'adx>30': longs.adx14 > 30,
    'vol_z>1': longs.vol_z20 > 1,
    'body<0.3': longs.body_frac < 0.3,
}
for k, m in cands.items():
    s = longs[m]
    print(f'  {k:<18} n={len(s):>3} mean={s.profit_ratio.mean()*100:>6.2f} win={s.win.mean()*100:>5.1f}%')

print('\n=== short book: filter candidates ===')
sc = {
    'rsi14 < 40': shorts.rsi14 < 40,
    'rsi14 > 55': shorts.rsi14 > 55,
    'ret_24h < -3': shorts.ret_24h_pct < -3,
    'dist_ema50 < -2': shorts.dist_ema50_pct < -2,
    'hour 6-11': shorts.hour_utc.isin([6, 7, 8]),
    'hour not 6-11': ~shorts.hour_utc.isin([6, 7, 8]),
    'funding>0': shorts.funding_rate > 0,
}
for k, m in sc.items():
    s = shorts[m]
    print(f'  {k:<18} n={len(s):>3} mean={s.profit_ratio.mean()*100:>6.2f} win={s.win.mean()*100:>5.1f}%')
