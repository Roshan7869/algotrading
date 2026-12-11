import sys, os
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/research/swarm/work/QA3')
import cofire as C
import pandas as pd


class StubDP2(C.StubDP):
    def runmode(self):
        return 'backtest'


C.StubDP = StubDP2
for rel, cls in [('MacdRsiStrategy.py', 'MacdRsiStrategy'), ('DmiAdxStrategy.py', 'DmiAdxStrategy'),
                 ('BollingerMeanReversion.py', 'BollingerMeanReversion'), ('RsiDivergenceStrategy.py', 'RsiDivergenceStrategy'),
                 ('SupertrendEmaStrategy.py', 'SupertrendEmaStrategy'), ('IVB_ORB_Crypto_V5.py', 'IVB_ORB_Crypto_V5'),
                 ('AroonMomentumEngine_Hybrid.py', 'AroonMomentumEngine_Hybrid')]:
    for sym in ['SOL', 'XRP', 'SUI']:
        try:
            C.probe(rel, cls, sym)
        except Exception as e:
            print(f'{cls} {sym} FAIL {type(e).__name__}: {str(e)[:100]}', flush=True)

# MacdRsi NaN check
S = '/home/roshan/Downloads/Algotrading/user_data/strategies'
import importlib.util
for rel, cls in [('MacdRsiStrategy.py', 'MacdRsiStrategy'), ('DmiAdxStrategy.py', 'DmiAdxStrategy')]:
    spec = importlib.util.spec_from_file_location('chk_' + cls, os.path.join(S, rel))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    cfg = {'stake_currency': 'USDT', 'exchange': {'name': 'binance', 'pair_whitelist': []},
           'trading_mode': 'futures', 'margin_mode': 'isolated', 'max_open_trades': 3, 'dry_run': True}
    s = getattr(m, cls)(cfg); s.dp = StubDP2()
    df = C.load('XRP')
    wi = df[df['date'] >= C.START].index
    out = s.populate_indicators(df.copy(), {'pair': 'XRP/USDT:USDT'})
    num = out.select_dtypes('number')
    nanfrac = (num.loc[wi].isna().mean().sort_values(ascending=False))
    print(f'\n{cls} indicator NaN fraction in window (top 6):')
    print(nanfrac.head(6).round(3).to_string())
