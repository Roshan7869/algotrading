#!/usr/bin/env python3
"""W3-KRONOS: replay VectorOmni_Kronos_v2 signals in pandas on the rank window.

Confirms (or refutes) QA3's '0 entries' for the 30-day SOL/XRP/SUI futures
window. Pure pandas/talib, no freqtrade backtest.
SIMULATION ONLY.
"""
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/home/roshan/Downloads/Algotrading")
sys.path.insert(0, "/home/roshan/Downloads/Algotrading/user_data/strategies")

import pandas as pd  # noqa: E402
from freqtrade.configuration import Configuration  # noqa: E402
from freqtrade.data.dataprovider import DataProvider  # noqa: E402
from VectorOmni_Kronos_v2 import VectorOmni_Kronos_v2  # noqa: E402

PAIRS = ["SOL/USDT:USDT", "XRP/USDT:USDT", "SUI/USDT:USDT"]
START = datetime(2026, 10, 23, tzinfo=timezone.utc)
END = datetime(2026, 11, 23, tzinfo=timezone.utc)


def main():
    s = VectorOmni_Kronos_v2({})
    # parameters at defaults (freqtrade uses .value on defaults outside hyperopt)
    for pair in PAIRS:
        sym = pair.split(":")[0].replace("/", "_")
        df = pd.read_feather(
            f"/home/roshan/Downloads/Algotrading/user_data/data/binance/futures/"
            f"{sym}_USDT-1h-futures.feather")
        df = df[(df["date"] >= pd.Timestamp("2026-10-01", tz="UTC"))
                & (df["date"] <= pd.Timestamp("2026-11-23", tz="UTC"))].reset_index(drop=True)
        df = s.populate_indicators(df, {"pair": pair})
        df = s.populate_entry_trend(df, {"pair": pair})
        df = s.populate_exit_trend(df, {"pair": pair})
        win = df[(df["date"] >= pd.Timestamp(START)) & (df["date"] <= pd.Timestamp(END))]
        el = int((win["enter_long"] == 1).sum()) if "enter_long" in win else -1
        xl = int((win["exit_long"] == 1).sum()) if "exit_long" in win else -1
        es = int((win["enter_short"] == 1).sum()) if "enter_short" in win else -1
        cofire = int(((win.get("enter_long", 0) == 1) & (win.get("exit_long", 0) == 1)).sum()) \
            if "enter_long" in win else -1
        # long_score value distribution in window (what would min_confluence=3 need)
        print(f"{sym}: bars={len(win)} enter_long={el} exit_long={xl} "
              f"enter_short={es} cofire={cofire}")


if __name__ == "__main__":
    main()
