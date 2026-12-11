"""SIMULATION ONLY — W2A out-of-sample variants.

Wraps the shipped BOS / FRVP strategy classes READ-ONLY (importlib from
user_data/strategies) and adds:
  * leverage pinned to 1x
  * short-only copies (long entries suppressed in populate_entry_trend)
  * gate filters F1/F2/F3, exit TP 6%, and the stacked variant
  * a random-short baseline

Nothing here edits user_data/strategies. Use with --strategy-path pointing at
this directory.

NOTE: freqtrade's resolver greps the module source for the literal
"class <Name>(" text, so every strategy class must be written out statically.
"""
import importlib.util
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import talib

from freqtrade.strategy import IStrategy

R = "/home/roshan/Downloads/Algotrading/user_data/strategies"
for _p in (R, R + "/ssrn-2147012_stat_arb_hft"):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _imp(rel, cname):
    spec = importlib.util.spec_from_file_location("w2a_" + Path(rel).stem, os.path.join(R, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return getattr(m, cname)


_V1 = _imp("bos_v1_short_top9.py", "BOS_V1_ShortTop9")
_FS = _imp("ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_short_vol_confirm.py",
           "BOS_FRVP_LVN_VWAP_Short_VolConfirm")
_FC = _imp("ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py",
           "BOS_FRVP_LVN_VWAP_VolConfirmCausal")


class _Lev1:
    """1x leverage, regardless of the shipped leverage_num default (10-12x)."""

    def leverage(self, pair, current_time, current_rate, proposed_leverage,
                 max_leverage, entry_tag, side, **kwargs):
        return 1.0


class _ShortOnly:
    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        df.loc[:, "enter_long"] = 0
        return df


class _GateInd:
    """Adds adx14 + CDLHARAMI, both computed only from closed bars."""

    def populate_indicators(self, dataframe, metadata):
        df = super().populate_indicators(dataframe, metadata)
        df["adx14"] = talib.ADX(df["high"].astype(float), df["low"].astype(float),
                                df["close"].astype(float), timeperiod=14)
        df["cdlharami"] = talib.CDLHARAMI(df["open"].astype(float), df["high"].astype(float),
                                         df["low"].astype(float), df["close"].astype(float))
        return df


class _Gate:
    gate_f1 = False   # no new shorts 06:00-08:59 UTC
    gate_f2 = False   # shorts require adx14 >= 22
    gate_f3 = False   # skip if CDLHARAMI != 0 on the last closed bar

    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        short_sig = df["enter_short"].fillna(0).astype(int) == 1
        blocked = pd.Series(False, index=df.index)
        if self.gate_f1:
            # signals are executed at the NEXT bar's open (verified: entry == signal+1h),
            # so to block ENTRY hours 06-08 UTC we must block signal hours 05-07 UTC.
            entry_hour = (df["date"].dt.hour + 1) % 24
            blocked |= short_sig & entry_hour.isin([6, 7, 8])
        if self.gate_f2:
            blocked |= short_sig & (df["adx14"].fillna(0.0) < 22.0)
        if self.gate_f3:
            blocked |= short_sig & (df["cdlharami"].fillna(0.0) != 0.0)
        df.loc[blocked, "enter_short"] = 0
        return df


class _FCShort(_ShortOnly, _FC):
    """Short-only copy of the causal FRVP sleeve (the only shipped long+short one)."""


# ---------------------------------------------------------------- T1 baselines
class W2A_BOSV1_BASE(_Gate, _GateInd, _Lev1, _V1):
    pass


class W2A_FRVPSV_BASE(_Gate, _GateInd, _Lev1, _FS):
    pass


class W2A_FRVPC_LS_BASE(_Gate, _GateInd, _Lev1, _FC):
    pass


class W2A_FRVPC_S_BASE(_Gate, _GateInd, _Lev1, _FCShort):
    pass


# ---------------------------------------------------------------- T2 gate filters
class W2A_FRVPC_S_F1(_Gate, _GateInd, _Lev1, _FCShort):
    gate_f1 = True


class W2A_FRVPC_S_F2(_Gate, _GateInd, _Lev1, _FCShort):
    gate_f2 = True


class W2A_FRVPC_S_F3(_Gate, _GateInd, _Lev1, _FCShort):
    gate_f3 = True


class W2A_FRVPC_S_TP6(_Gate, _GateInd, _Lev1, _FCShort):
    minimal_roi = {"0": 0.06}


class W2A_FRVPC_S_STACK(_Gate, _GateInd, _Lev1, _FCShort):
    gate_f1 = True
    gate_f2 = True
    gate_f3 = True
    minimal_roi = {"0": 0.06}


class W2A_FRVPC_S_STACK_F1F2F3(_Gate, _GateInd, _Lev1, _FCShort):
    gate_f1 = True
    gate_f2 = True
    gate_f3 = True


class W2A_BOSV1_STACK(_Gate, _GateInd, _Lev1, _V1):
    """Cross-sleeve check: same stacked gate on the BOS_V1 short sleeve."""
    gate_f1 = True
    gate_f2 = True
    gate_f3 = True
    minimal_roi = {"0": 0.06}


class _CausalBos(_V1):
    """BOS_V1 with the swing-pivot confirmation lag like the 'Causal' FRVP sleeve.

    The shipped _compute_bos stamps a pivot at bar i while using highs[i-half:i+half+1],
    i.e. it knows the next `half`=10 bars (lookahead-analysis: bias in is_swing_high /
    last_swing_high / is_swing_low / last_swing_low). Here a pivot at j is only used
    from j+half onward. Everything else is untouched.
    """

    def _compute_bos(self, df):
        lookback = int(self.swing_lookback.value)
        half = lookback // 2
        highs = df["high"].values
        lows = df["low"].values
        n = len(df)
        is_sh = np.zeros(n, dtype=bool)
        is_sl = np.zeros(n, dtype=bool)
        for i in range(half, n - half):
            if highs[i] == np.max(highs[i - half:i + half + 1]):
                is_sh[i] = True
            if lows[i] == np.min(lows[i - half:i + half + 1]):
                is_sl[i] = True
        conf_sh = np.zeros(n, dtype=int)
        conf_sl = np.zeros(n, dtype=int)
        for i in range(half, n - half):
            conf_sh[i + half] = int(is_sh[i])
            conf_sl[i + half] = int(is_sl[i])
        df["is_swing_high"] = conf_sh
        df["is_swing_low"] = conf_sl

        last_sh = np.full(n, np.nan)
        last_sl = np.full(n, np.nan)
        sh_val = sl_val = np.nan
        for t in range(n):
            j = t - half
            if j >= half:
                if is_sh[j]:
                    sh_val = highs[j]
                if is_sl[j]:
                    sl_val = lows[j]
            last_sh[t] = sh_val
            last_sl[t] = sl_val
        df["last_swing_high"] = last_sh
        df["last_swing_low"] = last_sl

        bullish_bos = ((df["close"] > pd.Series(last_sh, index=df.index).shift(1)) &
                       pd.Series(last_sh, index=df.index).shift(1).notna()).astype(int)
        bearish_bos = ((df["close"] < pd.Series(last_sl, index=df.index).shift(1)) &
                       pd.Series(last_sl, index=df.index).shift(1).notna()).astype(int)
        bos_trend = np.zeros(n, dtype=int)
        state = 0
        for i in range(n):
            if bullish_bos.iloc[i] == 1:
                state = 1
            elif bearish_bos.iloc[i] == 1:
                state = -1
            bos_trend[i] = state
        df["bos_trend"] = bos_trend
        df["ema_trend_bearish"] = (df["close"] < df["ema_50"]).astype(int)
        return df


class W2A_BOSV1_CAUSAL(_Gate, _GateInd, _Lev1, _CausalBos):
    """De-biased BOS_V1 (causal pivots), no gate."""


class W2A_BOSV1_CAUSAL_STACK(_Gate, _GateInd, _Lev1, _CausalBos):
    """De-biased BOS_V1 + stacked gate."""
    gate_f1 = True
    gate_f2 = True
    gate_f3 = True
    minimal_roi = {"0": 0.06}


# ---------------------------------------------------------------- T3 random short
class W2A_RandomShort(_Lev1, IStrategy):
    """Random-entry short baseline: shorts at a reproducible pseudo-random subset
    of bars (hash of pair+bar time), same exits as the sleeves (stop 8%, TP 6%,
    exit_signal off). Probability set by env W2A_RAND_P."""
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


class W2A_RandomShort_p1(W2A_RandomShort):
    p_base = 0.01


class W2A_RandomShort_p6(W2A_RandomShort):
    p_base = 0.06
