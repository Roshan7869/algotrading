"""REG part 2: per-strategy tables, tests, persistence, allocation (SIMULATION ONLY)."""
from __future__ import annotations
import json, os, sys
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = "/home/roshan/Downloads/Algotrading"
OUT = f"{ROOT}/research/swarm/work/REG"
RNG = np.random.default_rng(11)


def pf(pr):
    pr = np.asarray(pr, float)
    pos = pr[pr > 0].sum(); neg = -pr[pr < 0].sum()
    if neg == 0:
        return np.inf if pos > 0 else np.nan
    return float(pos / neg)


def wilson(k, n, z=1.959964):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def boot_pf(pr, B=2000):
    pr = np.asarray(pr, float)
    if len(pr) < 5:
        return (np.nan, np.nan)
    n = len(pr)
    vals = np.array([pf(pr[RNG.integers(0, n, n)]) for _ in range(B)])
    vals = vals[np.isfinite(vals)]
    if len(vals) < B * 0.9:
        return (np.nan, np.nan)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))

m = pd.read_csv(f"{OUT}/trades_regime.csv", parse_dates=["open_date", "close_date",
                                                          "bar_date", "date"])
reg = pd.read_feather(f"{OUT}/regimes.feather")
end = reg.date.max()
w30 = reg[reg.date >= end - pd.Timedelta(days=30)]

ded = m.drop_duplicates(subset=["sym", "open_date", "is_short"])

# exact-duplicate strategies in the rank phase (same pair+time+dir, identical pnl)
sig = {}
for st, g in m.groupby("strategy"):
    sig[st] = set(zip(g.sym, g.open_date, g.is_short))
dups = [(a, b, len(sig[a] & sig[b]), min(len(sig[a]), len(sig[b])))
        for i, a in enumerate(sig) for b in list(sig)[i + 1:]
        if min(len(sig[a]), len(sig[b])) >= 10
        and len(sig[a] & sig[b]) / min(len(sig[a]), len(sig[b])) >= 0.9]
print("duplicate strategy pairs (>=90% shared entries, >=10 trades):")
for d in dups: print("   ", d)

# ---------------------------------------------------------------- 4h agreement
from regime import classify_frame
btc = pd.read_feather(f"{ROOT}/user_data/data/binance/futures/BTC_USDT_USDT-1h-futures.feather")
b4 = btc.copy()
print("\n=== 1h trend vs 4h structural trend (30d, all syms) ===")
print(pd.crosstab(w30.trend, w30.trend4h, normalize="index").round(3).to_string())

# ---------------------------------------------------------------- persistence
print("\n=== regime persistence (30d): mean run length, hours ===")
pers = []
for s in w30.sym.unique():
    g = w30[w30.sym == s].sort_values("date")
    runs = (g.regime != g.regime.shift()).cumsum()
    rl = g.groupby(runs.values).agg(regime=("regime", "first"), hours=("regime", "size"))
    rl = rl.reset_index(drop=True)
    for rg, gg in rl.groupby("regime"):
        pers.append(dict(sym=s, regime=rg, n_runs=len(gg), mean_h=gg.hours.mean(),
                         med_h=gg.hours.median(), max_h=gg.hours.max()))
P = pd.DataFrame(pers)
print(P.pivot_table(index="regime", values=["n_runs", "mean_h", "med_h", "max_h"],
                    aggfunc="mean").round(1).to_string())

# ---------------------------------------------------------------- per-strategy
def cell(g):
    a = g.profit_ratio.to_numpy(float)
    k = int((a > 0).sum()); n = len(a)
    lo, hi = wilson(k, n); plo, phi = boot_pf(a)
    return dict(n=n, n_short=int(g.is_short.sum()),
                winrate=k / n, wr_lo=lo, wr_hi=hi, pf=pf(a),
                pf_lo=plo, pf_hi=phi, mean_pr=float(a.mean()),
                total_pr=float(a.sum()),
                med_dur_h=float(g.trade_duration.median() / 60))

rows = []
for (st, rg), g in m.groupby(["strategy", "regime_trend_vol"]):
    d = cell(g); d.update(strategy=st, regime=rg)
    rows.append(d)
S = pd.DataFrame(rows)

# direction-matched baseline per regime (pooled, deduped)
base = {}
for rg, g in ded.groupby("regime_trend_vol"):
    base[rg] = dict(b_n=len(g), b_wr=float((g.profit_ratio > 0).mean()),
                    b_pf=pf(g.profit_ratio.to_numpy(float)),
                    b_short_pf=pf(g[g.is_short].profit_ratio.to_numpy(float)),
                    b_mean=float(g.profit_ratio.mean()))
S["base_wr"] = S.regime.map({k: v["b_wr"] for k, v in base.items()})
S["base_pf"] = S.regime.map({k: v["b_pf"] for k, v in base.items()})
S["base_mean"] = S.regime.map({k: v["b_mean"] for k, v in base.items()})

# Fisher exact vs baseline win-rate (only n>=10), then BH
pvals = []
for i, r in S.iterrows():
    if r.n < 10:
        pvals.append(np.nan); continue
    b = base[r.regime]
    k = int(round(r.winrate * r.n))
    bk = int(round(b["b_wr"] * b["b_n"]))
    tab = [[k, r.n - k], [bk, b["b_n"] - bk]]
    pvals.append(stats.fisher_exact(tab)[1])
S["p_fisher_base"] = pvals

def bh(p):
    p = np.asarray(p, float); ok = ~np.isnan(p)
    out = np.full(len(p), np.nan)
    idx = np.where(ok)[0]
    order = idx[np.argsort(p[idx])]
    mm = len(order)
    prev = 1.0
    for rank, j in enumerate(order[::-1]):
        i2 = mm - rank
        prev = min(prev, p[j] * mm / i2)
        out[j] = prev
    return out

S["q_bh"] = bh(S.p_fisher_base)
S["flag"] = np.where(S.n < 15, "UNTESTED",
                     np.where((S.pf_lo > 1.0) & (S.q_bh < 0.10), "ON",
                              np.where(S.pf_hi < 1.0, "OFF", "WEAK")))
S = S.sort_values(["regime", "pf"], ascending=[True, False])
cols = ["strategy", "regime", "n", "n_short", "winrate", "wr_lo", "wr_hi", "pf",
        "pf_lo", "pf_hi", "mean_pr", "base_wr", "base_pf", "p_fisher_base",
        "q_bh", "flag"]
print("\n=== per strategy x (trend|vol) — ALL rank trades of that strategy ===")
print(S[cols].to_string(index=False, float_format=lambda v: f"{v:,.3f}"))
S.to_csv(f"{OUT}/strategy_by_regime_full.csv", index=False)

# ---------------------------------------------------------------- trend-only cells
rows = []
for (st, rg), g in m.groupby(["strategy", "regime_trend"]):
    d = cell(g); d.update(strategy=st, regime=rg); rows.append(d)
ST = pd.DataFrame(rows)
bT = {rg: dict(n=len(g), wr=float((g.profit_ratio > 0).mean()),
               pf=pf(g.profit_ratio.to_numpy(float)))
      for rg, g in ded.groupby("regime_trend")}
pv = []
for _, r in ST.iterrows():
    if r.n < 8:
        pv.append(np.nan); continue
    b = bT[r.regime]
    k = int(round(r.winrate * r.n)); bk = int(round(b["wr"] * b["n"]))
    pv.append(stats.fisher_exact([[k, r.n - k], [bk, b["n"] - bk]])[1])
ST["p"] = pv; ST["q_bh"] = bh(ST.p)
ST["base_wr"] = ST.regime.map({k: v["wr"] for k, v in bT.items()})
ST["base_pf"] = ST.regime.map({k: v["pf"] for k, v in bT.items()})
ST["flag"] = np.where(ST.n < 15, "UNTESTED",
                      np.where((ST.pf_lo > 1) & (ST.q_bh < 0.10), "ON",
                               np.where(ST.pf_hi < 1, "OFF", "WEAK")))
print("\n=== per strategy x TREND (all rank trades) ===")
print(ST.sort_values(["regime", "pf"], ascending=[True, False])[
    ["strategy", "regime", "n", "n_short", "winrate", "wr_lo", "wr_hi", "pf",
     "pf_lo", "pf_hi", "mean_pr", "base_wr", "base_pf", "p", "q_bh", "flag"]]
    .to_string(index=False, float_format=lambda v: f"{v:,.3f}"))
ST.to_csv(f"{OUT}/strategy_by_trend.csv", index=False)

# ---------------------------------------------------------------- exposure bias
print("\n=== strategy trade mix by regime (share of its own trades) ===")
mix = pd.crosstab(m.strategy, m.regime_trend_vol, normalize="index").round(2)
print(mix.to_string())

print("\n=== LONGS vs SHORTS in rank window (all trades) ===")
for lab, g in (("all", m), ("shorts", m[m.is_short]), ("longs", m[~m.is_short])):
    print(f"  {lab:7s} n={len(g):3d} tot_pr={g.profit_ratio.sum():+.3f} "
          f"mean={g.profit_ratio.mean():+.4f} pf={pf(g.profit_ratio.to_numpy(float)):.2f} "
          f"wr={(g.profit_ratio>0).mean():.3f}")

print("\n=== BASELINE note: share of rank trades that are SHORTS: %.1f%% ==="
      % (100 * m.is_short.mean()))
print("regime-level pooled short PF vs long PF (deduped):")
for comp in ("regime_trend_vol", "trend", "vol", "funding"):
    print(f"-- {comp}")
    for rg, g in ded.groupby(comp):
        print(f"   {rg:28s} n={len(g):3d} short_n={int(g.is_short.sum()):3d} "
              f"short_pf={pf(g[g.is_short].profit_ratio.to_numpy(float)):6.2f} "
              f"long_n={int((~g.is_short).sum()):3d} "
              f"long_pf={pf(g[~g.is_short].profit_ratio.to_numpy(float)):6.2f} "
              f"hours30d={int((w30[comp] == rg).sum())}")

json.dump(dict(persistence=P.to_dict(orient="records"),
               dup_pairs=[list(d) for d in dups],
               strat_regime=S.to_dict(orient="records"),
               strat_trend=ST.to_dict(orient="records"),
               four_h=pd.crosstab(w30.trend, w30.trend4h).to_dict()),
          open(f"{OUT}/stats2.json", "w"), indent=1, default=float)
print("\nwrote stats2.json")
