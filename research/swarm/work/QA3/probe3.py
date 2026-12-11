import sys, os, json, importlib.util
import pandas as pd
STRAT = '/home/roshan/Downloads/Algotrading/research/last30/strat'
sys.path.insert(0, STRAT)
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
spec = importlib.util.spec_from_file_location('lwp', os.path.join(STRAT, 'LevWrapped.py'))
lw = importlib.util.module_from_spec(spec); spec.loader.exec_module(lw)
STATS = '/home/roshan/Downloads/Algotrading/research/swarm/work/QA3/probe_stats.json'


def _bump(key, n=1):
    d = {}
    if os.path.exists(STATS):
        d = json.load(open(STATS))
    d[key] = d.get(key, 0) + n
    json.dump(d, open(STATS, 'w'), indent=1)


class _Base(lw.VectorStrategy_P3E_HYPEROPT_L):
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        n = int(df['enter_long'].fillna(0).sum()) if 'enter_long' in df else -1
        _bump('entry_calls'); _bump('raw_signals', max(n, 0))
        print(f'PROBE {metadata.get("pair")} long={n}', flush=True)
        return df

    def confirm_trade_entry(self, *a, **kw):
        _bump('confirm_called')
        return True


class Probe2Mkt(_Base):
    order_types = {'entry': 'market', 'exit': 'market', 'stoploss': 'market', 'stoploss_on_exchange': False}
