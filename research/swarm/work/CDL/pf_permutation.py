#!/usr/bin/env python
"""CDL part 3: is the PF lift from each veto rule distinguishable from
randomly dropping the same number of trades?  (permutation test)"""
import numpy as np, pandas as pd
rng = np.random.default_rng(7)

TR = 'research/swarm/data/trades.csv'
df = pd.read_csv(TR, parse_dates=['open_date'])
r = df[df.phase == 'rank'].sort_values('open_date')
d = r.drop_duplicates(['pair', 'open_date', 'is_short']).reset_index(drop=True)
pr = d.profit_ratio.values


def pf(x):
    l = -x[x < 0].sum()
    return x[x > 0].sum()/l if l > 0 else np.inf


base = pf(pr)
cands = ['cdlharami', 'cdlshortline', 'cdlspinningtop', 'cdlbelthold',
         'cdlengulfing', 'cdllongline', 'cdldoji']
print('baseline PF %.4f  n=%d  wins=%d  total_pr=%+.4f\n' % (base, len(pr), d.win.sum(), pr.sum()))
print('%-16s %4s %4s %8s %8s %8s %8s %7s' % (
    'veto pattern', 'n_rm', 'w_rm', 'PF_keep', 'dPF', 'perm_p', 'perm_q95', 'rank'))
for c in cands:
    m = d[c].ne(0).values
    k = m.sum()
    if k == 0 or k >= len(d):
        continue
    keep = pr[~m]
    p0 = pf(keep)
    # permutation: drop k random trades
    sims = np.empty(4000)
    for i in range(4000):
        idx = rng.choice(len(pr), size=k, replace=False)
        mask = np.ones(len(pr), bool); mask[idx] = False
        sims[i] = pf(pr[mask])
    pv = (sims >= p0).mean()
    print('%-16s %4d %4d %8.4f %+8.4f %8.4f %8.4f %7.1f%%' % (
        c, k, int(d.win.values[m].sum()), p0, p0-base, pv,
        np.quantile(sims, 0.95), 100*(sims < p0).mean()))
print('\n(perm_p = P(random same-size drop gives PF >= observed); '
      'perm_q95 = 95th pct of random-drop PF)')

print('\n--- what the harami-fired trades look like (the 19 removed) ---')
m = d.cdlharami.ne(0)
h = d[m]
print('n=%d wins=%d wr=%.3f mean_pr=%+.4f median=%+.4f' % (
    len(h), h.win.sum(), h.win.mean(), h.profit_ratio.mean(), h.profit_ratio.median()))
print('exit reasons:'); print(h.exit_reason.value_counts().to_string())
print('by direction:'); print(h.groupby('is_short').agg(n=('win','size'), wr=('win','mean'),
                                                       pr=('profit_ratio','mean')).to_string())
print('by strategy:'); print(h.groupby('strategy').agg(n=('win','size'), pr=('profit_ratio','mean')).to_string())
print('aligned values:', h.cdlharami_aligned.value_counts().to_dict())
print('\nnon-harami baseline for comparison: n=%d wr=%.3f mean_pr=%+.4f' % (
    (~m).sum(), d[~m].win.mean(), d[~m].profit_ratio.mean()))
w = h.profit_ratio
print('harami excess-loss contribution: sum=%+.4f vs equal-n random mean %.4f' % (
    w.sum(), pr.mean()*len(w)))
