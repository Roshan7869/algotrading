#!/usr/bin/env python3
# W3 probe 6: slippage stress replay (the viability number), funding actually paid,
# sleeve Sharpe at each stress level. SIMULATION ONLY — read-only pandas.
import pandas as pd, numpy as np, json, zipfile, glob

BASE = "/home/roshan/Downloads/Algotrading"
OUT = {}

def load_trades(run):
    z = glob.glob(f"{BASE}/research/swarm/work/W2A/runs/{run}/*.zip")[0]
    zf = zipfile.ZipFile(z)
    name = [n for n in zf.namelist() if n.endswith(".json") and "config" not in n][0]
    data = json.loads(zf.read(name))
    strat = list(data["strategy"].keys())[0]
    tr = pd.DataFrame(data["strategy"][strat]["trades"])
    tr["open_date"] = pd.to_datetime(tr["open_date"], utc=True)
    return tr[tr["is_short"]].drop_duplicates(subset=["pair", "open_date"]).reset_index(drop=True)

def stats(pr):
    g = pr[pr > 0].sum(); l = -pr[pr < 0].sum()
    pf = g / l if l > 0 else np.inf
    mo = pd.Series(pr.values, index=range(len(pr)))  # per-trade; PF + mean is enough
    return round(float(pf), 3), round(float(pr.mean() * 100), 3), int((pr > 0).sum()), int(len(pr))

for run, label in (("W2A_BOSV1_CAUSAL", "bosv1_causal"),
                   ("W2A_BOSV1_CAUSAL_STACK", "bosv1_causal_stack"),
                   ("W2A_RandomShort", "random_short"),
                   ("W2A_FRVPC_S_STACK", "frvpc_stack")):
    tr = load_trades(run)
    pr = tr["profit_ratio"]
    row = {}
    for slip_bp in (0, 5, 10, 15, 20):
        prs = pr - 2 * slip_bp / 1e4  # extra slippage per side, round trip on notional
        pf, mean, wins, n = stats(prs)
        row[f"slip{slip_bp}bp_side"] = {"pf": pf, "mean_pp": mean, "wins": wins, "n": n}
    OUT[label] = row
    # funding actually paid by this run
    ff = pd.to_numeric(tr.get("funding_fees", pd.Series(dtype=float)), errors="coerce").fillna(0)
    OUT[f"{label}_funding_paid_usdt_sum"] = round(float(ff.sum()), 2)
    OUT[f"{label}_funding_paid_mean_pp_of_stake"] = round(float((ff / 200).mean() * 100), 3)

# monthly Sharpe of the causal STACK sleeve (the Phase-1 candidate config) at 0 and 10bp
tr = load_trades("W2A_BOSV1_CAUSAL_STACK")
for slip in (0, 10):
    prs = tr["profit_ratio"] - 2 * slip / 1e4
    mo = pd.Series(prs.values * 100, index=tr["open_date"]).resample("ME").sum()
    OUT[f"stack_monthly_sharpe_slip{slip}"] = round(float(mo.mean() / mo.std() * np.sqrt(12)), 2) if mo.std() > 0 else None

print(json.dumps(OUT, indent=1, default=str))
with open(f"{BASE}/research/swarm/work/W3/probe6_out.json", "w") as f:
    json.dump(OUT, f, indent=1, default=str)
