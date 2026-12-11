"""SIMULATION ONLY — W2A sequential backtest runner.

usage: python w2a_run.py Strat1,Strat2,... [timerange]
Appends one JSON line per run to results.jsonl; skips runs already recorded
unless W2A_FORCE=1. Env W2A_RAND_P is forwarded (random baseline density).
"""
import glob
import json
import os
import subprocess
import sys
import time
import zipfile

import numpy as np

ROOT = "/home/roshan/Downloads/Algotrading"
HERE = ROOT + "/research/swarm/work/W2A"
PY = ROOT + "/.venv/bin/freqtrade"
TR = sys.argv[2] if len(sys.argv) > 2 else "20250201-20261023"
strats = [s for s in sys.argv[1].split(",") if s]
out = HERE + "/results.jsonl"

done = set()
if os.path.exists(out) and os.environ.get("W2A_FORCE") != "1":
    for line in open(out):
        r = json.loads(line)
        done.add((r["strategy"], r["timerange"]))


def pf(x):
    g = x[x > 0].sum()
    l = -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else 0.0)


for s in strats:
    if (s, TR) in done:
        print("skip", s, flush=True)
        continue
    rd = f"{HERE}/runs/{s}"
    os.makedirs(rd, exist_ok=True)
    for f in glob.glob(rd + "/*.zip"):
        os.remove(f)
    t0 = time.time()
    cmd = [PY, "backtesting", "-c", f"{HERE}/config_oos.json",
           "--strategy-path", HERE + "/strategies", "-s", s,
           "--timerange", TR, "--export", "trades",
           "--backtest-directory", rd, "--cache", "none"]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=3600)
    log = f"{HERE}/runs/{s}.log"
    open(log, "w").write((p.stdout or "") + "\n" + (p.stderr or ""))
    rec = {"strategy": s, "timerange": TR, "rc": p.returncode,
           "secs": round(time.time() - t0, 1), "cmd": " ".join(cmd)}
    zips = sorted(glob.glob(rd + "/*.zip"), key=os.path.getmtime)
    if p.returncode != 0 or not zips:
        rec["err"] = (p.stderr or p.stdout)[-600:]
    else:
        z = zipfile.ZipFile(zips[-1])
        js = [n for n in z.namelist() if n.endswith(".json") and "config" not in n]
        data = json.loads(z.read(js[0]))
        st = data["strategy"][s]
        tr = st["trades"]
        pr = np.array([t["profit_ratio"] for t in tr]) if tr else np.array([])
        ab = np.array([t["profit_abs"] for t in tr]) if tr else np.array([])
        per_pair = {}
        for pair in sorted({t["pair"] for t in tr}):
            q = np.array([t["profit_ratio"] for t in tr if t["pair"] == pair])
            per_pair[pair.split("/")[0]] = {
                "n": int(len(q)), "wins": int((q > 0).sum()), "pf": round(pf(q), 3),
                "pnl_usdt": round(float(sum(t["profit_abs"] for t in tr if t["pair"] == pair)), 2)}
        rec.update({
            "trades": int(len(pr)), "wins": int((pr > 0).sum()), "losses": int((pr < 0).sum()),
            "winrate": round(float((pr > 0).mean()), 4) if len(pr) else 0.0,
            "pf_trade": round(pf(pr), 4),
            "pnl_usdt": round(float(ab.sum()), 2),
            "pnl_pct": round(100 * float(ab.sum()) / 1000.0, 2),
            "exp_ratio": round(float(pr.mean()), 5) if len(pr) else 0.0,
            "max_dd_pct": round(100 * float(st.get("max_drawdown_account", 0) or 0), 2),
            "exit_reasons": ({k: int(v) for k, v in
                              zip(*np.unique([t["exit_reason"] for t in tr], return_counts=True))}
                             if tr else {}),
            "longs": int(sum(1 for t in tr if not t.get("is_short"))),
            "shorts": int(sum(1 for t in tr if t.get("is_short"))),
            "per_pair": per_pair,
            "trade_zip": zips[-1],
        })
    with open(out, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(s, rec.get("rc"), rec.get("secs"), rec.get("trades"), rec.get("pf_trade"),
          rec.get("pnl_pct"), rec.get("max_dd_pct"), rec.get("err", "")[-160:], flush=True)
print("W2A_RUN_DONE", flush=True)
