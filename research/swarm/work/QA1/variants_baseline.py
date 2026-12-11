"""QA1: per-variant stats, exit reasons, direction-matched baseline (SIMULATION ONLY)."""
import pandas as pd, numpy as np, os
from scipy import stats

ROOT = os.path.expanduser("~/Downloads/Algotrading")
df = pd.read_csv(f"{ROOT}/research/swarm/data/trades.csv")
fam = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_rows.csv")
ded = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_unique.csv")
rank = df[df.phase == "rank"]

def pf(s):
    return s[s > 0].sum() / abs(s[s <= 0].sum()) if (s <= 0).any() else np.inf

print("=== per-variant (all rows, overlapping entries) ===")
for s, g in fam.groupby("strategy"):
    print(f"{s:32s} n={len(g):3d} nwin={int(g.win.sum()):3d} wr={g.win.mean():.3f} pf={pf(g.profit_ratio):.2f} "
          f"avg={g.profit_ratio.mean():+.4f} tot={g.profit_ratio.sum():+.3f} med_dur={g.trade_duration.median():.0f}")

print("\n=== exit reasons by variant ===")
t = fam.groupby(["strategy", "exit_reason"]).agg(n=("profit_ratio", "size"), wr=("win", "mean"),
                                                 avg=("profit_ratio", "mean"), tot=("profit_ratio", "sum"))
print(t.round(4).to_string())

print("\n=== MFE / MAE ===")
for s, g in fam.groupby("strategy"):
    w = g[g.win == 1]; l = g[g.win == 0]
    print(f"{s:32s} MFE win med={w.mfe_price_pct.median():.2f} mean={w.mfe_price_pct.mean():.2f} max={g.mfe_price_pct.max():.2f} | "
          f"MAE loss med={l.mae_price_pct.median():.2f} mean={l.mae_price_pct.mean():.2f} | "
          f"MFE loss med={l.mfe_price_pct.median():.2f} | giveback win med={ (w.mfe_price_pct - w.px_ret*100).median():.2f}")

print("\n=== family unique: winners giveback ===")
w = ded[ded.win == 1].copy()
w["giveback_pct"] = w.mfe_price_pct - w.px_ret * 100
w["capture"] = w.px_ret * 100 / w.mfe_price_pct.replace(0, np.nan)
print(w.giveback_pct.describe(percentiles=[.25, .5, .75, .9]).round(2).to_string())
print("capture ratio med", round(w.capture.median(), 3), "mean", round(w.capture.mean(), 3))
print("MFE max family unique %.2f  p90 %.2f  p95 %.2f" % (ded.mfe_price_pct.max(), ded.mfe_price_pct.quantile(.9), ded.mfe_price_pct.quantile(.95)))
print("trades with MFE>=5%%: %d, >=8%%: %d, >=12%%: %d, >=20%%: %d" % (
    (ded.mfe_price_pct >= 5).sum(), (ded.mfe_price_pct >= 8).sum(), (ded.mfe_price_pct >= 12).sum(), (ded.mfe_price_pct >= 20).sum()))

print("\n=== losers: could a profit-lock / target have saved them? ===")
l = ded[ded.win == 0]
for x in [2, 3, 4, 5, 6]:
    print(f"losers with MFE>={x}%: {int((l.mfe_price_pct >= x).sum())}/{len(l)}  "
          f"(their mean MAE {l[l.mfe_price_pct>=x].mae_price_pct.mean():.2f}%)")

print("\n=== baseline: all rank shorts ===")
sh = rank[rank.is_short == 1]
print("n", len(sh), "wr", round(sh.win.mean(), 3), "pf", round(pf(sh.profit_ratio), 3))
print(sh.groupby("pair").agg(n=("win", "size"), wr=("win", "mean"), avg=("profit_ratio", "mean"),
                             tot=("profit_ratio", "sum")).round(4).to_string())
print("\nbaseline feature AUC (win vs loss, all rank shorts):")
for f in ["rsi14", "adx14", "atr_pct", "dist_ema50_pct", "ret_24h_pct", "ret_4h_pct", "vol_z20"]:
    xw = sh.loc[sh.win == 1, f].dropna(); xl = sh.loc[sh.win == 0, f].dropna()
    p = stats.mannwhitneyu(xw, xl).pvalue
    aucv = stats.mannwhitneyu(xw, xl).statistic / (len(xw) * len(xl))
    print(f"  {f:16s} auc={aucv:.3f} p={p:.4f} meanW={xw.mean():.3f} meanL={xl.mean():.3f}")
print("\nbaseline hour buckets:")
sh = sh.copy(); sh["hb"] = pd.cut(sh.hour_utc, [-1, 5, 11, 17, 23], labels=["00-05", "06-11", "12-17", "18-23"])
print(sh.groupby("hb", observed=True).agg(n=("win", "size"), wr=("win", "mean"), avg=("profit_ratio", "mean")).round(3).to_string())

print("\n=== 30d buy&hold per pair (1h candles) ===")
for p in ["SOL", "XRP", "SUI"]:
    c = pd.read_feather(f"{ROOT}/user_data/data/binance/futures/{p}_USDT_USDT-1h-futures.feather").sort_values("date")
    c = c[(c.date >= "2026-10-24") & (c.date <= "2026-11-22 13:00:00+00:00")]
    print(f"{p}: {c.close.iloc[0]:.4f} -> {c.close.iloc[-1]:.4f} = {(c.close.iloc[-1]/c.close.iloc[0]-1)*100:+.2f}% ; min {c.low.min():.4f} max {c.high.max():.4f}")
