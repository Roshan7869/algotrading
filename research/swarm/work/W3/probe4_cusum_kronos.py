#!/usr/bin/env python3
# W3 probe 4: CUSUM calibration (ARL0 >= ~150 trades, delay for edge->0 / edge->negative),
# Kronos forecast timing on this box.
# SIMULATION ONLY — read-only; runs the local Kronos smoke harness in its own venv.
import numpy as np, json, subprocess, time

BASE = "/home/roshan/Downloads/Algotrading"
OUT = {}
rng = np.random.default_rng(11)
mu0, sd = 0.145, 2.5  # causal sleeve mean/sd per trade (W2A: +0.145%, fat tail ignored)

def arl_and_delay(k, h, mu, n_sim=600, cap=3000):
    """ARL (avg run length) until CUSUM flag, in trades, under per-trade mean mu."""
    runs = []
    for _ in range(n_sim):
        c = 0.0; t = 0
        while t < cap:
            x = rng.normal(mu, sd)
            c = max(0.0, c + (mu0 - x - k))
            t += 1
            if c > h:
                break
        runs.append(t)
    runs = np.array(runs)
    return float(np.mean(runs)), float(np.percentile(runs, 50)), float(np.percentile(runs, 90)), float((runs >= cap).mean() * 100)

# grid: k around mu0/2, h such that ARL0 ~ 150-400 trades
rows = {}
for k, h in ((0.07, 5.0), (0.07, 8.0), (0.07, 10.0), (0.07, 12.0), (0.10, 10.0), (0.10, 14.0), (0.145, 10.0)):
    m, med, p90, cens = arl_and_delay(k, h, mu0)
    rows[f"k{k}_h{h}"] = {"ARL0_mean": round(m, 0), "ARL0_med": round(med, 0), "ARL0_p90": round(p90, 0),
                          "pct_censored_at_3000": round(cens, 1)}
OUT["cusum_arl0_grid"] = rows

# detection delay under chosen operating point k=0.07, h=10
for mu1 in (0.0, -0.2, 0.0725):
    m, med, p90, cens = arl_and_delay(0.07, 10.0, mu1)
    OUT[f"cusum_delay_k0.07_h10_mu{mu1}"] = {"mean_trades": round(m, 0), "median": round(med, 0),
                                              "p90": round(p90, 0), "pct_never": round(cens, 1)}

# trades/month on the causal sleeve -> convert ARL to wall-clock
n_per_month = 729 / 20.7
OUT["sleeve_trades_per_month"] = round(n_per_month, 1)
OUT["delay_to_months"] = {mu: round(m / n_per_month, 1) for mu, m in
                          ((0.0, OUT[f"cusum_delay_k0.07_h10_mu{mu}"]["mean_trades"]) for mu in (0.0, -0.2, 0.0725))}

# --- Kronos smoke timing (its own venv, read-only SOL feather) ---
try:
    t0 = time.time()
    r = subprocess.run(["/home/roshan/kronos/venv/bin/python", "/home/roshan/kronos/smoke.py"],
                       capture_output=True, text=True, timeout=600, cwd="/home/roshan/kronos")
    OUT["kronos_smoke"] = {"rc": r.returncode, "wall_s": round(time.time() - t0, 1),
                           "stdout_tail": r.stdout.strip().splitlines()[-6:],
                           "stderr_tail": r.stderr.strip().splitlines()[-3:]}
except Exception as e:
    OUT["kronos_smoke"] = {"error": str(e)}

# research cost projection: walk-forward 24h-ahead forecasts on 1h bars, forecast every 8h
if "wall_s" in OUT.get("kronos_smoke", {}):
    per = OUT["kronos_smoke"]["wall_s"]  # includes ~40s model load
    per_fc = max(per - 40, 1.0)          # rough: subtract load
    OUT["kronos_research_cost"] = {
        "per_forecast_s_est": round(per_fc, 1),
        "walkfwd_1h_every8h_3pairs_hours": round(15096 / 8 * 3 * per_fc / 3600, 1),
        "walkfwd_4h_every_bar_3pairs_hours": round(3961 * 3 * per_fc / 3600, 1),
        "live_cost_per_hour_s": round(3 * per_fc, 1)}

print(json.dumps(OUT, indent=1, default=str))
with open(f"{BASE}/research/swarm/work/W3/probe4_out.json", "w") as f:
    json.dump(OUT, f, indent=1, default=str)
