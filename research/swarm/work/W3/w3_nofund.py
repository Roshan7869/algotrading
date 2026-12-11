"""SIMULATION ONLY — W3 funding-coverage A/B: same candles/strategy/window,
funding feathers hidden (config futures_funding_rate: 0 fallback) vs present.

Isolates what W2A's funding gap (funding only from 2026-04-07) did to the
OOS numbers. Runs BOS_V1_ShortTop9_L + W3_RandomShort on 20250201-20261023
against work/DATA/binance_nofund (no funding files -> rate 0) and compares
with the DOWN runs on work/DATA/binance (real funding, full coverage).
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
HERE = ROOT + "/research/swarm/work/W3"
FT = ROOT + "/.venv/bin/freqtrade"
LOCK = "/home/roshan/.hermes/cache/scratch/freqtrade.lock"
CFG = HERE + "/data/config_oos.json"
DATADIR = ROOT + "/research/swarm/work/DATA/binance_nofund"
SP = HERE + "/data/strategies"
TR = "20250201-20261023"
out = HERE + "/w3_nofund_results.jsonl"

import os as _os
STRATS = _os.environ.get("W3_NOFUND_STRATS", "BOS_V1_ShortTop9_L,W3_RandomShort").split(",")
for s in STRATS:
    rd = f"{HERE}/runs/NOFUND_{s}"
    os.makedirs(rd, exist_ok=True)
    for f in glob.glob(rd + "/*.zip"):
        os.remove(f)
    t0 = time.time()
    cmd = ["flock", LOCK, "nice", "-n", "10", FT, "backtesting",
           "-c", CFG, "-d", DATADIR, "--strategy-path", SP, "-s", s,
           "--timerange", TR, "--export", "trades",
           "--backtest-directory", rd, "--cache", "none"]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=3600)
    open(f"{HERE}/runs/NOFUND_{s}.log", "w").write((p.stdout or "") + "\n" + (p.stderr or ""))
    rec = {"runid": "NOFUND", "strategy": s, "timerange": TR,
           "rc": p.returncode, "secs": round(time.time() - t0, 1),
           "cmd": " ".join(cmd[3:]).replace(CFG, "W3/data/config_oos.json")
                 .replace(DATADIR, "work/DATA/binance_nofund")}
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
        rec.update({
            "trades": int(len(pr)), "wins": int((pr > 0).sum()),
            "pnl_usdt": round(float(ab.sum()), 2),
            "pnl_pct": round(100 * float(ab.sum()) / 1000.0, 2),
            "exp_ratio": round(float(pr.mean()), 5) if len(pr) else 0.0,
            "funding_usdt": round(float(sum(t.get("funding_fees", 0) for t in trd)), 2),
            "trade_zip": zips[-1],
        })
    with open(out, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(s, rec.get("rc"), rec.get("secs"), "trades:", rec.get("trades"),
          "pnl%:", rec.get("pnl_pct"), "fundingU:", rec.get("funding_usdt"),
          rec.get("err", "")[-200:], flush=True)
print("W3_NOFUND_DONE", flush=True)
