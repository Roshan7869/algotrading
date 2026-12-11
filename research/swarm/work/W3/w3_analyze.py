"""SIMULATION ONLY — W3 analyzer: regime-scored backtest results + cost model.

Reads trade zips from work/W3/runs/<RUNID>_<Strat>/ written by w3_run.py,
regime labels from work/W3/w3_regimes.json, funding/candles/mark from
work/DATA/binance/futures. Reports, per regime window:
  n / win% (Wilson) / mean % per trade (bootstrap 95%) / PF (bootstrap 95%)
  fixed-stake return % / max DD % / strategy-minus-random mean diff (bootstrap)
  funding distribution per pair per regime (annualized cost of holding a
  short through that regime) and a slippage proxy from 1h candles.

All numbers print with the file or command they come from.
"""
import glob
import json
import math
import zipfile

import numpy as np
import pandas as pd

ROOT = "/home/roshan/Downloads/Algotrading"
HERE = ROOT + "/research/swarm/work/W3"
DATA = ROOT + "/research/swarm/work/DATA/binance/futures"
REG = json.load(open(HERE + "/w3_regimes.json"))
RNG = np.random.default_rng(42)
NBOOT = 10000
PAIRS = ["SOL", "XRP", "SUI"]
EQUITY = 1000.0
STAKE = 200.0  # 5 slots, unlimited stake -> 200 USDT per trade (W2A convention)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def pf_of(x):
    g = x[x > 0].sum()
    l = -x[x < 0].sum()
    if l > 0:
        return float(g / l)
    return float("inf") if g > 0 else 0.0


def boot_mean_ci(x, nb=NBOOT):
    if len(x) < 2:
        return (float("nan"), float("nan"))
    idx = RNG.integers(0, len(x), size=(nb, len(x)))
    m = x[idx].mean(axis=1)
    return (float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)))


def boot_pf_ci(x, nb=4000):
    if len(x) < 4:
        return (float("nan"), float("nan"))
    out = np.empty(nb)
    for i in range(nb):
        s = x[RNG.integers(0, len(x), size=len(x))]
        out[i] = pf_of(s)
    out = out[np.isfinite(out)]
    if len(out) == 0:
        return (float("nan"), float("nan"))
    return (float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)))


def boot_diff_ci(a, b, nb=NBOOT):
    if len(a) < 2 or len(b) < 2:
        return (float("nan"), float("nan"))
    ma = a[RNG.integers(0, len(a), size=(nb, len(a)))].mean(axis=1)
    mb = b[RNG.integers(0, len(b), size=(nb, len(b)))].mean(axis=1)
    d = ma - mb
    return (float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)))


def cell_dd(x):
    if len(x) == 0:
        return 0.0
    eq = np.concatenate([[0.0], np.cumsum(x * STAKE)])
    peak = np.maximum.accumulate(eq)
    return float(100 * (peak - eq).max() / EQUITY)


def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n == 0:
        return {"n": 0}
    w = int((x > 0).sum())
    lo, hi = wilson(w, n)
    mlo, mhi = boot_mean_ci(x)
    plo, phi = boot_pf_ci(x)
    return {
        "n": n, "wins": w, "win_pct": round(100 * w / n, 1),
        "win_ci": [round(100 * lo, 1), round(100 * hi, 1)],
        "mean_pct": round(100 * float(x.mean()), 3),
        "mean_ci": [round(100 * mlo, 3), round(100 * mhi, 3)],
        "pf": round(pf_of(x), 3),
        "pf_ci": [None if not np.isfinite(v) else round(v, 2) for v in (plo, phi)],
        "ret_pct": round(100 * float((x * STAKE).sum()) / EQUITY, 2),
        "dd_pct": round(cell_dd(x), 2),
    }


def fmt(s):
    if s["n"] == 0:
        return "n=0"
    pf_lo = s["pf_ci"][0] if s["pf_ci"][0] is not None else "inf"
    pf_hi = s["pf_ci"][1] if s["pf_ci"][1] is not None else "inf"
    return (f"n={s['n']:4d} win={s['wins']:4d} ({s['win_pct']:4.1f}%) "
            f"mean={s['mean_pct']:+6.3f}% CI[{s['mean_ci'][0]:+.3f},{s['mean_ci'][1]:+.3f}] "
            f"PF={s['pf']:5.2f} CI[{pf_lo},{pf_hi}] "
            f"ret={s['ret_pct']:+7.2f}% dd={s['dd_pct']:5.2f}%")


def load_run(runid, strategy):
    files = glob.glob(f"{HERE}/runs/{runid}_{strategy}/*.zip")
    if not files:
        return None
    z = zipfile.ZipFile(sorted(files)[-1])
    js = [n for n in z.namelist() if n.endswith(".json") and "config" not in n]
    d = json.loads(z.read(js[0]))
    st = d["strategy"][strategy]
    rows = []
    for t in st["trades"]:
        rows.append({
            "pair": t["pair"], "is_short": bool(t.get("is_short")),
            "open_date": pd.Timestamp(t["open_date"], tz="UTC"),
            "close_date": pd.Timestamp(t["close_date"], tz="UTC"),
            "profit_ratio": float(t["profit_ratio"]),
            "profit_abs": float(t["profit_abs"]),
            "exit_reason": t.get("exit_reason"),
            "leverage": float(t.get("leverage", 1.0)),
            "funding_fees": float(t.get("funding_fees", 0.0)),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- regimes
def daily_labels(sym):
    df = pd.read_feather(f"{DATA}/{sym}_USDT_USDT-1h-futures.feather")
    df = df.set_index("date").sort_index()
    d = df["close"].resample("1D").last().dropna()
    r30 = d / d.shift(30) - 1.0
    sma200 = d.rolling(200).mean()
    slope = sma200 / sma200.shift(10) - 1.0
    lab = pd.Series("warmup", index=d.index)
    ok = r30.notna() & slope.notna()
    up = ok & (r30 >= 0.20) & (slope > 0)
    dn = ok & (r30 <= -0.20) & (slope < 0)
    lab[up] = "UP"
    lab[dn] = "DOWN"
    lab[ok & ~up & ~dn] = "RANGE"
    lab.loc[: d.index[208]] = "warmup"
    return d, lab.shift(1).fillna("warmup")


# ---------------------------------------------------------------- costs
def funding_by_regime():
    """Per pair, per daily-regime label, pooled across ALL labeled history
    (not per window — a window-scoped version silently mixed windows via
    setdefault). Reports mean/median/p10/p90 8h funding print, share of
    negative prints, and annualized funding a short would EARN.
    Engine sign (freqtrade/exchange/exchange.py:3971
    `return fees if is_short else -fees`): a POSITIVE rate CREDITS the
    short, verified against a real trade: sum(rate*mark*amount) equals
    the engine's exported funding_fees to 1e-6."""
    out = {}
    for sym in PAIRS:
        fr = pd.read_feather(f"{DATA}/{sym}_USDT_USDT-1h-funding_rate.feather")
        fr = fr.set_index("date").sort_index()
        r = fr["open"]  # 8h prints in the 'open' column
        _, lab = daily_labels(sym)
        seg_lab = lab.reindex(r.index.normalize()).to_numpy()
        out[sym] = {}
        for k in ("UP", "RANGE", "DOWN"):
            m = seg_lab == k
            if m.sum() < 5:
                continue
            x = r.to_numpy()[m]
            # 3 prints/day (8h) -> annualized = mean * 3 * 365
            out[sym][k] = {
                "prints": int(m.sum()),
                "mean_print": float(np.mean(x)),
                "median_print": float(np.median(x)),
                "p10": float(np.percentile(x, 10)),
                "p90": float(np.percentile(x, 90)),
                "neg_share": float((x < 0).mean()),
                "short_ann_pct": float(np.mean(x) * 3 * 365 * 100),
            }
    return out


def slippage_proxy():
    """Proxy (stated, from 1h candles only — no tick/orderbook data on disk):
    For a next-bar-open market order of ~200 USDT against 1h volumes of
    $9-83M, depth is not binding; the candle-observable execution frictions
    are (i) the absolute close->next-open gap (signal close vs fill price)
    and (ii) the fixed taker fee. We report per pair/regime: median 1h
    candle range %, median absolute close->open gap % (= the candle-based
    slippage proxy), and median 1h USD volume (depth context). A stated
    flat entry-cost stress of 5 bps over the engine's fees is used for the
    break-even table in the report; these numbers scale it, they bound
    nothing."""
    windows = {"UP": ("2023-10-01", "2024-04-01"),
               "RANGE": (REG["range_window"]["start"], REG["range_window"]["end"]),
               "DOWN": ("2025-02-01", "2026-10-23")}
    out = {}
    for sym in PAIRS:
        df = pd.read_feather(f"{DATA}/{sym}_USDT_USDT-1h-futures.feather")
        df = df.set_index("date").sort_index()
        dpx, lab = daily_labels(sym)
        dl = lab.reindex(df.index.normalize()).to_numpy()
        rngp = (df["high"] - df["low"]) / df["close"]
        gap = (df["open"] - df["close"].shift(1)).abs() / df["close"].shift(1)
        out[sym] = {}
        for k in ("UP", "RANGE", "DOWN"):
            m = dl == k
            if m.sum() < 100:
                continue
            out[sym][k] = {
                "bars": int(m.sum()),
                "med_range_pct": float(100 * np.median(rngp.to_numpy()[m])),
                "p10_range_pct": float(100 * np.percentile(rngp.to_numpy()[m], 10)),
                "med_gap_pct": float(100 * np.nanmedian(gap.to_numpy()[m])),
                "p90_gap_pct": float(100 * np.nanpercentile(gap.to_numpy()[m], 90)),
                "med_usd_vol": float(np.median(df["volume"].to_numpy()[m] *
                                                df["close"].to_numpy()[m])),
                "stated_entry_stress_bps": 5.0,
            }
    return out


def main():
    runids = sorted({p.split("/")[-2].split("_")[0]
                     for p in glob.glob(f"{HERE}/runs/*_*/")})
    print("run ids:", runids)

    runs = {}
    for runid in runids:
        for s in ("BOS_V1_ShortTop9_L", "BOS_FRVP_LVN_VWAP_Short_VolConfirm_L",
                  "YTBT_VD_4H", "W3_RandomShort"):
            df = load_run(runid, s)
            if df is not None and len(df):
                runs[(runid, s)] = df
    if not runs:
        print("no runs found yet")
        return

    print("\n===== PER-RUN OVERALL =====")
    for (runid, s), df in sorted(runs.items()):
        st = stats(df["profit_ratio"].to_numpy())
        print(f"{runid:22s} {s:40s} {fmt(st)}")

    # per-regime scoring: split each run's trades by daily label of entry day
    labs = {sym: daily_labels(sym) for sym in PAIRS}
    print("\n===== PER-RUN x REGIME (label of entry day, daily rule) =====")
    by_regime = {}
    for (runid, s), df in sorted(runs.items()):
        syms = df["pair"].str.split("/").str[0]
        entry_lab = []
        for sym, ts in zip(syms, df["open_date"]):
            _, lab = labs[sym]
            entry_lab.append(lab.asof(ts.normalize()))
        df = df.assign(regime=entry_lab)
        dur_h = (df["close_date"] - df["open_date"]).dt.total_seconds() / 3600.0
        df = df.assign(dur_h=dur_h)
        for k, g in df.groupby("regime"):
            if k == "warmup":
                continue
            st = stats(g["profit_ratio"].to_numpy())
            st["fund_usdt"] = round(float(g["funding_fees"].sum()), 2)
            st["med_dur_h"] = round(float(g["dur_h"].median()), 1)
            st["longs"] = int((~g["is_short"]).sum())
            by_regime.setdefault((s, k), []).append(
                {"runid": runid, **st})
            print(f"{runid:22s} {s:40s} {k:5s} {fmt(st)} "
                  f"fund={st['fund_usdt']:+7.2f}U dur={st['med_dur_h']:6.1f}h "
                  f"longs={st['longs']}")
        # side split within each run/regime
        for (k, side), g in df[df["regime"] != "warmup"].groupby(
                ["regime", "is_short"]):
            if len(g) == 0:
                continue
            st = stats(g["profit_ratio"].to_numpy())
            tag = "SHORT" if side else "LONG "
            print(f"{runid:22s} {s:40s} {k:5s} {tag} {fmt(st)}")

    print("\n===== STRATEGY - RANDOM (mean % per trade, bootstrap CI) =====")
    for s in ("BOS_V1_ShortTop9_L", "BOS_FRVP_LVN_VWAP_Short_VolConfirm_L",
              "YTBT_VD_4H"):
        for runid in sorted({r for (r, ss) in runs if ss == s}):
            rdf = runs.get((runid, "W3_RandomShort"))
            sdf = runs.get((runid, s))
            if sdf is None:
                continue
            a = sdf["profit_ratio"].to_numpy()
            if rdf is None or len(rdf) == 0:
                print(f"{runid:22s} {s:40s} no random run")
                continue
            b = rdf["profit_ratio"].to_numpy()
            lo, hi = boot_diff_ci(a, b)
            verdict = "DIFF>0" if lo > 0 else ("DIFF<0" if hi < 0 else "spans 0")
            print(f"{runid:22s} {s:40s} "
                  f"diff={100 * (a.mean() - b.mean()):+.3f}% "
                  f"CI[{100 * lo:+.3f},{100 * hi:+.3f}] {verdict}")

    print("\n===== FUNDING per pair x regime (from DATA/binance feathers) =====")
    fb = funding_by_regime()
    for sym in PAIRS:
        for k, v in fb[sym].items():
            print(f"{sym} {k:5s} prints={v['prints']:5d} "
                  f"mean={v['mean_print']:+.5f} med={v['median_print']:+.5f} "
                  f"p10={v['p10']:+.5f} p90={v['p90']:+.5f} neg%={100 * v['neg_share']:.1f}% "
                  f"short_ann={v['short_ann_pct']:+.1f}%/yr")

    print("\n===== SLIPPAGE PROXY per pair x regime (1h candles) =====")
    sp_ = slippage_proxy()
    for sym in PAIRS:
        for k, v in sp_[sym].items():
            print(f"{sym} {k:5s} bars={v['bars']:6d} "
                  f"medR={v['med_range_pct']:.2f}% p10R={v['p10_range_pct']:.2f}% "
                  f"medGap={v['med_gap_pct']:.3f}% p90Gap={v['p90_gap_pct']:.3f}% "
                  f"medUSDvol={v['med_usd_vol'] / 1e6:.2f}M "
                  f"stress={v['stated_entry_stress_bps']:.0f}bps")

    out = {"by_run": {f"{r}|{s}": stats(df["profit_ratio"].to_numpy())
                      for (r, s), df in runs.items()},
           "by_regime": {f"{s}|{k}": v for (s, k), v in by_regime.items()},
           "funding": fb, "slippage": sp_}
    with open(HERE + "/w3data_analysis.json", "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    print("\nwrote", HERE + "/w3data_analysis.json")


if __name__ == "__main__":
    main()
