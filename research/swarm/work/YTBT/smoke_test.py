"""SIMULATION ONLY — YTBT smoke test.

1. Compiles the strategy module and runs populate_* on real 1h/4h data.
2. Causality truncation check: for random bars k, populate_indicators on
   df.iloc[:k+1] must match the full-run value at row k for every signal /
   level column (the independent lookahead test; see skill reference).
3. Signal counts and enter/exit collision counts (entry skipped when the exit
   signal is true on the same candle).
No freqtrade process is started; pure pandas + the strategy classes.
"""
import sys
import types

import numpy as np
import pandas as pd

ROOT = "/home/roshan/Downloads/Algotrading"
DATA = ROOT + "/user_data/data/binance/futures"
sys.path.insert(0, ROOT + "/research/swarm/work/YTBT/strategies")

import ytbt_variants as Y  # noqa: E402

PAIRS = ["SOL", "XRP", "SUI"]
FAILS = []


def check(cond, msg):
    tag = "ok" if cond else "FAIL"
    print(f"[{tag}] {msg}")
    if not cond:
        FAILS.append(msg)


class _DP:
    """Minimal dataprovider stub: serves 4h feathers by pair."""

    def __init__(self):
        self.cache = {}

    def get_pair_dataframe(self, pair, timeframe):
        key = (pair, timeframe)
        if key not in self.cache:
            sym = pair.split("/")[0]
            self.cache[key] = pd.read_feather(
                f"{DATA}/{sym}_USDT_USDT-{timeframe}-futures.feather")
        return self.cache[key].copy()


def load_1h(sym, start=None):
    df = pd.read_feather(f"{DATA}/{sym}_USDT_USDT-1h-futures.feather")
    if start:
        df = df[df["date"] >= pd.Timestamp(start, tz="UTC")]
    return df.reset_index(drop=True)


def prep(strategy_cls, df1h, dp):
    s = strategy_cls({})
    s.dp = dp
    ind = s.populate_indicators(df1h.copy(), {"pair": "SOL/USDT:USDT"})
    ent = s.populate_entry_trend(ind.copy(), {"pair": "SOL/USDT:USDT"})
    ex = s.populate_exit_trend(ent.copy(), {"pair": "SOL/USDT:USDT"})
    return s, ind, ent, ex


STRATS = ["YTBT_ST_1H", "YTBT_ST_4H", "YTBT_VD_1H", "YTBT_VD_4H", "YTBT_DC_1H",
          "YTBT_DC_4H", "YTBT_AO_1H", "YTBT_AO_4H", "YTBT_MB_1H", "YTBT_MB_4H"]

dp = _DP()
print("=" * 70)
print("STEP 1+3: populate on 3 months of SOL 1h; signal counts; collisions")
print("=" * 70)
for name in STRATS:
    cls = getattr(Y, name)
    df = load_1h("SOL", "2025-06-01")
    s, ind, ent, ex = prep(cls, df, dp)
    nl = int((ent["enter_long"] == 1).sum())
    ns = int((ent["enter_short"] == 1).sum())
    # collision on the SAME candle (entry would be skipped by freqtrade)
    col_l = int(((ent["enter_long"] == 1) & (ex["exit_long"] == 1)).sum())
    col_s = int(((ent["enter_short"] == 1) & (ex["exit_short"] == 1)).sum())
    x_l = int((ex["exit_long"] == 1).sum())
    x_s = int((ex["exit_short"] == 1).sum())
    print(f"{name:14s} enterL={nl:4d} enterS={ns:4d} exitL={x_l:4d} exitS={x_s:4d} "
          f"collisions L={col_l} S={col_s}")
    check(not pd.isna(ent["enter_long"]).any(), f"{name}: enter_long has no NaN")

print()
print("=" * 70)
print("STEP 2: causality truncation check (independent of lookahead-analysis)")
print("=" * 70)
LEVEL_COLS = ["sl_long", "sl_short", "atr", "ema200", "vwap", "adx", "chop", "ema50",
              "hh20", "ll20", "hh40", "ll40", "ema100", "roc10", "obv", "obv_ma",
              "st_dir", "st_line", "plus_di", "minus_di",
              "enter_long", "enter_short", "exit_long", "exit_short"]
rng = np.random.default_rng(7)
for name in STRATS:
    cls = getattr(Y, name)
    df_full = load_1h("SOL", "2025-06-01")          # 3 months ~ 2200 bars
    s, ind_full, _, _ = prep(cls, df_full, dp)
    cols = [c for c in LEVEL_COLS if c in ind_full.columns]
    n = len(ind_full)
    ks = rng.integers(600, n - 2, size=25)
    bad = 0
    for k in ks:
        part = prep(cls, df_full.iloc[: k + 1].reset_index(drop=True), dp)[1]
        for c in cols:
            a, b = ind_full[c].iloc[k], part[c].iloc[k]
            if pd.isna(a) and pd.isna(b):
                continue
            if pd.isna(a) != pd.isna(b) or not np.isclose(float(a), float(b), equal_nan=True):
                bad += 1
                print(f"  {name}: MISMATCH col={c} k={k} full={a} cut={b}")
    check(bad == 0, f"{name}: truncation check over 25 bars x {len(cols)} cols "
                    f"({'0 mismatches' if bad == 0 else str(bad)})")

print()
print("=" * 70)
print("STEP 4: informative-merge causality (4h): value at 1h bar t must equal the")
print("value computed from 4h bars CLOSED before t (spot-check by hand)")
print("=" * 70)
for name in ["YTBT_ST_4H", "YTBT_VD_4H", "YTBT_DC_4H", "YTBT_AO_4H", "YTBT_MB_4H"]:
    cls = getattr(Y, name)
    df = load_1h("SOL", "2025-06-01")
    s, ind, _, _ = prep(cls, df, dp)
    inf = dp.get_pair_dataframe("SOL/USDT:USDT", "4h")
    core = Y.CORES[cls.core_name](inf.copy())
    # pick a 4h bar INSIDE the 1h window (after 2025-06-01 + warmup)
    dmin = df["date"].min()
    idx_candidates = np.where(core["date"] >= dmin + pd.Timedelta(days=10))[0]
    idx = int(idx_candidates[0])
    d4 = core["date"].iloc[idx]           # 4h open time
    # a 4h candle dated d4 closes at d4+4h; its values may first appear on the
    # 1h bar opening d4+3h (merge_informative_pair shifts by tf_inf - 1h).
    first_live = d4 + pd.Timedelta(hours=3)
    pos = int(ind["date"].searchsorted(first_live))
    cols4 = [c for c in ("adx", "st_dir", "hh20", "obv") if c in core.columns]
    col = cols4[0] if cols4 else "close"
    val4 = core[col].iloc[idx]
    got = ind[col].iloc[pos] if col in ind.columns else None
    okv = (pd.isna(val4) and (got is None or pd.isna(got))) or (
        got is not None and np.isclose(float(val4), float(got), equal_nan=True))
    check(okv, f"{name}: 4h {col} at {d4} first visible on 1h bar {first_live} "
              f"(4h={val4} 1h={got})")
    prev = ind[col].iloc[pos - 1] if col in ind.columns else None
    prev4 = core[col].iloc[idx - 1]
    okp = (pd.isna(prev4) and (prev is None or pd.isna(prev))) or (
        prev is not None and np.isclose(float(prev4), float(prev), equal_nan=True))
    check(okp, f"{name}: 1h bar {ind['date'].iloc[pos-1]} still shows previous 4h {col}")

print()
print("=" * 70)
print("STEP 5: baselines instantiate and produce entries")
print("=" * 70)
for name in ["YTBT_RandomShort", "YTBT_AllShorts"]:
    cls = getattr(Y, name)
    s = cls({})
    df = load_1h("SOL", "2025-06-01")
    ind = s.populate_indicators(df.copy(), {"pair": "SOL/USDT:USDT"})
    ent = s.populate_entry_trend(ind.copy(), {"pair": "SOL/USDT:USDT"})
    ns = int((ent["enter_short"] == 1).sum())
    print(f"{name}: enter_short={ns} / {len(df)} bars")
    check(ns > 0, f"{name}: entries produced")

print()
if FAILS:
    print(f"SMOKE TEST FAILED: {len(FAILS)} checks")
    for f in FAILS:
        print(" -", f)
    sys.exit(1)
print("SMOKE TEST PASSED")
