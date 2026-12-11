"""SIMULATION ONLY — W2A analysis: per-quarter and per-regime OOS scoring.

Reads the trade exports written by w2a_run.py (runs/<Strat>/*.zip), joins a
causal 4h trend label (research/swarm/work/REG/regime.py), dedupes events by
(pair, open_date, is_short), and reports n / wins / win% (Wilson 95%) /
mean%/trade (bootstrap 95%) / PF (bootstrap 95%) / fixed-stake return% / cell DD.

Outputs results_summary.json + markdown tables on stdout.
"""
import glob
import json
import math
import os
import sys
import zipfile

import numpy as np
import pandas as pd
import talib

ROOT = "/home/roshan/Downloads/Algotrading"
HERE = ROOT + "/research/swarm/work/W2A"
DATA = ROOT + "/user_data/data/binance/futures"
sys.path.insert(0, ROOT + "/research/swarm/work/REG")
import regime as REG  # noqa: E402

RNG = np.random.default_rng(42)
NBOOT = 20000
PAIRS = ["SOL", "XRP", "SUI"]
EQUITY = 1000.0
STAKE = EQUITY / 5.0          # 5 slots, unlimited stake -> 200 USDT per trade


# ------------------------------------------------------------------ helpers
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


def boot_mean_ci(x, nb=NBOOT, rng=RNG):
    if len(x) < 2:
        return (float("nan"), float("nan"))
    idx = rng.integers(0, len(x), size=(nb, len(x)))
    m = x[idx].mean(axis=1)
    return (float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)))


def boot_pf_ci(x, nb=4000, rng=RNG):
    if len(x) < 4:
        return (float("nan"), float("nan"))
    out = np.empty(nb)
    for i in range(nb):
        s = x[rng.integers(0, len(x), size=len(x))]
        out[i] = pf_of(s)
    out = out[np.isfinite(out)]
    if len(out) == 0:
        return (float("nan"), float("nan"))
    return (float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)))


def boot_diff_ci(a, b, nb=10000, rng=RNG):
    """Bootstrap CI for mean(a) - mean(b), independent samples."""
    if len(a) < 2 or len(b) < 2:
        return (float("nan"), float("nan"))
    ma = a[rng.integers(0, len(a), size=(nb, len(a)))].mean(axis=1)
    mb = b[rng.integers(0, len(b), size=(nb, len(b)))].mean(axis=1)
    d = ma - mb
    return (float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)))


def cell_dd(x):
    """Max drawdown (%) of the cumulative PnL of this cell's trades, fixed 200 stake."""
    if len(x) == 0:
        return 0.0
    eq = np.concatenate([[0.0], np.cumsum(x * STAKE)])
    peak = np.maximum.accumulate(eq)
    return float(100 * (peak - eq).max() / EQUITY)


def stats(x, dts=None):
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
        "dd_pct": round(cell_dd(x), 2) if dts is None else round(cell_dd(x), 2),
    }


def fmt(s):
    if s["n"] == 0:
        return "n=0"
    return (f"n={s['n']:4d} win={s['wins']:4d} ({s['win_pct']:4.1f}%) "
            f"mean={s['mean_pct']:+6.3f}% CI[{s['mean_ci'][0]:+.3f},{s['mean_ci'][1]:+.3f}] "
            f"PF={s['pf']:5.2f} CI[{s['pf_ci'][0]},{s['pf_ci'][1]}] "
            f"ret={s['ret_pct']:+7.2f}% dd={s['dd_pct']:5.2f}%")


# ------------------------------------------------------------------ load trades
def load_run(strategy):
    files = glob.glob(f"{HERE}/runs/{strategy}/*.zip")
    if not files:
        return None
    z = zipfile.ZipFile(sorted(files)[-1])
    js = [n for n in z.namelist() if n.endswith(".json") and "config" not in n]
    d = json.loads(z.read(js[0]))
    st = d["strategy"][strategy]
    rows = []
    for t in st["trades"]:
        rows.append({
            "strategy": strategy, "pair": t["pair"], "is_short": bool(t.get("is_short")),
            "open_date": pd.Timestamp(t["open_date"], tz="UTC"),
            "close_date": pd.Timestamp(t["close_date"], tz="UTC"),
            "profit_ratio": float(t["profit_ratio"]), "profit_abs": float(t["profit_abs"]),
            "exit_reason": t.get("exit_reason"), "leverage": float(t.get("leverage", 1.0)),
        })
    df = pd.DataFrame(rows)
    summary = {
        "pnl_pct": round(100 * float(st.get("profit_total", 0)), 2),
        "max_dd_pct": round(100 * float(st.get("max_drawdown_account", 0) or 0), 2),
        "trades": int(st.get("total_trades", len(df))),
        "win_pct": round(100 * float(st.get("wins", 0) / max(st.get("total_trades", 1), 1)), 1),
        "pf": round(float(st.get("profit_factor", 0) or 0), 3),
    }
    return df, summary


def dedupe(df):
    before = len(df)
    df = df.drop_duplicates(subset=["pair", "open_date", "is_short"]).reset_index(drop=True)
    return df, before - len(df)


# ------------------------------------------------------------------ regime labels
def load_regimes():
    out = {}
    for p in PAIRS:
        df = pd.read_feather(f"{DATA}/{p}_USDT_USDT-1h-futures.feather")
        fr = REG.classify_frame(df)
        out[p] = fr
    return out


REGIMES = load_regimes()


def attach(df):
    if len(df) == 0:
        return df
    df = df.copy()
    df["sym"] = df["pair"].str.split("/").str[0]
    df["q"] = df["open_date"].dt.to_period("Q").astype(str)
    # last CLOSED bar before entry: entry is at the open of bar T, so T-1h just closed
    look = df["open_date"] - pd.Timedelta(hours=1)
    t4, tr = [], []
    for sym, ts in zip(df["sym"], look):
        fr = REGIMES[sym]
        if ts in fr.index:
            row = fr.loc[ts]
            t4.append(row["trend4h"])
            tr.append(row["trend"])
        else:
            pos = fr.index.searchsorted(ts, side="right") - 1
            if pos >= 0:
                row = fr.iloc[pos]
                t4.append(row["trend4h"])
                tr.append(row["trend"])
            else:
                t4.append(np.nan)
                tr.append("na")
    df["trend4h"] = t4
    df["trend"] = tr
    df["t4"] = df["trend4h"].map({1.0: "up", -1.0: "down", 0.0: "range"}).fillna("na")
    df["entry_hour"] = df["open_date"].dt.hour
    return df


def entry_features():
    """adx14 / CDLHARAMI per pair, indexed by bar close (= bar open + 1h)."""
    out = {}
    for p in PAIRS:
        d = pd.read_feather(f"{DATA}/{p}_USDT_USDT-1h-futures.feather")
        d = d.set_index("date").sort_index()
        h, l, c, o = (d[x].to_numpy(float) for x in ("high", "low", "close", "open"))
        f = pd.DataFrame(index=d.index)
        f["adx14"] = talib.ADX(h, l, c, timeperiod=14)
        f["cdlharami"] = talib.CDLHARAMI(o, h, l, c)
        f.index = f.index + pd.Timedelta(hours=1)   # value known at close of that bar
        out[p] = f
    return out


def add_features(df, feat):
    df = df.copy()
    look = df["open_date"]          # last closed bar closes exactly at entry time
    cols = {"adx14": [], "cdlharami": []}
    for sym, ts in zip(df["sym"], look):
        f = feat[sym]
        pos = f.index.searchsorted(ts, side="right") - 1
        if pos >= 0:
            row = f.iloc[pos]
            cols["adx14"].append(row["adx14"])
            cols["cdlharami"].append(row["cdlharami"])
        else:
            cols["adx14"].append(np.nan)
            cols["cdlharami"].append(np.nan)
    df["adx14"] = cols["adx14"]
    df["cdlharami"] = cols["cdlharami"]
    return df


def halves(df):
    mid = pd.Timestamp("2026-02-01", tz="UTC")
    return df[df["open_date"] < mid], df[df["open_date"] >= mid]


def cell_block(df, col):
    rows = {}
    for k, g in df.groupby(col):
        rows[str(k)] = stats(g["profit_ratio"].to_numpy())
    return rows


def main():
    runs = {}
    summaries = {}
    for d in sorted(glob.glob(HERE + "/runs/*/")):
        name = os.path.basename(d.rstrip("/"))
        if name.startswith("la_") or name.startswith("lookahead"):
            continue      # lookahead-analysis scratch dirs, not strategy runs
        r = load_run(name)
        if r is None:
            continue
        df, summ = r
        df, ndup = dedupe(df)
        df = attach(df)
        runs[name] = df
        summaries[name] = dict(summ, dup_rows_removed=ndup,
                               first=df["open_date"].min().isoformat() if len(df) else None,
                               last=df["open_date"].max().isoformat() if len(df) else None,
                               longs=int((~df["is_short"]).sum()))
    print("RUNS:", list(runs))

    out = {"summary": summaries, "cells": {}}
    print("\n===== OVERALL (deduped) =====")
    for name, df in runs.items():
        s = stats(df["profit_ratio"].to_numpy())
        print(f"{name:32s} {fmt(s)} | freqtrade pnl={summaries[name]['pnl_pct']:+.2f}% "
              f"dd={summaries[name]['max_dd_pct']:.2f}% longs={summaries[name]['longs']}")
        out["cells"].setdefault(name, {})["ALL"] = s

    for dim in ("q", "t4"):
        print(f"\n===== BY {dim.upper()} =====")
        for name, df in runs.items():
            print(f"-- {name}")
            for k, s in cell_block(df, dim).items():
                print(f"   {k:8s} {fmt(s)}")
                out["cells"][name][f"{dim}:{k}"] = s

    # direction split: longs vs shorts
    print("\n===== LONG vs SHORT (pooled across sleeves, deduped) =====")
    allt = pd.concat(runs.values(), ignore_index=True)
    allt = allt.drop_duplicates(subset=["pair", "open_date", "is_short"])
    out["long_short"] = {}
    for lab, g in allt.groupby("is_short"):
        s = stats(g["profit_ratio"].to_numpy())
        print(("LONG " if not lab else "SHORT"), fmt(s))
        out["long_short"]["long" if not lab else "short"] = s
        for dim in ("q", "t4"):
            for k, gg in g.groupby(dim):
                st = stats(gg["profit_ratio"].to_numpy())
                out["long_short"].setdefault(f"{'long' if not lab else 'short'}|{dim}", {})[str(k)] = st
                print(f"   {dim}={k}: {fmt(st)}")

    # cross-sleeve deduped sample for filter evaluation (short-only sleeves)
    print("\n===== FILTER DELTAS (base vs variant, same sleeve, per cell) =====")
    pairs_cmp = [("W2A_FRVPC_S_BASE", ["W2A_FRVPC_S_F1", "W2A_FRVPC_S_F2", "W2A_FRVPC_S_F3",
                                      "W2A_FRVPC_S_TP6", "W2A_FRVPC_S_STACK",
                                      "W2A_FRVPC_S_STACK_F1F2F3"]),
                 ("W2A_BOSV1_BASE", ["W2A_BOSV1_STACK"]),
                 ("W2A_BOSV1_CAUSAL", ["W2A_BOSV1_CAUSAL_STACK"])]
    out["deltas"] = {}
    for base, variants in pairs_cmp:
        if base not in runs:
            continue
        bdf = runs[base]
        bkey = bdf.set_index(["pair", "open_date", "is_short"]).index
        for v in variants:
            if v not in runs:
                continue
            vdf = runs[v]
            vkey = vdf.set_index(["pair", "open_date", "is_short"]).index
            kept = bkey.intersection(vkey)
            removed = bkey.difference(vkey)
            added = vkey.difference(bkey)
            rec = {"base_n": len(bkey), "var_n": len(vkey), "kept": len(kept),
                   "removed": len(removed), "added": len(added)}
            for dim in (None, "q", "t4"):
                bs = bdf if dim is None else None
                # base stats on kept events
                b_kept = bdf.set_index(["pair", "open_date", "is_short"]).loc[kept]["profit_ratio"].to_numpy()
                b_rem = bdf.set_index(["pair", "open_date", "is_short"]).loc[removed]["profit_ratio"].to_numpy() \
                    if len(removed) else np.array([])
                if dim is None:
                    b_all = bdf["profit_ratio"].to_numpy()
                    v_all = vdf["profit_ratio"].to_numpy()
                    rec["all"] = {
                        "base": stats(b_all), "variant": stats(v_all),
                        "kept_events": stats(np.array(b_kept)),
                        "removed_events": stats(b_rem) if len(b_rem) else {"n": 0},
                        "diff_mean_ci": [round(100 * x, 3) for x in boot_diff_ci(v_all, b_all)],
                    }
                else:
                    key = f"by_{dim}"
                    rec[key] = {}
                    for k in sorted(set(bdf[dim]) | set(vdf[dim])):
                        vb = vdf[vdf[dim] == k]["profit_ratio"].to_numpy()
                        bb = bdf[bdf[dim] == k]["profit_ratio"].to_numpy()
                        rec[key][str(k)] = {"base": stats(bb), "variant": stats(vb),
                                            "diff_mean_ci": [round(100 * x, 3) for x in boot_diff_ci(vb, bb)]}
            # halves
            b1, b2 = halves(bdf)
            v1, v2 = halves(vdf)
            rec["halves"] = {
                "H1": {"base": stats(b1["profit_ratio"].to_numpy()), "variant": stats(v1["profit_ratio"].to_numpy())},
                "H2": {"base": stats(b2["profit_ratio"].to_numpy()), "variant": stats(v2["profit_ratio"].to_numpy())},
            }
            out["deltas"].setdefault(base, {})[v] = rec
            a = rec["all"]
            print(f"{base} -> {v}: n {rec['base_n']}->{rec['var_n']} (kept {rec['kept']}, "
                  f"removed {rec['removed']}, added {rec['added']})")
            print(f"   base    {fmt(a['base'])}")
            print(f"   variant {fmt(a['variant'])}")
            print(f"   removed {fmt(a['removed_events'])}  diff_mean_CI={a['diff_mean_ci']}")

    # ---- signal-level rule evaluation (no concurrency-cap confound) -------------
    print("\n===== SIGNAL-LEVEL RULE EVALUATION (base sleeve trades, rule splits) =====")
    feat = entry_features()
    out["rule_signal_level"] = {}
    for base in ("W2A_BOSV1_BASE", "W2A_FRVPSV_BASE", "W2A_FRVPC_S_BASE",
                 "W2A_BOSV1_CAUSAL"):
        if base not in runs:
            continue
        df = add_features(runs[base], feat)
        out["rule_signal_level"][base] = {}
        rules = {
            "F1_no_shorts_0608": df["entry_hour"].isin([6, 7, 8]),
            "F2_adx14_lt_22": df["adx14"].fillna(0) < 22,
            "F3_harami_ne_0": df["cdlharami"].fillna(0) != 0,
        }
        for rule, bad in rules.items():
            rec = {"blocked": int(bad.sum()), "kept": int((~bad).sum())}
            kept_x = df.loc[~bad, "profit_ratio"].to_numpy()
            rem_x = df.loc[bad, "profit_ratio"].to_numpy()
            rec["all"] = {"kept": stats(kept_x),
                          "removed": stats(rem_x) if len(rem_x) else {"n": 0},
                          "diff_mean_ci": [round(100 * x, 3) for x in boot_diff_ci(kept_x, rem_x)]}
            for dim in ("q", "t4"):
                rec[f"by_{dim}"] = {}
                for k in sorted(df[dim].unique()):
                    sub = df[df[dim] == k]
                    b = sub["entry_hour"].isin([6, 7, 8]) if rule.startswith("F1") else \
                        (sub["adx14"].fillna(0) < 22 if rule.startswith("F2") else
                         sub["cdlharami"].fillna(0) != 0)
                    rec[f"by_{dim}"][str(k)] = {
                        "kept": stats(sub.loc[~b, "profit_ratio"].to_numpy()),
                        "removed": stats(sub.loc[b, "profit_ratio"].to_numpy()) if b.sum() else {"n": 0},
                        "diff_mean_ci": [round(100 * x, 3) for x in
                                         boot_diff_ci(sub.loc[~b, "profit_ratio"].to_numpy(),
                                                      sub.loc[b, "profit_ratio"].to_numpy())]}
            out["rule_signal_level"][base][rule] = rec
            print(f"{base} {rule}: blocked {rec['blocked']} kept {rec['kept']}")
            print(f"   kept    {fmt(rec['all']['kept'])}")
            print(f"   removed {fmt(rec['all']['removed'])}")
            print(f"   diff(kept-removed) CI {rec['all']['diff_mean_ci']}")

    # random baseline comparisons
    print("\n===== RANDOM-SHORT BASELINE vs SLEEVES (per cell) =====")
    out["random"] = {}
    for rs in [k for k in runs if "Random" in k]:
        for name in ("W2A_FRVPC_S_BASE", "W2A_BOSV1_BASE", "W2A_FRVPC_S_STACK",
                     "W2A_BOSV1_CAUSAL", "W2A_BOSV1_CAUSAL_STACK"):
            if name not in runs:
                continue
            rdf, sdf = runs[rs], runs[name]
            rec = {"random": stats(rdf["profit_ratio"].to_numpy()),
                   "strategy": stats(sdf["profit_ratio"].to_numpy()),
                   "cells": {}}
            for dim in ("q", "t4"):
                rec["cells"][dim] = {}
                for k in sorted(set(rdf[dim]) | set(sdf[dim])):
                    r = rdf[rdf[dim] == k]["profit_ratio"].to_numpy()
                    s = sdf[sdf[dim] == k]["profit_ratio"].to_numpy()
                    rec["cells"][dim][str(k)] = {
                        "random": stats(r), "strategy": stats(s),
                        "diff_mean_ci": [round(100 * x, 3) for x in boot_diff_ci(s, r)]}
            out["random"].setdefault(rs, {})[name] = rec
            print(f"{rs} vs {name}: random {fmt(rec['random'])}")
            print(f"{'':*<20} strategy {fmt(rec['strategy'])}")

    with open(HERE + "/results_summary.json", "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    print("\nwrote", HERE + "/results_summary.json")


if __name__ == "__main__":
    main()
