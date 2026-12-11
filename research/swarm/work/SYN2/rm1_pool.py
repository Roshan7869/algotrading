"""SYN2 re-measurement, part 1: W2G F2/F4/F5-table/F8/F10/F13/F14 vs research/swarm/data/trades.csv
SIMULATION ONLY. Read-only pandas over existing result files. No freqtrade, no bots, no orders.
Run: nice -n 10 .venv/bin/python research/swarm/work/SYN2/rm1_pool.py
"""
import pandas as pd, numpy as np

ROOT = "/home/roshan/Downloads/Algotrading"
t = pd.read_csv(f"{ROOT}/research/swarm/data/trades.csv", parse_dates=["open_date", "close_date"])

def pf(s):
    s = pd.Series(s)
    gp = s[s > 0].sum(); gl = -s[s <= 0].sum()
    return gp / gl if gl > 0 else np.inf

KEY = ["pair", "open_date", "is_short"]
pool = t[(t.phase == "rank") | ((t.phase == "matrix") & (t.leverage == 1.0))].copy()
sh = pool[pool.is_short].copy()
lo = pool[~pool.is_short].copy()
print(f"pool rows={len(pool)}  shorts={len(sh)}  longs={len(lo)}")
print(f"raw rank longs n={(t.phase=='rank').sum() and len(t[(t.phase=='rank')&(~t.is_short)])}")

# ---- keepers (W2G-F2) ----
fileorder = sh.drop_duplicates(subset=KEY, keep="first")
print("\n[keepers] n / wins / PF")
for name, df in [
    ("file-order (as SYNTHESIS_W1)", fileorder),
    ("sorted open_date,strategy", sh.sort_values(["open_date", "strategy"]).drop_duplicates(subset=KEY, keep="first")),
    ("min-PR keeper", sh.sort_values("profit_ratio").drop_duplicates(subset=KEY, keep="first")),
    ("max-PR keeper", sh.sort_values("profit_ratio", ascending=False).drop_duplicates(subset=KEY, keep="first")),
]:
    print(f"  {name:32s} n={len(df):4d} wins={int(df.win.sum()):4d} PF={pf(df.profit_ratio):.3f}")
meanagg = sh.groupby(KEY, as_index=False)["profit_ratio"].mean()
print(f"  {'mean-aggregate (pre-registered)':32s} n={len(meanagg):4d} PF={pf(meanagg.profit_ratio):.3f}")

print("\n[keeper sleeve composition, file-order keeper]")
print(fileorder.strategy.value_counts().to_string())

# ---- the eight Part-1 filter rows on the file-order keeper ----
E = fileorder
def row(label, keep_mask):
    k = E[keep_mask]; r = E[~keep_mask]
    print(f"  {label:14s} kept n={len(k):4d} wins={int(k.win.sum()):4d} PF={pf(k.profit_ratio):5.2f} "
          f"| removed n={len(r):4d} wins={int(r.win.sum()):4d} PF={pf(r.profit_ratio):5.2f} sum={r.profit_ratio.sum():+.3f}")
    return k, r

print("\n[eight filters on 178 file-order events]")
row("base", pd.Series(True, index=E.index))
k06, r06 = row("not 06-08", ~E.hour_utc.isin([6, 7, 8]))
kadx, radx = row("adx14>=22", E.adx14 >= 22)
kh, rh = row("no harami", E.cdlharami == 0)
ksui, rsui = row("noSUI", ~E.pair.str.contains("SUI"))
kret, rret = row("ret_24h>-3", E.ret_24h_pct > -3)
katr, ratr = row("atr_pct<=1.6", E.atr_pct <= 1.6)
krsi, rrsi = row("rsi14<=45", E.rsi14 <= 45)
kvz, rvz = row("vol_z20>0", E.vol_z20 > 0)

# ---- joint row (W2G-F10) ----
print("\n[joint F1+F2+F3+F4]")
jm = (~E.hour_utc.isin([6, 7, 8])) & (E.adx14 >= 22) & (E.cdlharami == 0) & (~E.pair.str.contains("SUI"))
j = E[jm]
print(f"  joint n={len(j)} wins={int(j.win.sum())} PF={pf(j.profit_ratio):.2f} sum={j.profit_ratio.sum():+.3f} (base sum {E.profit_ratio.sum():+.3f})")
jm2 = jm & (E.ret_24h_pct > -3)
j2 = E[jm2]
print(f"  joint+ret24 n={len(j2)} wins={int(j2.win.sum())} PF={pf(j2.profit_ratio):.2f} sum={j2.profit_ratio.sum():+.3f}")

# ---- hour buckets (W2G-F4) ----
print("\n[hour buckets, removed trades]")
for label, mask in [("06-08", E.hour_utc.isin([6, 7, 8])), ("06-11", E.hour_utc.isin([6, 7, 8, 9, 10, 11])),
                    ("hour 08 only", E.hour_utc == 8)]:
    r = E[mask]
    print(f"  {label:12s} n={len(r):3d} wins={int(r.win.sum()):3d} PF={pf(r.profit_ratio):5.2f} sum={r.profit_ratio.sum():+.3f}")
r68 = E[E.hour_utc.isin([6, 7, 8])]
print("  pair split inside 06-08:")
for p, g in r68.groupby("pair"):
    print(f"    {p:14s} n={len(g):3d} wins={int(g.win.sum())} sum={g.profit_ratio.sum():+.3f} PF={pf(g.profit_ratio):.2f}")

# ---- stop exits (W2G-F8) ----
print("\n[stop_loss exits, pooled 1x data]")
for phase, g in pool[pool.exit_reason == "stop_loss"].groupby("phase"):
    print(f"  phase={phase:8s} n={len(g):3d} median PR={g.profit_ratio.median():+.3f} min={g.profit_ratio.min():+.3f}")
rk = sh[sh.exit_reason == "stop_loss"]
print("  rank stop-loss medians by strategy:")
print(rk.groupby("strategy").profit_ratio.median().round(3).sort_values().to_string())

# ---- longs deduped (W2G-F13) ----
rank_long = t[(t.phase == "rank") & (~t.is_short)]
ded_long = rank_long.drop_duplicates(subset=KEY, keep="first")
print(f"\n[longs] raw rank n={len(rank_long)} PF={pf(rank_long.profit_ratio):.2f} | deduped n={len(ded_long)} "
      f"wins={int(ded_long.win.sum())} PF={pf(ded_long.profit_ratio):.2f}")

# ---- row counts (W2G-F14) ----
print("\n[row counts, rank phase]")
for s in ["BOS_V5_Hyperopt_L", "BOS_V2_Short_SL8_L"]:
    g = t[(t.phase == "rank") & (t.strategy == s)]
    print(f"  {s:24s} rows={len(g):3d} longs={int((~g.is_short).sum()):3d} shorts={int(g.is_short.sum()):3d}")
g = t[(t.phase == "matrix") & (t.leverage == 1.0) & (t.strategy == "BOS_V1_ShortTop9_L")]
print(f"  BOS_V1_ShortTop9_L matrix@1x rows={len(g)} shorts={int(g.is_short.sum())}")
v1keys = set(map(tuple, g[["pair", "open_date"]].values))
v5 = t[(t.phase == "rank") & (t.strategy == "BOS_V5_Hyperopt_L") & (t.is_short)]
v5keys = set(map(tuple, v5[["pair", "open_date"]].values))
print(f"  V1(m@1x) short keys={len(v1keys)}  V5 rank short keys={len(v5keys)}  shared={len(v1keys & v5keys)}")

# ---- data inventory (W2G-F17 / W2A window) ----
print("\n[feather inventory]")
for p in ["SOL", "XRP", "SUI"]:
    d = pd.read_feather(f"{ROOT}/user_data/data/binance/futures/{p}_USDT_USDT-1h-futures.feather")
    d["date"] = pd.to_datetime(d.date, utc=True)
    w = d[(d.date >= "2025-02-01") & (d.date <= "2026-10-23 23:00")]
    a = float(d.close.iloc[0]) if False else None
    i0 = d.date.searchsorted(pd.Timestamp("2025-02-01", tz="UTC"))
    i1 = d.date.searchsorted(pd.Timestamp("2026-10-23", tz="UTC"), side="right")
    c0, c1 = d.close.iat[i0], d.close.iat[i1 - 1]
    print(f"  {p}: first={d.date.min()} last={d.date.max()} bars 2025-02-01..2026-10-23={len(w)} "
          f"close {c0:.4f}->{c1:.4f} ret={(c1/c0-1)*100:+.1f}%")
