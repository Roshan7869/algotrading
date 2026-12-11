import sys, os, importlib.util
_STRAT = '/home/roshan/Downloads/Algotrading/research/last30/strat'
sys.path.insert(0, _STRAT)
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
_s = importlib.util.spec_from_file_location('lw_V_AroonV2_shortSide', os.path.join(_STRAT, 'LevWrapped.py'))
lw = importlib.util.module_from_spec(_s); _s.loader.exec_module(lw)

class V_AroonV2_shortSide(lw.AroonMomentumEngine_V2_L):
    """Aroon V2 short book only (longs disabled)."""
    can_short = True
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df['enter_long'] = 0
        return df
