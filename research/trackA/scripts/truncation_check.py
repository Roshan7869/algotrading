"""Independent causality check (skill: references/lookahead-causal-fixes.md).

1. Truncation check: populate_indicators + entry + exit on df.iloc[:k+1] must equal the full-run
   values at row k for every column, for ~25 random k in the last 1500 bars.
2. Stop-causality check: the ATR read at entry and the "best close" used by custom_stoploss,
   evaluated with the dataframe truncated at the current bar, must equal the full-dataframe value.

Usage: python research/trackA/scripts/truncation_check.py
"""
import os
import sys
import random

import numpy as np
import pandas as pd

REPO = "/home/roshan/Downloads/Algotrading"
SDIR = os.path.join(REPO, "user_data/strategies/ssrn-2147012_stat_arb_hft")
sys.path.insert(0, SDIR)

PAIR = "SOL/USDT:USDT"
FILE = os.path.join(REPO, "user_data/data/binance/futures/SOL_USDT_USDT-1h-futures.feather")
OUT = os.path.join(REPO, "research/trackA", "truncation_check.txt")

_here = SDIR
from bos_frvp_lvn_vwap_vol_confirm_causal_atrstop import (  # noqa: E402
    BOS_FRVP_LVN_VWAP_VolConfirmCausalATR as ATR,
    BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase as NC,
)

CLASSES = [("ATR", ATR), ("NoChase", NC)]


def load(n_bars=2000):
    df = pd.read_feather(FILE)
    df["date"] = pd.to_datetime(df["date"], utc=True)
    df = df.sort_values("date").reset_index(drop=True)
    return df.iloc[-n_bars:].reset_index(drop=True)


def full_signals(strat, df):
    d = strat.populate_indicators(df.copy(), {"pair": PAIR})
    d = strat.populate_entry_trend(d, {"pair": PAIR})
    d = strat.populate_exit_trend(d, {"pair": PAIR})
    return d


class FakeDP:
    def __init__(self, df):
        self.df = df

    def get_analyzed_dataframe(self, pair, timeframe):
        return self.df, self.df["date"].iloc[-1]


CFG = {
    "stake_currency": "USDT",
    "trading_mode": "futures",
    "margin_mode": "isolated",
    "dry_run": True,
    "timeframe": "1h",
    "exchange": {"name": "binance", "key": "", "secret": ""},
}


def new(cls):
    return cls(CFG)


class StubTrade:
    def __init__(self, open_date, open_rate, is_short=False, leverage=3.0, tid=1):
        self.open_date_utc = open_date
        self.open_rate = open_rate
        self.is_short = is_short
        self.leverage = leverage
        self.id = tid


def main():
    df = load()
    lines = []
    rng = random.Random(20261123)
    ks = sorted(rng.sample(range(len(df) - 1500, len(df) - 2), 25))

    for name, cls in CLASSES:
        strat = new(cls)
        full = full_signals(strat, df)
        cols = [c for c in full.columns if c not in ("date",)]
        mism_total = 0
        for k in ks:
            part = full_signals(new(cls), df.iloc[: k + 1].copy())
            a, b = part.iloc[k], full.iloc[k]
            for c in cols:
                x, y = a[c], b[c]
                if isinstance(x, (float, np.floating)) or isinstance(y, (float, np.floating)):
                    if pd.isna(x) and pd.isna(y):
                        continue
                    bad = (pd.isna(x) != pd.isna(y)) or (
                        not pd.isna(x) and not pd.isna(y) and abs(float(x) - float(y)) > 1e-8 * max(1.0, abs(float(y)))
                    )
                else:
                    bad = x != y
                if bad:
                    mism_total += 1
                    lines.append(f"{name} k={k} col={c} truncated={x!r} full={y!r}")
        lines.append(f"{name}: bars_checked={len(ks)} mismatching_values={mism_total}")
        print(f"{name}: bars_checked={len(ks)} mismatching_values={mism_total}")

    # stop-causality check: fresh instances each k so the running-best state cannot leak between rows
    stop_lines = []
    for k in ks:
        trade = StubTrade(df["date"].iloc[k], float(df["close"].iloc[k]))
        s1 = new(ATR)
        s1.dp = FakeDP(df)
        atr_full = s1._atr_at_entry(PAIR, trade)
        best_full = s1._best_close(PAIR, trade, df["date"].iloc[k])
        s2 = new(ATR)
        s2.dp = FakeDP(df.iloc[: k + 1].copy())
        atr_tr = s2._atr_at_entry(PAIR, trade)
        best_tr = s2._best_close(PAIR, trade, df["date"].iloc[k])
        ok = (
            (pd.isna(atr_full) and pd.isna(atr_tr))
            or abs(atr_full - atr_tr) <= 1e-9
        ) and (
            (best_full is None and best_tr is None)
            or (best_full is not None and best_tr is not None and abs(best_full - best_tr) <= 1e-9)
        )
        if not ok:
            stop_lines.append(f"k={k} atr full={atr_full} trunc={atr_tr} best full={best_full} trunc={best_tr}")
    lines.append(f"stop_helpers: checks={len(ks)} mismatches={len(stop_lines)}")
    print(f"stop_helpers: checks={len(ks)} mismatches={len(stop_lines)}")
    lines.extend(stop_lines)

    with open(OUT, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
