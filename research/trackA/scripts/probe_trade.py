"""Dump one suspicious trade with the raw closes in its window."""
import json
import sys

import pandas as pd

sys.path.insert(0, "/home/roshan/Downloads/Algotrading/research/trackA/scripts")
import analyse as an  # noqa: E402

d = json.load(open("/home/roshan/Downloads/Algotrading/research/trackA/results/runs/V1_atr_lev3/trades.json"))
hits = [t for t in d["trades"] if t["pair"] == "SOL/USDT:USDT" and abs(t["open_rate"] - 125.06) < 0.5]
print("hits:", len(hits))
for t in hits:
    print({k: t[k] for k in ("open_date", "close_date", "open_rate", "close_rate", "stop_loss_abs",
                             "initial_stop_loss_abs", "stop_loss_ratio", "exit_reason", "is_short",
                             "profit_ratio", "trade_duration", "leverage")})
    df = an.atr_series(t["pair"])
    A = an.atr_at(df, t["open_date"])
    win = df[(df["date"] >= pd.Timestamp(t["open_date"])) & (df["date"] <= pd.Timestamp(t["close_date"]))]
    print("my A:", A, "rows in window:", len(win))
    print(win[["date", "open", "high", "low", "close", "atr"]].head(30).to_string(index=False))
    print("A at entry candle (inclusive):",
          df.loc[df["date"] == pd.Timestamp(t["open_date"]), "atr"].to_list())
