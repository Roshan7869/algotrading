"""Load and merge: fix the mark splice (8h mark pre-2026-04-07 + 1h mark after) and
re-save the merged feathers. SIMULATION ONLY.

Funding splice verified: 8h funding 2025-02-01 -> 2026-05-06 + 1h funding 2026-04-07 -> end,
concatenated and forward-filled onto the 1h grid — coverage 100% (checked in 00_load output).
Mark: 8h mark 2025-02-01 -> 2026-05-06 + 1h mark 2026-04-07 -> end, same treatment.
"""
import pandas as pd, numpy as np, os

BASE = "/home/roshan/Downloads/Algotrading"
DATA = f"{BASE}/user_data/data/binance/futures"
OUT = f"{BASE}/research/swarm/work/W3/out"
PAIRS = ["SOL", "XRP", "SUI"]
START = pd.Timestamp("2025-02-01", tz="UTC")
END = pd.Timestamp("2026-11-23", tz="UTC")

for p in PAIRS:
    px = pd.read_feather(f"{DATA}/{p}_USDT_USDT-1h-futures.feather")
    m1 = pd.read_feather(f"{DATA}/{p}_USDT_USDT-1h-mark.feather")
    m8 = pd.read_feather(f"{DATA}/{p}_USDT_USDT-8h-mark.feather")
    f1 = pd.read_feather(f"{DATA}/{p}_USDT_USDT-1h-funding_rate.feather")
    f8 = pd.read_feather(f"{DATA}/{p}_USDT_USDT-8h-funding_rate.feather")
    for df in (px, m1, m8, f1, f8):
        df.rename(columns={df.columns[0]: "date"}, inplace=True)
        df["date"] = pd.to_datetime(df["date"], utc=True)
    px = px.sort_values("date").drop_duplicates("date")
    mark = pd.concat([m8[["date", "close"]], m1[["date", "close"]]]).sort_values("date") \
            .drop_duplicates("date").rename(columns={"close": "mark"})
    fund = pd.concat([f8[["date", "open"]], f1[["date", "open"]]]).sort_values("date") \
            .drop_duplicates("date").rename(columns={"open": "funding"})
    # merge_asof backward: last known mark/funding at each bar (8h values ffill across their window)
    px = pd.merge_asof(px, mark, on="date", direction="backward")
    px = pd.merge_asof(px, fund, on="date", direction="backward")
    # sanity: premium = (close - mark)/mark
    px["prem_pct"] = (px["close"] - px["mark"]) / px["mark"] * 100.0
    px = px[(px["date"] >= START) & (px["date"] <= END)].reset_index(drop=True)
    bad = px[px["prem_pct"].abs() > 20]
    print(f"{p}: mark pre-first-1h-bar sample prem% "
          f"{px.loc[px.date < '2026-04-07','prem_pct'].abs().median():.3f} median; "
          f"bars |prem|>20%: {len(bad)}")
    px["ret"] = px["close"].pct_change()
    px["range_pct"] = (px["high"] - px["low"]) / px["close"] * 100.0
    px["hi_gap_pct"] = (px["high"] - px["close"].shift(1)) / px["close"].shift(1) * 100.0
    px["lo_gap_pct"] = (px["low"] - px["close"].shift(1)) / px["close"].shift(1) * 100.0
    px["vol21"] = px["ret"].rolling(21).std() * 100.0
    px["vol63"] = px["ret"].rolling(63).std() * 100.0
    px["range21"] = px["range_pct"].rolling(21).mean()
    px["ewma_vol"] = px["ret"].ewm(halflife=42).std() * 100.0
    hi4 = px["high"].rolling(4).max().shift(-4)
    lo4 = px["low"].rolling(4).min().shift(-4)
    px["adv4h_short_pct"] = (hi4 / px["close"] - 1.0) * 100.0   # adverse up-move vs short opened at close
    px["adv4h_long_pct"] = (lo4 / px["close"] - 1.0) * 100.0
    px.to_feather(f"{OUT}/{p}_1h_merged.feather")
    print(f"   {p}: rows={len(px)} {px.date.min()} -> {px.date.max()} "
          f"mark_cov={px.mark.notna().mean():.3f} fund_cov={px.funding.notna().mean():.3f}")
    print(px[["date","close","mark","prem_pct","funding"]].head(2).to_string())
    print(px[["date","close","mark","prem_pct","funding"]].tail(2).to_string())
