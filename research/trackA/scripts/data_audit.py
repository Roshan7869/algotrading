"""A1 data audit: 1h futures/mark/funding coverage for SOL, XRP, SUI.

Writes research/trackA/data_audit.csv and prints a summary.
Partitions are the pre-registered ones from docs/designs/robust-research-v2.md s.3
(end-exclusive).
"""
import json
import os
from datetime import datetime, timezone

import pandas as pd

REPO = "/home/roshan/Downloads/Algotrading"
OUT = os.path.join(REPO, "research", "trackA", "data_audit.csv")

SOURCES = {
    "main": os.path.join(REPO, "user_data/data/binance/futures"),
    "bt30d": os.path.join(REPO, "user_data/backtest_results/sol-xrp-sui-30d-20261122/data/futures"),
}
PAIRS = ["SOL_USDT_USDT", "XRP_USDT_USDT", "SUI_USDT_USDT"]
KINDS = ["futures", "mark", "funding_rate"]
TF = "1h"

PARTITIONS = [
    ("TRAIN", "2025-03-01", "2025-11-01"),
    ("VALIDATION", "2025-11-04", "2026-05-17"),
    ("HOLDOUT_B", "2026-09-01", "2026-11-22"),
]
H = pd.Timedelta(hours=1)


def load(path):
    df = pd.read_feather(path)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], utc=True)
    return df.sort_values("date").reset_index(drop=True)


rows = []
frames = {}
for src, d in SOURCES.items():
    for p in PAIRS:
        for k in KINDS:
            f = os.path.join(d, f"{p}-{TF}-{k}.feather")
            if not os.path.exists(f):
                rows.append(dict(source=src, pair=p, kind=k, path=f, exists=False,
                                 rows=0, first="", last="", median_bar_s="", max_gap_h=""))
                continue
            df = load(f)
            dt = df["date"].diff().dt.total_seconds().dropna()
            frames[(src, p, k)] = df
            rows.append(dict(
                source=src, pair=p, kind=k, path=f, exists=True, rows=len(df),
                first=df["date"].iloc[0].strftime("%Y-%m-%d %H:%M:%S"),
                last=df["date"].iloc[-1].strftime("%Y-%m-%d %H:%M:%S"),
                median_bar_s=int(dt.median()) if len(dt) else "",
                max_gap_h=round(float(dt.max()) / 3600.0, 2) if len(dt) else "",
            ))

audit = pd.DataFrame(rows)
audit.to_csv(OUT, index=False)

print("=== %s ===" % OUT)
print(audit[["source", "pair", "kind", "exists", "rows", "first", "last", "median_bar_s", "max_gap_h"]].to_string(index=False))

KIND_STEP_H = {"futures": 1, "mark": 1, "funding_rate": 8}

# ---- partition coverage: contiguous grid at each kind's native step, bars in [start, end) ----
print("\n=== partition coverage (bars present / expected at native step, contiguity) ===")
cov = []
for src in SOURCES:
    for p in PAIRS:
        for name, s, e in PARTITIONS:
            start = pd.Timestamp(s, tz="UTC")
            end = pd.Timestamp(e, tz="UTC")
            hours = int((end - start) / H)
            rec = dict(source=src, pair=p, partition=name, start=s, end=e, window_hours=hours)
            for k in KINDS:
                step = pd.Timedelta(hours=KIND_STEP_H[k])
                expected = int(hours / KIND_STEP_H[k])
                rec[f"{k}_expected"] = expected
                df = frames.get((src, p, k))
                if df is None:
                    rec[f"{k}_bars"] = 0
                    rec[f"{k}_cov_pct"] = 0.0
                    rec[f"{k}_contiguous"] = False
                    continue
                sub = df[(df["date"] >= start) & (df["date"] < end)]["date"]
                n = len(sub)
                contig = False
                if n >= 2:
                    diffs = sub.diff().dropna()
                    contig = bool((diffs == step).all()) and n >= expected
                elif n == 1:
                    contig = False
                rec[f"{k}_bars"] = n
                rec[f"{k}_cov_pct"] = round(100.0 * n / expected, 2)
                rec[f"{k}_contiguous"] = contig
            rec["all_contiguous"] = all(rec[f"{k}_contiguous"] for k in KINDS)
            cov.append(rec)

c = pd.DataFrame(cov)
print(c.to_string(index=False))
c.to_csv(os.path.join(REPO, "research", "trackA", "data_audit_partitions.csv"), index=False)

# ---- where is the VALIDATION window actually available? ----
print("\n=== per pair: available span per source (1h futures) ===")
for src in SOURCES:
    for p in PAIRS:
        df = frames.get((src, p, "futures"))
        if df is None:
            print(f"{src:6s} {p:12s} MISSING")
            continue
        print(f"{src:6s} {p:12s} {df['date'].iloc[0]}  ->  {df['date'].iloc[-1]}  n={len(df)}")

print("\n=== uncovered hours inside VALIDATION 2025-11-04 -> 2026-05-17 (main) ===")
for p in PAIRS:
    df = frames.get(("main", p, "futures"))
    if df is None:
        continue
    start = pd.Timestamp("2025-11-04", tz="UTC")
    end = pd.Timestamp("2026-05-17", tz="UTC")
    sub = df[(df["date"] >= start) & (df["date"] < end)]["date"]
    expected = pd.date_range(start, end, freq="1h", inclusive="left")
    missing = expected.difference(pd.DatetimeIndex(sub))
    print(f"{p}: present={len(sub)} expected={len(expected)} missing={len(missing)}")
    if len(missing):
        print("   first 5 missing:", [str(x) for x in missing[:5]])
        print("   last 5 missing: ", [str(x) for x in missing[-5:]])
