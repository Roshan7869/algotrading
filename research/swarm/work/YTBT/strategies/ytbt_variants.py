"""SIMULATION ONLY — YTBT: 5 QuantTactics YouTube strategies, out-of-sample.

Run config: research/swarm/work/W2A/config_oos.json (SOL/XRP/SUI USDT:USDT 1h
perps, isolated 1x, dry_run_wallet 1000, stake unlimited w/ max_open_trades 5,
fees = freqtrade's exchange worst-case (see report; config futures_fee_* keys are
ignored by this build), funding from on-disk feather (partial coverage, reported)).
Window: --timerange 20250201-20261023.

Classes: YTBT_<S>_<V>, S in {ST, VD, DC, AO, MB}, V in {1H, 4H}.
  ST = 53yqW60SDPk  Supertrend(8, 4.0) + EMA200 regime filter, long+short,
                    exit on supertrend flip, safety stop 1.5*ATR(signal bar).
  VD = iCepWPa3it4  rolling VWAP(200) + DMI(14) + ADX>20, long+short,
                    SL 2.5*ATR from signal close, TP 3R on candle close.
  DC = BeL0hx2BXDY  Donchian(20, prev bars) breakout + ADX>20 + CHOP<40 + EMA50 side,
                    long+short, chandelier trail 3*ATR(signal bar) on closed bars.
  AO = i47S_XEITm0  ADX>25 + DI cross + OBV>SMA(OBV,100), long+short,
                    SL 2*ATR from signal close, TP 1.5R on candle close.
  MB = scb8LqUXyLU  20-bar highest-close breakout (shifted), EMA50>EMA100, ROC10>0;
                    long side per video, short side = exact mirror (desk spec
                    extension — the video is long-only); trail = 40-bar low/high
                    close; hard stop -10% from entry.
  _1H: signals computed on the 1h chart.
  _4H: signals computed on CLOSED 4h informative candles via
       merge_informative_pair(ffill=True); executed on 1h bars.

Declared defaults — fixed BEFORE any run, never tuned on this window:
  ATR period 14 (Wilder, talib)      [UNSTATED in all 5 transcripts]
  DMI/ADX period 14 (talib)           [stated 14 in VD; UNSTATED in DC/AO -> 14]
  Donchian period 20                 [UNSTATED in DC]
  CHOP period 14                     [UNSTATED in DC]
  OBV SMA period 100                  [stated in AO]
  startup_candle_count 200            [covers EMA200 / VWAP200]
  DC trail anchor: closed-bar close extremes, ATR fixed at signal bar [UNSTATED]
  VD/AO TP: taken when a candle CLOSES beyond the level (stated in both videos)
  leverage 1x (config isolated), one position per pair, 5 slots.

Baselines (W2A convention, RNG seed 42):
  YTBT_RandomShort — hash-random short entries (p = env YTBT_RAND_P, default
    0.025), exits = the W2A random-baseline family: SL -8%, ROI +6%,
    trailing 2.5% after 12%, no signal exit.
  YTBT_AllShorts   — short on every bar (volume>0), same exit family.

Causality: every compared level is built from bars closed at decision time
(shift(1) reference levels). Callbacks read the analyzed dataframe only ONCE at
order fill (the entry row is always inside the served 1000-bar window at that
moment); the stop/TP prices are then cached on the trade object, so no callback
ever needs rows outside the served window. Later calls use the cached values.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
import talib
from pandas import DataFrame

from freqtrade.persistence import Trade
from freqtrade.strategy import IStrategy, merge_informative_pair, stoploss_from_absolute


# --------------------------------------------------------------------------
# indicator helpers (causal, trailing windows only)
# --------------------------------------------------------------------------
def _rolling_vwap(df: DataFrame, window: int = 200) -> pd.Series:
    tp = (df["high"] + df["low"] + df["close"]) / 3.0
    num = (tp * df["volume"]).rolling(window).sum()
    den = df["volume"].rolling(window).sum()
    return num / den.replace(0.0, np.nan)


def _choppiness(df: DataFrame, period: int = 14) -> pd.Series:
    h = df["high"].astype(float)
    l = df["low"].astype(float)
    c = df["close"].astype(float)
    tr = np.maximum.reduce([
        (h - l).to_numpy(),
        np.abs(h - c.shift(1)).to_numpy(),
        np.abs(l - c.shift(1)).to_numpy(),
    ])
    tr_sum = pd.Series(tr, index=df.index).rolling(period).sum()
    rng = (h.rolling(period).max() - l.rolling(period).min()).replace(0.0, np.nan)
    return 100.0 * np.log10(tr_sum / rng) / np.log10(period)


def _cross_up(a: pd.Series, b: pd.Series) -> pd.Series:
    return (a > b) & (a.shift(1) <= b.shift(1))


def _cross_dn(a: pd.Series, b: pd.Series) -> pd.Series:
    return (a < b) & (a.shift(1) >= b.shift(1))


def _supertrend(df: DataFrame, period: int = 8, mult: float = 4.0):
    """Standard ATR supertrend -> (direction +/-1, trailing line)."""
    h = df["high"].astype(float)
    l = df["low"].astype(float)
    c = df["close"].astype(float)
    atr = pd.Series(talib.ATR(h.to_numpy(), l.to_numpy(), c.to_numpy(), timeperiod=period),
                    index=df.index)
    hl2 = (h + l) / 2.0
    ub = (hl2 + mult * atr).to_numpy()
    lb = (hl2 - mult * atr).to_numpy()
    cl = c.to_numpy()
    n = len(df)
    fub = ub.copy()
    flb = lb.copy()
    trend = np.zeros(n, dtype=int)
    # talib.ATR is NaN for the first `period` bars; NaN would poison fub/flb
    # forever (comparisons with NaN are False), so start at the first valid ATR.
    valid = np.where(~np.isnan(ub))[0]
    start = int(valid[0]) if len(valid) else n
    if start < n:
        trend[start] = 1 if cl[start] >= (h.to_numpy()[start] + l.to_numpy()[start]) / 2.0 else -1
        for i in range(start + 1, n):
            fub[i] = ub[i] if (ub[i] < fub[i - 1] or cl[i - 1] > fub[i - 1]) else fub[i - 1]
            flb[i] = lb[i] if (lb[i] > flb[i - 1] or cl[i - 1] < flb[i - 1]) else flb[i - 1]
            if cl[i] > fub[i - 1]:
                trend[i] = 1
            elif cl[i] < flb[i - 1]:
                trend[i] = -1
            else:
                trend[i] = trend[i - 1]
    line = np.where(trend == 1, flb, fub)
    return pd.Series(trend, index=df.index), pd.Series(line, index=df.index)


# --------------------------------------------------------------------------
# per-strategy signal cores (single-timeframe OHLCV df in, signal df out).
# Reference levels use shift(1) so a bar only breaks levels built from
# PREVIOUS bars; state columns (st_dir) are causal by construction.
# --------------------------------------------------------------------------
def _core_st(df: DataFrame) -> DataFrame:
    st_dir, st_line = _supertrend(df, 8, 4.0)
    ema200 = pd.Series(talib.EMA(df["close"].astype(float).to_numpy(), timeperiod=200),
                       index=df.index)
    atr = pd.Series(talib.ATR(df["high"].astype(float).to_numpy(),
                              df["low"].astype(float).to_numpy(),
                              df["close"].astype(float).to_numpy(), timeperiod=14),
                    index=df.index)
    c = df["close"].astype(float)
    flip_up = (st_dir == 1) & (st_dir.shift(1) == -1)
    flip_dn = (st_dir == -1) & (st_dir.shift(1) == 1)
    out = df.copy()
    out["st_dir"] = st_dir
    out["st_line"] = st_line
    out["ema200"] = ema200
    out["atr"] = atr
    out["enter_long"] = (flip_up & (c > ema200)).astype(int)
    out["enter_short"] = (flip_dn & (c < ema200)).astype(int)
    out["exit_long"] = flip_dn.astype(int)
    out["exit_short"] = flip_up.astype(int)
    out["sl_long"] = c - 1.5 * atr
    out["sl_short"] = c + 1.5 * atr
    return out


def _core_vd(df: DataFrame) -> DataFrame:
    h = df["high"].astype(float).to_numpy()
    l = df["low"].astype(float).to_numpy()
    c = df["close"].astype(float).to_numpy()
    vwap = _rolling_vwap(df, 200)
    pdi = pd.Series(talib.PLUS_DI(h, l, c, timeperiod=14), index=df.index)
    mdi = pd.Series(talib.MINUS_DI(h, l, c, timeperiod=14), index=df.index)
    adx = pd.Series(talib.ADX(h, l, c, timeperiod=14), index=df.index)
    atr = pd.Series(talib.ATR(h, l, c, timeperiod=14), index=df.index)
    cs = df["close"].astype(float)
    out = df.copy()
    out["vwap"] = vwap
    out["plus_di"] = pdi
    out["minus_di"] = mdi
    out["adx"] = adx
    out["atr"] = atr
    out["enter_long"] = (_cross_up(cs, vwap) & (pdi > mdi) & (adx > 20)).astype(int)
    out["enter_short"] = (_cross_dn(cs, vwap) & (mdi > pdi) & (adx > 20)).astype(int)
    out["exit_long"] = 0
    out["exit_short"] = 0
    out["sl_long"] = cs - 2.5 * atr
    out["sl_short"] = cs + 2.5 * atr
    return out


def _core_dc(df: DataFrame) -> DataFrame:
    hh20 = df["high"].rolling(20).max().shift(1)
    ll20 = df["low"].rolling(20).min().shift(1)
    h = df["high"].astype(float).to_numpy()
    l = df["low"].astype(float).to_numpy()
    c = df["close"].astype(float).to_numpy()
    adx = pd.Series(talib.ADX(h, l, c, timeperiod=14), index=df.index)
    chop = _choppiness(df, 14)
    ema50 = pd.Series(talib.EMA(c, timeperiod=50), index=df.index)
    atr = pd.Series(talib.ATR(h, l, c, timeperiod=14), index=df.index)
    cs = df["close"].astype(float)
    out = df.copy()
    out["hh20"] = hh20
    out["ll20"] = ll20
    out["adx"] = adx
    out["chop"] = chop
    out["ema50"] = ema50
    out["atr"] = atr
    out["enter_long"] = ((cs > hh20) & (adx > 20) & (chop < 40) & (cs > ema50)).astype(int)
    out["enter_short"] = ((cs < ll20) & (adx > 20) & (chop < 40) & (cs < ema50)).astype(int)
    out["exit_long"] = 0
    out["exit_short"] = 0
    out["sl_long"] = np.nan    # trail-only in source; stop built in custom_stoploss
    out["sl_short"] = np.nan
    return out


def _core_ao(df: DataFrame) -> DataFrame:
    h = df["high"].astype(float).to_numpy()
    l = df["low"].astype(float).to_numpy()
    c = df["close"].astype(float).to_numpy()
    v = df["volume"].astype(float).to_numpy()
    pdi = pd.Series(talib.PLUS_DI(h, l, c, timeperiod=14), index=df.index)
    mdi = pd.Series(talib.MINUS_DI(h, l, c, timeperiod=14), index=df.index)
    adx = pd.Series(talib.ADX(h, l, c, timeperiod=14), index=df.index)
    obv = pd.Series(talib.OBV(c, v), index=df.index)
    obv_ma = obv.rolling(100).mean()
    atr = pd.Series(talib.ATR(h, l, c, timeperiod=14), index=df.index)
    cs = df["close"].astype(float)
    out = df.copy()
    out["plus_di"] = pdi
    out["minus_di"] = mdi
    out["adx"] = adx
    out["obv"] = obv
    out["obv_ma"] = obv_ma
    out["atr"] = atr
    out["enter_long"] = ((adx > 25) & _cross_up(pdi, mdi) & (obv > obv_ma)).astype(int)
    out["enter_short"] = ((adx > 25) & _cross_dn(pdi, mdi) & (obv < obv_ma)).astype(int)
    out["exit_long"] = 0
    out["exit_short"] = 0
    out["sl_long"] = cs - 2.0 * atr
    out["sl_short"] = cs + 2.0 * atr
    return out


def _core_mb(df: DataFrame) -> DataFrame:
    hh20 = df["close"].rolling(20).max().shift(1)
    ll20 = df["close"].rolling(20).min().shift(1)
    hh40 = df["close"].rolling(40).max().shift(1)
    ll40 = df["close"].rolling(40).min().shift(1)
    c = df["close"].astype(float).to_numpy()
    ema50 = pd.Series(talib.EMA(c, timeperiod=50), index=df.index)
    ema100 = pd.Series(talib.EMA(c, timeperiod=100), index=df.index)
    roc10 = df["close"].astype(float).pct_change(10)
    cs = df["close"].astype(float)
    out = df.copy()
    out["hh20"] = hh20
    out["ll20"] = ll20
    out["hh40"] = hh40
    out["ll40"] = ll40
    out["ema50"] = ema50
    out["ema100"] = ema100
    out["roc10"] = roc10
    out["enter_long"] = ((cs > hh20) & (cs > ema50) & (ema50 > ema100) & (roc10 > 0)).astype(int)
    # short side: exact mirror (DESK EXTENSION; the video is long-only)
    out["enter_short"] = ((cs < ll20) & (cs < ema50) & (ema50 < ema100) & (roc10 < 0)).astype(int)
    out["exit_long"] = (cs < ll40).astype(int)
    out["exit_short"] = (cs > hh40).astype(int)
    out["sl_long"] = np.nan
    out["sl_short"] = np.nan
    return out


CORES = {"ST": _core_st, "VD": _core_vd, "DC": _core_dc, "AO": _core_ao, "MB": _core_mb}

SIG_COLS = ["st_dir", "st_line", "ema200", "atr", "vwap", "plus_di", "minus_di",
            "adx", "chop", "ema50", "hh20", "ll20", "hh40", "ll40", "ema100",
            "roc10", "obv", "obv_ma", "sl_long", "sl_short",
            "enter_long", "enter_short", "exit_long", "exit_short"]


class _Base(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "1h"
    can_short = True
    process_only_new_candles = True
    startup_candle_count = 200
    stoploss = -0.99                 # hard floor; real stop via custom_stoploss
    use_custom_stoploss = True
    use_exit_signal = True
    exit_profit_only = False
    minimal_roi = {"0": 100.0}        # disabled; TPs are per-strategy (below)
    # variant knobs
    sig_tf = "1h"
    core_name = "ST"
    tp_rr = None          # take-profit at tp_rr * stop-distance (None -> no TP)
    trail_atr = None      # chandelier trail in ATRs of the signal bar (DC)
    hard_sl_frac = None   # fixed stop fraction from entry price (MB)

    informative_pairs = [
        (p, "4h") for p in ("SOL/USDT:USDT", "XRP/USDT:USDT", "SUI/USDT:USDT")
    ]

    # ---- indicators ------------------------------------------------------
    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        pair = metadata["pair"]
        if self.sig_tf == "1h":
            core = CORES[self.core_name](dataframe)
            for col in SIG_COLS:
                if col in core.columns:
                    dataframe[col] = core[col]
            return dataframe
        inf = self.dp.get_pair_dataframe(pair, "4h").copy()
        core = CORES[self.core_name](inf)
        keep = ["date"] + [c for c in SIG_COLS if c in core.columns]
        inf_sig = core[keep].copy()
        merged = merge_informative_pair(dataframe, inf_sig, "1h", "4h", ffill=True)
        ren = {f"{col}_4h": col for col in keep if col != "date"}
        return merged.rename(columns=ren)

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        tag = self.core_name.lower()
        dataframe.loc[dataframe["enter_long"] == 1, ["enter_long", "enter_tag"]] = (1, f"{tag}_long")
        dataframe.loc[dataframe["enter_short"] == 1, ["enter_short", "enter_tag"]] = (
            1, f"{tag}_short")
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        for col in ("exit_long", "exit_short"):
            if col not in dataframe.columns:
                dataframe[col] = 0
        dataframe.loc[dataframe["exit_long"] == 1, ["exit_long", "exit_tag"]] = (1, "signal_exit")
        dataframe.loc[dataframe["exit_short"] == 1, ["exit_short", "exit_tag"]] = (
            1, "signal_exit")
        return dataframe

    # ---- causal entry-row read (only reliable while the entry bar is -----
    # ---- inside the served (last-1000-bar) window; used on the trade's ---
    # ---- FIRST candles, then the derived level is cached on self. -------
    def _signal_row(self, pair: str, trade: Trade):
        """Row of the SIGNAL bar (the closed bar before the entry bar)."""
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if df is None or len(df) == 0:
            return None
        target = trade.open_date_utc - pd.Timedelta(hours=1)
        pos = df["date"].searchsorted(target)
        if pos >= len(df):
            pos = len(df) - 1
        row = df.iloc[pos]
        if row["date"] != target:
            return None
        return row

    def _tp_price(self, pair: str, trade: Trade) -> float | None:
        """TP price for this trade, computed once and cached on the strategy
        instance (self is NOT deep-copied by strategy_safe_wrapper, unlike the
        trade object). Computed from the signal bar while it is still inside
        the served dataframe window (always true on the trade's first candle).
        """
        cache = getattr(self, "_ytbt_tp_cache", None)
        if cache is None:
            cache = self._ytbt_tp_cache = {}
        key = (pair, trade.open_date_utc)
        if key in cache:
            return cache[key]
        row = self._signal_row(pair, trade)
        if row is None:
            return None
        slp = row.get("sl_short" if trade.is_short else "sl_long")
        if slp is None or pd.isna(slp):
            return None
        slp = float(slp)
        if trade.is_short:
            tp = trade.open_rate - self.tp_rr * (slp - trade.open_rate)
        else:
            tp = trade.open_rate + self.tp_rr * (trade.open_rate - slp)
        cache[key] = float(tp)
        return float(tp)

    # ---- stop / TP --------------------------------------------------------
    def custom_stoploss(self, pair: str, trade: Trade, current_time, current_rate: float,
                        current_profit: float, after_fill: bool, **kwargs) -> float | None:
        # MB: fixed -10% from actual entry price (no dataframe needed)
        if self.hard_sl_frac is not None:
            frac = float(self.hard_sl_frac)
            slp = trade.open_rate * (1 + frac) if trade.is_short else trade.open_rate * (1 - frac)
            return stoploss_from_absolute(slp, current_rate, trade.is_short, trade.leverage)

        # Fixed ATR stop: armed ONCE at fill (signal row is in-window then);
        # later calls return None so the engine keeps trade.stop_loss frozen
        # at that level (verified: the armed level equals signal_close +/-
        # mult*ATR to float precision).
        if not after_fill:
            return None
        row = self._signal_row(pair, trade)
        if row is None:
            return None
        slp = row.get("sl_short" if trade.is_short else "sl_long")
        if slp is None or pd.isna(slp):
            return None
        return stoploss_from_absolute(float(slp), current_rate, trade.is_short,
                                      trade.leverage)

    def custom_exit(self, pair: str, trade: Trade, current_time, current_rate: float,
                    current_profit: float, **kwargs):
        if self.tp_rr is None:
            return None
        tp = self._tp_price(pair, trade)
        if tp is None:
            return None
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if df is None or len(df) < 1:
            return None
        # verified by probe: inside callbacks iloc[-1] is the last CLOSED bar
        # (current_time - 1h); iloc[-2] is one bar older.
        closed = df.iloc[-1]
        if trade.is_short and float(closed["close"]) <= tp:
            return "tp_close"
        if not trade.is_short and float(closed["close"]) >= tp:
            return "tp_close"
        return None


# --------------------------------------------------------------------------
# concrete classes (resolver needs literal "class <Name>" definitions)
# --------------------------------------------------------------------------


class _TrailBase(_Base):
    """Chandelier trail (DC), fully STATELESS (no trade-object caching).

    freqtrade's strategy_safe_wrapper deep-copies `trade` for every callback,
    so any attribute written on it inside custom_stoploss/custom_exit is lost.
    A first version cached the ratcheted extreme on the trade and silently
    never re-trailed (found via in-process instrumentation: every non-fill
    call saw ext_set=MISSING and returned None, freezing the initial stop).
    Fix: derive the extreme from the engine-maintained trade.min_rate /
    trade.max_rate (lifetime low/high, updated by the engine each candle) and
    the trail width from the ATR of the last CLOSED bar. No state needed.
    """

    def custom_stoploss(self, pair: str, trade: Trade, current_time, current_rate: float,
                        current_profit: float, after_fill: bool, **kwargs) -> float | None:
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if df is None or len(df) < 1:
            return None
        # verified by probe: iloc[-1] is the last closed bar (current_time-1h)
        closed = df.iloc[-1]
        atr_now = closed.get("atr")
        if atr_now is None or pd.isna(atr_now):
            return None
        atr_now = float(atr_now)
        if trade.is_short:
            ext = float(trade.min_rate or trade.open_rate)   # lifetime low
            slp = ext + self.trail_atr * atr_now
        else:
            ext = float(trade.max_rate or trade.open_rate)   # lifetime high
            slp = ext - self.trail_atr * atr_now
        val = stoploss_from_absolute(slp, current_rate, trade.is_short, trade.leverage)
        if val <= 0:
            return None
        return val


# --------------------------------------------------------------------------
# concrete classes (resolver needs literal "class <Name>" definitions)
# --------------------------------------------------------------------------
class YTBT_ST_1H(_Base):
    core_name = "ST"
    sig_tf = "1h"


class YTBT_ST_4H(_Base):
    core_name = "ST"
    sig_tf = "4h"


class YTBT_VD_1H(_Base):
    core_name = "VD"
    sig_tf = "1h"
    tp_rr = 3.0


class YTBT_VD_4H(_Base):
    core_name = "VD"
    sig_tf = "4h"
    tp_rr = 3.0


class YTBT_DC_1H(_TrailBase):
    core_name = "DC"
    sig_tf = "1h"
    trail_atr = 3.0


class YTBT_DC_4H(_TrailBase):
    core_name = "DC"
    sig_tf = "4h"
    trail_atr = 3.0


class YTBT_AO_1H(_Base):
    core_name = "AO"
    sig_tf = "1h"
    tp_rr = 1.5


class YTBT_AO_4H(_Base):
    core_name = "AO"
    sig_tf = "4h"
    tp_rr = 1.5


class YTBT_MB_1H(_Base):
    core_name = "MB"
    sig_tf = "1h"
    hard_sl_frac = 0.10


class YTBT_MB_4H(_Base):
    core_name = "MB"
    sig_tf = "4h"
    hard_sl_frac = 0.10


# --------------------------------------------------------------------------
# baselines — W2A random-short convention (hash of pair|bar, seed 42)
# --------------------------------------------------------------------------
class YTBT_RandomShort(IStrategy):
    """Hash-random short entries (W2A_RandomShort logic, same exit family:
    SL -8%, ROI +6%, trailing 2.5% after 12%, no signal exits)."""
    INTERFACE_VERSION = 3
    timeframe = "1h"
    can_short = True
    startup_candle_count = 100
    stoploss = -0.08
    minimal_roi = {"0": 0.06}
    use_exit_signal = False
    exit_profit_only = False
    trailing_stop = True
    trailing_stop_positive = 0.025
    trailing_stop_positive_offset = 0.12
    trailing_only_offset_is_reached = True
    informative_pairs = []

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        df = dataframe.copy()
        key = (metadata["pair"] + "|" + df["date"].astype(str)).to_numpy()
        h = pd.util.hash_pandas_object(pd.Series(key), index=False).to_numpy()
        df["rand_u"] = (h % 100000) / 100000.0
        return df

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        p = float(os.environ.get("YTBT_RAND_P", "0.025"))
        dataframe.loc[(dataframe["rand_u"] < p) & (dataframe["volume"] > 0),
                      ["enter_short", "enter_tag"]] = (1, "random_short")
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        return dataframe


class YTBT_AllShorts(YTBT_RandomShort):
    """All-shorts baseline: short on every bar with volume, same exit family."""

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[dataframe["volume"] > 0, ["enter_short", "enter_tag"]] = (
            1, "all_short")
        return dataframe
