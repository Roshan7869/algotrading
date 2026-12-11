"""QA3: why do the zero-trade strategies not fire? Re-evaluate entry conditions on the
same 1h candles used by the rank backtest. Read-only."""
import sys, os, importlib.util, traceback
import pandas as pd, numpy as np, datetime as dt
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies/ssrn-2147012_stat_arb_hft')
D = '/home/roshan/Downloads/Algotrading/user_data/data/binance/futures'
START = pd.Timestamp('2026-10-24', tz='UTC'); END = pd.Timestamp('2026-11-23', tz='UTC')
PAIRS = ['SOL', 'XRP', 'SUI']

def load(sym, tf='1h'):
    df = pd.read_feather(f'{D}/{sym}_USDT_USDT-{tf}-futures.feather')
    df['date'] = pd.to_datetime(df['date'], utc=True)
    return df.sort_values('date').reset_index(drop=True)

class StubDP:
    def __init__(self): self._c = {}
    def get_pair_dataframe(self, pair, timeframe):
        sym = pair.split('/')[0]
        k = (sym, timeframe)
        if k not in self._c: self._c[k] = load(sym, timeframe)
        return self._c[k]
    def get_analyzed_dataframe(self, pair, timeframe):
        return self._c.get((pair.split('/')[0], timeframe), pd.DataFrame()), None
    def runmode(self): return 'backtest'

def make(stratfile, cls):
    spec = importlib.util.spec_from_file_location('qa3_' + os.path.basename(stratfile)[:-3],
                                                  os.path.join('/home/roshan/Downloads/Algotrading/user_data/strategies', stratfile))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    obj = getattr(m, cls)({'stake_currency': 'USDT', 'exchange': {'name': 'binance', 'pair_whitelist': []},
                           'trading_mode': 'futures', 'margin_mode': 'isolated', 'runmode': 'backtest',
                           'max_open_trades': 3, 'dry_run': True})
    obj.dp = StubDP()
    obj.wallets = type('W', (), {'get_all_open_stake_amounts': lambda self: []})()
    return obj

def run(stratfile, cls):
    print(f'\n=== {cls}')
    try:
        s = make(stratfile, cls)
    except Exception as e:
        print('  IMPORT FAIL:', e); return
    tot_in = tot_bars = 0
    for sym in PAIRS:
        df = load(sym).copy()
        df['date'] = pd.to_datetime(df['date'], utc=True)
        try:
            df = s.populate_indicators(df.copy(), {'pair': f'{sym}/USDT:USDT'})
            df = s.populate_entry_trend(df.copy(), {'pair': f'{sym}/USDT:USDT'})
        except Exception as e:
            print(f'  {sym}: pop FAIL {type(e).__name__}: {e}'); continue
        w = df[(df.date >= START) & (df.date < END)]
        bars = len(w)
        ent = int(w['enter_long'].fillna(0).sum()) if 'enter_long' in w else -1
        tot_in += max(ent, 0); tot_bars += bars
        print(f'  {sym}: bars={bars} enter_long={ent}  vol0_bars={int((w.volume.fillna(0)==0).sum())}')
    print(f'  TOTAL signals={tot_in} / bars={tot_bars}')
    return s

if __name__ == '__main__':
    jobs = [
        ('VectorStrategy_P3E_HYPEROPT.py', 'VectorStrategy_P3E_HYPEROPT'),
        ('VectorStrategy_P3E_KEY_LEVEL_BOOST.py', 'VectorStrategy_P3E_KEY_LEVEL_BOOST'),
        ('VectorOmni_Kronos_v2.py', 'VectorOmni_Kronos_v2'),
        ('VectorOmni_MeanRevEV.py', 'VectorOmni_MeanRevEV'),
        ('AroonMomentumEngine_Hybrid.py', 'AroonMomentumEngine_Hybrid'),
        ('BollingerMeanReversion.py', 'BollingerMeanReversion'),
        ('DmiAdxStrategy.py', 'DmiAdxStrategy'),
        ('MacdRsiStrategy.py', 'MacdRsiStrategy'),
        ('RsiDivergenceStrategy.py', 'RsiDivergenceStrategy'),
        ('SupertrendEmaStrategy.py', 'SupertrendEmaStrategy'),
        ('IVB_ORB_Crypto_V5.py', 'IVB_ORB_Crypto_V5'),
    ]
    for f, c in jobs: run(f, c)
