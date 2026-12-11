import os
OUT = '/home/roshan/Downloads/Algotrading/research/swarm/work/QA3/variants'
HDR = '''import sys, os, importlib.util
_STRAT = '/home/roshan/Downloads/Algotrading/research/last30/strat'
sys.path.insert(0, _STRAT)
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/user_data/strategies')
_s = importlib.util.spec_from_file_location('lw_{tag}', os.path.join(_STRAT, 'LevWrapped.py'))
lw = importlib.util.module_from_spec(_s); _s.loader.exec_module(lw)
'''

TPL = '''
class {cls}(lw.{base}):
    """shorts only + no new entries 06:00-08:59 UTC (London open)"""
    can_short = True
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df['enter_long'] = 0
        df.loc[df['date'].dt.hour.isin([6, 7, 8]), 'enter_short'] = 0
        return df
'''
for tag, base in [('V_BOSV5_noLDN', 'BOS_V5_Hyperopt_L'),
                  ('V_FRVPCausal_noLDN', 'BOS_FRVP_LVN_VWAP_VolConfirmCausal_L'),
                  ('V_BOSV5Vol_noLDN', 'BOS_V5_Hyperopt_VolConfirm_L')]:
    open(os.path.join(OUT, tag + '.py'), 'w').write(
        HDR.format(tag=tag) + TPL.format(cls=tag, base=base))
print('ok')
