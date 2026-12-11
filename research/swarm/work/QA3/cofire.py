"""QA3: for every zero-trade strategy, count raw entry / exit signals and how often they
co-fire on the same bar (freqtrade refuses the entry when exit_long is also 1:
backtesting.py:1270). One pair (XRP) to keep runtime low."""
import sys, os, importlib.util, traceback
import pandas as pd
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies/ssrn-2147012_stat_arb_hft')
D = '/home/roshan/Downloads/Algotrading/user_data/data/binance/futures'
START = pd.Timestamp('2026-10-24', tz='UTC'); END = pd.Timestamp('2026-11-23', tz='UTC')
S = '/home/roshan/Downloads/Algotrading/user_data/strategies'


def load(sym, tf='1h'):
    df = pd.read_feather(f'{D}/{sym}_USDT_USDT-{tf}-futures.feather')
    df['date'] = pd.to_datetime(df['date'], utc=True)
    return df.sort_values('date').reset_index(drop=True)


class StubDP:
    def get_pair_dataframe(self, pair, timeframe):
        return load(pair.split('/')[0], timeframe)

    def get_analyzed_dataframe(self, pair, timeframe):
        return pd.DataFrame(), None


def probe(rel, cls, sym='XRP'):
    cfg = {'stake_currency': 'USDT', 'exchange': {'name': 'binance', 'pair_whitelist': []},
           'trading_mode': 'futures', 'margin_mode': 'isolated', 'max_open_trades': 3, 'dry_run': True}
    spec = importlib.util.spec_from_file_location('q3_' + cls, os.path.join(S, rel))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    s = getattr(m, cls)(cfg); s.dp = StubDP()
    df = load(sym)
    df = s.populate_indicators(df, {'pair': f'{sym}/USDT:USDT'})
    df = s.populate_entry_trend(df, {'pair': f'{sym}/USDT:USDT'})
    df = s.populate_exit_trend(df, {'pair': f'{sym}/USDT:USDT'})
    w = df[(df['date'] >= START) & (df['date'] < END)].copy()
    e = (w.get('enter_long', pd.Series(0, index=w.index)).fillna(0) == 1)
    x = (w.get('exit_long', pd.Series(0, index=w.index)).fillna(0) == 1)
    es = (w.get('enter_short', pd.Series(0, index=w.index)).fillna(0) == 1)
    xs = (w.get('exit_short', pd.Series(0, index=w.index)).fillna(0) == 1)
    print(f'{cls:<40} bars={len(w):>3} enter_long={int(e.sum()):>3} exit_long={int(x.sum()):>3} '
          f'cofire={int((e & x).sum()):>3} short={int(es.sum()):>3} xshort={int(xs.sum()):>3} '
          f'valid_long={int((e & ~x & ~es).sum()):>3}', flush=True)


JOBS = [
    ('VectorStrategy_P3E_HYPEROPT.py', 'VectorStrategy_P3E_HYPEROPT'),
    ('VectorStrategy_P3E_KEY_LEVEL_BOOST.py', 'VectorStrategy_P3E_KEY_LEVEL_BOOST'),
    ('VectorOmni_ATRBoost.py', 'VectorOmni_ATRBoost'),
    ('VectorOmni_Alistair21.py', 'VectorOmni_Alistair21'),
    ('VectorOmni_CandleFilter.py', 'VectorOmni_CandleFilter'),
    ('VectorOmni_FVG_OB_v2.py', 'VectorOmni_FVG_OB_v2'),
    ('VectorOmni_Kronos_v2.py', 'VectorOmni_Kronos_v2'),
    ('VectorOmni_LiquidTrap.py', 'VectorOmni_LiquidTrap'),
    ('VectorOmni_MeanRevEV.py', 'VectorOmni_MeanRevEV'),
    ('VectorOmni_MetaLearner.py', 'VectorOmni_MetaLearner'),
    ('VectorOmni_RegimeAdaptive.py', 'VectorOmni_RegimeAdaptive'),
    ('AroonMomentumEngine_Hybrid.py', 'AroonMomentumEngine_Hybrid'),
    ('BollingerMeanReversion.py', 'BollingerMeanReversion'),
    ('DmiAdxStrategy.py', 'DmiAdxStrategy'),
    ('MacdRsiStrategy.py', 'MacdRsiStrategy'),
    ('RsiDivergenceStrategy.py', 'RsiDivergenceStrategy'),
    ('SupertrendEmaStrategy.py', 'SupertrendEmaStrategy'),
    ('IVB_ORB_Crypto_V5.py', 'IVB_ORB_Crypto_V5'),
]
if __name__ == '__main__':
    for rel, cls in JOBS:
        try:
            probe(rel, cls)
        except Exception as e:
            print(f'{cls:<40} FAIL {type(e).__name__}: {str(e)[:110]}', flush=True)
