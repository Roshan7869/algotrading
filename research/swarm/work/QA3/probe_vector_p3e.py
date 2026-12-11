"""QA3 probe: subclass the zero-trade strategy, log whether populate_entry_trend runs
and how many raw signals it produces inside freqtrade's own backtest loop."""
import sys, os, json
import pandas as pd
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
from freqtrade.strategy.interface import IStrategy

STATS = '/home/roshan/Downloads/Algotrading/research/swarm/work/QA3/probe_stats.json'


def _bump(key, n=1):
    d = {}
    if os.path.exists(STATS):
        d = json.load(open(STATS))
    d[key] = d.get(key, 0) + n
    json.dump(d, open(STATS, 'w'), indent=1)


class ProbeVectorP3E(IStrategy):
    from VectorStrategy_P3E_HYPEROPT import VectorStrategy_P3E_HYPEROPT as _P
    timeframe = '1h'
    can_short = False
    startup_candle_count = 200
    minimal_roi = _P.minimal_roi
    stoploss = _P.stoploss
    trailing_stop = _P.trailing_stop
    trailing_stop_positive = _P.trailing_stop_positive
    trailing_stop_positive_offset = _P.trailing_stop_positive_offset
    trailing_only_offset_is_reached = _P.trailing_only_offset_is_reached
    process_only_new_candles = True
    order_types = _P.order_types
    order_time_in_force = _P.order_time_in_force

    def populate_indicators(self, dataframe, metadata):
        _bump('populate_indicators_calls')
        return self._P.populate_indicators(self, dataframe, metadata)

    def populate_entry_trend(self, dataframe, metadata):
        df = self._P.populate_entry_trend(self, dataframe, metadata)
        n = int(df['enter_long'].fillna(0).sum()) if 'enter_long' in df else -1
        _bump('entry_calls')
        _bump('raw_signals', max(n, 0))
        print(f'PROBE {metadata.get("pair")} bars={len(df)} enter_long={n}', flush=True)
        return df

    def populate_exit_trend(self, dataframe, metadata):
        return self._P.populate_exit_trend(self, dataframe, metadata)

    def confirm_trade_entry(self, *a, **kw):
        _bump('confirm_called')
        return True
