import pandas as pd, numpy as np
pd.set_option('display.width', 250)
F = '/home/roshan/Downloads/Algotrading/research/swarm/data/trades.csv'
df = pd.read_csv(F)
r = df[df.phase == 'rank'].copy()
for s in ['BOS_V5_Hyperopt_L', 'BOS_V5_Hyperopt_VolConfirm_L', 'BOS_V4_4H_Validation_L',
          'BOS_FRVP_LVN_VWAP_VolConfirm_L', 'BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L', 'AroonMomentumEngine_V2_L']:
    t = r[r.strategy == s]
    g = t.groupby('exit_reason').agg(n=('trade_duration', 'size'), dur_min=('trade_duration', 'median'),
                                     mean=('profit_ratio', 'mean'), win=('win', 'mean'))
    print(f'\n== {s}')
    print((g.assign(mean=(g['mean'] * 100).round(2), win=(g['win'] * 100).round(1))).to_string())

print('\n== BOS_V5 shorts exited by bos_reversal_or_oversold: per-trade ===')
x = r[(r.strategy == 'BOS_V5_Hyperopt_L') & (r.is_short) & (r.exit_reason == 'bos_reversal_or_oversold')]
print(x[['pair', 'open_date', 'trade_duration', 'profit_ratio', 'rsi14', 'mfe_price_pct', 'mae_price_pct']].to_string(index=False))
print('\n== same, VolConfirm ===')
x = r[(r.strategy == 'BOS_V5_Hyperopt_VolConfirm_L') & (r.is_short) & (r.exit_reason == 'bos_reversal_or_oversold')]
print(x[['pair', 'open_date', 'trade_duration', 'profit_ratio', 'rsi14']].to_string(index=False))
