#!/usr/bin/env python3
# W3 probe 2: funding-gate OOS on causal sleeves, vol-target replay, limit-fill rates,
# basis (futures vs mark), sleeve overlap for ensemble feasibility.
# SIMULATION ONLY — read-only pandas over W2A trade exports + feathers. No backtests.
import pandas as pd, numpy as np, json, zipfile, glob, io

BASE = "/home/roshan/Downloads/Algotrading"
FUT = f"{BASE}/user_data/data/binance/futures"
OUT = {}

def load_trades(run):
    z = glob.glob(f"{BASE}/research/swarm/work/W2A/runs/{run}/*.zip")[0]
    zf = zipfile.ZipFile(z)
    name = [n for n in zf.namelist() if n.endswith(".json") and "config" not in n][0]
    data = json.loads(zf.read(name))
    strat = list(data["strategy"].keys())[0]
    tr = pd.DataFrame(data["strategy"][strat]["trades"])
    tr["open_date"] = pd.to_datetime(tr["open_date"], utc=True)
    tr["close_date"] = pd.to_datetime(tr["close_date"], utc=True)
    return tr

runs = {
    "BOSV1_CAUSAL": "W2A_BOSV1_CAUSAL",
    "FRVPC_S_BASE": "W2A_FRVPC_S_BASE",
    "FRVPC_S_STACK": "W2A_FRVPC_S_STACK",
    "BOSV1_CAUSAL_STACK": "W2A_BOSV1_CAUSAL_STACK",
    "RANDOM": "W2A_RandomShort",
}
trades = {k: load_trades(v) for k, v in runs.items()}
for k, v in trades.items():
    v = v[v["is_short"]]
    trades[k] = v.drop_duplicates(subset=["pair", "open_date"]).reset_index(drop=True)
    OUT[f"{k}_n_dedup_shorts"] = int(len(trades[k]))

# --- funding join (charter splice: 8h feather to 2026-05-06 + 1h-funding feather from 2026-04-07) ---
fund = {}
for s in ("SOL", "XRP", "SUI"):
    fr8 = pd.read_feather(f"{FUT}/{s}_USDT_USDT-8h-funding_rate.feather")
    fr8["date"] = pd.to_datetime(fr8["date"], utc=True)
    val8 = "open" if "open" in fr8.columns else fr8.columns[1]
    s8 = pd.Series(fr8[val8].values, index=fr8["date"]).sort_index()
    fr1 = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-funding_rate.feather")
    fr1["date"] = pd.to_datetime(fr1["date"], utc=True)
    val1 = "open" if "open" in fr1.columns else fr1.columns[1]
    s1 = pd.Series(fr1[val1].values, index=fr1["date"]).sort_index()
    # splice: 8h prints up to 2026-05-06, 1h-file prints after 2026-04-07 (they overlap 04-07..05-06; prefer 1h file after 04-07)
    cut = pd.Timestamp("2026-04-07", tz="UTC")
    fund[s] = pd.concat([s8[s8.index < cut], s1[s1.index >= cut]]).sort_index()
    OUT[f"fund_splice_{s}"] = [str(fund[s].index[0]), str(fund[s].index[-1]), int(len(fund[s]))]

def last_fund(sym, ts):
    f = fund[sym]
    i = f.index.searchsorted(ts, side="right") - 1
    return f.iloc[i] if i >= 0 else np.nan

def pf(win_pr, lose_pr=None):
    lose_pr = lose_pr if lose_pr is not None else win_pr
    g = win_pr[win_pr > 0].sum(); l = -lose_pr[lose_pr < 0].sum()
    return float(g / l) if l > 0 else np.inf

for name in ("BOSV1_CAUSAL", "FRVPC_S_BASE", "FRVPC_S_STACK", "BOSV1_CAUSAL_STACK", "RANDOM"):
    tr = trades[name]
    sym = tr["pair"].str.split("/").str[0]
    tr = tr.assign(fund=[last_fund(s, t) for s, t in zip(sym, tr["open_date"])])
    pos, neg = tr[tr["fund"] >= 0], tr[tr["fund"] < 0]
    OUT[f"fundgate_{name}"] = {
        "n_pos": int(len(pos)), "pf_pos": round(pf(pos["profit_ratio"]), 2),
        "mean_pos_pp": round(float(pos["profit_ratio"].mean() * 100), 3),
        "n_neg": int(len(neg)), "pf_neg": round(pf(neg["profit_ratio"]), 2),
        "mean_neg_pp": round(float(neg["profit_ratio"].mean() * 100), 3),
    }

# --- basis: futures close vs mark close on 1h grid (causal, full window) ---
basis_stats = {}
for s in ("SOL", "XRP", "SUI"):
    fu = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-futures.feather")
    mk = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-mark.feather")
    fu["date"] = pd.to_datetime(fu["date"], utc=True); mk["date"] = pd.to_datetime(mk["date"], utc=True)
    m = fu.merge(mk, on="date", suffixes=("_f", "_m")).set_index("date")
    b = (m["close_f"] - m["close_m"]) / m["close_m"] * 100
    b = b["2025-02-01":"2026-10-23"]
    basis_stats[s] = {"mean_bp": round(float(b.mean() * 100), 1), "p50_bp": round(float(b.median() * 100), 1),
                      "p05_bp": round(float(b.quantile(0.05) * 100), 1), "p95_bp": round(float(b.quantile(0.95) * 100), 1),
                      "pct_pos": round(float((b > 0).mean() * 100), 1),
                      "corr_with_fund": None}
    # correlation of basis sign with last funding print
    f = fund[s].reindex(b.index, method="ffill")
    basis_stats[s]["corr_with_fund"] = round(float(np.corrcoef(b.values, f.values)[0, 1]), 3)
OUT["basis"] = basis_stats

# basis split of causal trades: does perp premium at entry predict short outcome?
tr = trades["BOSV1_CAUSAL"].copy()
bvals = {}
for s in ("SOL", "XRP", "SUI"):
    fu = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-futures.feather")
    mk = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-mark.feather")
    fu["date"] = pd.to_datetime(fu["date"], utc=True); mk["date"] = pd.to_datetime(mk["date"], utc=True)
    m = fu.merge(mk, on="date", suffixes=("_f", "_m")).set_index("date")
    bvals[s] = ((m["close_f"] - m["close_m"]) / m["close_m"]).sort_index()
sym = tr["pair"].str.split("/").str[0]
bar_ts = tr["open_date"] - pd.Timedelta(hours=1)  # last closed bar before entry
tr["basis"] = [bvals[s].asof(t) for s, t in zip(sym, bar_ts)]
hi, lo = tr[tr["basis"] > tr["basis"].median()], tr[tr["basis"] <= tr["basis"].median()]
OUT["basis_split_BOSV1_CAUSAL"] = {
    "hi_n": int(len(hi)), "hi_mean_pp": round(float(hi["profit_ratio"].mean() * 100), 3),
    "hi_pf": round(pf(hi["profit_ratio"]), 2),
    "lo_n": int(len(lo)), "lo_mean_pp": round(float(lo["profit_ratio"].mean() * 100), 3),
    "lo_pf": round(pf(lo["profit_ratio"]), 2)}

# --- vol-target replay on the causal sleeve (event-study, not a portfolio backtest) ---
fu = {}
for s in ("SOL", "XRP", "SUI"):
    d = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-futures.feather")
    d["date"] = pd.to_datetime(d["date"], utc=True)
    fu[s] = d.set_index("date")["close"]
closes = pd.DataFrame(fu).loc["2025-02-01":"2026-10-23"]
rets = np.log(closes).diff()
ewvol = rets.pow(2).ewm(alpha=0.06).mean().pipe(np.sqrt).shift(1) * np.sqrt(24) * 100  # daily vol %, causal
tr = trades["BOSV1_CAUSAL"].copy()
sym = tr["pair"].str.split("/").str[0]
bar_ts = tr["open_date"] - pd.Timedelta(hours=1)
mult = np.array([(1.5 / ewvol[s].asof(t)) if pd.notna(ewvol[s].asof(t)) else 1.0
                 for s, t in zip(sym, bar_ts)])
mult = np.clip(mult, 0.25, 1.5)
pr = tr["profit_ratio"].values
base_sum = float(pr.sum() * 100)
vt_sum = float((pr * mult).sum() * 100)
# monthly PnL correlation naive vs vol-targeted
mo = pd.DataFrame({"pnl": pr * 100, "vt": pr * mult * 100,
                   "m": tr["open_date"].dt.to_period("M")}).groupby("m")[["pnl", "vt"]].sum()
dd_base = float((mo["pnl"].cumsum() - mo["pnl"].cumsum().cummax()).min())
dd_vt = float((mo["vt"].cumsum() - mo["vt"].cumsum().cummax()).min())
OUT["voltgt_replay_BOSV1_CAUSAL"] = {
    "sum_pr_base_pp": round(base_sum, 1), "sum_pr_voltgt_pp": round(vt_sum, 1),
    "maxdd_base_pp": round(dd_base, 1), "maxdd_voltgt_pp": round(dd_vt, 1),
    "mult_mean": round(float(mult.mean()), 2), "mult_p10": round(float(np.quantile(mult, 0.1)), 2),
    "mult_p90": round(float(np.quantile(mult, 0.9)), 2)}
# scale check: EWMA daily vol vs realised daily-vol proxy from the same 1h returns
rv_proxy = rets.pow(2).rolling(24).sum().pipe(np.sqrt) * 100  # realised daily-vol %, same grid
OUT["voltgt_ewma_mean_daily_pct"] = {s: round(float(ewvol[s].mean()), 2) for s in ("SOL", "XRP", "SUI")}
OUT["voltgt_rvproxy_mean_daily_pct"] = {s: round(float(rv_proxy[s].mean()), 2) for s in ("SOL", "XRP", "SUI")}

# --- limit-fill study (short entries): fill prob if entry limit set at signal-bar close + offset ---
# Signal bar = open_date - 1h; execution bar = [open_date, open_date+1h). For a short limit at
# close*(1+off), fill iff execution-bar high >= limit.
fills = {}
tr = trades["BOSV1_CAUSAL"].copy()
sym = tr["pair"].str.split("/").str[0]
sig_ts = tr["open_date"] - pd.Timedelta(hours=1)
ohl = {}
for s in ("SOL", "XRP", "SUI"):
    d = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-futures.feather")
    d["date"] = pd.to_datetime(d["date"], utc=True)
    ohl[s] = d.set_index("date")
for off in (0.0, 0.001, 0.002, 0.003):
    n_fill = 0; n_tot = 0; miss_moves = []
    for s, t0, close0 in zip(sym, tr["open_date"], tr["open_rate"]):
        d = ohl[s]
        row = d.loc[t0] if t0 in d.index else None
        if row is None:
            continue
        n_tot += 1
        limit = close0 * (1 + off)  # close0 ~ execution-bar open ~ signal close
        if row["high"] >= limit:
            n_fill += 1
        else:
            miss_moves.append((limit - row["close"]) / row["close"])  # give-up if chased at bar close
    fills[f"off_{off*1000:.0f}bp"] = {
        "fill_pct": round(n_fill / max(n_tot, 1) * 100, 1),
        "n": n_tot,
        "median_miss_close_gap_bp": round(float(np.median(miss_moves)) * 1e4, 1) if miss_moves else None}
OUT["limit_fill_shorts"] = fills

# --- sleeve overlap (ensemble feasibility): BOSV1_CAUSAL vs FRVPC_S_BASE ---
a = set(zip(trades["BOSV1_CAUSAL"]["pair"], trades["BOSV1_CAUSAL"]["open_date"]))
b = set(zip(trades["FRVPC_S_BASE"]["pair"], trades["FRVPC_S_BASE"]["open_date"]))
inter = a & b
OUT["sleeve_overlap"] = {"bosv1_n": len(a), "frvpc_n": len(b), "shared_events": len(inter),
                         "shared_pct_of_bosv1": round(len(inter) / len(a) * 100, 1)}
# monthly PnL correlation between the two sleeves
ma = trades["BOSV1_CAUSAL"].assign(m=trades["BOSV1_CAUSAL"]["open_date"].dt.to_period("M")).groupby("m")["profit_ratio"].sum()
mb = trades["FRVPC_S_BASE"].assign(m=trades["FRVPC_S_BASE"]["open_date"].dt.to_period("M")).groupby("m")["profit_ratio"].sum()
j = pd.concat([ma, mb], axis=1, keys=["a", "b"]).dropna()
OUT["sleeve_monthly_pnl_corr"] = round(float(j["a"].corr(j["b"])), 3)
# union book
u = pd.concat([trades["BOSV1_CAUSAL"], trades["FRVPC_S_BASE"]]).drop_duplicates(subset=["pair", "open_date"])
OUT["union_book"] = {"n": int(len(u)), "pf": round(pf(u["profit_ratio"]), 2),
                     "sum_pr_pp": round(float(u["profit_ratio"].sum() * 100), 1)}
# 2-of-2 vote (both sleeves fire same pair+hour)
both = trades["BOSV1_CAUSAL"].merge(trades["FRVPC_S_BASE"], on=["pair", "open_date"], suffixes=("_a", "_b"))
OUT["vote_2of2"] = {"n": int(len(both)),
                    "mean_pr_a_pp": round(float(both["profit_ratio_a"].mean() * 100), 3),
                    "mean_pr_b_pp": round(float(both["profit_ratio_b"].mean() * 100), 3),
                    "pf_a": round(pf(both["profit_ratio_a"]), 2)}

print(json.dumps(OUT, indent=1, default=str))
with open(f"{BASE}/research/swarm/work/W3/probe2_out.json", "w") as f:
    json.dump(OUT, f, indent=1, default=str)
