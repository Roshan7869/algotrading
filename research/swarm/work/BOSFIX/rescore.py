"""BOSFIX before/after re-score driver. SIMULATION ONLY.

For each wave-1 rank-phase BOS/FRVP class: backtest ORIGINAL (from
work/BOSFIX/orig/) and PATCHED (live user_data/strategies) on the SAME window,
config, stake and fees as wave-1:
    freqtrade backtesting -c research/last30/config_last30.json
        --strategy-path research/swarm/work/BOSFIX/rescore
        -s <BOSFIX_ORIG|NEW>_<Class>_L --timerange 20261024-20261123
        SWEEP_LEV=1, stake 300, fee 0.0005 (from config)
Every freqtrade call is wrapped: flock <scratch>/freqtrade.lock nice -n 10 ...

Metrics per run (deduped by (pair, open_date, is_short) before any pooling):
  trades, wins, win%, PF (profit_ratio-based), total profit_abs on 1000 wallet,
  maxDD% (freqtrade max_drawdown_account).
Appends JSONL to work/BOSFIX/rescore_results.jsonl; resumable by (strategy, lev).
"""
import json
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

A = Path("/home/roshan/Downloads/Algotrading")
FT = str(A / ".venv/bin/freqtrade")
LOCK = "/home/roshan/.hermes/cache/scratch/freqtrade.lock"
CFG = "research/last30/config_last30.json"
SP = "research/swarm/work/BOSFIX/rescore"
TR = "20261024-20261123"
OUT = A / "research/swarm/work/BOSFIX/rescore_results.jsonl"
RD = A / "research/swarm/work/BOSFIX/rescore_runs"

CLASSES = [
    "BOS_V1_ShortTop9",
    "BOS_V2_Short_SL4",
    "BOS_V2_Short_SL6",
    "BOS_V2_Short_SL8",
    "BOS_V3_LateTrailMerge",
    "BOS_V4_4H_Validation",
    "BOS_V5_Hyperopt",
    "BOS_FRVP_LVN_VWAP_Short_VolConfirm",
    "BOS_FRVP_LVN_VWAP_VolConfirm",
    "BOS_FRVP_LVN_VWAP_CVD",
    "BOS_FRVP_LVN_VWAP_VolConfirmCausal",
    "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR",
    "BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase",
    "BOS_FRVP_LVN_VWAP_VolConfirmCausalLev",
    "BOS_V1_ShortTop9_VolConfirm",
    "BOS_V5_Hyperopt_VolConfirm",
]

OUT.parent.mkdir(parents=True, exist_ok=True)
RD.mkdir(parents=True, exist_ok=True)

done = set()
if OUT.exists():
    for line in OUT.read_text().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("rc") == 0:
            done.add(rec["strategy"])
        # rows with rc != 0 (e.g. loader errors) are retried, not skipped;

import numpy as np

def pf(x):
    g = x[x > 0].sum()
    l = -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else 0.0)

def dedupe(trades):
    seen = {}
    for t in trades:
        key = (t["pair"], t["open_date"], bool(t.get("is_short")))
        seen.setdefault(key, t)
    return list(seen.values())

jobs = []
for c in CLASSES:
    for tag in ("ORIG", "NEW"):
        s = f"BOSFIX_{tag}_{c}_L"
        if s not in done:
            jobs.append((s, c, tag))
print(f"rescore: {len(done)} done, {len(jobs)} to run", flush=True)

for s, c, tag in jobs:
    rd = RD / s
    rd.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, SWEEP_LEV="1")
    cmd = [
        "flock", LOCK, "nice", "-n", "10", FT, "backtesting",
        "-c", CFG, "--strategy-path", str(A / SP), "-s", s,
        "--timerange", TR, "--export", "trades",
        "--backtest-directory", str(rd), "--cache", "none",
    ]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=str(A), env=env, capture_output=True, text=True, timeout=1800)
    secs = round(time.time() - t0, 1)
    (rd / "run.log").write_text(p.stdout + "\n=== STDERR ===\n" + p.stderr)
    rec = {"strategy": s, "class": c, "variant": tag, "rc": p.returncode, "secs": secs}
    zips = sorted(rd.glob("*.zip"), key=lambda q: q.stat().st_mtime)
    if p.returncode != 0 or not zips:
        rec["err"] = (p.stderr or p.stdout)[-400:]
        print(f"RESCORE {s}: rc={p.returncode} FAILED {rec['err'][-150:]}", flush=True)
    else:
        z = zipfile.ZipFile(zips[-1])
        js = [n for n in z.namelist() if n.endswith(".json") and "config" not in n and "_" in n]
        data = json.loads(z.read(js[0]))
        st = data["strategy"][s]
        trades = dedupe(st["trades"])
        pr = np.array([t["profit_ratio"] for t in trades]) if trades else np.array([])
        ab = np.array([t["profit_abs"] for t in trades]) if trades else np.array([])
        rec.update({
            "trades": int(len(pr)),
            "wins": int((pr > 0).sum()),
            "losses": int((pr < 0).sum()),
            "win_pct": round(float((pr > 0).mean() * 100), 1) if len(pr) else 0.0,
            "pf": round(pf(pr), 4) if len(pr) else None,
            "profit_abs": round(float(ab.sum()), 2) if len(ab) else 0.0,
            "profit_pct_of_wallet": round(float(ab.sum()) / 10, 2) if len(ab) else 0.0,
            "max_dd_pct": round(100 * float(st.get("max_drawdown_account", 0) or 0), 2),
            "trade_leverages": sorted({float(t.get("leverage", 1.0)) for t in trades}),
            "zip": str(zips[-1]),
        })
        print(f"RESCORE {s}: rc=0 n={rec['trades']} PF={rec['pf']} "
              f"win%={rec['win_pct']} pnl={rec['profit_pct_of_wallet']}% "
              f"dd={rec['max_dd_pct']}% {secs}s", flush=True)
    with open(OUT, "a") as fh:
        fh.write(json.dumps(rec) + "\n")

print("RESCORE_DONE", flush=True)
