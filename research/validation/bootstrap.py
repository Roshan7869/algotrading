"""B2 — stationary bootstrap confidence intervals.

Source: D. N. Politis & J. P. Romano (1994), "The Stationary Bootstrap",
Journal of the American Statistical Association 89(428), pp. 1303-1313.
The trade sequence is ordered by close_date; blocks are geometric with
expected length `mean_block` (jump probability p = 1/mean_block to a
uniformly resampled start, otherwise the next index on a circular timeline).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .metrics import expectancy as _expectancy
from .metrics import profit_factor as _profit_factor

DEFAULT_SEED = 20261123


def stationary_bootstrap_indices(n: int, n_boot: int, mean_block: float, seed: int = DEFAULT_SEED):
    """Index matrix (n_boot, n) for the stationary bootstrap.

    Algorithm (Politis & Romano 1994): place the series on a circle of
    length n; the first position is a uniform draw on {0..n-1}; at each
    subsequent position, with probability p = 1/mean_block the walk jumps to
    a fresh uniform start, otherwise it advances to (previous + 1) mod n.
    Expected block length is 1/p = mean_block. Seeded via numpy default_rng.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    if n_boot < 1:
        raise ValueError("n_boot must be >= 1")
    if mean_block < 1:
        raise ValueError("mean_block must be >= 1 (trade counts)")
    rng = np.random.default_rng(seed)
    p = 1.0 / float(mean_block)
    starts = rng.integers(0, n, size=(n_boot, n))
    jump = rng.random((n_boot, n)) < p
    idx = np.empty((n_boot, n), dtype=np.int64)
    idx[:, 0] = starts[:, 0]
    for j in range(1, n):
        idx[:, j] = np.where(jump[:, j], starts[:, j], (idx[:, j - 1] + 1) % n)
    return idx


def bootstrap_ci(
    trades: pd.DataFrame,
    n_boot: int = 1000,
    mean_block: float = 5.0,
    ci: float = 95.0,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Percentile CI for profit factor and expectancy via the stationary bootstrap.

    Method: B = n_boot stationary-bootstrap resamples of the trade sequence
    (ordered by close_date, stable; if the frame has no close_date column it
    is taken as already ordered); PF and expectancy are recomputed on every
    resample and the ci% percentile interval is returned.

    Formulas per resample:
        PF        = sum(profit_abs > 0) / |sum(profit_abs < 0)   [on profit_abs]
        expectancy= mean(profit_ratio)                             [on profit_ratio]
    PF is undefined on a resample with no losing trade; such resamples are
    excluded from the PF percentile (count returned as n_pf_undefined) and
    never counted as 0 or infinity. If every resample is PF-undefined the PF
    CI is (None, None).

    mean_block: expected block length in trades. Design v2 s.4 sets the block
    length to the mean trade duration in trades with a floor of 5; this floor
    is the default here and callers pass their computed value.

    Seeded; returns a dict, no side effects.
    """
    df = trades
    if df is None or len(df) == 0:
        return {
            "pf_ci": (None, None), "expectancy_ci": (None, None),
            "pf_point": None, "expectancy_point": None,
            "n_boot": int(n_boot), "mean_block": float(mean_block), "ci": float(ci),
            "n_trades": 0, "n_pf_undefined": int(n_boot), "seed": int(seed),
        }
    if "close_date" in df.columns:
        df = df.sort_values("close_date", kind="stable")
    pa = df["profit_abs"].to_numpy(dtype=float)
    pr = df["profit_ratio"].to_numpy(dtype=float)
    n = len(df)

    idx = stationary_bootstrap_indices(n, n_boot, mean_block, seed)
    pa_b = pa[idx]
    gp = np.clip(pa_b, 0.0, None).sum(axis=1)
    gl = np.clip(-pa_b, 0.0, None).sum(axis=1)
    defined = gl > 0.0
    n_undef = int((~defined).sum())
    if defined.any():
        pf_boot = gp[defined] / gl[defined]
    else:
        pf_boot = None
    exp_boot = pr[idx].mean(axis=1)

    alpha = (100.0 - float(ci)) / 2.0
    qs = [alpha, 100.0 - alpha]
    pf_ci = (
        tuple(float(x) for x in np.percentile(pf_boot, qs))
        if pf_boot is not None else (None, None)
    )
    exp_ci = tuple(float(x) for x in np.percentile(exp_boot, qs))

    return {
        "pf_ci": pf_ci,
        "expectancy_ci": exp_ci,
        "pf_point": _profit_factor(df),
        "expectancy_point": _expectancy(df),
        "n_boot": int(n_boot),
        "mean_block": float(mean_block),
        "ci": float(ci),
        "n_trades": int(n),
        "n_pf_undefined": n_undef,
        "seed": int(seed),
    }
