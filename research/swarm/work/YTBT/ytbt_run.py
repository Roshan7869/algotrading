"""SIMULATION ONLY — YTBT sequential backtest runner (W2A convention).

usage: python ytbt_run.py Strat1,Strat2,... [timerange]
Appends one JSON line per run to results.jsonl; skips recorded (strategy,
timerange) pairs unless YTBT_FORCE=1. Every freqtrade call is wrapped in
flock + nice. Exports trades to runs/<Strat>/ for the analyzer.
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
HERE = ROOT + "/research/swarm/work/YTBT"
FT = ROOT + "/.venv/bin/freqtrade"
LOCK = "/home/roshan/.hermes/cache/scratch/freqtrade.lock"
CFG = ROOT + "/research/swarm/work/W2A/config_oos.json"
TR = sys.argv[2] if len(sys.argv) > 2 else "20250201-20261023"
strats = [s for s in sys.argv[1].split(",") if s]
out = HERE + "/results.jsonl"

done = set()
if os.path.exists(out) and os.environ.get("YTBT_FORCE") != "1":
    for line in open(out):
        try:
            r = json.loads(line)
            done.add((r["strategy"], r["timerange"]))
        except Exception:
            pass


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
    cmd = ["flock", LOCK, "nice", "-n", "10", FT, "backtesting",
           "-c", CFG, "--strategy-path", HERE + "/strategies", "-s", s,
           "--timerange", TR, "--export", "trades",
           "--backtest-directory", rd, "--cache", "none"]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=3600)
    open(f"{HERE}/runs/{s}.log", "w").write((p.stdout or "") + "\n" + (p.stderr or ""))
    rec = {"strategy": s, "timerange": TR, "rc": p.returncode,
           "secs": round(time.time() - t0, 1), "cmd": " ".join(cmd[3:])}
    zips = sorted(glob.glob(rd + "/*.zip"), key=os.path.getmtime)
    if p.returncode != 0 or not zips:
        rec["err"] = (p.stderr or p.stdout)[-600:]
    else:
        z = zipfile.ZipFile(zips[-1])
        js = [n for n in z.namelist() if n.endswith(".json") and "config" not in n]
        data = json.loads(z.read(js[0]))
        st = data["strategy"][s]
        trd = st["trades"]
        pr = np.array([t["profit_ratio"] for t in trd]) if trd else np.array([])
        ab = np.array([t["profit_abs"] for t in trd]) if trd else np.array([])
        per_pair = {}
        for pair in sorted({t["pair"] for t in trd}):
            q = np.array([t["profit_ratio"] for t in trd if t["pair"] == pair])
            per_pair[pair.split("/")[0]] = {
                "n": int(len(q)), "wins": int((q > 0).sum()),
                "pf": round(pf(q), 3) if len(q) else None,
                "pnl_usdt": round(float(sum(t["profit_abs"] for t in trd
                                             if t["pair"] == pair)), 2)}
        rec.update({
            "trades": int(len(pr)),
            "wins": int((pr > 0).sum()), "losses": int((pr < 0).sum()),
            "winrate": round(float((pr > 0).mean()), 4) if len(pr) else 0.0,
            "pf_trade": (round(pf(pr), 4) if np.isfinite(pf(pr)) else None) if len(pr) else None,
            "pnl_usdt": round(float(ab.sum()), 2),
            "pnl_pct": round(100 * float(ab.sum()) / 1000.0, 2),
            "exp_ratio": round(float(pr.mean()), 5) if len(pr) else 0.0,
            "max_dd_pct": round(100 * float(st.get("max_drawdown_account", 0) or 0), 2),
            "exit_reasons": ({k: int(v) for k, v in zip(
                *np.unique([t["exit_reason"] for t in trd], return_counts=True))}
                if trd else {}),
            "longs": int(sum(1 for t in trd if not t.get("is_short"))),
            "shorts": int(sum(1 for t in trd if t.get("is_short"))),
            "funding_usdt": round(float(sum(t.get("funding_fees", 0) for t in trd)), 2),
            "per_pair": per_pair,
            "trade_zip": zips[-1],
        })
    with open(out, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(s, rec.get("rc"), rec.get("secs"), "trades:", rec.get("trades"),
          "pf:", rec.get("pf_trade"), "pnl%:", rec.get("pnl_pct"),
          "dd%:", rec.get("max_dd_pct"), rec.get("err", "")[-160:], flush=True)
print("YTBT_RUN_DONE", flush=True)
