import sys, os, importlib.util
_STRAT = '/home/roshan/Downloads/Algotrading/research/last30/strat'
sys.path.insert(0, _STRAT)
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
_s = importlib.util.spec_from_file_location('lw_V_AroonV2_noRevExit', os.path.join(_STRAT, 'LevWrapped.py'))
lw = importlib.util.module_from_spec(_s); _s.loader.exec_module(lw)

class V_AroonV2_noRevExit(lw.AroonMomentumEngine_V2_L):
    """Aroon V2 with the aroon_momentum_reversal exit signal removed (ROI/SL/custom_exit only)."""
    def populate_exit_trend(self, dataframe, metadata):
        dataframe['exit_long'] = 0
        dataframe['exit_short'] = 0
        return dataframe
