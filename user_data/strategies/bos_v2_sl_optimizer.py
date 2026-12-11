"""
V2: BOS+LVN+VWAP SHORT — Stop Loss Optimizer (4%, 6%, 8%)
============================================================
Three strategy classes with identical entry/exit logic but different
hard stops to find the sweet spot.

From the study: 8% stop had 241/435 trades hit stop at 0% WR.
Tighter stops should reduce DD but may cut winning trades short.
"""

import numpy as np
import pandas as pd
from freqtrade.strategy import IStrategy, DecimalParameter, IntParameter


def _populate_indicators_base(self, dataframe, metadata):
    """Shared indicator computation for all V2 variants."""
    df = dataframe.copy()
    delta = df["close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/14, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1/14, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi"] = 100 - (100 / (1 + rs))
    high_low = df["high"] - df["low"]
    high_close = np.abs(df["high"] - df["close"].shift())
    low_close = np.abs(df["low"] - df["close"].shift())
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df["atr"] = tr.rolling(14).mean()
    df["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()
    df["ema_200"] = df["close"].ewm(span=200, adjust=False).mean()
    df = self._compute_vwap(df)
    df = self._compute_bos(df)
    df = self._compute_volume_profile(df)
    df = self._compute_confluence(df)
    return df


def _compute_vwap(self, df):
    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    df["vwap_tp_vol"] = typical_price * df["volume"]
    df["date_only"] = df["date"].dt.date
    cum_tp_vol = df.groupby("date_only")["vwap_tp_vol"].cumsum()
    cum_vol = df.groupby("date_only")["volume"].cumsum()
    df["vwap"] = cum_tp_vol / cum_vol.replace(0, np.nan)
    df["vwap"] = df["vwap"].ffill()
    df["vwap_dist_pct"] = ((df["close"] - df["vwap"]) / df["vwap"]) * 100
    df["vwap_slope"] = df["vwap"].diff(3) / df["vwap"].shift(3) * 100
    df.drop(columns=["date_only", "vwap_tp_vol"], inplace=True)
    return df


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
    last_sh = np.full(n, np.nan)
    last_sl = np.full(n, np.nan)
    sh_val = sl_val = np.nan
    # CAUSAL (BOSFIX): a pivot at bar j is only confirmed once bar j+half has closed;
    # at bar t only pivots with j = t - half (and j >= half) may be read.
    for t in range(n):
        j = t - half
        if j >= half:
            if is_sh[j]: sh_val = highs[j]
            if is_sl[j]: sl_val = lows[j]
        last_sh[t] = sh_val
        last_sl[t] = sl_val
    df["last_swing_high"] = last_sh
    df["last_swing_low"] = last_sl
    bullish_bos = ((df["close"] > pd.Series(last_sh).shift(1)) & pd.Series(last_sh).shift(1).notna()).astype(int)
    bearish_bos = ((df["close"] < pd.Series(last_sl).shift(1)) & pd.Series(last_sl).shift(1).notna()).astype(int)
    bos_trend = np.zeros(n, dtype=int)
    state = 0
    for i in range(n):
        if bullish_bos.iloc[i] == 1: state = 1
        elif bearish_bos.iloc[i] == 1: state = -1
        bos_trend[i] = state
    df["bos_trend"] = bos_trend
    return df


def _compute_volume_profile(self, df):
    lookback = int(self.swing_lookback.value)
    n_bins = int(self.volume_bins.value)
    lvn_thresh = float(self.lvn_threshold.value)
    vwap_prox = float(self.vwap_proximity_pct.value)
    n = len(df)
    lvn_top = np.full(n, np.nan)
    lvn_bottom = np.full(n, np.nan)
    highs = df["high"].values
    lows = df["low"].values
    volumes = df["volume"].values
    closes = df["close"].values
    for i in range(lookback, n):
        win_low = lows[i - lookback:i + 1].min()
        win_high = highs[i - lookback:i + 1].max()
        if win_high == win_low: continue
        bin_edges = np.linspace(win_low, win_high, n_bins + 1)
        vol_per_bin = np.zeros(n_bins)
        for j in range(i - lookback, i + 1):
            if volumes[j] <= 0: continue
            candle_range = highs[j] - lows[j]
            if candle_range <= 0: continue
            overlaps = np.maximum(0, np.minimum(highs[j], bin_edges[1:]) - np.maximum(lows[j], bin_edges[:-1]))
            vol_per_bin += volumes[j] * (overlaps / candle_range)
        total_vol = vol_per_bin.sum()
        if total_vol == 0: continue
        poc_bin = np.argmax(vol_per_bin)
        poc_volume = vol_per_bin[poc_bin]
        lvn_bins = np.where((vol_per_bin > 0) & (vol_per_bin < lvn_thresh * poc_volume))[0]
        if len(lvn_bins) > 0:
            zones = []
            start = lvn_bins[0]
            for k in range(1, len(lvn_bins)):
                if lvn_bins[k] != lvn_bins[k - 1] + 1:
                    zones.append((start, lvn_bins[k - 1]))
                    start = lvn_bins[k]
            zones.append((start, lvn_bins[-1]))
            current_close = closes[i]
            best_zone = None
            best_dist = float("inf")
            for zs, ze in zones:
                zone_mid = (bin_edges[zs] + bin_edges[ze + 1]) / 2
                dist = abs(zone_mid - current_close)
                if dist < best_dist:
                    best_dist = dist
                    best_zone = (zs, ze)
            if best_zone:
                lvn_bottom[i] = bin_edges[best_zone[0]]
                lvn_top[i] = bin_edges[best_zone[1] + 1]
    df["lvn_top"] = lvn_top
    df["lvn_bottom"] = lvn_bottom
    df["price_in_lvn"] = (
        df["lvn_bottom"].notna() &
        (df["close"] >= df["lvn_bottom"]) &
        (df["close"] <= df["lvn_top"])
    ).astype(int)
    df["near_vwap"] = (df["vwap_dist_pct"].abs() <= vwap_prox).astype(int)
    return df


def _compute_confluence(self, df):
    min_br = float(self.min_body_ratio.value)
    df["body"] = (df["close"] - df["open"]).abs()
    df["candle_range"] = df["high"] - df["low"]
    df["body_ratio"] = df["body"] / df["candle_range"].replace(0, np.nan)
    df["bearish_candle"] = ((df["close"] < df["open"]) & (df["body_ratio"] >= min_br)).astype(int)
    df["vwap_declining"] = (df["vwap_slope"] < 0).astype(int)
    df["short_bos"] = (df["bos_trend"] == -1).astype(int)
    df["short_lvn"] = df["price_in_lvn"]
    df["short_vwap_relaxed"] = df["near_vwap"]
    df["short_confirm"] = df["bearish_candle"]
    df["short_pillars"] = df["short_bos"] + df["short_lvn"] + df["short_vwap_relaxed"] + df["short_confirm"]
    df["short_partial"] = ((df["short_bos"] == 1) & (df["short_pillars"] >= 3)).astype(int)
    df["rsi_not_oversold"] = (df["rsi"] > 30).astype(int)
    return df


def _entry_exit(self, dataframe, metadata):
    dataframe.loc[
        (dataframe["short_partial"] == 1) &
        (dataframe["rsi_not_oversold"] == 1) &
        (dataframe["volume"] > 0),
        ["enter_short", "enter_tag"]
    ] = (1, "bos_short_sl_opt")
    return dataframe


def _exit(self, dataframe, metadata):
    dataframe.loc[
        (dataframe["bos_trend"] == 1) | (dataframe["rsi"] < 30),
        ["exit_short", "exit_tag"]
    ] = (1, "bos_reversal_or_oversold")
    return dataframe


# ─── 4% STOP ──────────────────────────────────────────────────────

class BOS_V2_Short_SL4(IStrategy):
    """4% hard stop — tighter, fewer losers, may cut some winners"""
    INTERFACE_VERSION = 3
    can_short = True
    timeframe = "1h"
    startup_candle_count = 100

    stoploss = -0.04
    minimal_roi = {"0": 100}
    use_exit_signal = True
    exit_profit_only = False

    trailing_stop = True
    trailing_stop_positive = 0.025
    trailing_stop_positive_offset = 0.12
    trailing_only_offset_is_reached = True

    stake_amount = "unlimited"
    max_open_trades = 5

    swing_lookback = IntParameter(10, 40, default=20, space="buy", optimize=False)
    volume_bins = IntParameter(15, 50, default=25, space="buy", optimize=False)
    lvn_threshold = DecimalParameter(0.2, 0.7, default=0.5, decimals=2, space="buy", optimize=False)
    vwap_proximity_pct = DecimalParameter(0.3, 1.5, default=0.5, decimals=2, space="buy", optimize=False)
    min_body_ratio = DecimalParameter(0.3, 0.7, default=0.4, decimals=2, space="buy", optimize=False)
    leverage_num = DecimalParameter(1, 20, default=10.0, decimals=1, space="buy", optimize=False)

    def leverage(self, pair, current_time, current_rate, proposed_leverage, max_leverage, entry_tag, side, **kwargs):
        return float(self.leverage_num.value)

    populate_indicators = _populate_indicators_base
    _compute_vwap = _compute_vwap
    _compute_bos = _compute_bos
    _compute_volume_profile = _compute_volume_profile
    _compute_confluence = _compute_confluence
    populate_entry_trend = _entry_exit
    populate_exit_trend = _exit

    def custom_stoploss(self, pair, trade, current_time, current_rate, current_profit, after_fill, **kwargs):
        if current_profit > 0.05:
            return -0.01
        if current_profit > 0.03:
            return -0.02
        return None

    def custom_exit(self, pair, trade, current_time, current_rate, current_profit, **kwargs):
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if len(dataframe) < 1:
            return None
        last = dataframe.iloc[-1]
        if trade.is_short and last.get("bos_trend", 0) == 1 and current_profit > 0.02:
            return "bullish_bos_reversal"
        return None


# ─── 6% STOP ──────────────────────────────────────────────────────

class BOS_V2_Short_SL6(IStrategy):
    """6% hard stop — middle ground"""
    INTERFACE_VERSION = 3
    can_short = True
    timeframe = "1h"
    startup_candle_count = 100

    stoploss = -0.06
    minimal_roi = {"0": 100}
    use_exit_signal = True
    exit_profit_only = False

    trailing_stop = True
    trailing_stop_positive = 0.025
    trailing_stop_positive_offset = 0.12
    trailing_only_offset_is_reached = True

    stake_amount = "unlimited"
    max_open_trades = 5

    swing_lookback = IntParameter(10, 40, default=20, space="buy", optimize=False)
    volume_bins = IntParameter(15, 50, default=25, space="buy", optimize=False)
    lvn_threshold = DecimalParameter(0.2, 0.7, default=0.5, decimals=2, space="buy", optimize=False)
    vwap_proximity_pct = DecimalParameter(0.3, 1.5, default=0.5, decimals=2, space="buy", optimize=False)
    min_body_ratio = DecimalParameter(0.3, 0.7, default=0.4, decimals=2, space="buy", optimize=False)
    leverage_num = DecimalParameter(1, 20, default=10.0, decimals=1, space="buy", optimize=False)

    def leverage(self, pair, current_time, current_rate, proposed_leverage, max_leverage, entry_tag, side, **kwargs):
        return float(self.leverage_num.value)

    populate_indicators = _populate_indicators_base
    _compute_vwap = _compute_vwap
    _compute_bos = _compute_bos
    _compute_volume_profile = _compute_volume_profile
    _compute_confluence = _compute_confluence
    populate_entry_trend = _entry_exit
    populate_exit_trend = _exit

    def custom_stoploss(self, pair, trade, current_time, current_rate, current_profit, after_fill, **kwargs):
        if current_profit > 0.05:
            return -0.01
        if current_profit > 0.03:
            return -0.02
        return None

    def custom_exit(self, pair, trade, current_time, current_rate, current_profit, **kwargs):
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if len(dataframe) < 1:
            return None
        last = dataframe.iloc[-1]
        if trade.is_short and last.get("bos_trend", 0) == 1 and current_profit > 0.02:
            return "bullish_bos_reversal"
        return None


# ─── 8% STOP (baseline) ──────────────────────────────────────────

class BOS_V2_Short_SL8(IStrategy):
    """8% hard stop — baseline from original study"""
    INTERFACE_VERSION = 3
    can_short = True
    timeframe = "1h"
    startup_candle_count = 100

    stoploss = -0.08
    minimal_roi = {"0": 100}
    use_exit_signal = True
    exit_profit_only = False

    trailing_stop = True
    trailing_stop_positive = 0.025
    trailing_stop_positive_offset = 0.12
    trailing_only_offset_is_reached = True

    stake_amount = "unlimited"
    max_open_trades = 5

    swing_lookback = IntParameter(10, 40, default=20, space="buy", optimize=False)
    volume_bins = IntParameter(15, 50, default=25, space="buy", optimize=False)
    lvn_threshold = DecimalParameter(0.2, 0.7, default=0.5, decimals=2, space="buy", optimize=False)
    vwap_proximity_pct = DecimalParameter(0.3, 1.5, default=0.5, decimals=2, space="buy", optimize=False)
    min_body_ratio = DecimalParameter(0.3, 0.7, default=0.4, decimals=2, space="buy", optimize=False)
    leverage_num = DecimalParameter(1, 20, default=10.0, decimals=1, space="buy", optimize=False)

    def leverage(self, pair, current_time, current_rate, proposed_leverage, max_leverage, entry_tag, side, **kwargs):
        return float(self.leverage_num.value)

    populate_indicators = _populate_indicators_base
    _compute_vwap = _compute_vwap
    _compute_bos = _compute_bos
    _compute_volume_profile = _compute_volume_profile
    _compute_confluence = _compute_confluence
    populate_entry_trend = _entry_exit
    populate_exit_trend = _exit

    def custom_stoploss(self, pair, trade, current_time, current_rate, current_profit, after_fill, **kwargs):
        if current_profit > 0.05:
            return -0.01
        if current_profit > 0.03:
            return -0.02
        return None

    def custom_exit(self, pair, trade, current_time, current_rate, current_profit, **kwargs):
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if len(dataframe) < 1:
            return None
        last = dataframe.iloc[-1]
        if trade.is_short and last.get("bos_trend", 0) == 1 and current_profit > 0.02:
            return "bullish_bos_reversal"
        return None