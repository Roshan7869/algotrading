#!/usr/bin/env python3
# W3 probe 5: honest CUSUM operating points (ARL0 >= 150 trades), inverse-vol vs equal-weight
# portfolio vol, union-book monthly DD, funding gate on XRP-only (full funding coverage pair).
# SIMULATION ONLY — read-only pandas/numpy.
import pandas as pd, numpy as np, json, zipfile, glob

BASE = "/home/roshan/Downloads/Algotrading"
FUT = f"{BASE}/user_data/data/binance/futures"
OUT = {}
rng = np.random.default_rng(23)
mu0, sd = 0.145, 2.5

def arl(k, h, mu, n_sim=800, cap=4000):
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
    return float(np.mean(runs)), float(np.percentile(runs, 90)), float((runs >= cap).mean() * 100)

for k, h in ((0.07, 20.0), (0.07, 25.0), (0.07, 30.0), (0.07, 40.0), (0.05, 30.0), (0.10, 30.0)):
    m, p90, cens = arl(k, h, mu0)
    OUT[f"arl0_k{k}_h{h}"] = {"ARL0_mean": round(m, 0), "p90": round(p90, 0), "pct_censor4000": round(cens, 1)}
# delays at chosen point k=0.07 h=30
for mu1 in (0.0, -0.2, 0.0725):
    m, p90, cens = arl(0.07, 30.0, mu1)
    OUT[f"delay_k0.07_h30_mu{mu1}"] = {"mean_trades": round(m, 0), "p90": round(p90, 0)}
OUT["trades_per_month"] = 35.2  # 729 / 20.7

# --- portfolio construction numbers (1h returns, OOS window) ---
fu = {}
for s in ("SOL", "XRP", "SUI"):
    d = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-futures.feather")
    d["date"] = pd.to_datetime(d["date"], utc=True)
    fu[s] = d.set_index("date")["close"]
closes = pd.DataFrame(fu).loc["2025-02-01":"2026-10-23"]
rets = np.log(closes).diff().dropna()
vol = rets.std()
w_eq = np.array([1/3, 1/3, 1/3])
w_iv = (1 / vol).values; w_iv /= w_iv.sum()
C = rets.corr().values
OUT["pair_vol_1h_pct"] = {s: round(float(v * 100), 3) for s, v in vol.items()}
for nm, w in (("equal", w_eq), ("invvol", w_iv)):
    pv = float(np.sqrt(w @ C @ (np.diag(vol.values**2)) @ w))
    # naive sum of vols (what you'd get if independent)
    indep = float(np.sqrt(np.sum((w * vol.values) ** 2)))
    OUT[f"portvol_{nm}_1h_pct"] = round(pv * 100, 3)
    OUT[f"portvol_{nm}_indep_1h_pct"] = round(indep * 100, 3)
    OUT[f"{nm}_divratio"] = round(indep / pv, 3)
# risk parity (ERC) via simple iterative scheme
w = np.array([1/3, 1/3, 1/3])
for _ in range(200):
    mrc = (C @ (w * vol.values**2))
    rc = w * mrc
    w = w * (rc.mean() / rc) ** 0.5
    w = w / w.sum()
pv = float(np.sqrt(w @ C @ (np.diag(vol.values**2)) @ w))
OUT["erc_weights"] = {s: round(float(x), 3) for s, x in zip(("SOL", "XRP", "SUI"), w)}
OUT["portvol_erc_1h_pct"] = round(pv * 100, 3)

# --- union book (BOSV1_CAUSAL + FRVPC_S_BASE) monthly PnL and DD, fixed stake ---
def load_trades(run):
    z = glob.glob(f"{BASE}/research/swarm/work/W2A/runs/{run}/*.zip")[0]
    zf = zipfile.ZipFile(z)
    name = [n for n in zf.namelist() if n.endswith(".json") and "config" not in n][0]
    data = json.loads(zf.read(name))
    strat = list(data["strategy"].keys())[0]
    tr = pd.DataFrame(data["strategy"][strat]["trades"])
    tr["open_date"] = pd.to_datetime(tr["open_date"], utc=True)
    return tr[tr["is_short"]].drop_duplicates(subset=["pair", "open_date"]).reset_index(drop=True)

a, b = load_trades("W2A_BOSV1_CAUSAL"), load_trades("W2A_FRVPC_S_BASE")
u = pd.concat([a, b]).drop_duplicates(subset=["pair", "open_date"])
u["m"] = u["open_date"].dt.tz_convert(None).dt.to_period("M")
mo = u.groupby("m")["profit_ratio"].sum() * 100
OUT["union_monthly"] = {"n_months": int(len(mo)), "pos_months": int((mo > 0).sum()),
                        "sum_pp": round(float(mo.sum()), 1),
                        "maxdd_pp": round(float((mo.cumsum() - mo.cumsum().cummax()).min()), 1),
                        "worst_month_pp": round(float(mo.min()), 1),
                        "monthly_mean_pp": round(float(mo.mean()), 2),
                        "monthly_sd_pp": round(float(mo.std()), 2)}
OUT["union_monthly_sharpe"] = round(float(mo.mean() / mo.std() * np.sqrt(12)), 2)

# --- XRP-only funding gate (only pair with full-coverage funding; check sign) ---
fr1 = pd.read_feather(f"{FUT}/XRP_USDT_USDT-1h-funding_rate.feather")
fr1["date"] = pd.to_datetime(fr1["date"], utc=True)
fx = pd.Series(fr1["open"].values, index=fr1["date"]).sort_index()
ax = a[a["pair"].str.startswith("XRP")]
ax_f = ax.assign(fund=[fx.asof(t) for t in ax["open_date"]])
pos, neg = ax_f[ax_f["fund"] >= 0]["profit_ratio"], ax_f[ax_f["fund"] < 0]["profit_ratio"]
OUT["fundgate_XRP_only_BOSV1"] = {"n_pos": int(len(pos)), "mean_pos_pp": round(float(pos.mean() * 100), 3),
                                  "n_neg": int(len(neg)), "mean_neg_pp": round(float(neg.mean() * 100), 3)}

print(json.dumps(OUT, indent=1, default=str))
with open(f"{BASE}/research/swarm/work/W3/probe5_out.json", "w") as f:
    json.dump(OUT, f, indent=1, default=str)
