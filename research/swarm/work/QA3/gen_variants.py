"""QA3 variant generator: each file = one testable modification of a rank-phase strategy.
All run at 1x (SWEEP_LEV=1) over 20261024-20261123 on SOL/XRP/SUI. Simulation only."""
import os
OUT = '/home/roshan/Downloads/Algotrading/research/swarm/work/QA3/variants'
os.makedirs(OUT, exist_ok=True)
HDR = '''import sys, os, importlib.util
_STRAT = '/home/roshan/Downloads/Algotrading/research/last30/strat'
sys.path.insert(0, _STRAT)
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
_s = importlib.util.spec_from_file_location('lw_{tag}', os.path.join(_STRAT, 'LevWrapped.py'))
lw = importlib.util.module_from_spec(_s); _s.loader.exec_module(lw)
'''

V = {}

V['V_AroonV2_noRevExit'] = ('''
class V_AroonV2_noRevExit(lw.AroonMomentumEngine_V2_L):
    """Aroon V2 with the aroon_momentum_reversal exit signal removed (ROI/SL/custom_exit only)."""
    def populate_exit_trend(self, dataframe, metadata):
        dataframe['exit_long'] = 0
        dataframe['exit_short'] = 0
        return dataframe
''')

V['V_AroonV2_uptrendOnly'] = ('''
class V_AroonV2_uptrendOnly(lw.AroonMomentumEngine_V2_L):
    """Aroon V2 longs only when the signal candle closed above EMA200 (regime filter)."""
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df.loc[df['close'] <= df['ema_200'], 'enter_long'] = 0
        return df
''')

V['V_AroonV2_shortSide'] = ('''
class V_AroonV2_shortSide(lw.AroonMomentumEngine_V2_L):
    """Aroon V2 short book only (longs disabled)."""
    can_short = True
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df['enter_long'] = 0
        return df
''')

V['V_BOSV5_shortOnly'] = ('''
class V_BOSV5_shortOnly(lw.BOS_V5_Hyperopt_L):
    """BOS V5 shorts only."""
    can_short = True
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df['enter_long'] = 0
        return df
''')

V['V_BOSV5Vol_shortOnly'] = ('''
class V_BOSV5Vol_shortOnly(lw.BOS_V5_Hyperopt_VolConfirm_L):
    """BOS V5 VolConfirm shorts only."""
    can_short = True
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df['enter_long'] = 0
        return df
''')

V['V_BOSV4_shortOnly'] = ('''
class V_BOSV4_shortOnly(lw.BOS_V4_4H_Validation_L):
    """BOS V4 4H shorts only."""
    can_short = True
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df['enter_long'] = 0
        return df
''')

V['V_FRVPCausal_shortOnly'] = ('''
class V_FRVPCausal_shortOnly(lw.BOS_FRVP_LVN_VWAP_VolConfirmCausal_L):
    """FRVP Causal shorts only."""
    can_short = True
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df['enter_long'] = 0
        return df
''')

V['V_FRVPATR_shortOnly'] = ('''
class V_FRVPATR_shortOnly(lw.BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L):
    """FRVP CausalATR shorts only."""
    can_short = True
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df['enter_long'] = 0
        return df
''')

V['V_FRVP_volConfirm_shortOnly'] = ('''
class V_FRVP_volConfirm_shortOnly(lw.BOS_FRVP_LVN_VWAP_VolConfirm_L):
    """FRVP VolConfirm shorts only."""
    can_short = True
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df['enter_long'] = 0
        return df
''')

for tag, body in V.items():
    open(os.path.join(OUT, tag + '.py'), 'w').write(HDR.format(tag=tag) + body)
print('wrote', len(V), 'variants to', OUT)
