import pandas as pd, numpy as np
rng = np.random.default_rng(42)
F = '/home/roshan/Downloads/Algotrading/research/swarm/data/trades.csv'
df = pd.read_csv(F)
r = df[df.phase == 'rank'].copy()
r['open_date'] = pd.to_datetime(r['open_date'], utc=True, format='mixed')


def boot(x, n=20000):
    x = np.asarray(x, float)
    m = rng.choice(x, (n, len(x)), replace=True).mean(1)
    return x.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def show(label, x):
    m, lo, hi = boot(x)
    print(f'{label:<52} n={len(x):>4} mean={m*100:>6.2f}%  95%CI=[{lo*100:>6.2f},{hi*100:>6.2f}]')


print('profit_ratio per trade, 20k bootstrap:')
show('Aroon V2 longs (all)', r[r.strategy == 'AroonMomentumEngine_V2_L'].profit_ratio)
show('all other long trades', r[(~r.is_short) & (r.strategy != 'AroonMomentumEngine_V2_L')].profit_ratio)
show('all short trades', r[r.is_short].profit_ratio)
show('BOS_V4 shorts', r[(r.strategy == 'BOS_V4_4H_Validation_L') & r.is_short].profit_ratio)
show('BOS_V5 shorts', r[(r.strategy == 'BOS_V5_Hyperopt_L') & r.is_short].profit_ratio)
show('BOS_V5 VolConfirm shorts', r[(r.strategy == 'BOS_V5_Hyperopt_VolConfirm_L') & r.is_short].profit_ratio)
show('FRVP VolConfirm shorts', r[(r.strategy == 'BOS_FRVP_LVN_VWAP_VolConfirm_L') & r.is_short].profit_ratio)
show('FRVP Causal shorts', r[(r.strategy == 'BOS_FRVP_LVN_VWAP_VolConfirmCausal_L') & r.is_short].profit_ratio)
show('FRVP CausalATR shorts', r[(r.strategy == 'BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L') & r.is_short].profit_ratio)
show('Pairs own-logic (ex force_exit)', r[(r.strategy == 'PairsTradingStatArb_L') & (r.exit_reason != 'force_exit')].profit_ratio)
print()
s = r[r.is_short]
show('shorts hour 06-11 UTC', s[s.hour_utc.isin([6, 7, 8])].profit_ratio)
show('shorts other hours', s[~s.hour_utc.isin([6, 7, 8])].profit_ratio)
show('shorts rsi14<40 at entry', s[s.rsi14 < 40].profit_ratio)
show('shorts rsi14>=40 at entry', s[s.rsi14 >= 40].profit_ratio)
print()
for s_ in ['BOS_V5_Hyperopt_L', 'BOS_V5_Hyperopt_VolConfirm_L', 'BOS_V4_4H_Validation_L', 'BOS_FRVP_LVN_VWAP_VolConfirm_L']:
    t = r[(r.strategy == s_) & r.is_short & (r.exit_reason.str.contains('oversold'))]
    if len(t):
        show(f'{s_[:32]} oversold-exit bucket', t.profit_ratio)
