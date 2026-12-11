import sys, os, importlib.util
import pandas as pd
STRAT = '/home/roshan/Downloads/Algotrading/research/last30/strat'
sys.path.insert(0, STRAT)
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
spec = importlib.util.spec_from_file_location('lwp', os.path.join(STRAT, 'LevWrapped.py'))
lw = importlib.util.module_from_spec(spec); spec.loader.exec_module(lw)


class ProbeForce(lw.VectorStrategy_P3E_HYPEROPT_L):
    """Force enter_long on every 60th bar in-window to test whether the harness can trade."""
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        print(f'PROBE {metadata.get("pair")} long_from_super={int(df["enter_long"].fillna(0).sum())}', flush=True)
        df['enter_long'] = 0
        df.loc[df.index[240::60], 'enter_long'] = 1
        df.loc[df.index[240::60], 'enter_tag'] = 'forced'
        return df
