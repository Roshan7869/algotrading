import pandas as pd, numpy as np
from scipy import stats
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 400)
F = '/home/roshan/Downloads/Algotrading/research/swarm/data/trades.csv'
df = pd.read_csv(F)
df['open_date'] = pd.to_datetime(df['open_date'], utc=True, format='mixed')
r = df[df.phase == 'rank'].copy()

def pf(x):
    g = x[x > 0].sum(); l = -x[x < 0].sum()
    return np.inf if l == 0 else (g / l if l > 0 else np.nan)

def wci(k, n):
    if n == 0: return (np.nan, np.nan)
    p = k/n; z = 1.96
    d = 1 + z*z/n
    c = (p + z*z/(2*n))/d; h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return (c-h, c+h)

TGT = ['AroonMomentumEngine_V2_L','BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L','BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L',
       'BOS_FRVP_LVN_VWAP_VolConfirmCausal_L','BOS_FRVP_LVN_VWAP_VolConfirm_L','PairsTradingStatArb_L',
       'BOS_V5_Hyperopt_L','BOS_V5_Hyperopt_VolConfirm_L','BOS_V4_4H_Validation_L','EmaTrendFollowing_L']

print('=== per-strategy: full vs short-only vs long-only (rank phase) ===')
print(f"{'strategy':<46}{'ntot':>5}{'PF':>7}{'px':>8}  | {'nS':>4}{'PF_S':>7}{'meanS':>8}{'winS':>7}  | {'nL':>4}{'PF_L':>7}{'meanL':>8}")
for s in TGT:
    t = r[r.strategy == s]
    S = t[t.is_short]; L = t[~t.is_short]
    print(f"{s:<46}{len(t):>5}{pf(t.profit_ratio):>7.2f}{t.profit_ratio.sum()*100:>8.1f}  | "
          f"{len(S):>4}{pf(S.profit_ratio):>7.2f}{S.profit_ratio.mean()*100:>8.2f}{S.win.mean():>7.2f}  | "
          f"{len(L):>4}{pf(L.profit_ratio):>7.2f}{L.profit_ratio.mean()*100:>8.2f}")

print('\n=== Aroon V2 vs baseline shorts: is long book just the wrong side? ===')
ao = r[r.strategy=='AroonMomentumEngine_V2_L']
print('Aroon all-long : n=%d mean=%.4f  win=%.3f  95%%CI=%.3f..%.3f' % (len(ao), ao.profit_ratio.mean(), ao.win.mean(), *wci(ao.win.sum(), len(ao))))
bs = r[(r.is_short) & (r.strategy!='AroonMomentumEngine_V2_L')]
print('Other shorts   : n=%d mean=%.4f  win=%.3f  95%%CI=%.3f..%.3f' % (len(bs), bs.profit_ratio.mean(), bs.win.mean(), *wci(bs.win.sum(), len(bs))))
bl = r[(~r.is_short) & (r.strategy!='AroonMomentumEngine_V2_L')]
print('Other longs    : n=%d mean=%.4f  win=%.3f  95%%CI=%.3f..%.3f' % (len(bl), bl.profit_ratio.mean(), bl.win.mean(), *wci(bl.win.sum(), len(bl))))
t_, p_ = stats.mannwhitneyu(ao.profit_ratio, bl.profit_ratio)
print('Aroon vs other longs MWU p=%.3f' % p_)

print('\n=== Aroon V2 entry context (longs) vs other longs ===')
cols = ['ret_24h_pct','ret_4h_pct','dist_ema50_pct','rsi14','adx14','atr_pct','ema50_gt_200','vol_z20','body_frac','funding_rate']
print(pd.DataFrame({'aroon': ao[cols].mean(), 'other_longs': bl[cols].mean(), 'all_shorts': bs[cols].mean()}).round(3).to_string())
print('\nAroon ema50>200 frac %.3f  other_longs %.3f  shorts %.3f' % (ao.ema50_gt_200.mean(), bl.ema50_gt_200.mean(), bs.ema50_gt_200.mean()))

print('\n=== time of day (UTC hour) ===')
for s in ['AroonMomentumEngine_V2_L','BOS_V5_Hyperopt_L','BOS_V5_Hyperopt_VolConfirm_L','BOS_V4_4H_Validation_L','PairsTradingStatArb_L','BOS_FRVP_LVN_VWAP_VolConfirm_L']:
    t = r[r.strategy==s]
    g = t.groupby('hour_utc').agg(n=('profit_ratio','size'), mean=('profit_ratio','mean'), win=('win','mean'))
    g['mean'] = (g['mean']*100).round(2)
    print(f'\n-- {s}'); print(g.to_string())
