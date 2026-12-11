"""W3-RISK measurement 3: funding per-print distribution + funding-conditional forward returns
(squeeze risk), and premium/mark dislocation on the TRUE 1h-mark segment only.
SIMULATION ONLY.
"""
import pandas as pd, numpy as np

BASE = "/home/roshan/Downloads/Algotrading"
DATA = f"{BASE}/user_data/data/binance/futures"
OUT = f"{BASE}/research/swarm/work/W3/out"
PAIRS = ["SOL", "XRP", "SUI"]

def q(s, qs=(0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 1.0)):
    return {f"q{int(round(q_*100)) if q_<1 else 'max'}": round(float(s.quantile(q_)), 6) for q_ in qs}

print("=" * 100)
print("A. FUNDING PER PRINT (8h cadence in both files; prints = all rows)")
for p in PAIRS:
    f8 = pd.read_feather(f"{DATA}/{p}_USDT_USDT-8h-funding_rate.feather")
    f1 = pd.read_feather(f"{DATA}/{p}_USDT_USDT-1h-funding_rate.feather")
    for df in (f8, f1):
        df.rename(columns={df.columns[0]: "date"}, inplace=True)
        df["date"] = pd.to_datetime(df["date"], utc=True)
    prints = pd.concat([f8[["date", "open"]], f1[["date", "open"]]]).sort_values("date") \
              .drop_duplicates("date").rename(columns={"open": "rate"})
    prints = prints[(prints.date >= "2025-02-01") & (prints.date <= "2026-11-23")]
    d = prints.date.diff().dt.total_seconds() / 3600
    print(f"\n{p}: n_prints={len(prints)} cadence median={d.median():.0f}h  {prints.date.min()} -> {prints.date.max()}")
    print(f"   rate/print: {q(prints.rate)}")
    print(f"   mean={prints.rate.mean():.6f}/8h -> annualized {prints.rate.mean()*3*365*100:+.2f}%/yr")
    r = prints.rate
    for thr in (0.0001, 0.0003, 0.0005, 0.00075, 0.001):
        print(f"   rate <= -{thr}: {(r <= -thr).sum():4d} prints ({(r <= -thr).mean()*100:.2f}%, "
              f"{(r <= -thr).sum()/ (len(r)/365/24*3):.0f}/yr)   rate >= +{thr}: "
              f"{(r >= thr).sum():4d} ({(r >= thr).mean()*100:.2f}%)")
    # 24h (3-print) and 72h (9-print) rolling cost for a SHORT (pays when negative)
    s24 = r.rolling(3).sum() * 100
    s72 = r.rolling(9).sum() * 100
    print(f"   24h funding P&L for short (%): {q(s24.dropna(),(0.01,0.05,0.5,0.95,0.99,1.0))}")
    print(f"   72h funding P&L for short (%): {q(s72.dropna(),(0.01,0.05,0.5,0.95,0.99,1.0))}")

print("\n" + "=" * 100)
print("B. FUNDING-CONDITIONAL FORWARD RETURNS (does crowded-short funding predict squeezes?)")
for p in PAIRS:
    f8 = pd.read_feather(f"{DATA}/{p}_USDT_USDT-8h-funding_rate.feather")
    f1 = pd.read_feather(f"{DATA}/{p}_USDT_USDT-1h-funding_rate.feather")
    for df in (f8, f1):
        df.rename(columns={df.columns[0]: "date"}, inplace=True)
        df["date"] = pd.to_datetime(df["date"], utc=True)
    prints = pd.concat([f8[["date", "open"]], f1[["date", "open"]]]).sort_values("date") \
              .drop_duplicates("date").rename(columns={"open": "rate"})
    px = pd.read_feather(f"{OUT}/{p}_1h_merged.feather").set_index("date")
    pr = prints.set_index("date").rate
    fwd24 = px.close.shift(-24) / px.close - 1
    fwd4 = px.close.shift(-4) / px.close - 1
    # group hours by current funding regime
    cur = pr.reindex(px.index, method="ffill")
    for lab, msk in [("funding <= -0.0005 (crowded shorts)", cur <= -0.0005),
                     ("funding >= +0.0001 (normal pos)", cur >= 0.0001),
                     ("all hours", pd.Series(True, index=px.index))]:
        m2 = msk.reindex(px.index).fillna(False)
        f24 = fwd24[m2].dropna() * 100
        f4 = fwd4[m2].dropna() * 100
        print(f"{p} {lab}: n={m2.sum():6d}  fwd24h mean {f24.mean():+.2f}% q95 {f24.quantile(0.95):+.2f}% "
              f"q99 {f24.quantile(0.99):+.2f}% max {f24.max():+.2f}%   fwd4h q99 {f4.quantile(0.99):+.2f}%")

print("\n" + "=" * 100)
print("C. PREMIUM / MARK DISLOCATION on TRUE 1h-mark segment (>= 2026-04-07 for SOL/SUI; full for XRP)")
for p in PAIRS:
    m = pd.read_feather(f"{OUT}/{p}_1h_merged.feather")
    seg = m[m.date >= "2026-04-07"]
    pr = seg.prem_pct.dropna()
    print(f"{p} (n={len(pr)}): {q(pr,(0.01,0.05,0.25,0.5,0.75,0.95,0.99,1.0))}")
    print(f"   |prem|>=1%: {(pr.abs()>=1).mean()*100:.2f}%  >=3%: {(pr.abs()>=3).mean()*100:.3f}%  "
         f">=5%: {(pr.abs()>=5).mean()*100:.3f}%")
