"""SIMULATION ONLY — W3-VAL identical-exit random baselines for the BOSFIX
NEW BOS_V1_ShortTop9 candidate (gated export class BOSFIX_NEW_BOS_V1_ShortTop9_L).

Both classes inherit EVERYTHING (indicators, populate_exit_trend, stoploss,
minimal_roi, trailing-stop config, startup candles, can_short) verbatim from
user_data/strategies/bos_v1_short_top9.py::BOS_V1_ShortTop9 — the exact code
the gated export ran (the BOSFIX wrapper only pins leverage to 1.0; these
classes do the same). ONLY populate_entry_trend is replaced by hash-random
entries (W2A/YTBT seed-42 convention: pandas hash of "PAIR|date", uniform via
modulo 1e5). The exit stack is therefore IDENTICAL to the candidate's by
construction: signal exit `bos_reversal_or_oversold` (RSI<30 or bullish BOS),
SL -8%, trailing 2.5% after 12%, ROI disabled.

W3VAL_BOSV1_RS — random SHORT entries, p per bar (env W3_RAND_P, default 0.025).
W3VAL_BOSV1_RD — random DIRECTION on a single disjoint hash stream:
                 short iff u < p, long iff u >= 1-p (never both on one bar).
"""
import os
import sys

import pandas as pd

R = "/home/roshan/Downloads/Algotrading/user_data/strategies"
for _p in (R,):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bos_v1_short_top9 as _bos_mod  # noqa: E402

_BOS = _bos_mod.BOS_V1_ShortTop9


def _rand_u(dataframe, metadata, salt: str) -> pd.Series:
    key = (metadata["pair"] + "|" + salt + "|" + dataframe["date"].astype(str)).to_numpy()
    h = pd.util.hash_pandas_object(pd.Series(key), index=False).to_numpy()
    return (h % 100000) / 100000.0


class W3VAL_BOSV1_RS(_BOS):
    """Identical-exit random-SHORT baseline for BOSFIX_NEW_BOS_V1_ShortTop9_L."""

    def leverage(self, pair, current_time, current_rate, proposed_leverage,
                 max_leverage, entry_tag, side, **kwargs):
        return 1.0

    def populate_entry_trend(self, dataframe, metadata):
        p = float(os.environ.get("W3_RAND_P", "0.025"))
        u = _rand_u(dataframe, metadata, "RS")
        dataframe.loc[(u < p) & (dataframe["volume"] > 0),
                      ["enter_short", "enter_tag"]] = (1, "w3_random_short")
        return dataframe


class W3VAL_BOSV1_RD(_BOS):
    """Identical-exit random-DIRECTION baseline (disjoint single hash stream)."""

    def leverage(self, pair, current_time, current_rate, proposed_leverage,
                 max_leverage, entry_tag, side, **kwargs):
        return 1.0

    def populate_entry_trend(self, dataframe, metadata):
        p = float(os.environ.get("W3_RAND_P", "0.025"))
        u = _rand_u(dataframe, metadata, "RD")
        dataframe.loc[(u < p) & (dataframe["volume"] > 0),
                      ["enter_short", "enter_tag"]] = (1, "w3_random_short")
        dataframe.loc[(u >= 1.0 - p) & (dataframe["volume"] > 0),
                      ["enter_long", "enter_tag"]] = (1, "w3_random_long")
        return dataframe
