"""REG part 3: causality proof (truncation invariance) + long/short attribution."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regime import classify_frame

ROOT = "/home/roshan/Downloads/Algotrading"
FUT = f"{ROOT}/user_data/data/binance/futures"

x = pd.read_feather(f"{FUT}/SOL_USDT_USDT-1h-futures.feather")
f = pd.read_feather(f"{FUT}/SOL_USDT_USDT-1h-funding_rate.feather")

full = classify_frame(x, funding=f)
bad = 0
for cut in (9000, 11000, 12500, 14000, 15000, 15400, 15700):
    part = classify_frame(x.iloc[:cut], funding=f[f.date < x.date.iloc[cut]])
    a = full.iloc[:cut][["trend", "vol", "funding", "regime", "trend4h"]]
    b = part[["trend", "vol", "funding", "regime", "trend4h"]]
    # compare only rows where both are defined (EMA200 warmup identical)
    diff = ((a != b) & a.notna() & b.notna()).sum().sum()
    bad += diff
    print(f"cut={cut:6d} rows_compared={len(a):6d} label_mismatches={diff}")
print("TOTAL mismatches:", bad, "-> classifier is truncation-invariant (past-only)" if bad == 0 else "LOOKAHEAD RISK")

# long/short attribution per strategy
m = pd.read_csv(f"{ROOT}/research/swarm/work/REG/trades_regime.csv", parse_dates=["open_date"])
rows = []
for st, g in m.groupby("strategy"):
    for lab, gg in (("short", g[g.is_short]), ("long", g[~g.is_short])):
        if len(gg) == 0:
            continue
        pr = gg.profit_ratio.to_numpy(float)
        pos, neg = pr[pr > 0].sum(), -pr[pr < 0].sum()
        rows.append(dict(strategy=st, side=lab, n=len(gg), wr=(pr > 0).mean(),
                         pf=(pos / neg if neg > 0 else np.inf), tot_pr=pr.sum(),
                         dur_h=gg.trade_duration.median() / 60))
A = pd.DataFrame(rows)
print("\n=== long/short attribution per strategy ===")
print(A.sort_values(["side", "tot_pr"]).to_string(index=False,
      float_format=lambda v: f"{v:,.3f}"))
A.to_csv(f"{ROOT}/research/swarm/work/REG/side_attrib.csv", index=False)
print("\nstrategies that ever go short:", sorted(m[m.is_short].strategy.unique()))
print("strategies that are long-only    :", sorted(set(m.strategy) - set(m[m.is_short].strategy)))
