"""B6 — matched-random entry null (design v2 s.3, arm N1).

Given a candle feather (or dict of feathers, one per pair) and a strategy's
trade list, generate R seeded random trade lists that match the strategy on
every structural property except the entry signal:

    - same trade count per (pair, side);
    - same holding-time distribution (durations resampled with replacement
      from the strategy's own per-(pair, side) durations);
    - entries only at bar opens (uniform over the candle range, warm-up
      excluded);
    - a fixed price-distance stop k * ATR14 placed at entry (Wilder ATR,
      computed only from bars that closed at or before the bar before the
      entry bar: strictly causal, no future bar enters the stop distance);
    - fee 0.05% per side (taker), charged on notional;
    - time exit at the open of the bar `duration_bars` after entry.

Exit price model (documented assumption): when a bar's low (long) / high
(short) crosses the stop level, the fill is at the stop level; if the bar
*gaps* through the stop at its open, the fill is the open (the worse,
realizable price). With intra-bar paths this is the standard fill-at-stop
idealization; on a continuous random walk it makes the exit price a
martingale sampled at a bounded stopping time, so the theoretical null
expectancy is exactly -2*fee (Kaminski & Lo 2014: under a random walk a
stop does not change the expected return — it only reshapes the tails).

Return metric: profit_ratio at the strategy's leverage (see leverage_mode),
    long :  L * ( (1 - fee) * P_exit / P_entry - (1 + fee) )
    short:  L * ( (1 - fee) - (1 + fee) * P_exit / P_entry )
with L resampled from the strategy's per-trade leverage (leverage_mode=
"resample", the default, so gate criterion 3 compares like with like) or
fixed at 1 ("one"). profit_abs = profit_ratio * 1.0 (unit stake; PF is
invariant to a constant positive stake scale).

Returns the distribution of expectancy and PF over the R runs, plus the
95th percentile of expectancy that gate criterion 3 consumes.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_SEED = 20261123


def _load_candle_frame(spec) -> pd.DataFrame:
    """Candles -> DataFrame(date, open, high, low, close), sorted, reset."""
    if isinstance(spec, (str, Path)):
        df = pd.read_feather(str(spec))
    elif isinstance(spec, pd.DataFrame):
        df = spec.copy()
    else:
        raise ValueError(f"candle spec must be a feather path or DataFrame, got {type(spec)}")
    need = {"date", "open", "high", "low", "close"}
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"candles missing columns {sorted(missing)}")
    df = df.sort_values("date", kind="stable").reset_index(drop=True)
    return df[["date", "open", "high", "low", "close"]]


def _prepare_candles(candles, pairs) -> dict:
    """Normalize the `candles` argument to {pair: (arrays, atr, tf_min)}."""
    if isinstance(candles, dict):
        specs = dict(candles)
    else:
        if len(pairs) != 1:
            raise ValueError(
                "a single candle path/Frame only supports a single-pair trade "
                f"list; got pairs {sorted(pairs)} — pass a dict {{pair: path}}"
            )
        specs = {pairs[0]: candles}
    for p in pairs:
        if p not in specs:
            raise ValueError(f"no candles provided for pair {p!r}")
    out = {}
    for pair, spec in specs.items():
        df = _load_candle_frame(spec)
        n = len(df)
        if n < 16:
            raise ValueError(f"pair {pair!r} has only {n} bars; need >= 16")
        dates = pd.to_datetime(df["date"], utc=True)
        diffs = dates.diff().dropna().dt.total_seconds()
        tf_min = float(np.median(diffs)) / 60.0
        if not (tf_min > 0):
            raise ValueError(f"pair {pair!r}: non-positive bar spacing")
        out[pair] = {
            "date": dates,
            "open": df["open"].to_numpy(dtype=float),
            "high": df["high"].to_numpy(dtype=float),
            "low": df["low"].to_numpy(dtype=float),
            "close": df["close"].to_numpy(dtype=float),
            "atr": _wilder_atr(df, 14),
            "tf_min": tf_min,
            "n_bars": n,
        }
    return out


def _wilder_atr(df: pd.DataFrame, period: int = 14) -> np.ndarray:
    """Wilder (1978) ATR: smoothing (prev*13 + TR)/14, SMA seed.

    Formula: TR_i = max(high_i - low_i, |high_i - close_{i-1}|,
    |low_i - close_{i-1}|); ATR_{period-1} = mean(TR_0..TR_{period-1});
    ATR_i = ((period-1)*ATR_{i-1} + TR_i) / period for i >= period.
    ATR_i uses bars 0..i only (causal); indices < period-1 are NaN.
    """
    high = df["high"].to_numpy(dtype=float)
    low = df["low"].to_numpy(dtype=float)
    close = df["close"].to_numpy(dtype=float)
    n = len(df)
    tr = np.empty(n)
    tr[0] = high[0] - low[0]
    pc = close[:-1]
    tr[1:] = np.maximum.reduce([
        high[1:] - low[1:],
        np.abs(high[1:] - pc),
        np.abs(low[1:] - pc),
    ])
    atr = np.full(n, np.nan)
    atr[period - 1] = tr[:period].mean()
    for i in range(period, n):
        atr[i] = ((period - 1) * atr[i - 1] + tr[i]) / period
    return atr


def matched_random_null(
    candles,
    trades: pd.DataFrame,
    R: int = 1000,
    k: float = 2.0,
    fee: float = 0.0005,
    seed: int = DEFAULT_SEED,
    leverage_mode: str = "resample",
    atr_period: int = 14,
) -> dict:
    """Distribution of expectancy and PF over R matched-random trade lists.

    Seeded: one numpy default_rng(seed) drives entry indices, duration
    resampling and leverage resampling, in a fixed (run, pair, side, i)
    order — same seed, same output, bit for bit.

    See the module docstring for the matching rules, the stop model and the
    profit_ratio formula. Parameters:
        candles : feather path, DataFrame(date,open,high,low,close), or dict
            {pair: path-or-DataFrame} covering every pair in `trades`.
        trades : strategy trade list in loader format (needs pair, is_short,
            open_date, close_date; leverage used when leverage_mode="resample").
        R : number of random replications.
        k : stop distance in ATR14 units.
        fee : per-side fee on notional (default 0.05% taker).
        leverage_mode : "resample" — pair each resampled duration with the
            source trade's leverage; "one" — fixed 1x.

    Returns a dict with expectancy_runs (R,), pf_runs (R, NaN where PF is
    undefined — never 0 or inf), summary percentiles for both, the config
    echo, the per-(pair, side) counts matched, and the last run's trade
    frame for inspection.
    """
    R = int(R)
    if R < 1:
        raise ValueError("R must be >= 1")
    k = float(k)
    if not k > 0:
        raise ValueError("k must be > 0")
    fee = float(fee)
    if not 0.0 <= fee < 1.0:
        raise ValueError("fee must be in [0, 1)")
    if leverage_mode not in ("resample", "one"):
        raise ValueError("leverage_mode must be 'resample' or 'one'")
    if trades is None or len(trades) == 0:
        raise ValueError("trades is empty")
    for col in ("pair", "is_short", "open_date", "close_date"):
        if col not in trades.columns:
            raise ValueError(f"trades missing column {col!r}")

    pairs = sorted(trades["pair"].unique().tolist())
    prepared = _prepare_candles(candles, pairs)

    durations = pd.to_datetime(trades["close_date"], utc=True) - pd.to_datetime(
        trades["open_date"], utc=True
    )
    dur_min = (durations.dt.total_seconds() / 60.0).to_numpy(dtype=float)
    if np.any(dur_min < 0):
        raise ValueError("a trade closes before it opens")
    if "leverage" in trades.columns:
        lev = trades["leverage"].to_numpy(dtype=float)
    else:
        lev = np.ones(len(trades))

    groups = []
    for pair in pairs:
        for side in (False, True):
            mask = (trades["pair"] == pair) & (trades["is_short"] == side)
            idx = np.flatnonzero(mask.to_numpy())
            if len(idx) == 0:
                continue
            groups.append({
                "pair": pair, "short": bool(side), "count": int(len(idx)),
                "dur_pool": dur_min[idx], "lev_pool": lev[idx],
            })

    rng = np.random.default_rng(seed)
    exp_runs = np.empty(R)
    pf_runs = np.full(R, np.nan)
    n_pf_undef = 0
    last_frame = None
    one = np.ones(1)

    for r in range(R):
        rows = []
        for g in groups:
            c = prepared[g["pair"]]
            o, h, l, atr = c["open"], c["high"], c["low"], c["atr"]
            n_bars = c["n_bars"]
            warmup = atr_period
            if n_bars < warmup + 2:
                raise ValueError(f"pair {g['pair']!r} too short for entries")
            e_idx = rng.integers(warmup, n_bars - 1, size=g["count"])
            d_idx = rng.integers(0, len(g["dur_pool"]), size=g["count"])
            for i in range(g["count"]):
                e = int(e_idx[i])
                entry = o[e]
                a = atr[e - 1]
                if not np.isfinite(a) or a <= 0:
                    raise ValueError(
                        f"ATR undefined at entry bar {e} for {g['pair']!r}"
                    )
                stop = entry - k * a if not g["short"] else entry + k * a
                dur_bars = max(1, int(round(g["dur_pool"][d_idx[i]] / c["tf_min"])))
                exit_bar = e + dur_bars
                clamped = exit_bar > n_bars - 1
                if clamped:
                    exit_bar = n_bars - 1
                if g["short"]:
                    seg = h[e:exit_bar]
                    hit = seg >= stop
                else:
                    seg = l[e:exit_bar]
                    hit = seg <= stop
                reason = "time_exit"
                if clamped:
                    reason = "end_of_data"
                if hit.any():
                    b = e + int(np.argmax(hit))
                    if g["short"]:
                        fill = max(o[b], stop)
                    else:
                        fill = min(o[b], stop)
                    reason = "stop_loss"
                else:
                    fill = o[exit_bar]
                lev = float(g["lev_pool"][d_idx[i]]) if leverage_mode == "resample" else 1.0
                m = fill / entry if entry != 0 else np.nan
                if g["short"]:
                    # short: sell at entry, buy back at fill
                    pr = lev * ((1.0 - fee) - (1.0 + fee) * m)
                else:
                    # long: buy at entry, sell at fill
                    pr = lev * ((1.0 - fee) * m - (1.0 + fee))
                rows.append({
                    "pair": g["pair"], "is_short": g["short"],
                    "open_date": c["date"].iloc[e], "close_date": c["date"].iloc[exit_bar],
                    "open_rate": entry, "close_rate": float(fill),
                    "profit_ratio": float(pr), "profit_abs": float(pr),
                    "exit_reason": reason, "leverage": lev,
                })
        run = pd.DataFrame(rows)
        exp_runs[r] = float(run["profit_ratio"].mean())
        pa = run["profit_abs"].to_numpy(dtype=float)
        gl = float(-pa[pa < 0].sum())
        if gl > 0.0:
            pf_runs[r] = float(pa[pa > 0].sum()) / gl
        else:
            n_pf_undef += 1
        last_frame = run

    def _summary(x):
        return {
            "mean": float(np.mean(x)),
            "std": float(np.std(x, ddof=1)) if len(x) > 1 else 0.0,
            "se": float(np.std(x, ddof=1) / np.sqrt(len(x))) if len(x) > 1 else 0.0,
            "p5": float(np.percentile(x, 5)),
            "p50": float(np.percentile(x, 50)),
            "p95": float(np.percentile(x, 95)),
        }

    pf_defined = pf_runs[np.isfinite(pf_runs)]
    return {
        "expectancy_runs": exp_runs,
        "pf_runs": pf_runs,
        "expectancy": _summary(exp_runs),
        "pf": (
            {**_summary(pf_defined), "n_undefined": int(n_pf_undef)}
            if len(pf_defined) else
            {"mean": None, "std": None, "se": None, "p5": None, "p50": None,
             "p95": None, "n_undefined": int(n_pf_undef)}
        ),
        "config": {
            "R": R, "k": k, "fee": fee, "seed": int(seed),
            "leverage_mode": leverage_mode, "atr_period": int(atr_period),
        },
        "counts": {(g["pair"], g["short"]): g["count"] for g in groups},
        "null_trades_last_run": last_frame,
    }
