import sys, os, importlib.util
import pandas as pd
STRAT = '/home/roshan/Downloads/Algotrading/research/last30/strat'
sys.path.insert(0, STRAT)
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
spec = importlib.util.spec_from_file_location('lwp', os.path.join(STRAT, 'LevWrapped.py'))
lw = importlib.util.module_from_spec(spec); spec.loader.exec_module(lw)


class ProbeNoExitFilter(lw.VectorStrategy_P3E_HYPEROPT_L):
    """Same signals as VectorStrategy_P3E_HYPEROPT_L, but exit_long zeroed so the
    entry-blocker (backtest 'exit and entry on same candle') is removed."""
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        n = int(df['enter_long'].fillna(0).sum())
        print(f'PROBE {metadata.get("pair")} enter_long={n}', flush=True)
        return df

    def populate_exit_trend(self, dataframe, metadata):
        df = super().populate_exit_trend(dataframe, metadata)
        if 'exit_long' in df:
            df['exit_long'] = 0
        if 'exit_short' in df:
            df['exit_short'] = 0
        return df
