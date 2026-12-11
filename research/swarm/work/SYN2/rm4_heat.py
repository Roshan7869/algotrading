"""SYN2 re-measurement, part 4: RSK-F5 29.6% all-three-pairs-short share; W2A rule_signal_level spot-check.
SIMULATION ONLY. Read-only pandas over existing result files.
Run: nice -n 10 .venv/bin/python research/swarm/work/SYN2/rm4_heat.py
"""
import pandas as pd, numpy as np, json

ROOT = "/home/roshan/Downloads/Algotrading"
t = pd.read_csv(f"{ROOT}/research/swarm/data/trades.csv", parse_dates=["open_date", "close_date"])
rank = t[t.phase == "rank"]
sh = rank[rank.is_short].copy()
print(f"rank shorts rows={len(sh)}")

W0 = sh.open_date.min().floor("h"); W1 = sh.close_date.max().ceil("h")
hours = pd.date_range(W0, W1, freq="h")
cover = {}
for p, g in sh.groupby("sym"):
    m = np.zeros(len(hours), bool)
    pos = {ts: i for i, ts in enumerate(hours)}
    for _, r in g.iterrows():
        i0 = hours.searchsorted(r.open_date.floor("h"))
        i1 = hours.searchsorted(r.close_date.ceil("h"))
        m[i0:i1] = True
    cover[p] = m
all3 = cover["SOL"] & cover["SUI"] & cover["XRP"]
any_ = cover["SOL"] | cover["SUI"] | cover["XRP"]
print(f"window {W0} .. {W1} = {len(hours)} h")
print(f"all three pairs short simultaneously: {all3.sum()} h = {100*all3.mean():.1f}% of window")
print(f"some pair short: {any_.sum()} h = {100*any_.mean():.1f}%")
for k in ["SOL", "SUI", "XRP"]:
    print(f"  {k} short: {cover[k].sum()} h = {100*cover[k].mean():.1f}%")

# concurrent different-pair shorts >= 2 (the proposed G2 cap)
two_plus = (cover["SOL"].astype(int) + cover["SUI"].astype(int) + cover["XRP"].astype(int)) >= 2
print(f"hours with >=2 pairs short: {two_plus.sum()} = {100*two_plus.mean():.1f}%")

# ---- W2A rule_signal_level spot-check (F1/F6/F7/F8 blocked-event numbers) ----
S = json.load(open(f"{ROOT}/research/swarm/work/W2A/results_summary.json"))
rsl = S["rule_signal_level"]
def show(run, rule=None):
    if run not in rsl: print(f"{run} not in rule_signal_level"); return
    d = rsl[run]
    for k, v in d.items():
        if isinstance(v, dict):
            print(f"  {run} {k}: " + json.dumps({kk: (round(vv,4) if isinstance(vv,float) else vv) for kk, vv in v.items() if kk in ('n','mean','pf','kept_n','kept_mean','blocked_n','blocked_mean','kept_pf','blocked_pf')}))
        else:
            print(f"  {run} {k}: {str(v)[:120]}")
for run in list(rsl)[:40]:
    pass
print("\n[rule_signal_level runs available]")
print(list(rsl.keys()))
for run in list(rsl.keys()):
    show(run)
