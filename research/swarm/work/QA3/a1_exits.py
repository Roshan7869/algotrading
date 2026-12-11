import pandas as pd, numpy as np
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 400); pd.set_option('display.max_columns', 60)
F = '/home/roshan/Downloads/Algotrading/research/swarm/data/trades.csv'
df = pd.read_csv(F)
df['open_date'] = pd.to_datetime(df['open_date'], utc=True, format='mixed')
df['close_date'] = pd.to_datetime(df['close_date'], utc=True, format='mixed')
r = df[df.phase == 'rank'].copy()
print('rank rows', len(r), 'strategies', r.strategy.nunique())
print('window', r.open_date.min(), '->', r.close_date.max())

TGT = ['AroonMomentumEngine_V2_L','BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L','BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L',
       'BOS_FRVP_LVN_VWAP_VolConfirmCausal_L','BOS_FRVP_LVN_VWAP_VolConfirm_L','PairsTradingStatArb_L',
       'BOS_V5_Hyperopt_L','BOS_V5_Hyperopt_VolConfirm_L','BOS_V4_4H_Validation_L','EmaTrendFollowing_L']

print('\n=== baseline: all rank trades by direction ===')
print(r.groupby('is_short').agg(n=('profit_ratio','size'), mean=('profit_ratio','mean'), total=('profit_ratio','sum'),
                                win=('win','mean')).to_string())

print('\n=== exit-reason PnL attribution per target ===')
for s in TGT:
    t = r[r.strategy == s]
    if len(t) == 0: continue
    g = t.groupby('exit_reason').agg(n=('profit_ratio','size'), mean=('profit_ratio','mean'),
                                     sum_=('profit_ratio','sum'), win=('win','mean'))
    g['share_of_loss'] = g['sum_']/t.profit_ratio.sum()*100
    print(f'\n-- {s}  n={len(t)} total={t.profit_ratio.sum():.4f}')
    print(g.sort_values('sum_').to_string())

print('\n=== long vs short per target ===')
for s in TGT:
    t = r[r.strategy == s]
    if len(t) == 0: continue
    g = t.groupby('is_short').agg(n=('profit_ratio','size'), mean=('profit_ratio','mean'), sum_=('profit_ratio','sum'), win=('win','mean'))
    print(f'\n-- {s}'); print(g.to_string())
