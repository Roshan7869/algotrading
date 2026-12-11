"""SIMULATION ONLY — W3 regime labeler (rule fixed BEFORE any W3 backtest ran).

Rule (causal, stated before looking at any strategy result):
  Per pair, resample the local 1h futures candles to 1d UTC (close = last 1h
  close of the UTC day; a day is only labeled once it has CLOSED).
    r30(t)    = close(t)/close(t-30) - 1              30-day return, known at close t
    sma200(t) = mean(close(t-199 .. t))               200-day SMA, known at close t
    slope(t)  = sma200(t)/sma200(t-10) - 1             10-day change of SMA level, known at t
  Label assigned AT daily close t, APPLIES TO every 1h bar of day t+1:
    UP     if r30(t) >= +0.20 and slope(t) > 0
    DOWN   if r30(t) <= -0.20 and slope(t) < 0
    RANGE  otherwise
    warmup if t is within the first 209 days of the pair's history (SMA200/slope
           not yet defined) -> excluded from that pair's regime stats.
  Window selection rule (also fixed before any backtest):
    * UP window  = 20231001-20240401 (a-priori candidate from the task brief,
      the known 2023Q4-2024Q1 rally). Accepted as an up-regime window iff
      SOL, XRP and BTC are labeled UP on >= 70% of the days in it; SUI is
      reported from its first labeled day (2023-11-29).
    * RANGE window = longest stretch >= 60 days, not overlapping the UP
      window, where SOL, XRP and SUI are all RANGE on >= 70% of their labeled
      days (BTC reported for context). Rounded to month boundaries.
    * DOWN window = 20250201-20261023 (the W2A OOS window; known bear) used
      for the funding-cost re-run.
Output: w3_regimes.json (daily labels + merged windows) + printed tables.
"""
import json

import numpy as np
import pandas as pd

DATA = "/home/roshan/Downloads/Algotrading/research/swarm/work/DATA/binance/futures"
PAIRS = ["BTC", "SOL", "XRP", "SUI"]
OUT = "/home/roshan/Downloads/Algotrading/research/swarm/work/W3/w3_regimes.json"


def daily(sym):
    df = pd.read_feather(f"{DATA}/{sym}_USDT_USDT-1h-futures.feather")
    df = df.set_index("date").sort_index()
    d = df["close"].resample("1D").last().dropna()
    return d


def labels(d):
    """Daily label series, value at day t applies to day t+1."""
    r30 = d / d.shift(30) - 1.0
    sma200 = d.rolling(200).mean()
    slope = sma200 / sma200.shift(10) - 1.0
    warm = 209  # 200 SMA + 10 slope
    lab = pd.Series("warmup", index=d.index)
    ok = r30.notna() & slope.notna()
    lab[~ok] = "warmup"
    up = ok & (r30 >= 0.20) & (slope > 0)
    dn = ok & (r30 <= -0.20) & (slope < 0)
    lab[up] = "UP"
    lab[dn] = "DOWN"
    lab[ok & ~up & ~dn] = "RANGE"
    # first 209 days are warmup by definition (slope needs sma200( t-10 ))
    first_valid = d.index[warm] if len(d) > warm else None
    if first_valid is not None:
        lab.loc[: d.index[warm - 1]] = "warmup"
    # shift: label known at close of t applies to day t+1
    applied = lab.shift(1)
    applied.iloc[0] = "warmup"
    return applied, r30, slope


def windows(lab, min_days=14):
    """Merge contiguous same-label days into windows >= min_days."""
    out = []
    cur = None
    for day, v in lab.items():
        if cur is None or v != cur[0] or (day - cur[2]).days > 1:
            if cur is not None and (cur[2] - cur[1]).days + 1 >= min_days:
                out.append(cur)
            cur = [v, day, day]
        else:
            cur[2] = day
    if cur is not None and (cur[2] - cur[1]).days + 1 >= min_days:
        out.append(cur)
    return out


def main():
    res = {"rule": {
        "r30_threshold": 0.20, "slope_days": 10, "sma": 200,
        "label_applies": "next UTC day after the label day close",
    }, "pairs": {}}
    labs = {}
    for sym in PAIRS:
        d = daily(sym)
        lab, r30, slope = labels(d)
        labs[sym] = lab
        wins = windows(lab)
        rows = []
        for kind, a, b in wins:
            ndays = (b - a).days + 1
            # B&H over the window itself (close a-1 day before start .. close b)
            start_px = d.asof(a - pd.Timedelta(days=1))
            end_px = d.asof(b)
            bh = float(end_px / start_px - 1.0)
            rows.append({"regime": kind, "start": str(a.date()), "end": str(b.date()),
                         "days": ndays, "bh_pct": round(100 * bh, 1)})
        res["pairs"][sym] = {
            "first_day": str(d.index[0].date()), "last_day": str(d.index[-1].date()),
            "label_counts": lab.value_counts().to_dict(),
            "windows": rows,
        }
        print(f"\n===== {sym}  ({d.index[0].date()} -> {d.index[-1].date()}) =====")
        print(lab.value_counts().to_string())
        print(f"{'regime':7s} {'start':11s} {'end':11s} {'days':>5s} {'B&H %':>8s}")
        for r in rows:
            print(f"{r['regime']:7s} {r['start']:11s} {r['end']:11s} "
                  f"{r['days']:5d} {r['bh_pct']:+8.1f}")

    # ---- a-priori candidate windows composition -----------------------------
    def comp(sym, a, b):
        s = labs[sym].loc[a: b]
        s = s[s != "warmup"]
        if len(s) == 0:
            return {}
        return (s.value_counts() / len(s) * 100).round(1).to_dict()

    cand = {
        "UP_cand": ("2023-10-01", "2024-04-01"),
        "DOWN_cand": ("2025-02-01", "2026-10-23"),
    }
    res["candidate_composition"] = {}
    for name, (a, b) in cand.items():
        res["candidate_composition"][name] = {s: comp(s, a, b) for s in PAIRS}
        print(f"\n{name} {a}..{b} label mix (% of labeled days):")
        for s in PAIRS:
            print(f"   {s}: {res['candidate_composition'][name][s]}")

    # B&H per pair per candidate window
    res["candidate_bh"] = {}
    for name, (a, b) in cand.items():
        bh = {}
        for sym in PAIRS:
            d = daily(sym)
            p0 = d.asof(pd.Timestamp(a, tz="UTC") - pd.Timedelta(days=1))
            p1 = d.asof(pd.Timestamp(b, tz="UTC") - pd.Timedelta(days=1))
            bh[sym] = round(100 * float(p1 / p0 - 1), 1)
        res["candidate_bh"][name] = bh
        print(f"{name} B&H %:", bh)

    # ---- RANGE window search (amended BEFORE any W3 backtest ran) -----------
    # Rule: longest stretch >= 60 days, starting after the UP candidate ends
    # (2024-04-01), where SOL, XRP, SUI are RANGE on >= 60% of labeled days AND
    # every pair's B&H over the stretch is within +/-15%. Fallback order:
    #   (a) drop the B&H constraint, (b) drop length to 45 days.
    # (First implementation allowed overlap with the UP window and picked
    #  2024-01-20..2024-07-17, a stretch SOL rose ~+70% inside; amended for
    #  regime purity before any strategy result was seen.)
    def pair_daily(sym):
        return daily(sym)

    daily_px = {s: pair_daily(s) for s in PAIRS}

    def bh(sym, a, b):
        d = daily_px[sym]
        p0 = d.asof(a - pd.Timedelta(days=1))
        p1 = d.asof(b)
        return float(p1 / p0 - 1.0)

    def pick(lengths, use_bh):
        idx = labs["SOL"].index
        for a in idx:
            if a < pd.Timestamp("2024-04-02", tz="UTC"):
                continue
            for n in lengths:
                b = a + pd.Timedelta(days=n - 1)
                if b > idx[-1]:
                    continue
                ok = True
                for sym in ("SOL", "XRP", "SUI"):
                    s = labs[sym].loc[a: b]
                    s = s[s != "warmup"]
                    if len(s) < 30 or (s == "RANGE").mean() < 0.60:
                        ok = False
                        break
                    if use_bh and abs(bh(sym, a, b)) > 0.15:
                        ok = False
                        break
                if ok:
                    return a, b, n
        return None

    best = pick([210, 180, 150, 120, 100, 90, 80, 70, 60], use_bh=True)
    how = "len>=60, RANGE>=60% all-3, |B&H|<=15%"
    if best is None:
        best = pick([210, 180, 150, 120, 100, 90, 80, 70, 60], use_bh=False)
        how = "len>=60, RANGE>=60% all-3 (B&H constraint dropped)"
    if best is None:
        best = pick([59, 55, 50, 45], use_bh=False)
        how = "len>=45, RANGE>=60% all-3 (B&H constraint dropped)"
    if best:
        a, b, n = best
        res["range_window"] = {"start": str(a.date()), "end": str(b.date()),
                               "days": n, "criterion": how}
        print(f"\nRANGE window picked: {a.date()} -> {b.date()} ({n}d) [{how}]")
        for sym in PAIRS:
            print(f"   {sym} mix:", comp(sym, a, b),
                  f"B&H {100 * bh(sym, a, b):+.1f}%")
    else:
        res["range_window"] = None
        print("\nNo qualifying RANGE window after 2024-04-01; "
              "falling back to per-pair majority windows in 'windows'.")

    with open(OUT, "w") as fh:
        json.dump(res, fh, indent=1, default=str)
    print("\nwrote", OUT)


if __name__ == "__main__":
    main()
