"""Was the -0.30 floor the binding stop at 12x? Compare recorded stop distance with the ATR stop
and the floor distance (0.30/leverage in price terms)."""
import json
import sys

import numpy as np

sys.path.insert(0, "/home/roshan/Downloads/Algotrading/research/trackA/scripts")
import analyse as an  # noqa: E402

R = "/home/roshan/Downloads/Algotrading/research/trackA/results/runs"

for tag in ("V1_atr_lev6", "V1_atr_lev12", "V1_atr_lev24", "V2_nochase_lev12"):
    d = json.load(open(f"{R}/{tag}/trades.json"))
    trades = d["trades"]
    lev = float(d["sweep_lev"])
    k = float(d["atr_k"])
    floor_px = 0.30 / lev
    rows = []
    for t in trades:
        df = an.atr_series(t["pair"])
        A = an.atr_at(df, t["open_date"])
        if not np.isfinite(A) or A <= 0:
            continue
        atr_px = k * A / t["open_rate"]
        stop_px = abs(t["stop_loss_abs"] - t["open_rate"]) / t["open_rate"]
        rows.append(dict(atr_px=atr_px, stop_px=stop_px, floor_px=floor_px,
                         planned_gt_floor=atr_px > floor_px,
                         stop_eq_floor=abs(stop_px - floor_px) < 0.05 * floor_px,
                         reason=t["exit_reason"], profit=t["profit_ratio"]))
    import pandas as pd
    r = pd.DataFrame(rows)
    print(f"\n=== {tag} lev={lev:g} k={k} floor_px={floor_px:.4f} n={len(r)}")
    print(f"planned k*ATR/price > floor: {int(r.planned_gt_floor.sum())} "
          f"({100*r.planned_gt_floor.mean():.1f}%)")
    print(f"final stop distance == floor distance: {int(r.stop_eq_floor.sum())} "
          f"({100*r.stop_eq_floor.mean():.1f}%)")
    sub = r[r.planned_gt_floor]
    print(f"  of the planned>floor trades: stop_eq_floor={int(sub.stop_eq_floor.sum())}/{len(sub)}, "
          f"median stop_px={sub.stop_px.median():.4f}, median atr_px={sub.atr_px.median():.4f}")
    print("  exit reasons for planned>floor:", sub.reason.value_counts().to_dict())
    print(f"worst realised profit_ratio: {r.profit.min():.3f}; "
          f"trades with profit_ratio < -0.30: {int((r.profit < -0.30).sum())}")
    print("  stop exits with ratio < 1.8:", int(((r.reason.isin(['stop_loss','trailing_stop_loss'])) & (r.stop_px / r.atr_px < 0.8)).sum()))
