"""REG: map rank-phase trades onto causal market regimes (SIMULATION ONLY).

Reads   user_data/data/binance/futures/{SYM}_USDT_USDT-1h-futures.feather
        user_data/data/binance/futures/{SYM}_USDT_USDT-1h-funding_rate.feather
        research/swarm/data/trades.csv
Writes  research/swarm/work/REG/regimes.feather, trades_regime.csv, stats.json
"""
from __future__ import annotations
import json, os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regime import classify_frame  # noqa: E402

ROOT = "/home/roshan/Downloads/Algotrading"
FUT = f"{ROOT}/user_data/data/binance/futures"
OUT = f"{ROOT}/research/swarm/work/REG"
SYMS = ["SOL", "XRP", "SUI"]
LOOKBACK_D = 90
RNG = np.random.default_rng(7)


# ------------------------------------------------------------------ stats helpers
def pf(pr: np.ndarray) -> float:
    pos = pr[pr > 0].sum()
    neg = -pr[pr < 0].sum()
    if neg == 0:
        return np.inf if pos > 0 else np.nan
    return float(pos / neg)


def wilson(k: int, n: int, z: float = 1.959964):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def boot_pf(pr: np.ndarray, B: int = 2000):
    if len(pr) < 5:
        return (np.nan, np.nan)
    vals = np.empty(B)
    n = len(pr)
    for i in range(B):
        vals[i] = pf(pr[RNG.integers(0, n, n)])
    vals = vals[np.isfinite(vals)]
    if len(vals) < B * 0.9:
        return (np.nan, np.nan)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))


def boot_mean(pr: np.ndarray, B: int = 2000):
    if len(pr) < 5:
        return (np.nan, np.nan)
    n = len(pr)
    m = np.array([pr[RNG.integers(0, n, n)].mean() for _ in range(B)])
    return (float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)))


def summ(pr: pd.Series, label: str):
    a = pr.to_numpy(float)
    n = len(a)
    k = int((a > 0).sum())
    lo, hi = wilson(k, n)
    plo, phi = boot_pf(a)
    mlo, mhi = boot_mean(a)
    return dict(scope=label, n=n, winrate=k / n if n else np.nan,
                wr_lo=lo, wr_hi=hi, pf=pf(a), pf_lo=plo, pf_hi=phi,
                mean_pr=float(a.mean()) if n else np.nan, m_lo=mlo, m_hi=mhi,
                total_pr=float(a.sum()) if n else np.nan)


# ------------------------------------------------------------------ 1. regimes
def load(sym):
    x = pd.read_feather(f"{FUT}/{sym}_USDT_USDT-1h-futures.feather")
    f = pd.read_feather(f"{FUT}/{sym}_USDT_USDT-1h-funding_rate.feather")
    return x, f


btc = pd.read_feather(f"{FUT}/BTC_USDT_USDT-1h-futures.feather")
frames = []
for s in SYMS:
    x, f = load(s)
    fr = classify_frame(x, funding=f, btc=btc)
    fr["sym"] = s
    fr = fr[fr.index >= fr.index.max() - pd.Timedelta(days=LOOKBACK_D)]
    frames.append(fr.reset_index().rename(columns={"index": "date"}))
reg = pd.concat(frames, ignore_index=True)
reg["date"] = pd.to_datetime(reg["date"], utc=True)
reg.to_feather(f"{OUT}/regimes.feather")
print("regime rows", len(reg), "span", reg.date.min(), reg.date.max())

end = reg.date.max()
w30 = reg[reg.date >= end - pd.Timedelta(days=30)]
w90 = reg

hours = []
for w, name in ((w90, "90d"), (w30, "30d")):
    g = w.groupby("regime").size().rename("hours").reset_index()
    g["window"] = name
    g["pct"] = 100 * g.hours / len(w)
    hours.append(g)
hours = pd.concat(hours)
print("\n=== hours per composite regime ===")
print(hours.pivot_table(index="regime", columns="window",
                        values=["hours", "pct"]).to_string())

for comp in ("trend", "vol", "funding"):
    hh = []
    for w, name in ((w90, "90d"), (w30, "30d")):
        g = w.groupby(comp).size().rename("hours").reset_index()
        g["window"] = name
        g["pct"] = 100 * g.hours / len(w)
        hh.append(g)
    print(f"\n=== component: {comp} ===")
    print(pd.concat(hh).pivot_table(index=comp, columns="window",
                                    values=["hours", "pct"]).to_string())

# ------------------------------------------------------------------ 2. join trades
t = pd.read_csv(f"{ROOT}/research/swarm/data/trades.csv")
r = t[t.phase == "rank"].copy()
r["open_date"] = pd.to_datetime(r["open_date"], utc=True)
r["close_date"] = pd.to_datetime(r["close_date"], utc=True)

# last 1h bar that CLOSED strictly before entry == bar open <= open_date - 1h
r["bar_date"] = r["open_date"] - pd.Timedelta(hours=1)
reg_sorted = reg.sort_values("date")
m = pd.merge_asof(r.sort_values("bar_date"), reg_sorted,
                  left_on="bar_date", right_on="date", by="sym",
                  direction="backward", tolerance=pd.Timedelta(hours=2),
                  suffixes=("", "_rg"))
print("\njoined", m.regime.notna().sum(), "of", len(m))

# validation: pre-entry close in trades.csv should equal the candle close at bar_date
chk = (m["prev_close"] - m["close"]).abs() / m["prev_close"]
print("join check: |prev_close - candle close| median %.3g, >0.5%% of rows: %d"
      % (np.nanmedian(chk), int((chk > 0.005).sum())))

m.to_csv(f"{OUT}/trades_regime.csv", index=False)

# ------------------------------------------------------------------ 3. stats
res = {}
rows = []

# pooled (deduped) per regime
ded = m.drop_duplicates(subset=["sym", "open_date", "is_short"])
print("\npooled dedupe:", len(m), "->", len(ded))
rows.append(summ(ded.profit_ratio, "ALL|pooled"))
for lev, name in ((True, "ALL|shorts"), (False, "ALL|longs")):
    rows.append(summ(ded[ded.is_short == lev].profit_ratio, name))

print("\n=== pooled by composite regime (deduped) ===")
reg_rows = []
for rg, g in ded.groupby("regime"):
    d = summ(g.profit_ratio, rg)
    d["shorts_n"] = int(g.is_short.sum()); d["longs_n"] = int((~g.is_short).sum())
    d["short_pf"] = pf(g[g.is_short].profit_ratio.to_numpy(float))
    d["long_pf"] = pf(g[~g.is_short].profit_ratio.to_numpy(float))
    d["hours_30d"] = int(w30[w30.regime == rg].shape[0])
    reg_rows.append(d)
R = pd.DataFrame(reg_rows).sort_values("n", ascending=False)
print(R.to_string(index=False, float_format=lambda v: f"{v:,.3f}"))

print("\n=== pooled by trend only ===")
T = pd.DataFrame([summ(g.profit_ratio, rg) for rg, g in ded.groupby("trend")])
print(T.to_string(index=False, float_format=lambda v: f"{v:,.3f}"))

print("\n=== pooled by vol / funding components ===")
for comp in ("vol", "funding"):
    print(pd.DataFrame([summ(g.profit_ratio, rg) for rg, g in ded.groupby(comp)])
          .to_string(index=False, float_format=lambda v: f"{v:,.3f}"))

# per strategy x regime
print("\n=== per strategy x trend x vol ===")
S = []
for (st, tv), g in ded.groupby(["strategy", "regime_trend_vol"]):
    d = summ(g.profit_ratio, f"{st}|{tv}")
    d["strategy"] = st; d["regime"] = tv; d["n_short"] = int(g.is_short.sum())
    S.append(d)
S = pd.DataFrame(S)
S["flag"] = np.where(S.n < 15, "UNTESTED",
                     np.where(S.pf_lo > 1.0, "ON",
                              np.where(S.pf_hi < 1.0, "OFF", "WEAK")))
S = S.sort_values(["regime", "pf"], ascending=[True, False])
print(S[["strategy", "regime", "n", "n_short", "winrate", "wr_lo", "wr_hi",
         "pf", "pf_lo", "pf_hi", "mean_pr", "flag"]]
      .to_string(index=False, float_format=lambda v: f"{v:,.3f}"))
S.to_csv(f"{OUT}/strategy_by_regime.csv", index=False)

# strategy overall in window (for comparison)
print("\n=== per strategy overall (rank window) ===")
OV = pd.DataFrame([summ(g.profit_ratio, st) for st, g in ded.groupby("strategy")])
print(OV.sort_values("pf", ascending=False).to_string(index=False,
      float_format=lambda v: f"{v:,.3f}"))

# never-traded regimes
present = set(w30.regime.unique())
traded = set(ded.regime.unique())
print("\nregimes present in 30d:", len(present), "| regimes traded:", len(traded))
print("NEVER TRADED (present in 30d, zero trades):", sorted(present - traded))
print("regimes in 90d but absent from 30d:", sorted(set(w90.regime.unique()) - present))

# time-in-market: share of hours with an open trade per regime (exposure skew)
print("\n=== trades per 100 regime-hours (30d) ===")
cnt = ded.groupby("regime").size().rename("trades")
hh = w30.groupby("regime").size().rename("hours")
sk = pd.concat([cnt, hh], axis=1).fillna(0)
sk["per100h"] = 100 * sk.trades / sk.hours
print(sk.sort_values("per100h", ascending=False).to_string())

res["hours"] = hours.to_dict(orient="records")
res["regime_stats"] = R.to_dict(orient="records")
res["trend_stats"] = T.to_dict(orient="records")
res["strategy_regime"] = S.to_dict(orient="records")
res["overall"] = OV.to_dict(orient="records")
res["never_traded_30d"] = sorted(present - traded)
res["present_30d"] = sorted(present)
res["present_90d"] = sorted(set(w90.regime.unique()))
res["skew"] = sk.reset_index().to_dict(orient="records")
json.dump(res, open(f"{OUT}/stats.json", "w"), indent=1, default=float)
print("\nwrote", OUT)
