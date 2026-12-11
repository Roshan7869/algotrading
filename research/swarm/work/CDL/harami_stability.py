#!/usr/bin/env python
"""CDL part 5: stability of the one rule that met both criteria (harami veto)."""
import numpy as np, pandas as pd
df = pd.read_csv('research/swarm/data/trades.csv', parse_dates=['open_date'])
r = df[df.phase == 'rank'].sort_values('open_date')
d = r.drop_duplicates(['pair', 'open_date', 'is_short']).reset_index(drop=True)


def pf(x):
    x = np.asarray(x, float); l = -x[x < 0].sum()
    return x[x > 0].sum()/l if l > 0 else np.inf


d['har'] = d.cdlharami.ne(0)
mid = d.open_date.quantile(0.5)
d['half'] = np.where(d.open_date <= mid, 'H1(first)', 'H2(second)')
print('split at', mid, '| n H1=%d H2=%d' % ((d.half == 'H1(first)').sum(), (d.half == 'H2(second)').sum()))

print('\n%-14s %-6s %3s %3s %7s %7s %7s %7s' % ('half', 'dir', 'n', 'w', 'PF', 'PF_nohar', 'dPF', 'n_har'))
for half in ['H1(first)', 'H2(second)']:
    for short, lbl in [(None, 'all'), (True, 'short'), (False, 'long')]:
        g = d[d.half == half]
        if short is not None:
            g = g[g.is_short == short]
        if len(g) < 10:
            continue
        a = g[g.har]; b = g[~g.har]
        print('%-14s %-6s %3d %3d %7.3f %7.3f %+7.3f %7d' % (
            half, lbl, len(g), int(g.win.sum()), pf(g.profit_ratio),
            pf(b.profit_ratio), pf(b.profit_ratio)-pf(g.profit_ratio), len(a)))

print('\nper-pair effect of harami:')
for pair, g in d.groupby('pair'):
    a = g[g.har]; b = g[~g.har]
    if len(a) == 0: 
        print('  %-14s harami n=0' % pair); continue
    print('  %-14s harami n=%2d mean_pr=%+.4f | rest n=%2d mean_pr=%+.4f' % (
        pair, len(a), a.profit_ratio.mean(), len(b), b.profit_ratio.mean()))

print('\nharami open_date clustering (19 trades):')
h = d[d.har]
print(h.open_date.dt.floor('D').value_counts().head(8).to_string())
print('\nSOL/XRP/SUI 1h: does harami fire in the same regime? (candle-only sanity)')
print('harami fires %d of %d deduped trades (%.1f%%)' % (
    d.har.sum(), len(d), 100*d.har.mean()))
