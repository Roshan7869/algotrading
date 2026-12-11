"""SIMULATION ONLY. 30-day backtest sweep, fixed 300 USDT stake (no compounding).
usage: sweep.py <phase> <lev,lev,..> [Strat_L,Strat_L,..|all]
Appends one JSON line per run to results_<phase>.jsonl (skips already-done runs)."""
import json, os, subprocess, sys, glob, zipfile, time
import numpy as np

ROOT = "/home/roshan/Downloads/Algotrading"
HERE = ROOT + "/research/last30"
TR = "20261024-20261123"
PY = ROOT + "/.venv/bin/freqtrade"
phase, levs = sys.argv[1], [float(x) for x in sys.argv[2].split(",")]
sel = sys.argv[3] if len(sys.argv) > 3 else "all"
out = f"{HERE}/results_{phase}.jsonl"
done = set()
if os.path.exists(out):
    for l in open(out):
        r = json.loads(l); done.add((r["strategy"], r["lev"]))

sys.path.insert(0, HERE)
os.environ.setdefault("SWEEP_LEV", "1")
if sel == "all":
    import LevAll
    strats = [w[0] for w in LevAll.WRAPPED]
else:
    strats = sel.split(",")


def pf(x):
    g = x[x > 0].sum(); l = -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else 0.0)


for lev in levs:
    for s in strats:
        if (s, lev) in done:
            continue
        rd = f"{HERE}/runs/{phase}/{s}_lev{lev:g}"
        os.makedirs(rd, exist_ok=True)
        env = dict(os.environ, SWEEP_LEV=str(lev))
        t0 = time.time()
        cmd = [PY, "backtesting", "-c", f"{HERE}/config_last30.json", "--strategy-path", HERE + "/strat",
               "-s", s, "--timerange", TR, "--export", "trades", "--backtest-directory", rd,
               "--cache", "none"]
        p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
        rec = {"strategy": s, "lev": lev, "rc": p.returncode, "secs": round(time.time() - t0, 1)}
        zips = sorted(glob.glob(rd + "/*.zip"), key=os.path.getmtime)
        if p.returncode != 0 or not zips:
            rec["err"] = (p.stderr or p.stdout)[-400:]
        else:
            z = zipfile.ZipFile(zips[-1])
            js = [n for n in z.namelist() if n.endswith(".json") and "config" not in n and "_" in n]
            data = json.loads(z.read(js[0]))
            st = data["strategy"][s]
            tr = st["trades"]
            pr = np.array([t["profit_ratio"] for t in tr]) if tr else np.array([])
            ab = np.array([t["profit_abs"] for t in tr]) if tr else np.array([])
            per_pair = {}
            for pair in sorted({t["pair"] for t in tr}):
                q = np.array([t["profit_ratio"] for t in tr if t["pair"] == pair])
                per_pair[pair.split("/")[0]] = {"n": int(len(q)), "wins": int((q > 0).sum()),
                                                "pf": round(pf(q), 3), "pnl_usdt": round(float(sum(t["profit_abs"] for t in tr if t["pair"] == pair)), 2)}
            rec.update({
                "trades": int(len(pr)), "wins": int((pr > 0).sum()), "losses": int((pr < 0).sum()),
                "winrate": round(float((pr > 0).mean()), 4) if len(pr) else 0.0,
                "pf_trade": round(pf(pr), 4), "pf_usd": round(pf(ab), 4),
                "pnl_usdt": round(float(ab.sum()), 2), "pnl_pct": round(float(ab.sum()) / 10, 2),
                "exp_ratio": round(float(pr.mean()), 5) if len(pr) else 0.0,
                "max_dd_pct": round(100 * float(st.get("max_drawdown_account", 0) or 0), 2),
                "worst_trade_margin_pct": round(100 * float(pr.min()), 1) if len(pr) else 0.0,
                "n_loss_gt30pct_margin": int((pr < -0.30).sum()),
                "liquidations": int(sum(1 for t in tr if "liquidation" in str(t.get("exit_reason", "")))),
                "exit_reasons": {k: int(v) for k, v in zip(*np.unique([t["exit_reason"] for t in tr], return_counts=True))} if tr else {},
                "longs": int(sum(1 for t in tr if not t.get("is_short"))), "shorts": int(sum(1 for t in tr if t.get("is_short"))),
                "per_pair": per_pair,
                "trade_leverages": sorted({float(t.get("leverage", 1.0)) for t in tr}),
            })
        with open(out, "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(s, lev, rec.get("trades"), rec.get("pf_trade"), rec.get("pnl_pct"), rec.get("err", "")[-120:], flush=True)
print("SWEEP_DONE", phase)
