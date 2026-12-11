"""Leverage-invariance spreads over the pre-registered grid {3,6,12} from invariance.csv.

Two definitions are written for each metric:
  max_dev_from_median_pct : max over L of |X_L - median(X)| / median(X)   (design doc s.4 gate 2)
  range_over_median_pct   : (max X - min X) / median(X)                   (brief A6 wording)
"""
import os

import pandas as pd

REPO = "/home/roshan/Downloads/Algotrading"
src = os.path.join(REPO, "research/trackA/invariance.csv")
dst = os.path.join(REPO, "research/trackA/invariance_spread.csv")

d = pd.read_csv(src)
d = d[d["lev"].isin([3, 6, 12])]
rows = []
for var, g in d.groupby("variant"):
    g = g.sort_values("lev")
    rec = {"variant": var, "levels": ",".join(f"{x:g}" for x in g["lev"])}
    for col in ("pf", "trades", "win_rate"):
        s = g[col].astype(float)
        med = s.median()
        rec[f"{col}_median"] = round(med, 4)
        rec[f"{col}_max_dev_from_median_pct"] = round(100 * (s - med).abs().max() / med, 2)
        rec[f"{col}_range_over_median_pct"] = round(100 * (s.max() - s.min()) / med, 2)
    rec["source"] = "research/trackA/invariance.csv"
    rows.append(rec)

out = pd.DataFrame(rows)
out.to_csv(dst, index=False)
print(out.to_string(index=False))
print("wrote", dst)
