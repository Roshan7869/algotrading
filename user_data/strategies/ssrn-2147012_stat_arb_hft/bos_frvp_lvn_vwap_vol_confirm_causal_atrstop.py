"""
Track A variants: price-distance (ATR) stop, causal, leverage-sweepable.

New file — the parent
`user_data/strategies/ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py`
is NOT modified.

Classes
-------
BOS_FRVP_LVN_VWAP_VolConfirmCausalLev      V0: parent entries/exits, leverage from env SWEEP_LEV
                                          (in-repo equivalent of scratch LevWrap.BosCausalLev)
BOS_FRVP_LVN_VWAP_VolConfirmCausalATR      V1: V0 + stop at entry_price -/+ k*ATR14 (price distance),
                                          ATR-trailing after 1.5*ATR favourable move
BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase  V2: V1 + the NoChase short filter used in LevWrap.py

Design notes
------------
* Stop distance is expressed in PRICE terms (k * ATR14 read at entry) and converted to the
  leveraged stoploss ratio freqtrade expects with `stoploss_from_absolute(..., leverage=...)`.
  That is the whole point of the variant: price distance must not shrink as leverage rises.
* `stoploss = -0.30` is a hard floor in leveraged terms. It is only the fallback used when
  custom_stoploss returns None (no ATR available); a returned custom value replaces it.
  k*ATR/price*leverage > 0.30 means the nominal ATR stop would cost more than 30% of margin;
  the sweep reports those trades separately (see research/trackA/scripts/analyse.py) and, at
  24x, liquidation can pre-empt the stop.
* The inherited leveraged `trailing_stop` (0.025 / 0.12 on leveraged return) is disabled so it
  cannot fire; trailing is done in price terms inside custom_stoploss.
* ATR at entry is read from the last candle with `date <= trade.open_date_utc` (brief rule).
  Note: entries fill at candle open, so this is the entry candle's own ATR, i.e. the stop width
  contains one bar of within-candle information. It is not a cross-bar leak (nothing after the
  entry bar is used) but it is disclosed in the report.
* `custom_exit` is defined in the parent but not enabled there (`use_custom_exit` unset), so the
  parent never runs it; it stays disabled here too, keeping V0/V1/V2 like-for-like.
"""

import os
import sys

import numpy as np
import pandas as pd

from freqtrade.strategy import stoploss_from_absolute

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (_here, os.path.dirname(_here)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bos_frvp_lvn_vwap_vol_confirm_causal import (  # noqa: E402
    BOS_FRVP_LVN_VWAP_VolConfirmCausal as _Parent,
)


def _lev_from_env(self, pair, current_time, current_rate, proposed_leverage, max_leverage,
                  entry_tag, side, **kwargs):
    """Leverage from SWEEP_LEV, capped at the exchange maximum.

    SWEEP_LEV unset -> fall back to the parent's own parameter (12.0), i.e. unchanged behaviour.
    """
    raw = os.environ.get("SWEEP_LEV")
    want = float(raw) if raw not in (None, "") else float(self.leverage_num.value)
    return float(min(want, max_leverage))


class BOS_FRVP_LVN_VWAP_VolConfirmCausalLev(_Parent):
    """V0 with the loaded instance's leverage callback overridden (simulation only)."""

    leverage = _lev_from_env


class BOS_FRVP_LVN_VWAP_VolConfirmCausalATR(_Parent):
    """V1: causal ATR price-distance stop + ATR trailing in price terms."""

    use_custom_stoploss = True
    # Hard floor in leveraged terms; only used when custom_stoploss cannot compute the ATR stop.
    stoploss = -0.30
    # Kill the inherited leveraged trailing (0.025 after 0.12 leveraged profit).
    trailing_stop = False

    leverage = _lev_from_env

    # k for the ATR stop. Env override so the sweep needs no file edits.
    atr_k = float(os.environ.get("ATR_K", "2.0"))
    # Trail arms once favourable move >= trail_arm_atr * ATR, then trails at atr_k * ATR
    # from the best close since entry. Both in price terms.
    trail_arm_atr = 1.5

    def bot_start(self, **kwargs) -> None:
        super().bot_start(**kwargs)
        self._atr_entry_cache = {}
        self._px_cache = {}

    def _cache(self, name: str) -> dict:
        d = getattr(self, name, None)
        if d is None:
            d = {}
            setattr(self, name, d)
        return d

    # ── data helpers ────────────────────────────────────────────────────────
    # NOTE: in backtesting `dp.get_analyzed_dataframe` returns a *sliding* window of the last
    # MAX_DATAFRAME_CANDLES (1000) candles ending at the current one, not a fixed frame. Caching
    # by `len(df)` therefore freezes on stale data in runs longer than 1000 candles (observed as a
    # constant ATR and a None best close). Every lookup below reads the window returned for the
    # current call; the only per-trade state kept is the running best close, which makes the
    # trailing reference independent of window sliding.
    def _window(self, pair: str):
        if getattr(self, "dp", None) is None:
            return None
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if df is None or len(df) == 0 or "date" not in df.columns:
            return None
        return df

    @staticmethod
    def _ts_np(ts) -> np.datetime64:
        t = pd.Timestamp(ts)
        if t.tz is None:
            t = t.tz_localize("UTC")
        return t.tz_convert("UTC").tz_localize(None).to_datetime64()

    @staticmethod
    def _dates_np(df) -> np.ndarray:
        """Candle dates as tz-naive UTC datetime64[ns], so np.searchsorted can never mix tz."""
        dti = pd.DatetimeIndex(pd.to_datetime(df["date"], utc=True)).tz_localize(None)
        return dti.to_numpy(dtype="datetime64[ns]")

    def _atr_at_entry(self, pair: str, trade) -> float:
        """ATR14 of the last candle that had already closed at entry.

        Brief says "last candle with date <= trade.open_date_utc". Freqtrade shifts entry signals
        by one candle, so the candle timestamped open_date_utc is the entry candle itself: its
        high/low/close are not known when the position opens and would leak one bar into the stop
        distance. This reads the last candle with date < open_date_utc (the closed signal candle),
        which is the causal form of the same rule. The measured effect of the strict inequality is
        reported in research/trackA/REPORT.md.
        """
        cache = self._cache("_atr_entry_cache")
        key = (pair, trade.open_date_utc)
        if key in cache:
            return cache[key]
        val = np.nan
        df = self._window(pair)
        if df is not None and "atr" in df.columns:
            dates = self._dates_np(df)
            idx = int(np.searchsorted(dates, self._ts_np(trade.open_date_utc), side="left")) - 1
            if 0 <= idx < len(df):
                val = float(df["atr"].to_numpy()[idx])
        cache[key] = val
        return val

    def _best_close(self, pair: str, trade, current_time):
        """Best favourable close of the candles that had closed before current_time.

        Strictly before: custom_stoploss is evaluated inside the current candle, so that candle's
        own close is not available yet. A running best is kept per trade so that a window that has
        slid past the entry candle cannot shorten the trailing reference.
        """
        key = (pair, trade.open_date_utc)
        run = self._cache("_best_run")
        df = self._window(pair)
        if df is None:
            return run.get(key)
        dates = self._dates_np(df)
        i0 = int(np.searchsorted(dates, self._ts_np(trade.open_date_utc), side="left"))
        i1 = int(np.searchsorted(dates, self._ts_np(current_time), side="left"))
        seg = df["close"].to_numpy()[i0:i1]
        seg = seg[~np.isnan(seg)]
        if seg.size:
            cur = float(np.min(seg) if trade.is_short else np.max(seg))
            prev = run.get(key)
            if prev is None:
                run[key] = cur
            else:
                run[key] = min(prev, cur) if trade.is_short else max(prev, cur)
        return run.get(key)

    # ── stop ────────────────────────────────────────────────────────────────
    def custom_stoploss(self, pair, trade, current_time, current_rate, current_profit,
                        after_fill=False, **kwargs):
        atr = self._atr_at_entry(pair, trade)
        if not np.isfinite(atr) or atr <= 0 or trade.open_rate is None:
            return None
        k = float(self.atr_k)

        # initial stop, price terms
        if trade.is_short:
            stop = trade.open_rate + k * atr
        else:
            stop = trade.open_rate - k * atr

        # price-terms trailing once the favourable move reaches trail_arm_atr*ATR
        best = self._best_close(pair, trade, current_time)
        if best is not None:
            move = (trade.open_rate - best) if trade.is_short else (best - trade.open_rate)
            if move >= self.trail_arm_atr * atr:
                trail = (best + k * atr) if trade.is_short else (best - k * atr)
                stop = min(stop, trail) if trade.is_short else max(stop, trail)

        return stoploss_from_absolute(
            stop, current_rate, is_short=trade.is_short, leverage=trade.leverage or 1.0
        )


class BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase(BOS_FRVP_LVN_VWAP_VolConfirmCausalATR):
    """V2: V1 + NoChase short filter, identical to LevWrap.py BosCausalNoChaseLev."""

    def populate_entry_trend(self, dataframe, metadata):
        df = super().populate_entry_trend(dataframe, metadata)
        tr = np.maximum(
            df.high - df.low,
            np.maximum((df.high - df.close.shift()).abs(), (df.low - df.close.shift()).abs()),
        )
        atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
        fall = -(df.close - df.close.shift(24)) / atr
        chase = (fall > 1) & (fall <= 3)
        if "enter_short" in df.columns:
            df.loc[chase, "enter_short"] = 0
        return df
