import pandas as pd, numpy as np
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 80)
F = '/home/roshan/Downloads/Algotrading/research/swarm/data/trades.csv'
df = pd.read_csv(F)
r = df[df.phase == 'rank'].copy()

for s in ['BOS_V5_Hyperopt_L', 'BOS_V5_Hyperopt_VolConfirm_L', 'BOS_V4_4H_Validation_L',
          'BOS_FRVP_LVN_VWAP_VolConfirm_L', 'BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L']:
    t = r[r.strategy == s]
    print(f'\n=== {s}: exit reason x direction ===')
    g = t.groupby(['is_short', 'exit_reason']).agg(n=('profit_ratio', 'size'), mean=('profit_ratio', 'mean'),
                                                   sum_=('profit_ratio', 'sum'), win=('win', 'mean'))
    print((g.assign(mean=(g['mean'] * 100).round(2), sum_=g['sum_'].round(3), win=(g['win'] * 100).round(1))).to_string())

print('\n=== Aroon V2: the 52 aroon_momentum_reversal exits ===')
a = r[(r.strategy == 'AroonMomentumEngine_V2_L') & (r.exit_reason == 'aroon_momentum_reversal')]
print('n=%d mean=%.4f win=%.3f' % (len(a), a.profit_ratio.mean(), a.win.mean()))
print('MFE distribution: mean %.2f%%  median %.2f%%  frac MFE>1%%: %.2f  frac MFE>2%%: %.2f' % (
    a.mfe_price_pct.mean(), a.mfe_price_pct.median(), (a.mfe_price_pct > 1).mean(), (a.mfe_price_pct > 2).mean()))
print('MAE: mean %.2f%%  duration mean %.1fh' % (a.mae_price_pct.mean(), a.trade_duration.mean() / 60))
print('stop_loss trades: n=%d mean=%.4f  dur %.1fh  MFE mean %.2f%%' % (
    (r[(r.strategy == 'AroonMomentumEngine_V2_L') & (r.exit_reason == 'stop_loss')].shape[0]),
    r[(r.strategy == 'AroonMomentumEngine_V2_L') & (r.exit_reason == 'stop_loss')].profit_ratio.mean(),
    r[(r.strategy == 'AroonMomentumEngine_V2_L') & (r.exit_reason == 'stop_loss')].trade_duration.mean() / 60,
    r[(r.strategy == 'AroonMomentumEngine_V2_L') & (r.exit_reason == 'stop_loss')].mfe_price_pct.mean()))
print('\nAroon stoploss setting:', open('/home/roshan/Downloads/Algotrading/user_data/strategies/AroonMomentumEngine_V2.py').read().split('stoploss')[1][:80].split('\n')[0])

print('\n=== Aroon: win rate by hour block ===')
a = r[r.strategy == 'AroonMomentumEngine_V2_L'].copy()
a['blk'] = pd.cut(a.hour_utc, [-1, 5, 11, 17, 23], labels=['00-05', '06-11', '12-17', '18-23'])
print(a.groupby('blk', observed=True).agg(n=('profit_ratio', 'size'), mean=('profit_ratio', 'mean'),
                                          win=('win', 'mean')).assign(
    mean=lambda d: (d['mean'] * 100).round(2), win=lambda d: (d['win'] * 100).round(1)).to_string())
