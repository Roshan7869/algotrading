import os, sys
R="/home/roshan/Downloads/Algotrading/user_data/strategies"
for p in (R, R+"/ssrn-2147012_stat_arb_hft"):
    if p not in sys.path: sys.path.insert(0,p)
from VectorStrategy_P3E_KEY_LEVEL_BOOST import VectorStrategy_P3E_KEY_LEVEL_BOOST as VO
from VectorStrategy_P3E_KEY_LEVEL_BOOST_causal import VectorStrategy_P3E_KEY_LEVEL_BOOSTCausal as VC
from bos_frvp_lvn_vwap_vol_confirm import BOS_FRVP_LVN_VWAP_VolConfirm as BO
from bos_frvp_lvn_vwap_vol_confirm_causal import BOS_FRVP_LVN_VWAP_VolConfirmCausal as BC
def _lev(self,pair,current_time,current_rate,proposed_leverage,max_leverage,entry_tag,side,**kw):
    return float(min(float(os.environ["SWEEP_LEV"]),max_leverage))
class VecOrigLev(VO): leverage=_lev
class VecCausalLev(VC): leverage=_lev
class BosOrigLev(BO): leverage=_lev
class BosCausalLev(BC): leverage=_lev

import numpy as _np
class BosCausalNoChaseLev(BC):
    """Causal BOS + filter chosen on Feb-Mar train only: skip shorts after a 1-3 ATR fall over 24h."""
    leverage=_lev
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        tr = _np.maximum(df.high - df.low, _np.maximum((df.high - df.close.shift()).abs(), (df.low - df.close.shift()).abs()))
        atr = tr.ewm(alpha=1/14, adjust=False).mean()
        fall = -(df.close - df.close.shift(24)) / atr
        chase = (fall > 1) & (fall <= 3)
        if 'enter_short' in df.columns:
            df.loc[chase, 'enter_short'] = 0
        return df
