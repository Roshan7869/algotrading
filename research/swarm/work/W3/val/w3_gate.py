#!/usr/bin/env python
"""SIMULATION ONLY — W3-VAL: pre-registered validation gate for one freqtrade
backtest export. Nine gates, every threshold numeric and pre-registered (see
reports/W3_VAL.md for full justification):

  G1 LOOKAHEAD        freqtrade lookahead-analysis has_bias=No (flock-wrapped).
  G2 BEATS-RANDOM      mean %/trade diff vs an identical-exit random-SHORT and
                       a random-DIRECTION baseline; bootstrap 95% CI (10k, seed
                       42); PASS iff BOTH lower bounds > 0.
  G3 BH-FAMILY        Benjamini-Hochberg at q=0.10 across every trial ever run
                       for the family; trials counted mechanically from
                       results.jsonl files; PASS iff best-case (rank-1) q<0.10.
  G4 DSR/PSR          Deflated Sharpe Ratio (Bailey & Lopez de Prado 2014,
                       JPM 40(5) 94-107) at the family trial count N with
                       cross-trial SR variance from the family variant exports;
                       PASS iff DSR > 0.95. PSR(0) reported alongside.
  G5 PBO-CSCV         Probability of Backtest Overfitting (Bailey, Borwein,
                       Lopez de Prado & Zhu 2017, JCF 20(4) 39-70), S=16
                       combinatorially symmetric blocks over the family
                       variant x block return matrix; PASS iff PBO < 0.30.
  G6 WF/CV-SPLIT      walk-forward / purged-embargoed CV split spec: the gate
                       evaluation window must start >= tuning-window end + 7d
                       embargo, and the CPCV machinery (N=6 groups, k=2,
                       embargo=24 1h bars) must run on the export; FAIL is the
                       verdict for any candidate evaluated on its own
                       tuning/selection window.
  G7 PER-REGIME       causal regime label at the last bar CLOSED before entry
                       (REG module: EMA50/200 + ADX14>=20 + 24h slope); every
                       up/down/range cell needs >= 30 candidate trades; the
                       direction-matched cell must beat the random-short
                       baseline (CI lower > 0) and no cell may be significantly
                       worse (CI upper < 0). Cells under 30 -> NOT_EVALUATED.
  G8 COST-STRESS      post-hoc ladder on the export identity
                       pr = sign*(open-close)/open*lev - (fee_o+fee_c)*lev
                            + funding/stake:
                       fee x2, slippage 5/10/20 bp per side, funding charged at
                       the pair's q90 |8h rate| against the trade. PASS iff mean
                       > 0 AND PF > 1.0 under the base stress (fee x2 + 10 bp +
                       funding q90).
  G9 SAMPLE           trades >= 100, losing trades >= 20, distinct entry months
                       >= 6.

Overall: PASS only if all nine PASS; any NOT_EVALUATED blocks PASS; else FAIL
(research/validation/gate.py convention).

Usage:
  .venv/bin/python research/swarm/work/W3/val/w3_gate.py SPEC.json [--out-dir DIR]
Every freqtrade call is wrapped: flock <scratch>/freqtrade.lock nice -n 10 ...
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats as sps

A = "/home/roshan/Downloads/Algotrading"
sys.path.insert(0, A)
from research.validation.dsr import psr, deflated_sharpe_ratio  # noqa: E402
from research.validation.pbo import pbo_cscv  # noqa: E402
from research.validation.cpcv import cpcv_splits  # noqa: E402

sys.path.insert(0, A + "/research/swarm/work/REG")
import regime as REG  # noqa: E402

FT = A + "/.venv/bin/freqtrade"
LOCK = "/home/roshan/.hermes/cache/scratch/freqtrade.lock"
DATA = A + "/user_data/data/binance/futures"
HERE = os.path.dirname(os.path.abspath(__file__))

RNG = np.random.default_rng(42)

# ---------------------------------------------------------------- thresholds
TH = {
    # G1
    "la_min_trades": 10,          # freqtrade lookahead-analysis floor (desk skill step 6)
    # G2
    "boot_n": 10000, "boot_ci": 95.0,   # W2A/YTBT desk convention, seed 42
    # G3
    "bh_q": 0.10,                 # desk convention (YTBT report); BH 1995 FDR
    # G4
    "dsr_min": 0.95,              # Bailey & Lopez de Prado 2014; repo gate.py
    # G5
    "pbo_max": 0.30,              # repo gate.py; pure-noise probe returns ~0.5-0.6
    "cscv_S": 16,                 # Bailey et al. 2017 recommended S
    # G6
    "cpcv_groups": 6, "cpcv_k": 2, "cpcv_embargo_bars": 24,  # 24h embargo at 1h
    "embargo_days": 7,            # tuning->evaluation separation
    # G7
    "regime_min_n": 30,           # Wilson 95% half-width ~ +/-18pp at p=.5
    # G8
    "stress_fee_mult": 2.0, "stress_slip_bp": 10, "funding_q": 0.90,
    # G9
    "min_trades": 100, "min_losers": 20, "min_months": 6,
}


# ------------------------------------------------------------------ loaders
def load_zip_trades(zip_glob):
    files = sorted(glob.glob(zip_glob))
    if not files:
        return None
    z = zipfile.ZipFile(files[-1])
    js = [n for n in z.namelist() if n.endswith(".json") and "config" not in n
          and "market_change" not in n][0]
    d = json.loads(z.read(js))
    st = d["strategy"][list(d["strategy"].keys())[0]]
    rows = []
    for t in st["trades"]:
        rows.append({
            "pair": t["pair"], "is_short": bool(t.get("is_short")),
            "open_date": pd.Timestamp(t["open_date"], tz="UTC"),
            "close_date": pd.Timestamp(t["close_date"], tz="UTC"),
            "profit_ratio": float(t["profit_ratio"]),
            "profit_abs": float(t["profit_abs"]),
            "leverage": float(t.get("leverage", 1.0)),
            "fee_open": float(t.get("fee_open", 0.0) or 0.0),
            "fee_close": float(t.get("fee_close", 0.0) or 0.0),
            "funding_fees": float(t.get("funding_fees", 0.0) or 0.0),
            "stake": float(t.get("stake_amount", 0.0) or 0.0),
            "exit_reason": t.get("exit_reason"),
            "open_rate": float(t["open_rate"]), "close_rate": float(t["close_rate"]),
        })
    df = pd.DataFrame(rows)
    if len(df):
        df = df.drop_duplicates(subset=["pair", "open_date", "is_short"])
        df = df.sort_values("close_date", kind="stable").reset_index(drop=True)
    return df, st


def pf_of(x):
    x = np.asarray(x, float)
    g = x[x > 0].sum()
    l = -x[x < 0].sum()
    if l > 0:
        return float(g / l)
    return float("inf") if g > 0 else 0.0


def boot_diff_ci(a, b, nb=None, rng=None):
    nb = nb or TH["boot_n"]
    rng = rng or np.random.default_rng(42)
    a = np.asarray(a, float); b = np.asarray(b, float)
    if len(a) < 2 or len(b) < 2:
        return (float("nan"), float("nan"))
    ma = a[rng.integers(0, len(a), size=(nb, len(a)))].mean(axis=1)
    mb = b[rng.integers(0, len(b), size=(nb, len(b)))].mean(axis=1)
    d = ma - mb
    return (float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)))


def count_family_trials(fam):
    """Distinct (file, strategy, timerange, lev) trial keys across all family
    results.jsonl files — the mechanical 'every trial ever run' count."""
    rx = re.compile(fam["regex"])
    keys = set()
    per_file = {}
    for jf in fam["jsonls"]:
        jf2 = jf if os.path.isabs(jf) else os.path.join(A, jf)
        base = os.path.basename(jf2)
        if not os.path.exists(jf2):
            per_file[base] = "MISSING"
            continue
        n = 0
        for line in open(jf2):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if r.get("rc") != 0:
                continue
            nm = r.get("strategy", "")
            if not rx.search(nm):
                continue
            keys.add((base, nm, str(r.get("timerange")), str(r.get("lev"))))
            n += 1
        per_file[base] = n
    return keys, per_file


# --------------------------------------------------------------- regimes
_REG_CACHE = {}


def regimes_for(sym):
    if sym not in _REG_CACHE:
        df = pd.read_feather(f"{DATA}/{sym}_USDT_USDT-1h-futures.feather")
        _REG_CACHE[sym] = REG.classify_frame(df)
    return _REG_CACHE[sym]


def attach_regime(df):
    """Causal label: REG 'trend' at the last bar CLOSED before entry.

    Entries happen at the open of bar T; the last closed bar is T-1h, whose
    OHLC is stamped at index time T-1h (feather index = bar OPEN time)."""
    if len(df) == 0:
        df = df.copy(); df["regime"] = []
        return df
    out = df.copy()
    out["sym"] = out["pair"].str.split("/").str[0]
    labels = []
    for sym, ts in zip(out["sym"], out["open_date"] - pd.Timedelta(hours=1)):
        fr = regimes_for(sym)
        if ts in fr.index:
            labels.append(fr.loc[ts, "trend"])
        else:
            pos = fr.index.searchsorted(ts, side="right") - 1
            labels.append(fr.iloc[pos]["trend"] if pos >= 0 else "na")
    out["regime"] = labels
    return out


# --------------------------------------------------------------- funding q90
_FUND_CACHE = {}


def funding_q90(sym):
    if sym not in _FUND_CACHE:
        try:
            f = pd.read_feather(f"{DATA}/{sym}_USDT_USDT-8h-funding_rate.feather")
            col = "open" if "open" in f.columns else f.columns[-1]
            v = f[col].astype(float).abs()
            _FUND_CACHE[sym] = float(v.quantile(TH["funding_q"]))
        except Exception:
            _FUND_CACHE[sym] = 1e-4
    return _FUND_CACHE[sym]


# ------------------------------------------------------------------ gates
def gate_lookahead(spec, log):
    cfg = spec["config"]
    sp = spec["strategy_path"]
    cls = spec["strategy_class"]
    tr = spec["timerange"]
    od = os.path.join(HERE, "la_runs", cls)
    os.makedirs(od, exist_ok=True)
    cmd = ["flock", LOCK, "nice", "-n", "10", FT, "lookahead-analysis",
           "-c", cfg, "--strategy-path", sp, "-s", cls, "--timerange", tr,
           "--minimum-trade-amount", str(TH["la_min_trades"]),
           "--targeted-trade-amount", str(TH["la_min_trades"]),
           "--backtest-directory", od]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=A, capture_output=True, text=True, timeout=2400)
    except subprocess.TimeoutExpired:
        return {"status": "NOT_EVALUATED",
                "detail": "lookahead-analysis timed out after 2400s"}
    secs = round(time.time() - t0, 1)
    out = p.stdout + "\n=== STDERR ===\n" + p.stderr
    open(os.path.join(od, "la.log"), "w").write(out)
    m = re.search(r"│\s*\S+\.py\s*│\s*" + re.escape(cls) + r"\s*│\s*(Yes|No)\s*│", out)
    has_bias = m.group(1) if m else "?"
    verdict_line = ""
    for line in out.splitlines():
        if "bias detected" in line:
            verdict_line = line.split(" - ", 3)[-1]
    ok = (p.returncode == 0) and (has_bias == "No")
    status = "PASS" if ok else ("FAIL" if has_bias == "Yes" else "NOT_EVALUATED")
    return {"status": status,
            "detail": f"has_bias={has_bias} rc={p.returncode} {secs}s "
                      f"'{verdict_line}' (min/targeted trades "
                      f"{TH['la_min_trades']})", "secs": secs}


def gate_beats_random(spec, cand, log):
    need = {}
    for key in ("baseline_rs", "baseline_rd"):
        if key not in spec:
            need[key] = None
            continue
        bl = load_zip_trades(spec[key]["zip_glob"])
        need[key] = bl[0] if bl else None
    rs, rd = need.get("baseline_rs"), need.get("baseline_rd")
    if rs is None or rd is None:
        return {"status": "NOT_EVALUATED",
                "detail": f"missing baselines: "
                          f"{[k for k, v in (('rs', rs), ('rd', rd)) if v is None]}"}
    x_all = cand["profit_ratio"].to_numpy()
    x_short = cand.loc[cand["is_short"], "profit_ratio"].to_numpy()
    res = {}
    ok = True
    for name, b, xs in (("rs", rs, x_short), ("rd", rd, x_all)):
        bx = b.loc[b["is_short"], "profit_ratio"].to_numpy() if name == "rs" \
            else b["profit_ratio"].to_numpy()
        diff = float(xs.mean() - bx.mean())
        ci = boot_diff_ci(xs, bx)
        res[name] = {"cand_n": len(xs), "base_n": len(bx),
                     "cand_subset": "shorts" if name == "rs" else "all",
                     "base_subset": "shorts" if name == "rs" else "all",
                     "diff_pct": round(100 * diff, 3),
                     "ci_pct": [round(100 * ci[0], 3), round(100 * ci[1], 3)]}
        ok = ok and ci[0] > 0
        log(f"  vs {name}: n {len(xs)}/{len(bx)} diff {100*diff:+.3f}% "
            f"CI[{100*ci[0]:+.3f},{100*ci[1]:+.3f}]")
    if len(x_short) == 0:
        return {"status": "NOT_EVALUATED",
                "detail": "candidate has no shorts for the RS comparison"}
    status = "PASS" if ok else "FAIL"
    return {"status": status, "detail": res}


def gate_bh(spec, cand, log):
    fam = spec["family"]
    keys, per_file = count_family_trials(fam)
    m = len(keys)
    log(f"  family trials counted m={m} from {len(fam['jsonls'])} jsonl files")
    for k, v in per_file.items():
        log(f"    {k}: {v} rows")
    if m == 0:
        return {"status": "NOT_EVALUATED", "detail": "no family trials counted"}
    bl = load_zip_trades(spec["baseline_rs"]["zip_glob"]) if "baseline_rs" in spec else None
    if bl is None:
        return {"status": "NOT_EVALUATED", "detail": "random-short baseline missing"}
    bx = bl[0]
    bx = bx[bx["is_short"]]["profit_ratio"].to_numpy()
    x = cand["profit_ratio"].to_numpy()
    x_short = cand.loc[cand["is_short"], "profit_ratio"].to_numpy()
    if len(x_short) < 2:
        return {"status": "NOT_EVALUATED",
                "detail": "candidate has no shorts for the RS comparison"}
    t, p = sps.ttest_ind(x_short, bx, equal_var=False)
    p = float(p)
    q_rank1 = min(p * m, 1.0)     # best case: candidate's p is the family minimum
    ok = q_rank1 < TH["bh_q"]
    log(f"  Welch p={p:.4g}; best-case(rank-1) q_BH={q_rank1:.4g} "
        f"vs q={TH['bh_q']}")
    return {"status": "PASS" if ok else "FAIL",
            "detail": {"m": m, "p": round(p, 5), "q_bh_rank1": round(q_rank1, 5),
                       "q": TH["bh_q"],
                       "note": "rank-1 assumption: PASS here would still need "
                               "the full family p-vector; FAIL at rank 1 is "
                               "definitive (q only grows with rank)."}}


def gate_dsr(spec, cand, log):
    x = cand["profit_ratio"].to_numpy()
    if len(x) < 5:
        return {"status": "NOT_EVALUATED", "detail": "candidate < 5 trades"}
    srs = []
    for g in spec.get("variant_zips", []):
        v = load_zip_trades(g)
        if v is None:
            continue
        vx = v[0]["profit_ratio"].to_numpy()
        if len(vx) >= 5 and vx.std() > 0:
            srs.append(float(vx.mean() / vx.std()))
    if len(srs) < 2:
        return {"status": "NOT_EVALUATED",
                "detail": "family variant exports missing for V[SR_n]"}
    var_sr = float(np.var(srs))
    fam = spec["family"]
    keys, _ = count_family_trials(fam)
    m = len(keys)
    if m == 0:
        m = len(srs)
    d = deflated_sharpe_ratio(x, m, var_sr)
    p0 = psr(x, sr_star=0.0)
    sr = float(x.mean() / x.std())
    ok = d is not None and d > TH["dsr_min"]
    log(f"  per-trade SR={sr:.4f} V[SR_n]={var_sr:.5f} (n_var={len(srs)}) "
        f"N={m} PSR(0)={p0:.4f} DSR={d if d is None else round(d,4)}")
    return {"status": "PASS" if ok else ("FAIL" if d is not None else "NOT_EVALUATED"),
            "detail": {"sr_per_trade": round(sr, 4), "psr0": round(p0, 4),
                       "dsr": None if d is None else round(d, 4),
                       "n_trials": m, "var_sr": round(var_sr, 6),
                       "n_variants_used": len(srs), "dsr_min": TH["dsr_min"]}}


def gate_pbo(spec, cand, log):
    bt = spec.get("block_type", "month")
    variant_dfs = []
    for g in spec.get("variant_zips", []):
        v = load_zip_trades(g)
        if v is None:
            continue
        variant_dfs.append((os.path.basename(os.path.dirname(glob.glob(g)[-1])), v[0]))
    if len(variant_dfs) < 2:
        return {"status": "NOT_EVALUATED", "detail": "need >= 2 variant exports"}
    start = pd.Timestamp(spec["window_start"], tz="UTC")
    end = pd.Timestamp(spec["window_end"], tz="UTC")
    if bt == "day":
        blocks = pd.date_range(start.tz_localize(None), end.tz_localize(None), freq="D")
        keys = [(b.year, b.month, b.day) for b in blocks]
    else:
        blocks = pd.period_range(start.tz_localize(None), end.tz_localize(None),
                                 freq="M")
        keys = [(p.year, p.month) for p in blocks]
    bidx = {k: i for i, k in enumerate(keys)}
    T, n = len(keys), len(variant_dfs)
    M = np.zeros((T, n))
    for j, (_, df) in enumerate(variant_dfs):
        od = df["open_date"]
        if bt == "day":
            bk = list(zip(od.dt.year, od.dt.month, od.dt.day))
        else:
            bk = list(zip(od.dt.year, od.dt.month))
        for k, pr in zip(bk, df["profit_ratio"].astype(float)):
            if k in bidx:
                M[bidx[k], j] += pr
    res = pbo_cscv(M, S=TH["cscv_S"])
    ok = res["pbo"] < TH["pbo_max"]
    log(f"  CSCV S={TH['cscv_S']} T={T} blocks x {n} variants "
        f"-> PBO={res['pbo']:.3f} (max {TH['pbo_max']})")
    return {"status": "PASS" if ok else "FAIL",
            "detail": {"pbo": round(res["pbo"], 4), "S": TH["cscv_S"],
                       "T_blocks": T, "n_variants": n,
                       "n_combinations": res["n_combinations"],
                       "block_type": bt}}


def gate_cv_split(spec, cand, log):
    start = pd.Timestamp(spec["window_start"], tz="UTC")
    end = pd.Timestamp(spec["window_end"], tz="UTC")
    eval_start = pd.Timestamp(spec["eval_start"], tz="UTC") \
        if "eval_start" in spec else start
    tw = spec.get("tuning_window")
    verdict = "FAIL"
    if tw:
        tun_end = pd.Timestamp(tw["end"], tz="UTC")
        gap_days = (eval_start - tun_end).days
        embargoed = eval_start >= tun_end + pd.Timedelta(days=TH["embargo_days"])
        verdict = "PASS" if embargoed else "FAIL"
        log(f"  eval_start {eval_start.date()} vs tuning_end {tun_end.date()} "
            f"(gap {gap_days}d, need >= {TH['embargo_days']}d)")
    else:
        log("  no tuning window declared -> FAIL (cannot certify OOS)")
    # CPCV machinery on the export
    try:
        bars = pd.date_range(start.tz_localize(None), end.tz_localize(None),
                             freq="1h")
        res = cpcv_splits(cand, bars, n_groups=TH["cpcv_groups"],
                          k_test=TH["cpcv_k"], embargo=TH["cpcv_embargo_bars"])
        cpcv_ok = True
        cinfo = {"phi_paths": res["phi"], "n_splits": len(res["splits"]),
                 "n_groups": TH["cpcv_groups"], "k_test": TH["cpcv_k"],
                 "embargo_bars": TH["cpcv_embargo_bars"],
                 "dropped_total": int(sum(res["dropped_per_split"])),
                 "median_train": int(np.median([len(s[0]) for s in res["splits"]])),
                 "median_test": int(np.median([len(s[1]) for s in res["splits"]]))}
        log(f"  CPCV: phi={res['phi']:.0f} paths, embargo "
            f"{TH['cpcv_embargo_bars']}h, purged trades total "
            f"{cinfo['dropped_total']}")
    except Exception as e:  # noqa: BLE001
        cpcv_ok = False
        cinfo = {"error": str(e)}
        log(f"  CPCV FAILED: {e}")
    if verdict == "PASS" and not cpcv_ok:
        verdict = "NOT_EVALUATED"
    return {"status": verdict,
            "detail": {"tuning_window": tw,
                       "eval_start": str(eval_start.date()),
                       "embargo_days": TH["embargo_days"], **cinfo}}


def gate_regime(spec, cand, log):
    df = attach_regime(cand)
    shorts = df[df["is_short"]]
    bl = load_zip_trades(spec["baseline_rs"]["zip_glob"]) \
        if "baseline_rs" in spec else None
    if bl is not None:
        bdf = attach_regime(bl[0])
        bshort = bdf[bdf["is_short"]]
    cells = {}
    cell_ok_n = True
    direction_ok = True
    worse_any = False
    for cell in ("trend_up", "trend_down", "range"):
        c = shorts[shorts["regime"] == cell]
        row = {"n": len(c)}
        if len(c):
            row["mean_pct"] = round(100 * float(c["profit_ratio"].mean()), 3)
        if bl is not None:
            b = bshort[bshort["regime"] == cell]
            row["base_n"] = len(b)
            if len(b):
                row["base_mean_pct"] = round(
                    100 * float(b["profit_ratio"].mean()), 3)
            if len(c) >= 2 and len(b) >= 2:
                ci = boot_diff_ci(c["profit_ratio"].to_numpy(),
                                  b["profit_ratio"].to_numpy())
                row["diff_ci_pct"] = [round(100 * ci[0], 3),
                                       round(100 * ci[1], 3)]
                if cell == "trend_down":
                    direction_ok = direction_ok and ci[0] > 0
                if ci[1] < 0:
                    worse_any = True
        if len(c) < TH["regime_min_n"]:
            cell_ok_n = False
        cells[cell] = row
        log(f"  {cell:10s} n={row['n']:4d} mean={row.get('mean_pct', float('nan')):+.3f}%"
            f" base_n={row.get('base_n', 0)} "
            f"diff_CI={row.get('diff_ci_pct', 'n/a')}")
    if not cell_ok_n:
        status = "NOT_EVALUATED"
    elif direction_ok and not worse_any:
        status = "PASS"
    else:
        status = "FAIL"
    return {"status": status, "detail": {"cells": cells,
                                          "min_n": TH["regime_min_n"],
                                          "longs_excluded": int((~df["is_short"]).sum()),
                                          "note": "shorts scored vs random-short "
                                                  "baseline, same regime rule"}}


def gate_cost_stress(spec, cand, log):
    df = cand
    sign = np.where(df["is_short"], 1.0, -1.0)
    lev = df["leverage"].to_numpy(float)
    price_ret = sign * (df["open_rate"].to_numpy() - df["close_rate"].to_numpy()) \
        / df["open_rate"].to_numpy() * lev
    fee_drag = (df["fee_open"].to_numpy() + df["fee_close"].to_numpy()) * lev
    fund_pr = df["funding_fees"].to_numpy() / df["stake"].to_numpy()
    dur_h = (df["close_date"] - df["open_date"]).dt.total_seconds().to_numpy() / 3600.0
    syms = df["pair"].str.split("/").str[0]
    q90 = np.array([funding_q90(s) for s in syms])
    fund_stress = -q90 * lev * np.maximum(dur_h / 8.0, 0.0)
    pr = df["profit_ratio"].to_numpy()
    recon_err = float(np.abs(price_ret - fee_drag + fund_pr - pr).max())
    rows = []
    ladder = [
        ("as_exported (identity check)", 1.0, 0.0, False),
        (f"fee x{TH['stress_fee_mult']:.0f}", TH["stress_fee_mult"], 0.0, False),
        (f"fee x{TH['stress_fee_mult']:.0f} + slip 5bp", TH["stress_fee_mult"], 5.0, False),
        (f"fee x{TH['stress_fee_mult']:.0f} + slip {TH['stress_slip_bp']}bp + fund q90 "
         f"(BASE)", TH["stress_fee_mult"], float(TH["stress_slip_bp"]), True),
        (f"fee x{TH['stress_fee_mult']:.0f} + slip 20bp + fund q90",
         TH["stress_fee_mult"], 20.0, True),
    ]
    base_idx = 3
    base_ok = False
    for i, (name, fm, slip_bp, fstress) in enumerate(ladder):
        slip = float(slip_bp) / 10000.0
        fund = fund_stress if fstress else fund_pr
        s_pr = price_ret - fee_drag * fm - 2.0 * slip * lev + fund
        mean = float(s_pr.mean())
        pf = pf_of(s_pr)
        rows.append({"stress": name, "mean_pct": round(100 * mean, 3),
                     "pf": None if not math.isfinite(pf) else round(pf, 3),
                     "n_losers": int((s_pr < 0).sum())})
        log(f"  {name:44s} mean={100*mean:+8.3f}% PF="
            f"{'inf' if not math.isfinite(pf) else f'{pf:.3f}'}")
        if i == base_idx:
            base_ok = mean > 0 and pf > 1.0
    log(f"  identity max|recon-pr|={recon_err:.2e}")
    return {"status": "PASS" if base_ok else "FAIL",
            "detail": {"ladder": rows, "identity_max_err": recon_err,
                       "funding_q90_by_pair": {s: round(funding_q90(s), 6)
                                               for s in sorted(set(syms))}}}


def gate_sample(spec, cand, log):
    n = len(cand)
    losers = int((cand["profit_ratio"] < 0).sum())
    months = int(cand["open_date"].dt.tz_localize(None).dt.to_period("M").nunique())
    ok = (n >= TH["min_trades"] and losers >= TH["min_losers"]
          and months >= TH["min_months"])
    log(f"  trades={n}/{TH['min_trades']} losers={losers}/{TH['min_losers']} "
        f"months={months}/{TH['min_months']}")
    return {"status": "PASS" if ok else "FAIL",
            "detail": {"trades": n, "losers": losers, "months": int(months)}}


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--out-dir", default=os.path.join(HERE, "out"))
    args = ap.parse_args()
    spec = json.load(open(args.spec))
    os.makedirs(args.out_dir, exist_ok=True)

    lines = []

    def log(s=""):
        print(s)
        lines.append(s)

    log(f"SIMULATION ONLY — W3-VAL gate run {datetime.now(timezone.utc).isoformat()}")
    log(f"candidate: {spec['name']}  class {spec['strategy_class']}")
    log(f"window: {spec['window_start']} -> {spec['window_end']} "
        f"(export: {spec['candidate_zip']})")
    cand, st = load_zip_trades(spec["candidate_zip"])
    if cand is None or len(cand) == 0:
        log("NO TRADES in candidate export — nothing to gate.")
        return 1
    log(f"trades loaded: {len(cand)} "
        f"(longs {int((~cand['is_short']).sum())}, shorts "
        f"{int(cand['is_short'].sum())}), freqtrade PF "
        f"{st.get('profit_factor', 0):.3f}")
    log("")
    log("THRESHOLDS (pre-registered): " + json.dumps(TH))
    log("")

    gates = [
        ("G1 lookahead", lambda: gate_lookahead(spec, log)),
        ("G2 beats-random", lambda: gate_beats_random(spec, cand, log)),
        ("G3 BH-family", lambda: gate_bh(spec, cand, log)),
        ("G4 DSR/PSR", lambda: gate_dsr(spec, cand, log)),
        ("G5 PBO-CSCV", lambda: gate_pbo(spec, cand, log)),
        ("G6 WF/CV-split", lambda: gate_cv_split(spec, cand, log)),
        ("G7 per-regime", lambda: gate_regime(spec, cand, log)),
        ("G8 cost-stress", lambda: gate_cost_stress(spec, cand, log)),
        ("G9 sample", lambda: gate_sample(spec, cand, log)),
    ]
    results = {}
    order = {"PASS": 0, "FAIL": 1, "NOT_EVALUATED": 2}
    log("==== GATES ====")
    for name, fn in gates:
        log(f"-- {name}")
        try:
            r = fn()
        except Exception as e:  # noqa: BLE001
            r = {"status": "NOT_EVALUATED", "detail": f"error: {e}"}
        results[name] = r
        log(f"   -> {r['status']}")
        log("")

    n_pass = sum(1 for r in results.values() if r["status"] == "PASS")
    n_fail = sum(1 for r in results.values() if r["status"] == "FAIL")
    n_ne = sum(1 for r in results.values() if r["status"] == "NOT_EVALUATED")
    overall = "PASS" if (n_fail == 0 and n_ne == 0 and n_pass == len(gates)) \
        else ("FAIL" if n_fail else "NOT_EVALUATED")

    log("==== GATE TABLE ====")
    log(f"{'gate':18s} {'status':14s} detail")
    for name, _ in gates:
        r = results[name]
        det = r["detail"]
        if isinstance(det, dict):
            det = json.dumps(det)
        log(f"{name:18s} {r['status']:14s} {det}")
    log("")
    log(f"OVERALL: {overall}  ({n_pass} PASS, {n_fail} FAIL, {n_ne} NOT_EVALUATED)")

    base = os.path.join(args.out_dir, spec["name"] + "_gate")
    open(base + ".md", "w").write("\n".join(lines) + "\n")
    json.dump({"spec": spec, "thresholds": TH, "results": results,
               "overall": overall,
               "generated": datetime.now(timezone.utc).isoformat()},
              open(base + ".json", "w"), indent=1, default=str)
    log(f"\nwrote {base}.md and {base}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
