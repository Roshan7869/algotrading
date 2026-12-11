"""Combine BOTH BH families into the full 20-test multiple-testing set the
task specifies: BH at q=0.10 across all strategy x variant tests vs random."""
import json

import numpy as np

HERE = "/home/roshan/Downloads/Algotrading/research/swarm/work/YTBT"
d = json.load(open(HERE + "/results_summary.json"))

tests = d["tests"] + d["tests_shortonly"]


def bh(pvals):
    p = np.asarray(pvals, float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order]
    q = ranked * n / (np.arange(n) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(q, 1.0)
    return out


qs = bh([t["p"] for t in tests])
print(f"combined family: n={len(tests)} tests (10 all + 10 short-only)")
for t, q in zip(tests, qs):
    sig = "SURVIVES BH q<0.10" if q < 0.10 else ""
    print(f"{t['strategy']:26s} diff={t['mean_diff']:+7.3f}% "
          f"CI[{t['diff_ci'][0]:+.3f},{t['diff_ci'][1]:+.3f}] "
          f"p={t['p']:.4f} q={q:.4f} {sig}")
n_sig = int((qs < 0.10).sum())
print(f"\nsurvivors at q<0.10: {n_sig} / {len(tests)}")
