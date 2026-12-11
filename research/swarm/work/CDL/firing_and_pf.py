#!/usr/bin/env python
"""CDL part 2: firing rates, dedupe sensitivity, PF impact of veto/confirm rules."""
import json
import numpy as np
import pandas as pd
from scipy import stats

TR = 'research/swarm/data/trades.csv'
CDLS = ['cdlengulfing','cdlhammer','cdlshootingstar','cdldoji','cdlharami',
        'cdlmorningstar','cdleveningstar','cdl3blackcrows','cdl3whitesoldiers',
        'cdlinvertedhammer','cdlhangingman','cdlmarubozu','cdlspinningtop',
        'cdldarkcloudcover','cdlpiercing','cdlbelthold','cdllongline','cdlshortline']


def pf(x):
    x = np.asarray(x, float)
    l = -x[x < 0].sum()
    return float(x[x > 0].sum()/l) if l > 0 else float('inf')


def wilson(k, n, z=1.959963985):
    if n == 0: return (np.nan, np.nan)
    p = k/n; d = 1+z*z/n; c = p+z*z/(2*n)
    h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return ((c-h)/d, (c+h)/d)


df = pd.read_csv(TR, parse_dates=['open_date','close_date'])
r = df[df.phase == 'rank'].sort_values('open_date')
d = r.drop_duplicates(['pair','open_date','is_short']).reset_index(drop=True)

print('=== A. firing rate of each pattern (deduped rank, n=%d) ===' % len(d))
print('%-20s %6s %6s %6s %6s %6s' % ('pattern','n_any','sh_fire','sh_n','lg_fire','lg_n'))
rows=[]
for c in CDLS:
    any_f = int((d[c] != 0).sum())
    sh = d[d.is_short]; lg = d[~d.is_short]
    sf = int((sh[c] != 0).sum()); lf = int((lg[c] != 0).sum())
    rows.append((c, any_f, sf, len(sh), lf, len(lg)))
    print('%-20s %6d %6d %6d %6d %6d' % (c, any_f, sf, len(sh), lf, len(lg)))
print('\npatterns with <8 fires in BOTH directions (untestable per-direction):',
      [c for c,s1,n1,s2,n2 in [(x[0],x[2],x[3],x[4],x[5]) for x in rows] if s1 < 8 and s2 < 8])

print('\n=== B. dedupe sensitivity: first-row vs mean-profit_ratio aggregate ===')
agg = r.groupby(['pair','open_date','is_short'], as_index=False).agg(
    profit_ratio=('profit_ratio','mean'), win=('win','mean'))
agg['win'] = (agg.profit_ratio > 0).astype(int)
print('first-row dedupe: n=%d wr=%.3f pf=%.3f' % (len(d), d.win.mean(), pf(d.profit_ratio)))
print('mean-aggregated : n=%d wr=%.3f pf=%.3f' % (len(agg), agg.win.mean(), pf(agg.profit_ratio)))

print('\n=== C. no dedupe at all (correlated rows, for reference only) ===')
print('n=%d wr=%.3f pf=%.3f' % (len(r), r.win.mean(), pf(r.profit_ratio)))

print('\n=== D. PF impact of veto / confirm rules (deduped, pooled both directions) ===')
base_pf = pf(d.profit_ratio); base_n = len(d); base_wins = int(d.win.sum())
print('baseline: n=%d wins=%d PF=%.3f  gross_win=%.4f' % (
    base_n, base_wins, base_pf, d.profit_ratio[d.profit_ratio>0].sum()))
print('%-42s %5s %6s %7s %7s %7s %7s' % ('rule','n','wins','PF','dPF','wins_lost','pr_lost'))
rules = []
for c in CDLS:
    fire = d[c].ne(0)
    al = d[c+'_aligned']
    rules.append((f'veto: {c} fires', ~fire))
    rules.append((f'confirm: {c} fires', fire))
    rules.append((f'veto: {c} against trade', ~al.eq(-1)))
    rules.append((f'confirm: {c} aligns with trade', al.eq(1)))
out=[]
for name, keep in rules:
    keep = keep.astype(bool) if keep.dtype != bool else keep
    k = d[keep]
    if len(k) == len(d) or len(k) < 30:
        continue
    p = pf(k.profit_ratio); wins = int(k.win.sum())
    lost_w = base_wins - wins
    lost_pr = k.profit_ratio.sum() - d.profit_ratio.sum()
    out.append((name, len(k), wins, p, p-base_pf, lost_w, wins/base_wins, lost_pr))
for o in sorted(out, key=lambda x: -x[4]):
    print('%-42s %5d %6d %7.3f %+7.3f %7d %6.1f%% %+7.4f' % (
        o[0], o[1], o[2], o[3], o[4], o[5], 100*o[6], o[7]))
print('\nrules that raise PF AND keep >=70%% of winners:',
      [o[0] for o in out if o[4] > 0 and o[6] >= 0.70] or 'NONE')

print('\n=== E. RSI-tercile survivor: detail + per-strategy check (short only) ===')
sh = d[d.is_short].copy()
q1, q2 = sh.rsi14.quantile([1/3, 2/3])
print('short rsi14 terciles: q33=%.2f q67=%.2f' % (q1, q2))
for nm, g in [('low rsi (<=q33)', sh[sh.rsi14 <= q1]),
              ('mid', sh[(sh.rsi14 > q1) & (sh.rsi14 < q2)]),
              ('high rsi (>=q67)', sh[sh.rsi14 >= q2])]:
    print('  %-18s n=%3d wr=%.3f ci=%s mean_pr=%+.4f pf=%.2f' % (
        nm, len(g), g.win.mean(), tuple(round(x,3) for x in wilson(int(g.win.sum()), len(g))),
        g.profit_ratio.mean(), pf(g.profit_ratio)))
hi = sh[sh.rsi14 >= q2]
print('\nhigh-rsi shorts by strategy:')
print(hi.groupby('strategy').agg(n=('win','size'), wr=('win','mean'),
                                 pr=('profit_ratio','mean')).round(3).to_string())
print('\nhigh-rsi shorts: how many are SOL vs others / date range')
print(hi.groupby('pair').agg(n=('win','size'), wr=('win','mean')).to_string())
print('open_date range', hi.open_date.min(), '->', hi.open_date.max())
print('\nsame test on non-candle feature ret_4h tercile (control, should be similar family):')
for f in ['ret_4h_pct','ret_24h_pct','dist_ema50_pct','adx14']:
    x = sh[f]; a = sh[x <= x.quantile(1/3)]; b = sh[x >= x.quantile(2/3)]
    print('  %-14s lo_wr=%.3f hi_wr=%.3f fisher_p=%.4f' % (
        f, a.win.mean(), b.win.mean(),
        stats.fisher_exact([[int(b.win.sum()), len(b)-int(b.win.sum())],
                            [int(a.win.sum()), len(a)-int(a.win.sum())]])[1]))
