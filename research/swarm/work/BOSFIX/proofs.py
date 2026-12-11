"""BOSFIX correctness proofs. SIMULATION ONLY.

A. Equivalence: patched _compute_bos output == W2A _CausalBos reference (and the
   already-causal FRVP file), and != the ORIGINAL shipped _compute_bos.
B. Truncation check (references/lookahead-causal-fixes.md): populate_indicators on
   df.iloc[:k+1] must equal the full run at row k, on random k in the last 1500 bars.
"""
import importlib.util
import sys
import time

import numpy as np
import pandas as pd

A = "/home/roshan/Downloads/Algotrading"
S = A + "/user_data/strategies"
W = A + "/research/swarm/work/BOSFIX"
D = A + "/user_data/data/binance/futures"

sys.path.insert(0, S)
sys.path.insert(0, S + "/ssrn-2147012_stat_arb_hft")
sys.path.insert(0, A + "/research/swarm/work/W2A/strategies")

CFG = {"stake_currency": "USDT", "exchange": {"name": "binance", "pair_whitelist": []},
       "trading_mode": "futures", "margin_mode": "isolated", "max_open_trades": 3, "dry_run": True}


def imp(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load(sym, tf="1h"):
    df = pd.read_feather(f"{D}/{sym}_USDT_USDT-{tf}-futures.feather")
    df["date"] = pd.to_datetime(df["date"], utc=True)
    return df.sort_values("date").reset_index(drop=True)


class StubDP:
    def get_pair_dataframe(self, pair, timeframe):
        return load(pair.split("/")[0], timeframe)

    def get_analyzed_dataframe(self, pair, timeframe):
        return pd.DataFrame(), None


def prep(df):
    df = df.copy()
    df["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()
    return df


# ---------------------------------------------------------------- A. equivalence
print("=== A. equivalence of patched _compute_bos vs W2A _CausalBos reference ===")
m_live_v1 = imp(S + "/bos_v1_short_top9.py", "bfp_bos_v1")
m_orig_v1 = imp(W + "/orig/bos_v1_short_top9.py", "bfo_bos_v1")
m_causal = imp(S + "/ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py",
               "bfp_causal")
m_w2a = imp(A + "/research/swarm/work/W2A/strategies/w2a_variants.py", "bfp_w2a")

df = prep(load("SOL").tail(3000).reset_index(drop=True))

s_live = m_live_v1.BOS_V1_ShortTop9(CFG)
s_orig = m_orig_v1.BOS_V1_ShortTop9(CFG)
s_cau = m_causal.BOS_FRVP_LVN_VWAP_VolConfirmCausal(CFG)
s_ref = m_w2a.W2A_BOSV1_CAUSAL(CFG)

out_live = s_live._compute_bos(df.copy())
out_orig = s_orig._compute_bos(df.copy())
out_cau = s_cau._compute_bos(df.copy())
out_ref = s_ref._compute_bos(df.copy())

cols = ["is_swing_high", "is_swing_low", "last_swing_high", "last_swing_low", "bos_trend"]
def eq(a, b):
    return bool(np.array_equal(a, b, equal_nan=True))
for c in cols:
    a, b = out_live[c].to_numpy(), out_ref[c].to_numpy()
    same = eq(a, b)
    print(f"  patched_v1 vs W2A_CausalBos  {c:16s} identical={same}")
    assert same, f"mismatch in {c}: {np.where(a != b)[0][:10]}"

for c in ["is_swing_high", "is_swing_low"]:
    a, b = out_live[c].to_numpy(), out_cau[c].to_numpy()
    print(f"  patched_v1 vs causal_FRVP    {c:16s} identical={eq(a, b)}")
    assert eq(a, b)
for c in ["last_swing_high", "last_swing_low"]:
    a, b = out_live[c].to_numpy(), out_cau[c].to_numpy()
    same = eq(a, b)
    print(f"  patched_v1 vs causal_FRVP    {c:16s} identical={same}")
    assert same
print(f"  patched_v1 vs causal_FRVP    bos_trend         identical="
      f"{eq(out_live['bos_trend'].to_numpy(), out_cau['bos_trend'].to_numpy())}")

# patched must DIFFER from the original (proves the shipped leak and the change)
for c in cols:
    a, b = out_live[c].to_numpy(), out_orig[c].to_numpy()
    if c in ("is_swing_high", "is_swing_low"):
        # original publishes at bar i, patched at i+half -> shifted by construction
        n = len(a)
        half = 10
        shifted_ok = np.array_equal(a[half:], b[:-half][: n - half])
        print(f"  patched vs ORIGINAL          {c:16s} equals-orig-shifted-by-half={shifted_ok}")
        assert shifted_ok
    else:
        ndiff = int((~np.isclose(a, b, equal_nan=True)).sum())
        print(f"  patched vs ORIGINAL          {c:16s} differing_rows={ndiff}")
        assert ndiff > 0, f"{c} unchanged vs original — patch may be a no-op!"
print("A: PASS")

# ---------------------------------------------------------- B. truncation check
print("\n=== B. truncation causality check ===")
import random
random.seed(20261123)

JOBS = [
    ("bos_v1_short_top9.py", "BOS_V1_ShortTop9", "1h", S),
    ("bos_v2_sl_optimizer.py", "BOS_V2_Short_SL4", "1h", S),
    ("bos_v4_4h_validation.py", "BOS_V4_4H_Validation", "4h", S),
    ("ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm.py",
     "BOS_FRVP_LVN_VWAP_VolConfirm", "1h", S),
    ("ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py",
     "BOS_FRVP_LVN_VWAP_VolConfirmCausal", "1h", S),
]

SIGCOLS = ["is_swing_high", "is_swing_low", "last_swing_high", "last_swing_low",
           "bos_trend", "short_partial", "enter_short", "enter_long", "exit_short", "exit_long"]

for rel, cls, tf, base in JOBS:
    m = imp(f"{base}/{rel}", "bft_" + cls)
    strat = getattr(m, cls)(CFG)
    strat.dp = StubDP()
    data = load("SOL", tf).tail(1600).reset_index(drop=True)
    t0 = time.time()
    full = strat.populate_indicators(data.copy(), {"pair": "SOL/USDT:USDT"})
    full = strat.populate_entry_trend(full, {"pair": "SOL/USDT:USDT"})
    full = strat.populate_exit_trend(full, {"pair": "SOL/USDT:USDT"})
    t_full = time.time() - t0
    ks = sorted(random.sample(range(700, len(data) - 5), 8))
    bad = []
    for k in ks:
        part = strat.populate_indicators(data.iloc[: k + 1].copy(), {"pair": "SOL/USDT:USDT"})
        part = strat.populate_entry_trend(part, {"pair": "SOL/USDT:USDT"})
        part = strat.populate_exit_trend(part, {"pair": "SOL/USDT:USDT"})
        row_f = full.iloc[k]
        row_p = part.iloc[k]
        for c in SIGCOLS:
            if c not in full.columns:
                continue
            v1, v2 = row_f[c], row_p[c]
            if isinstance(v1, float) and np.isnan(v1):
                ok = isinstance(v2, float) and np.isnan(v2)
            else:
                ok = v1 == v2
            if not ok:
                bad.append((k, c, v1, v2))
    status = "PASS" if not bad else "FAIL"
    print(f"  {cls:42s} tf={tf:2s} bars={len(data):4d} full={t_full:5.1f}s "
          f"trunc@{ks} -> {status}")
    for k, c, v1, v2 in bad[:10]:
        print(f"      k={k} col={c} full={v1} trunc={v2}")
    assert not bad
print("B: PASS")
print("ALL_PROOFS_PASS")
