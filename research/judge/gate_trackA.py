"""Judge: run Track B's validation harness over Track A's V0/V1/V2 (VALIDATION window). Simulation only."""
import glob, json, sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/roshan/Downloads/Algotrading/research")
from validation.loader import load_trades
from validation.bootstrap import bootstrap_ci
from validation.null import matched_random_null
from validation.pbo import pbo_cscv
from validation.dsr import deflated_sharpe_ratio
from validation.gate import evaluate

RUNS = "/home/roshan/Downloads/Algotrading/research/trackA/results/runs"
DATA = sys.argv[1]
CANDLES = {f"{p}/USDT:USDT": f"{DATA}/{p}_USDT_USDT-1h-futures.feather" for p in ("SOL", "XRP", "SUI")}
MONTHS = (pd.Timestamp("2026-05-17") - pd.Timestamp("2025-11-04")).days / 30.0

def trades(v, lev):
    z = sorted(glob.glob(f"{RUNS}/{v}_lev{lev}/*.zip"))[-1]
    return load_trades(z)

def pf_ratio(t):
    r = t.profit_ratio
    return r[r > 0].sum() / -r[r < 0].sum()

V = {"V0": "V0_bos", "V1": "V1_atr", "V2": "V2_nochase"}
T3 = {k: trades(v, 3) for k, v in V.items()}

# PBO over the 3 variants @3x: daily per-variant summed profit_ratio, S=16 blocks.
days = pd.date_range("2025-11-04", "2026-05-17", freq="D", tz="UTC")
M = np.column_stack([
    t.assign(d=pd.to_datetime(t.close_date, utc=True).dt.floor("D")).groupby("d").profit_ratio.sum()
     .reindex(days, fill_value=0.0).to_numpy() for t in T3.values()])
M = M[: (len(M) // 16) * 16]
pbo = pbo_cscv(M, 16)["pbo"]
sharpes = [t.profit_ratio.mean() / t.profit_ratio.std() for t in T3.values()]
var_sr = float(np.var(sharpes, ddof=1))

v0 = T3["V0"]
v0_wins30 = (v0.profit_ratio > 0).sum() / MONTHS
v0_exp = v0.profit_ratio.mean()

out = {}
for k, v in V.items():
    t = T3[k]
    bs = bootstrap_ci(t, n_boot=1000)
    nl = matched_random_null(CANDLES, t, R=200, k=2.0)
    dsr = deflated_sharpe_ratio(t.profit_ratio.to_numpy(), n_trials=3, var_trial_sharpes=var_sr)
    meta = json.load(open(glob.glob(f"{RUNS}/{v}_lev3/run_meta.json")[0])) if glob.glob(f"{RUNS}/{v}_lev3/run_meta.json") else {}
    zipdd = None
    g = {
        "pf_pooled": float(pf_ratio(t)),
        "pf_ci95_lower": float(bs["pf_ci"][0]) if "pf_ci" in bs else float(list(bs.values())[0][0]),
        "pf_by_leverage": {L: float(pf_ratio(trades(v, L))) for L in (3, 6, 12)},
        "trade_counts_by_leverage": {L: int(len(trades(v, L))) for L in (3, 6, 12)},
        "strategy_expectancy": float(t.profit_ratio.mean()),
        "null_expectancy_p95": float(nl["expectancy"]["p95"]),
        "pbo": float(pbo),
        "dsr": float(dsr["dsr"] if isinstance(dsr, dict) else dsr),
        "max_drawdown": {"V0": 0.3138, "V1": 0.4731, "V2": 0.4168}[k],  # Track A invariance.csv max_dd_account @3x
        "n_trades_pooled": int(len(t)),
        "n_losing_trades": int((t.profit_ratio < 0).sum()),
        "pair_pfs": {p: float(pf_ratio(x)) for p, x in t.groupby("pair")},
        "wins_per_30d": float((t.profit_ratio > 0).sum() / MONTHS),
        "expectancy": float(t.profit_ratio.mean()),
        "v0_wins_per_30d_3x": float(v0_wins30),
        "v0_expectancy_3x": float(v0_exp),
    }
    res = evaluate(g)
    out[k] = res
    print(f"==== {k} @3x  overall={res['overall']}")
    for name, c in res["criteria"].items():
        print(f"  {name:16s} {c['status']:14s} {c['detail'][:110]}")
print(f"==== PBO(3 variants, S=16) = {pbo:.3f}; per-trade Sharpes = {[round(s, 4) for s in sharpes]}")
