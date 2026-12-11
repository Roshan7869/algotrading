"""SIMULATION ONLY — W3 causal sleeves for the bull/range OOS test.

_L wrappers in the BOSFIX/rescore convention: import the BOSFIX-patched
classes READ-ONLY from user_data/strategies, pin leverage to 1x, add
nothing else. The random baseline is byte-identical logic to
work/W2A/strategies/w2a_variants.py W2A_RandomShort (hash of pair|bar-time,
deterministic; the 'seed 42' convention lives in the analyzer bootstrap,
np.random.default_rng(42)).

Nothing here edits user_data/strategies. Use with --strategy-path pointing
at this directory. Resolver needs literal "class <Name>(" definitions.
"""
import os
import sys
from pathlib import Path

import importlib.util

import pandas as pd

from freqtrade.strategy import IStrategy

R = "/home/roshan/Downloads/Algotrading/user_data/strategies"
for _p in (R, R + "/ssrn-2147012_stat_arb_hft"):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _imp(rel, cname):
    spec = importlib.util.spec_from_file_location("w3_" + Path(rel).stem,
                                                  os.path.join(R, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return getattr(m, cname)


def _lev(self, pair, current_time, current_rate, proposed_leverage,
         max_leverage, entry_tag, side, **kwargs):
    return 1.0


_P_BOS_V1_ShortTop9 = _imp("bos_v1_short_top9.py", "BOS_V1_ShortTop9")


class BOS_V1_ShortTop9_L(_P_BOS_V1_ShortTop9):
    """BOSFIX-patched BOS_V1_ShortTop9, leverage pinned to 1x."""
    leverage = _lev


_P_BOS_FRVP_SVC = _imp(
    "ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_short_vol_confirm.py",
    "BOS_FRVP_LVN_VWAP_Short_VolConfirm")


class BOS_FRVP_LVN_VWAP_Short_VolConfirm_L(_P_BOS_FRVP_SVC):
    """BOSFIX-patched BOS_FRVP_LVN_VWAP_Short_VolConfirm, leverage 1x."""
    leverage = _lev


# ----------------------------------------------------------- random baseline
class W3_RandomShort(IStrategy):
    """W2A_RandomShort logic verbatim: shorts at a reproducible hash-random
    subset of bars, exits SL -8% / ROI +6% / trail 2.5% after 12%, no signal
    exit. p via env W2A_RAND_P (default 0.025)."""
    INTERFACE_VERSION = 3
    can_short = True
    timeframe = "1h"
    startup_candle_count = 100
    stoploss = -0.08
    minimal_roi = {"0": 0.06}
    use_exit_signal = False
    exit_profit_only = False
    trailing_stop = True
    trailing_stop_positive = 0.025
    trailing_stop_positive_offset = 0.12
    trailing_only_offset_is_reached = True
    stake_amount = "unlimited"
    max_open_trades = 5

    p_base = 0.025

    @property
    def p(self):
        return float(os.environ.get("W2A_RAND_P", str(self.p_base)))

    def populate_indicators(self, dataframe, metadata):
        df = dataframe.copy()
        key = (metadata["pair"] + "|" + df["date"].astype(str)).to_numpy()
        h = pd.util.hash_pandas_object(pd.Series(key), index=False).to_numpy()
        df["rand_u"] = (h % 100000) / 100000.0
        return df

    def populate_entry_trend(self, dataframe, metadata):
        dataframe.loc[(dataframe["rand_u"] < self.p) & (dataframe["volume"] > 0),
                      ["enter_short", "enter_tag"]] = (1, "random_short")
        return dataframe

    def populate_exit_trend(self, dataframe, metadata):
        return dataframe
