import pandas as pd, numpy as np
from scipy import stats
pd.set_option('display.width', 250)
F = '/home/roshan/Downloads/Algotrading/research/swarm/data/trades.csv'
df = pd.read_csv(F)
df['open_date'] = pd.to_datetime(df['open_date'], utc=True, format='mixed')
r = df[df.phase == 'rank'].copy()

print('=== market context: 30d move per pair (from 1h candles) ===')
D = '/home/roshan/Downloads/Algotrading/user_data/data/binance/futures'
for s in ['SOL', 'XRP', 'SUI']:
    c = pd.read_feather(f'{D}/{s}_USDT_USDT-1h-futures.feather')
    c['date'] = pd.to_datetime(c['date'], utc=True)
    w = c[(c.date >= '2026-10-24') & (c.date < '2026-11-23')]
    print(f'  {s}: {w.close.iloc[0]:.4f} -> {w.close.iloc[-1]:.4f}  {(w.close.iloc[-1]/w.close.iloc[0]-1)*100:+.2f}%  '
          f'max {w.high.max():.4f}  min {w.low.min():.4f}')

print('\n=== hour buckets, all rank trades (n=%d) ===' % len(r))
def blk(h):
    return '00-05' if h < 6 else ('06-11' if h < 12 else ('12-17' if h < 18 else '18-23'))
r['blk'] = r.hour_utc.map(blk)
g = r.groupby(['blk', 'is_short']).agg(n=('profit_ratio', 'size'), mean=('profit_ratio', 'mean'), win=('win', 'mean'))
g['mean'] = (g['mean'] * 100).round(2); g['win'] = (g['win'] * 100).round(1)
print(g.to_string())

TGT = ['AroonMomentumEngine_V2_L', 'BOS_V5_Hyperopt_L', 'BOS_V5_Hyperopt_VolConfirm_L', 'BOS_V4_4H_Validation_L',
       'BOS_FRVP_LVN_VWAP_VolConfirm_L', 'BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L', 'PairsTradingStatArb_L']

print('\n=== hour-of-day tests per strategy (hours 6,7,8 = London open vs rest), shorts only where mixed ===')
tests = []
for s in TGT:
    t = r[r.strategy == s]
    if len(t) < 10: continue
    bad = t[t.hour_utc.isin([6, 7, 8])]
    rest = t[~t.hour_utc.isin([6, 7, 8])]
    if len(bad) >= 4 and len(rest) >= 4:
        u, p = stats.mannwhitneyu(bad.profit_ratio, rest.profit_ratio)
        tests.append((s, len(bad), bad.profit_ratio.mean() * 100, bad.win.mean() * 100, len(rest), rest.profit_ratio.mean() * 100, p))

print(f"{'strategy':<44}{'n_bad':>6}{'mean_bad':>10}{'win_bad':>9}{'n_rest':>7}{'mean_rest':>11}{'p':>8}")
for t in sorted(tests, key=lambda x: x[6]):
    print(f'{t[0]:<44}{t[1]:>6}{t[2]:>10.2f}{t[3]:>9.1f}{t[4]:>7}{t[5]:>11.2f}{t[6]:>8.3f}')

print('\n=== pooled BOS family: shorts only, hour blocks ===')
bos = r[r.strategy.str.startswith('BOS_') & r.is_short].copy()
bos['blk'] = bos.hour_utc.map(blk)
print(bos.groupby('blk').agg(n=('profit_ratio', 'size'), mean=('profit_ratio', 'mean'), win=('win', 'mean')).round(3).to_string())
u, p = stats.mannwhitneyu(bos[bos.blk == '06-11'].profit_ratio, bos[bos.blk != '06-11'].profit_ratio)
print(f'06-11 vs rest: n={len(bos[bos.blk=="06-11"])} mean={bos[bos.blk=="06-11"].profit_ratio.mean()*100:.2f}% '
      f'vs {bos[bos.blk!="06-11"].profit_ratio.mean()*100:.2f}%  MWU p={p:.4f}')

print('\n=== weekday (all rank trades) ===')
g = r.groupby('weekday').agg(n=('profit_ratio', 'size'), mean=('profit_ratio', 'mean'), win=('win', 'mean'))
print((g.assign(mean=(g['mean'] * 100).round(2), win=(g['win'] * 100).round(1))).to_string())

print('\n=== duration & MFE/MAE: losers vs winners ===')
g = r.groupby('win').agg(n=('profit_ratio', 'size'), dur_h=('trade_duration', lambda x: x.mean() / 60),
                         mfe=('mfe_price_pct', 'mean'), mae=('mae_price_pct', 'mean'))
print(g.round(3).to_string())
