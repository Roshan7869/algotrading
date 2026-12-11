#!/usr/bin/env python3
# W3 probe 1: data inventory, cross-pair correlation, vol stats, funding coverage, regime shares.
# SIMULATION ONLY — read-only pandas over user_data feathers. No backtests, no orders.
import pandas as pd, numpy as np, json, glob, os

DATA = "/home/roshan/Downloads/Algotrading/user_data/data/binance"
FUT = f"{DATA}/futures"
OUT = {}

def load(sym, tf="1h"):
    df = pd.read_feather(f"{FUT}/{sym}_USDT_USDT-{tf}-futures.feather")
    df["date"] = pd.to_datetime(df["date"], utc=True)
    return df.set_index("date")

pairs = ["SOL", "XRP", "SUI", "BTC"]
px = {}
for s in pairs:
    df = load(s)
    px[s] = df["close"]
    OUT[f"{s}_1h_range"] = [str(df.index[0]), str(df.index[-1]), len(df)]
    if s in ("SOL", "XRP", "SUI"):
        for tf in ("4h", "5m", "15m"):
            p = f"{FUT}/{s}_USDT_USDT-{tf}-futures.feather"
            if os.path.exists(p):
                d2 = pd.read_feather(p)
                OUT[f"{s}_{tf}_range"] = [str(pd.to_datetime(d2['date'].iloc[0])),
                                          str(pd.to_datetime(d2['date'].iloc[-1])), len(d2)]
        for tf in ("1h-funding_rate", "8h-funding_rate"):
            p = f"{FUT}/{s}_USDT_USDT-{tf}.feather"
            if os.path.exists(p):
                fr = pd.read_feather(p)
                frd = pd.to_datetime(fr["date"], utc=True)
                OUT[f"{s}_{tf}_range"] = [str(frd.min()), str(frd.max()), len(fr)]
                if s != "BTC":
                    frs = pd.Series(fr["open"].values if "open" in fr else fr.iloc[:, 1].values,
                                    index=frd)
                    OUT[f"{s}_{tf}_stats"] = {
                        "mean_ann_pct": round(float(frs.mean()) * 8760, 2) if tf.startswith("1h") else round(float(frs.mean()) * 365 * 3, 2),
                        "pct_neg": round(float((frs < 0).mean()) * 100, 1),
                        "p05": float(frs.quantile(0.05)), "p50": float(frs.median()),
                        "p95": float(frs.quantile(0.95)),
                    }

# OOS window
W0, W1 = "2025-02-01", "2026-10-23"
closes = pd.DataFrame({s: px[s] for s in pairs}).loc[W0:W1]
rets = np.log(closes).diff().dropna()

# B&H over OOS
for s in ("SOL", "XRP", "SUI"):
    c = closes[s].dropna()
    OUT[f"{s}_bh_oos_pct"] = round(float((c.iloc[-1] / c.iloc[0] - 1) * 100), 1)

# --- correlation structure (assumption 5) ---
r3 = rets[["SOL", "XRP", "SUI"]].dropna()
corr = r3.corr()
OUT["corr_1h_full"] = corr.round(3).to_dict()
# 30d rolling corr SOL-XRP etc.
roll = r3["SOL"].rolling(720).corr(r3["XRP"])
OUT["roll30d_corr_SOL_XRP"] = {"mean": round(float(roll.mean()), 3), "p10": round(float(roll.quantile(0.1)), 3),
                               "p90": round(float(roll.quantile(0.9)), 3)}
roll2 = r3["SOL"].rolling(720).corr(r3["SUI"])
OUT["roll30d_corr_SOL_SUI"] = {"mean": round(float(roll2.mean()), 3)}
roll3 = r3["XRP"].rolling(720).corr(r3["SUI"])
OUT["roll30d_corr_XRP_SUI"] = {"mean": round(float(roll3.mean()), 3)}

# eigenvalue concentration -> effective bets
ev = np.linalg.eigvalsh(corr.values)
lam1 = ev.max() / ev.sum()
eff = (ev.sum() ** 2) / (ev ** 2).sum()   # participation ratio -> effective independent bets
OUT["corr_eig"] = {"top_eig_share": round(float(lam1), 3), "eff_independent_bets": round(float(eff), 2)}

# 4h and 1d correlation (lower sampling noise)
c4 = closes.resample("4h").last()
r4 = np.log(c4[["SOL", "XRP", "SUI"]]).diff().dropna()
OUT["corr_4h"] = r4.corr().round(3).to_dict()

# BTC correlation
OUT["corr_SOL_BTC_1h"] = round(float(rets["SOL"].corr(rets["BTC"])), 3)
OUT["corr_XRP_BTC_1h"] = round(float(rets["XRP"].corr(rets["BTC"])), 3)

# --- vol stats (vol targeting feasibility) ---
rv24 = (r3 ** 2).rolling(24).sum().pipe(np.sqrt) * 100  # daily vol %
rv24d = {}
for s in ("SOL", "XRP", "SUI"):
    v = rv24[s].dropna()
    rv24d[s] = {"p10": round(float(v.quantile(0.10)), 2), "p50": round(float(v.quantile(0.50)), 2),
                "p90": round(float(v.quantile(0.90)), 2), "mean": round(float(v.mean()), 2)}
OUT["rv24_daily_pct"] = rv24d
# vol-of-vol and autocorr -> how predictable is vol
OUT["rv24_autocorr_lag1h"] = round(float(rv24.apply(lambda c: c.autocorr(1)).mean()), 3)
OUT["rv24_autocorr_lag24h"] = round(float(rv24.apply(lambda c: c.autocorr(24)).mean()), 3)
# EWMA(0.94) vol forecast accuracy (harvey). root mean squared error vs realized
ew = r3.pow(2).ewm(alpha=0.06).sum().pipe(np.sqrt).shift(1) * 100  # 1-step ahead daily vol proxy
valid = (~ew.isna()) & (~rv24.isna())
err = (ew[valid] - rv24[valid]) ** 2
OUT["ewma_vol_rmse_daily_pct"] = round(float(np.sqrt(err.mean().mean())), 2)
# stake multiplier distribution if targeting 1.5% daily vol with 30d cap
tgt = 1.5
mult = (tgt / ew).clip(0.1, 2.0)
OUT["voltgt_mult"] = {"mean": round(float(mult.mean().mean()), 2),
                      "p10": round(float(mult.quantile(0.1).mean()), 2),
                      "p90": round(float(mult.quantile(0.9).mean()), 2),
                      "pct_clipped_low": round(float((ew > tgt * 10).mean().mean() * 100), 1),
                      "pct_clipped_high": round(float((ew < tgt / 2).mean().mean() * 100), 1)}

# --- regime shares on full OOS (rule-based trend+vol from the brief) ---
def regime_labels(c):
    out = pd.DataFrame(index=c.index)
    ema50 = c.ewm(span=50, adjust=False).mean()
    ema200 = c.ewm(span=200, adjust=False).mean()
    out["trend"] = np.where(c > ema200, np.where(ema50 > ema200, 1, 0),
                            np.where(ema50 < ema200, -1, 0))
    return out

for s in ("SOL", "XRP", "SUI", "BTC"):
    lab = regime_labels(closes[s].dropna())
    vals, cnts = np.unique(lab["trend"].values, return_counts=True)
    OUT[f"{s}_trend_share_oos"] = {int(v): round(float(c / len(lab) * 100), 1) for v, c in zip(vals, cnts)}

# combined book-level 'bull gate' share: BTC trend_up AND SOL trend_up
btc_lab = regime_labels(closes["BTC"].dropna())["trend"].reindex(closes.index).ffill()
sol_lab = regime_labels(closes["SOL"].dropna())["trend"].reindex(closes.index).ffill()
xrp_lab = regime_labels(closes["XRP"].dropna())["trend"].reindex(closes.index).ffill()
bull = (btc_lab == 1) & (sol_lab == 1)
OUT["both_btc_sol_trendup_share_pct"] = round(float(bull.mean() * 100), 1)
any_up = (sol_lab == 1) | (xrp_lab == 1)
OUT["any_pair_trendup_share_pct"] = round(float(any_up.mean() * 100), 1)

# spot data for basis
for s, fn in (("SOL", "SOL_USDT-1h"), ("XRP", "XRP_USDT-1h"), ("BTC", "BTC_USDT-1h")):
    p = f"{DATA}/spot/{fn}.feather"
    if os.path.exists(p):
        sp = pd.read_feather(p)
        spd = pd.to_datetime(sp["date"], utc=True)
        OUT[f"spot_{s}_range"] = [str(spd.min()), str(spd.max()), len(sp)]
    else:
        OUT[f"spot_{s}_range"] = "MISSING"
# SUI spot?
OUT["spot_SUI"] = "PRESENT" if os.path.exists(f"{DATA}/spot/SUI_USDT-1h.feather") else "MISSING"

print(json.dumps(OUT, indent=1, default=str))
with open("/home/roshan/Downloads/Algotrading/research/swarm/work/W3/probe1_out.json", "w") as f:
    json.dump(OUT, f, indent=1, default=str)
