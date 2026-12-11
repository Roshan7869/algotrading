"""SIMULATION ONLY — YTBT analysis: per-strategy OOS scoring vs baselines.

Reads runs/<Strat>/*.zip trade exports (written by ytbt_run.py), dedupes by
(pair, open_date, is_short), and reports per strategy:
  trades, PF, win%, mean %/trade with bootstrap 95% CI, max DD% (fixed stake),
  total profit% at fixed stake, PF per pair, PF per quarter,
  strategy-minus-random mean diff with bootstrap CI, BH(q=0.10) across all
  strategy x variant tests vs random, long-only/short-only splits from the
  same trades.
RNG seed 42 (W2A convention). Outputs results_summary.json + markdown to stdout.
"""
import glob
import json
import math
import zipfile
from datetime import datetime

import numpy as np
import pandas as pd

ROOT = "/home/roshan/Downloads/Algotrading"
HERE = ROOT + "/research/swarm/work/YTBT"

RNG = np.random.default_rng(42)
NBOOT = 20000
PAIRS = ["SOL", "XRP", "SUI"]
EQUITY = 1000.0
STAKE = EQUITY / 5.0           # 5 slots, unlimited stake -> 200 USDT/trade

STRATS = ["YTBT_ST_1H", "YTBT_ST_4H", "YTBT_VD_1H", "YTBT_VD_4H",
          "YTBT_DC_1H", "YTBT_DC_4H", "YTBT_AO_1H", "YTBT_AO_4H",
          "YTBT_MB_1H", "YTBT_MB_4H"]
BASE_RAND = "YTBT_RandomShort"
BASE_ALL = "YTBT_AllShorts"
ALL_NAMES = STRATS + [BASE_RAND, BASE_ALL]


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


def boot_diff_ci(a, b, nb=10000, rng=RNG):
    """Bootstrap CI for mean(a) - mean(b), independent samples."""
    if len(a) < 2 or len(b) < 2:
        return (float("nan"), float("nan"))
    ma = a[rng.integers(0, len(a), size=(nb, len(a)))].mean(axis=1)
    mb = b[rng.integers(0, len(b), size=(nb, len(b)))].mean(axis=1)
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
    return {
        "n": n, "wins": w, "win_pct": round(100 * w / n, 1),
        "win_ci": [round(100 * lo, 1), round(100 * hi, 1)],
        "mean_pct": round(100 * float(x.mean()), 3),
        "mean_ci": [round(100 * mlo, 3), round(100 * mhi, 3)],
        "pf": None if not np.isfinite(pf_of(x)) else round(pf_of(x), 3),
        "pf_raw": pf_of(x),
        "ret_pct": round(100 * float((x * STAKE).sum()) / EQUITY, 2),
        "dd_pct": round(cell_dd(x), 2),
        "sum_ratio": float(x.sum()),
    }


def fmt(s):
    if s["n"] == 0:
        return "n=0"
    pf = "inf" if not np.isfinite(s["pf_raw"]) else f"{s['pf_raw']:5.2f}"
    return (f"n={s['n']:4d} win={s['win_pct']:5.1f}% mean={s['mean_pct']:+6.3f}% "
            f"CI[{s['mean_ci'][0]:+.3f},{s['mean_ci'][1]:+.3f}] PF={pf} "
            f"ret={s['ret_pct']:+7.2f}% dd={s['dd_pct']:5.2f}%")


# ------------------------------------------------------------------ loading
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
            "exit_reason": t.get("exit_reason"),
            "funding_fees": float(t.get("funding_fees", 0.0) or 0.0),
            "leverage": float(t.get("leverage", 1.0)),
            "duration_h": (pd.Timestamp(t["close_date"], tz="UTC")
                           - pd.Timestamp(t["open_date"], tz="UTC")).total_seconds() / 3600.0,
        })
    df = pd.DataFrame(rows)
    return df, st


def dedupe(df):
    before = len(df)
    df = df.drop_duplicates(subset=["pair", "open_date", "is_short"]).reset_index(drop=True)
    return df, before - len(df)


def enrich(df):
    df = df.copy()
    df["sym"] = df["pair"].str.split("/").str[0]
    df["q"] = df["open_date"].dt.to_period("Q").astype(str)
    return df


# ------------------------------------------------------------------ BH
def bh_qvalues(pvals):
    """Benjamini-Hochberg: returns adjusted q-values in the original order."""
    p = np.asarray(pvals, float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order]
    q = ranked * n / (np.arange(n) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(q, 1.0)
    return out


def welch_p(a, b):
    """Two-sample Welch t-test p-value (scipy-free normal approx + t table)."""
    from scipy import stats as sps
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    t, p = sps.ttest_ind(a, b, equal_var=False)
    return float(p)


# ------------------------------------------------------------------ main
def main():
    out = {"generated": datetime.utcnow().isoformat(), "runs": {}, "tests": []}
    runs = {}
    for name in ALL_NAMES:
        loaded = load_run(name)
        if loaded is None:
            print(f"MISSING RUN: {name}")
            continue
        df, st = loaded
        df, ndup = dedupe(df)
        df = enrich(df)
        runs[name] = df
        summary = stats(df["profit_ratio"].to_numpy())
        out["runs"][name] = {
            "dedup_removed": ndup, "overall": summary,
            "freqtrade": {
                "pnl_pct": round(100 * float(st.get("profit_total", 0)), 2),
                "max_dd_pct": round(100 * float(st.get("max_drawdown_account", 0) or 0), 2),
                "trades": int(st.get("total_trades", len(df))),
            },
            "funding_usdt": round(float(df["funding_fees"].sum()), 2),
        }
        print(f"\n{name}  (dedup removed {ndup})")
        print("  all      ", fmt(summary))

        # long/short split from the same trades
        for side, mask in (("long", ~df["is_short"]), ("short", df["is_short"])):
            s = stats(df.loc[mask, "profit_ratio"].to_numpy())
            out["runs"][name][side] = s
            print(f"  {side:9s}", fmt(s))

        # per pair PF
        per_pair = {}
        for sym, g in df.groupby("sym"):
            s = stats(g["profit_ratio"].to_numpy())
            per_pair[sym] = s
            pf = "inf" if not np.isfinite(s.get("pf_raw", 0)) else round(s["pf_raw"], 2)
            print(f"    {sym:4s} n={s['n']:4d} PF={pf} mean={s['mean_pct']:+.3f}%")
        out["runs"][name]["per_pair"] = per_pair

        # per quarter PF
        per_q = {}
        for q, g in df.groupby("q"):
            s = stats(g["profit_ratio"].to_numpy())
            per_q[q] = s
        out["runs"][name]["per_quarter"] = per_q
        qs = ""
        for q, s in sorted(per_q.items()):
            pfv = "inf" if not np.isfinite(s["pf_raw"]) else round(s["pf_raw"], 2)
            qs += f"{q}:{pfv}(n={s['n']})  "
        print(f"  quarters: {qs}")

        # exit reasons
        er = df["exit_reason"].value_counts().to_dict()
        out["runs"][name]["exit_reasons"] = {k: int(v) for k, v in er.items()}
        dur = df["duration_h"].median()
        out["runs"][name]["median_duration_h"] = round(float(dur), 1) if len(df) else None
        print(f"  exits: {er}  median duration {dur:.0f}h")

    # ---- strategy vs random baseline ------------------------------------
    print("\n" + "=" * 78)
    print("STRATEGY vs RANDOM-SHORT (mean %/trade diff, bootstrap 95% CI, Welch p)")
    print("=" * 78)
    rand = runs.get(BASE_RAND)
    if rand is not None:
        rand_x = rand["profit_ratio"].to_numpy()
        tests = []
        for name in STRATS:
            if name not in runs:
                continue
            df = runs[name]
            x = df["profit_ratio"].to_numpy()
            diff_ci = boot_diff_ci(x, rand_x)
            p = welch_p(x, rand_x)
            # paired-by-count scaling not needed: Welch on two samples
            tests.append({"strategy": name, "n": len(x), "rand_n": len(rand_x),
                          "mean_diff": round(100 * (x.mean() - rand_x.mean()), 3),
                          "diff_ci": [round(100 * diff_ci[0], 3), round(100 * diff_ci[1], 3)],
                          "p": p})
        qs = bh_qvalues([t["p"] for t in tests])
        for t, q in zip(tests, qs):
            t["q_bh"] = float(q)
        out["tests"] = tests
        for t in tests:
            sig = "*" if t["q_bh"] < 0.10 else " "
            print(f"{t['strategy']:14s}{sig} diff={t['mean_diff']:+7.3f}% "
                  f"CI[{t['diff_ci'][0]:+.3f},{t['diff_ci'][1]:+.3f}] "
                  f"p={t['p']:.4f} q_BH={t['q_bh']:.4f}")

    # ---- short-only vs random (direction-matched) ------------------------
    print("\n" + "=" * 78)
    print("SHORT-ONLY vs RANDOM-SHORT (direction-matched)")
    print("=" * 78)
    if rand is not None:
        rand_x = rand["profit_ratio"].to_numpy()
        tests_s = []
        for name in STRATS:
            if name not in runs:
                continue
            df = runs[name]
            xs = df.loc[df["is_short"], "profit_ratio"].to_numpy()
            if len(xs) < 10:
                continue
            diff_ci = boot_diff_ci(xs, rand_x)
            p = welch_p(xs, rand_x)
            tests_s.append({"strategy": name + "_shortonly", "n": len(xs),
                            "rand_n": len(rand_x),
                            "mean_diff": round(100 * (xs.mean() - rand_x.mean()), 3),
                            "diff_ci": [round(100 * diff_ci[0], 3), round(100 * diff_ci[1], 3)],
                            "p": p})
        qs = bh_qvalues([t["p"] for t in tests_s])
        for t, q in zip(tests_s, qs):
            t["q_bh"] = float(q)
        out["tests_shortonly"] = tests_s
        for t in tests_s:
            sig = "*" if t["q_bh"] < 0.10 else " "
            print(f"{t['strategy']:24s}{sig} diff={t['mean_diff']:+7.3f}% "
                  f"CI[{t['diff_ci'][0]:+.3f},{t['diff_ci'][1]:+.3f}] "
                  f"p={t['p']:.4f} q_BH={t['q_bh']:.4f}")

    # ---- all-shorts reference --------------------------------------------
    if BASE_ALL in runs:
        s = out["runs"][BASE_ALL]["overall"]
        print(f"\nALL-SHORTS baseline: {fmt(s)}")

    with open(HERE + "/results_summary.json", "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    print("\nwrote", HERE + "/results_summary.json")


if __name__ == "__main__":
    main()
