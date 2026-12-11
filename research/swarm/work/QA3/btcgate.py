import sys, os, importlib.util
import pandas as pd
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/research/swarm/work/QA3')
import cofire as C
S = '/home/roshan/Downloads/Algotrading/user_data/strategies'
CFG = {'stake_currency': 'USDT', 'exchange': {'name': 'binance', 'pair_whitelist': []},
       'trading_mode': 'futures', 'margin_mode': 'isolated', 'max_open_trades': 3, 'dry_run': True}


class DP(C.StubDP):
    def runmode(self):
        return 'backtest'


for rel, cls in [('MacdRsiStrategy.py', 'MacdRsiStrategy'), ('BollingerMeanReversion.py', 'BollingerMeanReversion'),
                 ('DmiAdxStrategy.py', 'DmiAdxStrategy'), ('RsiDivergenceStrategy.py', 'RsiDivergenceStrategy'),
                 ('SupertrendEmaStrategy.py', 'SupertrendEmaStrategy'), ('IVB_ORB_Crypto_V5.py', 'IVB_ORB_Crypto_V5')]:
    spec = importlib.util.spec_from_file_location('z_' + cls, os.path.join(S, rel))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    s = getattr(m, cls)(CFG); s.dp = DP()
    df = s.populate_indicators(C.load('XRP'), {'pair': 'XRP/USDT:USDT'})
    w = df[df['date'] >= C.START]
    print(f'\n== {cls}')
    for col in ['btc_bullish', 'btc_trend_up', 'trend_up', 'signal_ta', 'signal_healthy',
                'ema50_4h', 'plus_di_4h', 'trending', 'rsi', 'adx', 'stoch_rsi_k']:
        if col in w:
            v = w[col]
            print(f'   {col:<14} fill_frac={v.notna().mean():.3f} true_frac={(v.astype(float) == 1).mean():.3f} '
                  f'mean={pd.to_numeric(v, errors="coerce").mean():.3f}')
    print('   cols with all-NaN:', [c for c in w.columns if w[c].isna().all()][:12])
