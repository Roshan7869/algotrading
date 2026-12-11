#!/usr/bin/env python
"""CDL: do candlestick patterns / candle shapes on the last closed 1h bar
before entry predict outcome?  SIMULATION ONLY (read-only pandas analysis).

Family = every test in parts A+B, BH-corrected together.
"""
import itertools, json, sys
import numpy as np
import pandas as pd
from scipy import stats

TR = 'research/swarm/data/trades.csv'
OUT = 'research/swarm/work/CDL/trades_tests.json'

CDLS = ['cdlengulfing','cdlhammer','cdlshootingstar','cdldoji','cdlharami',
        'cdlmorningstar','cdleveningstar','cdl3blackcrows','cdl3whitesoldiers',
        'cdlinvertedhammer','cdlhangingman','cdlmarubozu','cdlspinningtop',
        'cdldarkcloudcover','cdlpiercing','cdlbelthold','cdllongline','cdlshortline']


def pf(x):
    x = np.asarray(x, float)
    g = x[x > 0].sum(); l = -x[x < 0].sum()
    return float(g / l) if l > 0 else float('inf')


def wilson(k, n, z=1.959963985):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z*z/n
    c = p + z*z/(2*n)
    h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return ((c - h)/d, (c + h)/d)


def load():
    df = pd.read_csv(TR, parse_dates=['open_date', 'close_date'])
    r = df[df.phase == 'rank'].copy()
    r = r.sort_values('open_date')
    d = r.drop_duplicates(['pair', 'open_date', 'is_short']).reset_index(drop=True)
    return r, d


def base_stats(d):
    out = {}
    for short, g in d.groupby('is_short'):
        out[bool(short)] = dict(n=len(g), wr=float(g.win.mean()),
                                wr_ci=wilson(int(g.win.sum()), len(g)),
                                mean_pr=float(g.profit_ratio.mean()),
                                med_pr=float(g.profit_ratio.median()),
                                pf=pf(g.profit_ratio))
    return out


def test_binary(d, mask_sub, label, direction, family, min_n=8):
    """Compare subset (fire) vs complement (no fire) inside one direction.
    Returns dict or None if too small."""
    g = d[d.is_short == direction]
    a = g[mask_sub.reindex(g.index).fillna(False).astype(bool)]
    b = g[~mask_sub.reindex(g.index).fillna(False).astype(bool)]
    if len(a) < min_n:
        return None
    k1, n1 = int(a.win.sum()), len(a)
    k2, n2 = int(b.win.sum()), len(b)
    ci1 = wilson(k1, n1); ci2 = wilson(k2, n2) if n2 else (np.nan, np.nan)
    # two-proportion z (pooled)
    p_val = np.nan
    if n1 and n2:
        pp = (k1 + k2)/(n1 + n2)
        se = np.sqrt(pp*(1-pp)*(1/n1 + 1/n2))
        if se > 0:
            z = (k1/n1 - k2/n2)/se
            p_val = 2*(1 - stats.norm.cdf(abs(z)))
    # profit_ratio mean lift: Welch
    p_pr = np.nan
    if n2 >= 5:
        p_pr = stats.ttest_ind(a.profit_ratio, b.profit_ratio, equal_var=False).pvalue
    return dict(test=label, dirn='short' if direction else 'long',
                n_fire=n1, wr_fire=k1/n1, ci_fire=ci1,
                n_rest=n2, wr_rest=(k2/n2 if n2 else np.nan), ci_rest=ci2,
                wr_lift=(k1/n1 - k2/n2) if n2 else np.nan,
                p_wr=p_val,
                mean_pr_fire=float(a.profit_ratio.mean()),
                mean_pr_rest=(float(b.profit_ratio.mean()) if n2 else np.nan),
                pr_lift=(float(a.profit_ratio.mean() - b.profit_ratio.mean()) if n2 else np.nan),
                p_pr=p_pr,
                pf_fire=pf(a.profit_ratio), pf_rest=(pf(b.profit_ratio) if n2 else np.nan))


def bh(pvals, q=0.10):
    """Benjamini-Hochberg; returns boolean reject array."""
    p = np.asarray(pvals, float)
    ok = ~np.isnan(p)
    idx = np.where(ok)[0]
    rej = np.zeros(len(p), bool)
    if len(idx) == 0:
        return rej
    ps = p[idx]
    order = np.argsort(ps)
    m = len(ps)
    thresh = q*np.arange(1, m+1)/m
    passed = ps[order] <= thresh
    if passed.any():
        kmax = np.max(np.where(passed)[0])
        sel = order[:kmax+1]
        rej[idx[sel]] = True
    return rej


def bucket_tests(d, out, family_label):
    """Tercile split of shape features, within direction, top vs bottom."""
    feats = ['body_frac', 'upper_wick_frac', 'lower_wick_frac', 'vol_z20',
             'atr_pct', 'rsi14']
    res = []
    for direction in (True, False):
        g = d[d.is_short == direction]
        for f in feats:
            x = g[f]
            try:
                q1, q2 = x.quantile([1/3, 2/3])
            except Exception:
                continue
            lo = g[x <= q1]; hi = g[x >= q2]
            if min(len(lo), len(hi)) < 8:
                continue
            r = dict(test=f'tercile {f} top-vs-bottom', dirn='short' if direction else 'long',
                     n_fire=len(hi), wr_fire=float(hi.win.mean()),
                     ci_fire=wilson(int(hi.win.sum()), len(hi)),
                     n_rest=len(lo), wr_rest=float(lo.win.mean()),
                     ci_rest=wilson(int(lo.win.sum()), len(lo)),
                     wr_lift=float(hi.win.mean() - lo.win.mean()),
                     mean_pr_fire=float(hi.profit_ratio.mean()),
                     mean_pr_rest=float(lo.profit_ratio.mean()),
                     pr_lift=float(hi.profit_ratio.mean() - lo.profit_ratio.mean()),
                     pf_fire=pf(hi.profit_ratio), pf_rest=pf(lo.profit_ratio))
            # WR: fisher exact
            r['p_wr'] = stats.fisher_exact(
                [[int(hi.win.sum()), len(hi)-int(hi.win.sum())],
                 [int(lo.win.sum()), len(lo)-int(lo.win.sum())]])[1]
            r['p_pr'] = stats.ttest_ind(hi.profit_ratio, lo.profit_ratio,
                                        equal_var=False).pvalue
            r['p_pr_spearman'] = stats.spearmanr(x, g.profit_ratio).pvalue
            r['rho_spearman'] = stats.spearmanr(x, g.profit_ratio).statistic
            res.append(r)
    return res


def main():
    r, d = load()
    base = base_stats(d)
    print('=== BASELINE (deduped rank, n=%d) ===' % len(d))
    for k, v in base.items():
        print(('SHORT' if k else 'LONG'), v)

    tests = []
    # ---- A1: pattern fires (any value) vs not, within direction
    for c in CDLS:
        fire = d[c] != 0
        for direction in (True, False):
            t = test_binary(d, fire, f'{c} fires', direction, 'A1')
            if t: tests.append(t)
    # ---- A2: alignment test among fires: aligned==+1 (with trade) vs -1 (against)
    for c in CDLS:
        col = c + '_aligned'
        fire = d[c] != 0
        sub = d[fire & d[col].notna()]
        for direction in (True, False):
            g = sub[sub.is_short == direction]
            with_t = g[g[col] == 1]; against = g[g[col] == -1]
            if len(with_t) < 8 or len(against) < 5:
                continue
            k1, n1 = int(with_t.win.sum()), len(with_t)
            k2, n2 = int(against.win.sum()), len(against)
            tests.append(dict(
                test=f'{c} aligned(+1) vs against(-1)', dirn='short' if direction else 'long',
                n_fire=n1, wr_fire=k1/n1, ci_fire=wilson(k1, n1),
                n_rest=n2, wr_rest=k2/n2, ci_rest=wilson(k2, n2),
                wr_lift=k1/n1 - k2/n2,
                p_wr=stats.fisher_exact([[k1, n1-k1], [k2, n2-k2]])[1],
                mean_pr_fire=float(with_t.profit_ratio.mean()),
                mean_pr_rest=float(against.profit_ratio.mean()),
                pr_lift=float(with_t.profit_ratio.mean() - against.profit_ratio.mean()),
                p_pr=stats.ttest_ind(with_t.profit_ratio, against.profit_ratio,
                                     equal_var=False).pvalue,
                pf_fire=pf(with_t.profit_ratio), pf_rest=pf(against.profit_ratio)))
    # ---- A3: direction of the bar (bar_dir) vs trade direction
    for direction in (True, False):
        g = d[d.is_short == direction]
        for val, nm in ((1.0, 'bull bar'), (-1.0, 'bear bar')):
            m = g.bar_dir == val
            t = test_binary(d, (d.bar_dir == val), f'prev bar is {nm}', direction, 'A3')
            if t: tests.append(t)
    # ---- B: shape terciles
    tests += bucket_tests(d, None, 'B')

    # BH over the whole family
    pv = np.array([np.nan if not np.isfinite(t.get('p_wr', np.nan)) else t['p_wr'] for t in tests])
    rej10 = bh(pv, 0.10); rej05 = bh(pv, 0.05)
    for t, r10, r05 in zip(tests, rej10, rej05):
        t['bh10'] = bool(r10); t['bh05'] = bool(r05)
        t['label'] = 'CONFIRMED' if r10 and abs(t['pr_lift']) > 0.004 else ('HYPOTHESIS' if t['p_wr'] == t['p_wr'] and t['p_wr'] < 0.05 else 'NOISE')

    print('\n=== TESTS: %d, survive BH q=0.10: %d, q=0.05: %d ===' % (len(tests), sum(rej10), sum(rej05)))
    s = sorted(tests, key=lambda t: (np.nan_to_num(t['p_wr'], nan=1.0)))
    print('%-46s %-5s %5s %6s %6s %8s %8s %6s %6s %5s' % (
        'test','dir','n_fire','wr_f','wr_r','pr_lift','p_wr','pf_f','pf_r','BH10'))
    for t in s:
        print('%-46s %-5s %5d %6.3f %6.3f %8.4f %8.4f %6.3f %6.3f %5s' % (
            t['test'][:46], t['dirn'], t['n_fire'], t['wr_fire'],
            np.nan_to_num(t['wr_rest'], nan=0), np.nan_to_num(t['pr_lift'], nan=0),
            np.nan_to_num(t['p_wr'], nan=1), np.nan_to_num(t['pf_fire'], nan=0),
            np.nan_to_num(t['pf_rest'], nan=0), 'Y' if t['bh10'] else ''))

    json.dump(dict(baseline={str(k):v for k,v in base.items()},
                   n_tests=len(tests), bh10=int(sum(rej10)), bh05=int(sum(rej05)),
                   tests=tests), open(OUT, 'w'), indent=1, default=str)
    print('\nwrote', OUT)


if __name__ == '__main__':
    main()
