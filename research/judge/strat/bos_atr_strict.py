"""Judge (Opus) strict-causal variant of Track A's ATR stop. SIMULATION ONLY.

Purpose: an A/B equivalence probe. Identical to BOS_FRVP_LVN_VWAP_VolConfirmCausalATR except every
read of the analysed dataframe uses STRICTLY closed candles (date < reference time):
  * ATR at entry: last candle with date <  trade.open_date_utc  (signal candle, closed at fill time)
  * trailing best close: candles with open_date <= date < current_time
If Track A's version (<= / side='right') produces byte-identical trades, the backtester's
_set_dataframe_max_index trimming already hides the in-progress candle and Track A is causal.
Any difference means Track A's stop read in-progress candle data.
"""
import os
import sys

import numpy as np
import pandas as pd

_here = os.path.dirname(os.path.abspath(__file__))
_strat = os.path.abspath(os.path.join(_here, "../../../user_data/strategies/ssrn-2147012_stat_arb_hft"))
for _p in (_strat, _here):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bos_frvp_lvn_vwap_vol_confirm_causal_atrstop import (  # noqa: E402
    BOS_FRVP_LVN_VWAP_VolConfirmCausalATR as _ATR,
)


class BOS_FRVP_LVN_VWAP_VolConfirmCausalATRStrict(_ATR):
    def _atr_at_entry(self, pair: str, trade) -> float:
        cache = self._cache("_atr_entry_cache")
        key = (pair, trade.open_date_utc)
        if key in cache:
            return cache[key]
        val = np.nan
        arrs = self._pair_arrays(pair)
        if arrs is not None:
            dates, _close, atr = arrs
            idx = int(np.searchsorted(dates, pd.Timestamp(trade.open_date_utc).value, side="left")) - 1
            if idx >= 0:
                val = float(atr[idx])
        if np.isfinite(val):
            cache[key] = val
        return val

    def _best_close(self, pair: str, trade, current_time):
        arrs = self._pair_arrays(pair)
        if arrs is None:
            return None
        dates, close, _atr = arrs
        i0 = int(np.searchsorted(dates, pd.Timestamp(trade.open_date_utc).value, side="left"))
        i1 = int(np.searchsorted(dates, pd.Timestamp(current_time).value, side="left"))
        if i1 <= i0:
            return None
        seg = close[i0:i1]
        seg = seg[~np.isnan(seg)]
        if seg.size == 0:
            return None
        return float(np.nanmin(seg) if trade.is_short else np.nanmax(seg))
