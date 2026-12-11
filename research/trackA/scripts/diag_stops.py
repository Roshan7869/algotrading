"""Diagnose the realised stop-distance distribution for one run (V1 3x by default)."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/roshan/Downloads/Algotrading/research/trackA/scripts")
from analyse import atr_series, atr_at, best_close  # noqa: E402

REPO = "/home/roshan/Downloads/Algotrading"
tag = sys.argv[1] if len(sys.argv) > 1 else "V1_atr_lev3"
d = json.load(open(os.path.join(REPO, "research/trackA/results/runs", tag, "trades.json")))
trades = d["trades"]
k = float(d["atr_k"])

rows = []
for t in trades:
    if t["exit_reason"] not in ("stop_loss", "trailing_stop_loss"):
        continue
    df = atr_series(t["pair"])
    A = atr_at(df, t["open_date"])
    bc = best_close(df, t["open_date"], t["close_date"], t["is_short"])
    move = (t["open_rate"] - bc) if t["is_short"] else (bc - t["open_rate"])
    armed = move >= 1.5 * A
    anchor = bc if armed else t["open_rate"]
    dist = (anchor - t["close_rate"]) if not t["is_short"] else (t["close_rate"] - anchor)
    # gap test: did the exit candle open beyond the stop?
    rows.append({
        "pair": t["pair"], "short": t["is_short"], "reason": t["exit_reason"],
        "armed": armed, "ratio": abs(dist) / A, "move_atr": move / A,
        "stop_abs": t["stop_loss_abs"], "open": t["open_rate"], "exit": t["close_rate"],
        "initial_stop": t["initial_stop_loss_abs"],
        "stop_ratio_at_exit": t["stop_loss_ratio"],
    })
r = pd.DataFrame(rows)
print(tag, "stop exits:", len(r))
print(r.groupby(["reason", "armed"]).agg(n=("ratio", "size"), med=("ratio", "median"),
                                         mean=("ratio", "mean"), p10=("ratio", lambda s: np.percentile(s, 10)),
                                         p90=("ratio", lambda s: np.percentile(s, 90))).to_string())
print("\nn within 2% of k:", int(((r.ratio - k).abs() <= 0.02 * k).sum()), "/", len(r))
print("\nworst 8 ratios:")
print(r.sort_values("ratio", ascending=False).head(8).to_string(index=False))
print("\nlowest 8 ratios (non-armed stop_loss):")
print(r[(~r.armed) & (r.reason == "stop_loss")].sort_values("ratio").head(8).to_string(index=False))
print("\narmed but stop_loss, 8 rows:")
print(r[(r.armed) & (r.reason == "stop_loss")].head(8).to_string(index=False))
print("\nstop_ratio_at_exit distribution (leveraged, as freqtrade reported):")
print(r["stop_ratio_at_exit"].describe().to_string())
