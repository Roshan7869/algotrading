#!/usr/bin/env python3
"""W3-KRONOS: analyze causal forecast skill (sui_skill.jsonl).

Directional hit rate + Spearman rank correlation of predicted vs realized
4h/24h returns, Kronos vs naive momentum (mom4/mom24), with bootstrap CIs.
SIMULATION ONLY.
"""
import json
import sys

import numpy as np
from scipy import stats as st

PATH = sys.argv[1] if len(sys.argv) > 1 else \
    "/home/roshan/Downloads/Algotrading/research/swarm/work/W3/kronos/sui_skill.jsonl"

rows = [json.loads(l) for l in open(PATH)]
print(f"n = {len(rows)}  pair = {rows[0]['pair']}  "
      f"origins {rows[0]['origin']} -> {rows[-1]['origin']}")


def boot_ci(fn, x, y, n=10000, seed=7):
    rng = np.random.default_rng(seed)
    vals = np.empty(n)
    idx = np.arange(len(x))
    for k in range(n):
        s = rng.choice(idx, size=len(idx), replace=True)
        vals[k] = fn(x[s], y[s])
    return fn(x, y), np.percentile(vals, 2.5), np.percentile(vals, 97.5)


def hit(x, y):
    return np.mean(np.sign(x) == np.sign(y)) * 100


def spear(x, y):
    if np.std(x) == 0 or np.std(y) == 0:
        return np.nan
    return st.spearmanr(x, y).statistic


for hor in (4, 24):
    pred = np.array([r[f"pred{hor}"] for r in rows])
    real = np.array([r[f"real{hor}"] for r in rows])
    mom = np.array([r[f"mom{hor}"] for r in rows])
    print(f"\n== {hor}h horizon ==  realized |ret| mean "
          f"{np.mean(np.abs(real)):.4f}, sd {np.std(real):.4f}")
    h, lo, hi = boot_ci(hit, pred, real)
    print(f"  Kronos  hit%: {h:5.1f}  CI[{lo:.1f}, {hi:.1f}]")
    h, lo, hi = boot_ci(hit, mom, real)
    print(f"  mom{hor}   hit%: {h:5.1f}  CI[{lo:.1f}, {hi:.1f}]")
    s, lo, hi = boot_ci(spear, pred, real)
    print(f"  Kronos  spearman: {s:+.3f}  CI[{lo:+.3f}, {hi:+.3f}]")
    s, lo, hi = boot_ci(spear, mom, real)
    print(f"  mom{hor}   spearman: {s:+.3f}  CI[{lo:+.3f}, {hi:+.3f}]")
    # conditional: when gate would matter (past 24h up => would block shorts)
    up = mom > 0
    if up.sum() > 5:
        h = hit(pred[up], real[up])
        print(f"  Kronos hit% when mom24>0 (n={up.sum()}): {h:.1f}")
        h = hit(mom[up], real[up])
        print(f"  mom24 hit% when mom24>0: {h:.1f}")

# gate-relevant: correlation between pred24 and FUTURE 24h sign, plus the
# distribution of pred24 in the window where realized 14d bull leg was on
print("\n== gate switch test (April-May 2025 SUI bull leg) ==")
pred = np.array([r["pred24"] for r in rows])
real = np.array([r["real24"] for r in rows])
print(f"  pred24>0 share: {np.mean(pred > 0):.2f}   real24>0 share: {np.mean(real > 0):.2f}")
# If Kronos had gated shorts (block when pred24 > +1%): how often blocked, and
# what was the realized 24h return when blocked vs not?
blocked = pred > 0.01
print(f"  blocked share (pred24>+1%): {np.mean(blocked):.2f}")
print(f"  mean real24 when blocked: {np.mean(real[blocked]) if blocked.any() else float('nan'):+.4f}")
print(f"  mean real24 when not blocked: {np.mean(real[~blocked]):+.4f}")
