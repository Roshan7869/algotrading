"""Probe one stop exit end to end: strategy ATR vs recomputed ATR vs recorded stop."""
import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/roshan/Downloads/Algotrading/research/trackA/scripts")
import analyse as an  # noqa: E402

d = json.load(open("/home/roshan/Downloads/Algotrading/research/trackA/results/runs/V1_atr_lev3/trades.json"))
trades = d["trades"]

# same ATR the strategy sees: rolling(14).mean of TR
rows = []
for t in trades:
    if t["exit_reason"] not in ("stop_loss", "trailing_stop_loss"):
        continue
    if t["pair"] != "SOL/USDT:USDT":
        continue
    df = an.atr_series(t["pair"])
    A = an.atr_at(df, t["open_date"])
    win = df[(df["date"] >= pd.Timestamp(t["open_date"])) & (df["date"] < pd.Timestamp(t["close_date"]))]
    lo, hi = win["low"].min(), win["high"].max()
    cmin, cmax = win["close"].min(), win["close"].max()
    entry = t["open_rate"]
    implied_A = abs(t["stop_loss_abs"] - entry) / 2.0 if t["exit_reason"] == "stop_loss" else np.nan
    rows.append(dict(short=t["is_short"], entry=entry, exit=t["close_rate"], stop=t["stop_loss_abs"],
                     A=A, implied_A=implied_A, win_low=lo, win_high=hi, cmin=cmin, cmax=cmax,
                     arm_move_s=(entry - cmin) / A, arm_move_l=(cmax - entry) / A,
                     dist_from_cmin=(t["close_rate"] - cmin) / A, dist_from_cmax=(cmax - t["close_rate"]) / A,
                     reason=t["exit_reason"], open=pd.Timestamp(t["open_date"]), close=pd.Timestamp(t["close_date"])))

df = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(df.head(12).to_string(index=False))
print("\nn rows", len(df))
print("implied_A vs A ratio:", (df.implied_A / df.A).describe().to_string())
