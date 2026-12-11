import sys, os, json, importlib.util
import pandas as pd
from pathlib import Path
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


class Probe2(lw.VectorStrategy_P3E_HYPEROPT_L):
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        n = int(df['enter_long'].fillna(0).sum()) if 'enter_long' in df else -1
        ns = int(df['enter_short'].fillna(0).sum()) if 'enter_short' in df else -1
        both = int(((df.get('enter_long', 0) == 1) & (df.get('enter_short', 0) == 1)).sum())
        w = df[df['date'] >= pd.Timestamp('2026-10-24', tz='UTC')]
        dates = list(w.loc[w['enter_long'] == 1, 'date'].astype(str))[:12]
        _bump('entry_calls'); _bump('raw_signals', max(n, 0))
        print(f'PROBE {metadata.get("pair")} bars={len(df)} long={n} short={ns} both={both} inwin={len(dates)}', flush=True)
        print('   ', dates, flush=True)
        return df

    def confirm_trade_entry(self, *a, **kw):
        _bump('confirm_called')
        return True


class Probe2Mkt(Probe2):
    order_types = dict(VectorClass.order_types, entry='market')
Probe2Mkt.order_types = dict(dict(entry='market', exit='market', stoploss='market', stoploss_on_exchange=False), exit='market')
