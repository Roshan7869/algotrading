import pandas as pd, numpy as np
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 60)
F = '/home/roshan/Downloads/Algotrading/research/swarm/data/trades.csv'
df = pd.read_csv(F)
r = df[df.phase == 'rank'].copy()

p = r[r.strategy == 'PairsTradingStatArb_L'].sort_values('open_date')
cols = ['pair', 'is_short', 'open_date', 'close_date', 'profit_ratio', 'exit_reason', 'trade_duration',
        'mfe_price_pct', 'mae_price_pct', 'enter_tag', 'rsi14', 'atr_pct', 'ret_24h_pct']
print(p[cols].to_string(index=False))
print('\ntotal %.4f  own-logic-only %.4f  (force_exit removed)' % (
    p.profit_ratio.sum(), p[p.exit_reason != 'force_exit'].profit_ratio.sum()))
print('own-logic trades n=%d mean=%.4f win=%.3f' % (
    (p.exit_reason != 'force_exit').sum(), p[p.exit_reason != 'force_exit'].profit_ratio.mean(),
    p[p.exit_reason != 'force_exit'].win.mean()))

print('\n=== BOS_V4 force_exit trades ===')
b4 = r[(r.strategy == 'BOS_V4_4H_Validation_L') & (r.exit_reason == 'force_exit')]
print(b4[['pair', 'is_short', 'open_date', 'profit_ratio', 'trade_duration', 'mfe_price_pct', 'mae_price_pct']].to_string(index=False))

print('\n=== force_exit count/impact per strategy (rank) ===')
g = r[r.exit_reason == 'force_exit'].groupby('strategy').agg(n=('profit_ratio', 'size'), sum_=('profit_ratio', 'sum'),
                                                             mean=('profit_ratio', 'mean'))
tot = r.groupby('strategy').profit_ratio.sum()
g['strategy_total'] = tot
g['pct_of_total'] = (g['sum_'] / g['strategy_total'] * 100).round(1)
print(g.round(4).to_string())
