"""SIMULATION ONLY — W3-VAL identical-exit random baselines for the YTBT
VD_4H candidate (gated export class YTBT_VD_4H).

Both classes inherit EVERYTHING (indicators incl. the 4h-informative merge,
populate_exit_trend, stoploss=-0.99 floor, custom_stoploss with armed ATR stop,
custom_exit tp_rr=3.0, startup 200, can_short) verbatim from
research/swarm/work/YTBT/strategies/ytbt_variants.py::YTBT_VD_4H. ONLY
populate_entry_trend is replaced by hash-random entries (W2A/YTBT seed-42
convention). The exit stack is therefore identical to the candidate's by
construction: custom_stoploss ATR stop + custom_exit TP 3R + hard floor -99%.

W3VAL_VD4H_RS — random SHORT entries, p per bar (env W3_RAND_P, default 0.025).
W3VAL_VD4H_RD — random DIRECTION on a single disjoint hash stream:
                 short iff u < p, long iff u >= 1-p (never both on one bar).
"""
import os
import sys

import pandas as pd

sys.path.insert(0, "/home/roshan/Downloads/Algotrading/research/swarm/work/YTBT/strategies")
import ytbt_variants as _ytbt  # noqa: E402

_VD4H = _ytbt.YTBT_VD_4H


def _rand_u(dataframe, metadata, salt: str) -> pd.Series:
    key = (metadata["pair"] + "|" + salt + "|" + dataframe["date"].astype(str)).to_numpy()
    h = pd.util.hash_pandas_object(pd.Series(key), index=False).to_numpy()
    return (h % 100000) / 100000.0


class W3VAL_VD4H_RS(_VD4H):
    """Identical-exit random-SHORT baseline for YTBT_VD_4H.

    NOTE: the VD core leaves `enter_long`/`enter_tag` columns populated by
    populate_indicators; this override must ZERO them explicitly, otherwise
    freqtrade picks up the core's long signals (2 leaked longs observed in the
    2026-11-24 export; both excluded from all comparisons by the is_short
    filter, but the class is now pure)."""

    def populate_entry_trend(self, dataframe, metadata):
        p = float(os.environ.get("W3_RAND_P", "0.025"))
        u = _rand_u(dataframe, metadata, "RS")
        # zero BOTH core entry columns: the VD core sets enter_short too
        dataframe["enter_short"] = 0
        dataframe["enter_long"] = 0
        dataframe["enter_tag"] = ""
        dataframe.loc[(u < p) & (dataframe["volume"] > 0),
                      ["enter_short", "enter_tag"]] = (1, "w3_random_short")
        return dataframe


class W3VAL_VD4H_RD(_VD4H):
    """Identical-exit random-DIRECTION baseline (disjoint single hash stream)."""

    def populate_entry_trend(self, dataframe, metadata):
        p = float(os.environ.get("W3_RAND_P", "0.025"))
        u = _rand_u(dataframe, metadata, "RD")
        dataframe["enter_short"] = 0
        dataframe["enter_long"] = 0
        dataframe["enter_tag"] = ""
        dataframe.loc[(u < p) & (dataframe["volume"] > 0),
                      ["enter_short", "enter_tag"]] = (1, "w3_random_short")
        dataframe.loc[(u >= 1.0 - p) & (dataframe["volume"] > 0),
                      ["enter_long", "enter_tag"]] = (1, "w3_random_long")
        return dataframe
