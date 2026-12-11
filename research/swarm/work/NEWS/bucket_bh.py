#!/usr/bin/env python3
"""NEWS — 24h-momentum bucket tests behind finding F5, with Benjamini-Hochberg correction.
SIMULATION ONLY. Read-only. Writes bh_momentum.txt next to this file.

Run: .venv/bin/python research/swarm/work/NEWS/bucket_bh.py
"""
from __future__ import annotations

import os

import pandas as pd
from scipy import stats

ROOT = "/home/roshan/Downloads/Algotrading"
TRADES = os.path.join(ROOT, "research/swarm/data/trades.csv")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bh_momentum.txt")
BINS = [-100, -8, -4, -1, 1, 4, 100]

rows = []
t = pd.read_csv(TRADES)
r = t[t.phase == "rank"].copy()
for side, g in (("long", r[~r.is_short]), ("short", r[r.is_short])):
    base = float(g.win.mean())
    for bucket, gg in g.groupby(pd.cut(g.ret_24h_pct, BINS), observed=True):
        if len(gg) < 10:
            continue
        k, n = int(gg.win.sum()), int(len(gg))
        rows.append({"side": side, "bucket": str(bucket), "n": n,
                     "winrate": round(k / n, 3), "base": round(base, 3),
                     "p": stats.binomtest(k, n, base).pvalue,
                     "mean_profit_pct": round(float(gg.profit_ratio.mean()) * 100, 2)})

rows.sort(key=lambda x: x["p"])
m = len(rows)
for i, row in enumerate(rows):
    row["q_bh"] = min(1.0, row["p"] * m / (i + 1))

lines = [f"rank-phase 24h-momentum buckets, {m} tests, Benjamini-Hochberg across all tests",
         f"{'side':5} {'bucket':12} {'n':>4} {'win':>6} {'base':>6} {'p':>9} {'q_bh':>7} {'mean%':>7}"]
for row in rows:
    lines.append(f"{row['side']:5} {row['bucket']:12} {row['n']:>4} {row['winrate']:>6.3f} "
                 f"{row['base']:>6.3f} {row['p']:>9.5f} {row['q_bh']:>7.4f} {row['mean_profit_pct']:>7.2f}")
txt = "\n".join(lines) + "\n"
open(OUT, "w", encoding="utf-8").write(txt)
print(txt)
