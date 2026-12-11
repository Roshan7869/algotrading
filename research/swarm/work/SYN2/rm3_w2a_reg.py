"""SYN2 re-measurement, part 3: W2A summary spot-checks + REG longs-by-cell + deduped longs variants.
SIMULATION ONLY. Read-only pandas over existing result files.
Run: nice -n 10 .venv/bin/python research/swarm/work/SYN2/rm3_w2a_reg.py
"""
import pandas as pd, numpy as np, json

ROOT = "/home/roshan/Downloads/Algotrading"
def pf(s):
    s = np.asarray(s, float); gp = s[s > 0].sum(); gl = -s[s <= 0].sum()
    return gp / gl if gl > 0 else np.inf

# ---- W2A results_summary.json: long/short + random + quarters ----
S = json.load(open(f"{ROOT}/research/swarm/work/W2A/results_summary.json"))
print("summary keys:", list(S.keys()))
ls = S.get("long_short")
if isinstance(ls, dict):
    for k, v in ls.items():
        if isinstance(v, dict):
            print(f"  {k}: " + json.dumps({kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk in ('n','wins','winrate','mean','mean_lo','mean_hi','pf','pf_lo','pf_hi','ret')}))
rnd = S.get("random")
if isinstance(rnd, dict):
    print("  random books:")
    for k, v in rnd.items():
        if isinstance(v, dict):
            print(f"    {k}: " + json.dumps({kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk in ('n','mean','pf','ret','dd','valid')}))

# ---- REG longs by composite cell (W2G-F13 / REG-F1) ----
print("\n[REG longs by composite regime cell, rank phase]")
rg = pd.read_csv(f"{ROOT}/research/swarm/work/REG/trades_regime.csv", parse_dates=["open_date"])
lgs = rg[(rg.phase == "rank") & (~rg.is_short)]
d_lgs = lgs.drop_duplicates(subset=["pair", "open_date", "is_short"], keep="first")
neg = 0; tot = 0; cells = []
for cell, g in d_lgs.groupby("regime"):
    tot += 1
    isneg = g.profit_ratio.mean() < 0
    neg += isneg
    cells.append((cell, len(g), round(g.profit_ratio.mean(), 4), round(pf(g.profit_ratio), 2)))
for c in sorted(cells, key=lambda x: -x[1]):
    print(f"  {c[0]:34s} n={c[1]:3d} mean={c[2]:+.3f} PF={c[3]}")
print(f"  negative-mean cells: {neg}/{tot}")

# ---- deduped longs PF, keeper variants (W2G-F13) ----
t = pd.read_csv(f"{ROOT}/research/swarm/data/trades.csv", parse_dates=["open_date", "close_date"])
KEY = ["pair", "open_date", "is_short"]
rl = t[(t.phase == "rank") & (~t.is_short)]
fo = rl.drop_duplicates(subset=KEY, keep="first")
ma = rl.groupby(KEY, as_index=False)["profit_ratio"].mean()
print(f"\n[longs] raw n={len(rl)} PF={pf(rl.profit_ratio):.2f}")
print(f"  file-order dedup n={len(fo)} wins={int(fo.win.sum())} PF={pf(fo.profit_ratio):.3f} mean={fo.profit_ratio.mean():+.4f}")
print(f"  mean-agg      dedup n={len(ma)} PF={pf(ma.profit_ratio):.3f} mean={ma.profit_ratio.mean():+.4f}")

# ---- M2 counterfactual cross-check: wave-1 'PF 0.03' vs re-measured ----
print("\n[M2/QA3-F2 counterfactual re-quote] probe PF 0.479 (re-measured), SYNTHESIS_W1 said 0.03 -> struck")

# ---- W2G-F17: REG trend_down share ----
print("\n[REG 30d census] trend_down share from REG.md: 54.5% -> flat-if-gated ~45.5%")

# ---- F7 numbers already in RSK.md; quote check ----
print("[RSK rec #1] 'Default 1x. Hard ceiling 6x.'; V3 1x; SL4-class 3x; SUI <=3x -> G1 rewrite per W2G-F7")
