import sys, os, importlib.util
import pandas as pd
STRAT = '/home/roshan/Downloads/Algotrading/research/last30/strat'
sys.path.insert(0, STRAT)
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
spec = importlib.util.spec_from_file_location('lwp', os.path.join(STRAT, 'LevWrapped.py'))
lw = importlib.util.module_from_spec(spec); spec.loader.exec_module(lw)
OUT = '/home/roshan/Downloads/Algotrading/research/swarm/work/QA3/diag_rows.txt'


class ProbeDiag(lw.VectorStrategy_P3E_HYPEROPT_L):
    def populate_entry_trend(self, dataframe, metadata):
        return super().populate_entry_trend(dataframe, metadata)

    def populate_exit_trend(self, dataframe, metadata):
        df = super().populate_exit_trend(dataframe, metadata)
        pair = metadata.get('pair')
        m = df['enter_long'] == 1
        sub = df.loc[m, ['date', 'enter_long', 'enter_short', 'exit_long', 'exit_short', 'enter_tag', 'bb_pctb', 'rsi']]
        with open(OUT, 'a') as f:
            f.write(f'\n== {pair}  dtypes long={df["enter_long"].dtype} el={df["exit_long"].dtype} es={df["enter_short"].dtype if "enter_short" in df else None}\n')
            f.write(sub.to_string() + '\n')
        return df
