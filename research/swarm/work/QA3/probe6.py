import sys, os, importlib.util
STRAT = '/home/roshan/Downloads/Algotrading/research/last30/strat'
sys.path.insert(0, STRAT)
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
spec = importlib.util.spec_from_file_location('lwp', os.path.join(STRAT, 'LevWrapped.py'))
lw = importlib.util.module_from_spec(spec); spec.loader.exec_module(lw)


class ProbeBisect(lw.VectorStrategy_P3E_HYPEROPT_L):
    """Keep the parent's indicators, replace entry/exit with trivial signals."""
    def populate_entry_trend(self, dataframe, metadata):
        dataframe['enter_long'] = 0
        dataframe['enter_tag'] = None
        idx = dataframe.index[240::60]
        dataframe.loc[idx, 'enter_long'] = 1
        dataframe.loc[idx, 'enter_tag'] = 'forced'
        print(f'PROBE {metadata.get("pair")} forced={len(idx)} dtype={dataframe["enter_long"].dtype}', flush=True)
        return dataframe

    def populate_exit_trend(self, dataframe, metadata):
        dataframe['exit_long'] = 0
        dataframe['exit_short'] = 0
        return dataframe
