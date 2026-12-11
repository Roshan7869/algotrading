#!/usr/bin/env python3
# W3 probe 3: triple-barrier meta-labeling walk-forward, Kelly fractions, CUSUM detection
# power, HMM fit feasibility, funding-gate quarterly stability, limit-miss PnL.
# SIMULATION ONLY — read-only pandas/sklearn/hmmlearn over stored feathers + W2A exports.
import pandas as pd, numpy as np, json, zipfile, glob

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
    tr = tr[tr["is_short"]].drop_duplicates(subset=["pair", "open_date"]).reset_index(drop=True)
    return tr

tr = load_trades("W2A_BOSV1_CAUSAL")
trf = load_trades("W2A_FRVPC_S_BASE")

# ---- 1. Triple-barrier labels on the causal sleeve's short entries ----
# barriers from the entry bar close: pt = +X% (profit for short = price down), sl = +Y% (price up),
# time horizon H bars. Label +1 if pt hit first (win), 0 if sl hit first (loss), else sign of
# mark-to-market at H (meta-label "hold to horizon" convention: label by final return sign).
ohl = {}
for s in ("SOL", "XRP", "SUI"):
    d = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-futures.feather")
    d["date"] = pd.to_datetime(d["date"], utc=True)
    ohl[s] = d.set_index("date")

def tb_label(row, pt=0.03, sl=0.03, H=48):
    s = row["pair"].split("/")[0]
    d = ohl[s]
    t0 = row["open_date"]
    path = d.loc[t0: t0 + pd.Timedelta(hours=H)]
    if len(path) < 2:
        return np.nan
    entry = row["open_rate"]
    for _, b in path.iloc[1:].iterrows():
        dn = (entry - b["low"]) / entry    # short profit if price falls to low
        up = (b["high"] - entry) / entry   # short loss if price rises to high
        if dn >= pt:
            return 1
        if up >= sl:
            return 0
    ret_h = (entry - path["close"].iloc[-1]) / entry
    return 1 if ret_h > 0 else 0

# barrier calibration: what pt/sl/H reproduces the sleeve's trade-level win rate (~60%)?
for pt, sl, H in ((0.03, 0.03, 48), (0.05, 0.04, 72), (0.06, 0.08, 96)):
    labs = tr.apply(lambda r: tb_label(r, pt, sl, H), axis=1)
    v = labs.dropna()
    OUT[f"tb_pt{pt}_sl{sl}_H{H}"] = {"n": int(len(v)), "win_rate_tb": round(float(v.mean() * 100), 1)}
# actual sleeve win rate for reference
OUT["sleeve_actual"] = {"n": int(len(tr)), "win_rate": round(float((tr["profit_ratio"] > 0).mean() * 100), 1),
                        "mean_pr_pp": round(float(tr["profit_ratio"].mean() * 100), 3)}

# ---- 2. Meta-labeling walk-forward: can features at entry predict the triple-barrier label? ----
def features(row):
    s = row["pair"].split("/")[0]
    d = ohl[s]
    t0 = row["open_date"] - pd.Timedelta(hours=1)   # signal bar (last closed bar)
    i = d.index.get_loc(t0) if t0 in d.index else None
    if i is None or i < 220:
        return None
    win = d.iloc[i-200:i+1]
    c = win["close"]
    r = np.log(c).diff()
    f = {}
    f["ret_24h"] = float(c.iloc[-1] / c.iloc[-25] - 1) * 100
    f["ret_4h"] = float(c.iloc[-1] / c.iloc[-5] - 1) * 100
    f["dist_ema50"] = float(c.iloc[-1] / c.ewm(span=50).mean().iloc[-1] - 1) * 100
    f["dist_ema200"] = float(c.iloc[-1] / c.ewm(span=200).mean().iloc[-1] - 1) * 100
    f["rv24"] = float(r.tail(24).std() * np.sqrt(24) * 100)
    f["rv_ratio"] = float(r.tail(24).std() / (r.tail(200).std() + 1e-12))
    f["rsi14"] = float((100 - 100 / (1 + r.tail(14).clip(lower=0).mean() / max(-r.tail(14).clip(upper=0).mean(), 1e-12))))
    rng = (win["high"] - win["low"]) / win["close"]
    f["atr_pct"] = float(rng.tail(14).mean() * 100)
    f["vol_z"] = float((win["volume"].iloc[-1] - win["volume"].tail(50).mean()) / (win["volume"].tail(50).std() + 1e-12))
    f["hour"] = row["open_date"].hour
    return f

pt, sl, H = 0.05, 0.04, 72
tr["label"] = tr.apply(lambda r: tb_label(r, pt, sl, H), axis=1)
tr["feat"] = tr.apply(lambda r: features(r), axis=1)
ok = tr.dropna(subset=["label"])
ok = ok[ok["feat"].notna()]
X = pd.DataFrame([f for f in ok["feat"]]).reset_index(drop=True)
y = ok["label"].values.astype(int)
dates = ok["open_date"].reset_index(drop=True)
OUT["meta_n"] = int(len(ok))

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

# walk-forward: train on trades before T, predict T..T+q; quarterly folds, min 200 train
aocs_lr, aocs_rf, base_rates = [], [], []
quarters = sorted(set(dates.dt.to_period("Q")))
for q in quarters:
    te_mask = (dates.dt.to_period("Q") == q).values
    tr_mask = (dates < dates[te_mask].min()).values
    if te_mask.sum() < 30 or tr_mask.sum() < 200:
        continue
    lr = LogisticRegression(max_iter=500).fit(X[tr_mask], y[tr_mask])
    rf = RandomForestClassifier(n_estimators=100, min_samples_leaf=20, random_state=0, n_jobs=2).fit(X[tr_mask], y[tr_mask])
    pl = lr.predict_proba(X[te_mask])[:, 1]
    pr = rf.predict_proba(X[te_mask])[:, 1]
    aocs_lr.append(roc_auc_score(y[te_mask], pl))
    aocs_rf.append(roc_auc_score(y[te_mask], pr))
    base_rates.append(float(y[te_mask].mean()))
OUT["meta_walkfwd_auc"] = {
    "logreg_mean_auc": round(float(np.mean(aocs_lr)), 3), "logreg_aucs": [round(float(a), 3) for a in aocs_lr],
    "rf_mean_auc": round(float(np.mean(aocs_rf)), 3), "rf_aucs": [round(float(a), 3) for a in aocs_rf],
    "n_folds": len(aocs_lr), "mean_base_rate": round(float(np.mean(base_rates)), 3)}

# effect of a probability gate (take trades with p_hat >= thr) on realised sleeve PnL:
# replay ok's profit_ratio filtered by rf prob from the matching fold (last fold only shown per thr)
# simpler: report in-fold AUC as the gate quality; a full replay needs per-fold probs — do it:
probs = np.full(len(ok), np.nan)
for q in quarters:
    te_mask = (dates.dt.to_period("Q") == q).values
    tr_mask = (dates < dates[te_mask].min()).values
    if te_mask.sum() < 30 or tr_mask.sum() < 200:
        continue
    rf = RandomForestClassifier(n_estimators=100, min_samples_leaf=20, random_state=0, n_jobs=2).fit(X[tr_mask], y[tr_mask])
    probs[te_mask] = rf.predict_proba(X[te_mask])[:, 1]
has_p = ~np.isnan(probs)
pr_r = ok["profit_ratio"].values
for thr in (0.5, 0.55, 0.6):
    keep = has_p & (probs >= thr)
    OUT[f"meta_gate_thr{thr}"] = {
        "kept_n": int(keep.sum()), "kept_mean_pp": round(float(pr_r[keep].mean() * 100), 3),
        "dropped_mean_pp": round(float(pr_r[has_p & (probs < thr)].mean() * 100), 3),
        "kept_pf": round(float(pr_r[keep][pr_r[keep] > 0].sum() / max(-pr_r[keep][pr_r[keep] < 0].sum(), 1e-9)), 2)}

# ---- 3. Kelly fractions from the causal sleeves ----
def kelly(pr):
    w = pr[pr > 0].mean(); l = -pr[pr < 0].mean()
    p = (pr > 0).mean()
    if l == 0:
        return np.nan
    R = w / l
    f = p - (1 - p) / R
    return f, p, R
for name, t in (("BOSV1_CAUSAL", tr), ("FRVPC_S_BASE", trf)):
    f, p, R = kelly(t["profit_ratio"].values)
    OUT[f"kelly_{name}"] = {"p": round(float(p), 3), "R": round(float(R), 3),
                            "kelly_frac": round(float(f), 4),
                            "quarter_kelly": round(float(f / 4), 4),
                            "note": "kelly on per-trade profit_ratio incl. fees; leverage 1x"}

# ---- 4. CUSUM detection delay: expectancy drop from backtest to live ----
# sim: sleeve mean +0.145%/trade, sd ~2.5%; live drifts to 0 or -0.2. How many trades to flag?
rng = np.random.default_rng(7)
mu0 = 0.145
def cusum_delay(mu1, k=0.05, h=5.0, n_sim=400):
    delays = []
    for _ in range(n_sim):
        c = 0.0; t = 0
        while t < 2000:
            x = rng.normal(mu1, 2.5)  # per-trade pct
            c = max(0.0, c + (mu0 - x - k))
            t += 1
            if c > h:
                break
        delays.append(t)
    return float(np.mean(delays)), float(np.percentile(delays, 90))
for mu1 in (0.0, -0.2, 0.072):  # edge halves
    d, p90 = cusum_delay(mu1)
    OUT[f"cusum_mu{mu1}"] = {"mean_trades_to_detect": round(d, 0), "p90_trades": round(p90, 0),
                             "k": 0.05, "h": 5.0}
# false alarm rate under mu0 (no drift)
d0, p90_0 = cusum_delay(mu0, n_sim=400)
OUT["cusum_falsealarm_mu0"] = {"mean_trades_to_flag": round(d0, 0), "p90": round(p90_0, 0)}

# ---- 5. HMM regime fit feasibility (2-state Gaussian on 24h returns, SOL) ----
import time
from hmmlearn.hmm import GaussianHMM
d = ohl["SOL"]
r24 = np.log(d["close"]).diff(24).dropna().values.reshape(-1, 1) * 100
t0 = time.time()
hmm = GaussianHMM(n_components=3, covariance_type="full", n_iter=50, random_state=0).fit(r24)
fit_s = time.time() - t0
states = hmm.predict(r24)
OUT["hmm_sol_24hret"] = {"fit_seconds_15k_bars": round(fit_s, 1), "n_obs": len(r24),
                         "state_share": {int(s): round(float((states == s).mean() * 100), 1) for s in np.unique(states)},
                         "state_means": {int(s): round(float(r24[states == s].mean()), 2) for s in np.unique(states)}}

# ---- 6. Funding gate quarterly stability (spliced series, BOSV1_CAUSAL) ----
fund = {}
for s in ("SOL", "XRP", "SUI"):
    fr8 = pd.read_feather(f"{FUT}/{s}_USDT_USDT-8h-funding_rate.feather")
    fr8["date"] = pd.to_datetime(fr8["date"], utc=True)
    s8 = pd.Series(fr8["open"].values, index=fr8["date"]).sort_index()
    fr1 = pd.read_feather(f"{FUT}/{s}_USDT_USDT-1h-funding_rate.feather")
    fr1["date"] = pd.to_datetime(fr1["date"], utc=True)
    s1 = pd.Series(fr1["open"].values, index=fr1["date"]).sort_index()
    cut = pd.Timestamp("2026-04-07", tz="UTC")
    fund[s] = pd.concat([s8[s8.index < cut], s1[s1.index >= cut]]).sort_index()
tr2 = tr.copy()
sym = tr2["pair"].str.split("/").str[0]
tr2["fund"] = [fund[s].asof(t) for s, t in zip(sym, tr2["open_date"])]
tr2["q"] = tr2["open_date"].dt.to_period("Q")
rows = {}
for q, g in tr2.groupby("q"):
    pos, neg = g[g["fund"] >= 0]["profit_ratio"], g[g["fund"] < 0]["profit_ratio"]
    if len(pos) >= 20 and len(neg) >= 20:
        rows[str(q)] = {"n_pos": int(len(pos)), "mean_pos_pp": round(float(pos.mean() * 100), 3),
                        "n_neg": int(len(neg)), "mean_neg_pp": round(float(neg.mean() * 100), 3)}
OUT["fundgate_quarterly_BOSV1"] = rows

# ---- 7. limit-miss PnL: which trades would a passive limit have missed? ----
fills_miss = []
for off in (0.001, 0.002, 0.003):
    miss_pr, keep_pr = [], []
    for i, row in tr.iterrows():
        s = row["pair"].split("/")[0]
        d = ohl[s]
        if row["open_date"] not in d.index:
            continue
        bar = d.loc[row["open_date"]]
        limit = row["open_rate"] * (1 + off)
        if bar["high"] >= limit:
            keep_pr.append(row["profit_ratio"])
        else:
            miss_pr.append(row["profit_ratio"])
    fills_miss.append({
        "off_bp": round(off * 1e4, 0),
        "kept_n": len(keep_pr), "kept_mean_pp": round(float(np.mean(keep_pr) * 100), 3),
        "missed_n": len(miss_pr), "missed_mean_pp": round(float(np.mean(miss_pr) * 100), 3) if miss_pr else None})
OUT["limit_miss_pnl"] = fills_miss

print(json.dumps(OUT, indent=1, default=str))
with open(f"{BASE}/research/swarm/work/W3/probe3_out.json", "w") as f:
    json.dump(OUT, f, indent=1, default=str)
