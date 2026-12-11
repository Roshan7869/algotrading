"""Print 6 stop_loss exits at 12x with entry/exit/stop/ATR so the floor vs ATR stop is unambiguous."""
import json
import sys

import numpy as np

sys.path.insert(0, "/home/roshan/Downloads/Algotrading/research/trackA/scripts")
import analyse as an  # noqa: E402

d = json.load(open("/home/roshan/Downloads/Algotrading/research/trackA/results/runs/V1_atr_lev12/trades.json"))
k = float(d["atr_k"])
lev = float(d["sweep_lev"])
out = []
for t in d["trades"]:
    if t["exit_reason"] != "stop_loss":
        continue
    A = an.atr_at(an.atr_series(t["pair"]), t["open_date"])
    floor_px = (t["open_rate"] * (1 + 0.30 / lev)) if t["is_short"] else (t["open_rate"] * (1 - 0.30 / lev))
    out.append(dict(
        pair=t["pair"][:3], short=t["is_short"], entry=t["open_rate"], exit=t["close_rate"],
        stop_abs=t["stop_loss_abs"], initial_stop=t["initial_stop_loss_abs"], atr=round(A, 5),
        k_atr_px=round(k * A, 5), floor_px=round(floor_px, 5),
        exit_minus_katr=round(abs(t["close_rate"] - (t["open_rate"] + (1 if t["is_short"] else -1) * k * A)), 5),
        exit_minus_floor=round(abs(t["close_rate"] - floor_px), 5),
        planned_lev_pct=round(100 * k * A / t["open_rate"] * lev, 1),
        realised_pct=round(100 * t["profit_ratio"], 1),
    ))
for r in out[:6] + out[200:203]:
    print(r)
print("n stop_loss exits:", len(out))
print("median planned leveraged stop cost %:", np.median([r["planned_lev_pct"] for r in out]))
print("median realised %:", np.median([r["realised_pct"] for r in out]))
print("share where |exit - k*ATR| < |exit - floor|:",
      np.mean([r["exit_minus_katr"] < r["exit_minus_floor"] for r in out]))
