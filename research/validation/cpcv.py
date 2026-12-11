"""B3 — combinatorial purged cross-validation (CPCV) split generator.

Source: M. Lopez de Prado (2018), "Advances in Financial Machine Learning",
ch. 12 ("Backtesting through Cross-Validation"), sec. 12.3-12.4. CPCV
evaluates C(N, k) train/test combinations instead of a single K-fold path,
yielding a distribution of out-of-sample backtest results.

Purging (ch. 7): a trade carries information over its holding interval
[open_date, close_date]; any train trade whose interval overlaps a test
group (extended forward by the embargo) is removed from that split's train
set, because its label was formed partly on test-period prices.
Embargo (ch. 7): the E bars immediately after each test group are excluded
from train intervals to kill serial-correlation leakage across the boundary.

Number of backtest paths: phi = k/N * C(N, k) — each combination gives k/N
out-of-sample coverage, so the C(N, k) splits traverse the sample phi times.
"""

from __future__ import annotations

import itertools
from math import comb

import numpy as np
import pandas as pd


def map_dates_to_bars(dates, bar_times) -> np.ndarray:
    """Map timestamps to bar indices: last bar whose open time <= timestamp.

    Formula: idx = searchsorted(bar_times, date, side='right') - 1 on int64
    ns since epoch. A date exactly on a bar open maps to that bar (the
    conservative choice for purge spans). Dates before the first bar map to
    -1; callers validate.

    bar_times: sorted (ascending, unique) array-like of bar open timestamps
    (tz-aware). dates: array-like of tz-aware timestamps.
    """
    bt = pd.DatetimeIndex(pd.to_datetime(list(bar_times), utc=True))
    if len(bt) == 0:
        raise ValueError("bar_times is empty")
    if not bt.is_monotonic_increasing:
        raise ValueError("bar_times must be sorted ascending")
    d = pd.DatetimeIndex(pd.to_datetime(list(dates), utc=True))
    idx = np.searchsorted(bt.asi8, d.asi8, side="right") - 1
    return idx.astype(np.int64)


def _group_edges(n_bars: int, n_groups: int) -> np.ndarray:
    edges = np.round(np.linspace(0, n_bars, n_groups + 1)).astype(np.int64)
    if np.any(np.diff(edges) == 0):
        raise ValueError(
            f"n_groups={n_groups} yields empty groups over {n_bars} bars"
        )
    return edges


def cpcv_splits(
    trades: pd.DataFrame,
    bar_times,
    n_groups: int,
    k_test: int,
    embargo: int = 0,
) -> dict:
    """CPCV splits over the trade sequence of a backtest.

    Construction (Lopez de Prado 2018, ch. 12):
      1. Bar timeline: `bar_times` (sorted bar open timestamps) is cut into
         N = n_groups contiguous, near-equal groups; group j covers bar
         indices [edges[j], edges[j+1]).
      2. Every trade is mapped to the bar grid: open_bar = last bar open
         <= open_date; close_bar = last bar open <= close_date (a trade
         whose interval ends exactly on a bar open includes that bar — the
         conservative span).
      3. For each of the C(N, k) combinations J of test groups:
           test  = trades with open_bar inside a test group;
           purge: a train candidate is dropped when its [open_bar,
                  close_bar] interval intersects any test group extended
                  forward by `embargo` bars, i.e. when
                  open_bar < edges[j+1] + embargo  and
                  close_bar >= edges[j]   for some j in J.
         Trades straddling a boundary therefore appear in neither set of
         that split (they are the leakage carriers CPCV removes).

    Parameters
    ----------
    trades : DataFrame in loader format (needs open_date, close_date).
    bar_times : sorted bar open timestamps covering every trade
        (open_date >= bar_times[0], close_date <= bar_times[-1]).
    n_groups : N >= 2.  k_test : 1 <= k <= N-1.  embargo : E >= 0 bars.

    Returns
    -------
    dict with:
      splits : list of (train_idx, test_idx) positional-index arrays into the
          close_date-sorted trade frame, one per test-group combination;
      phi : number of backtest paths = k/N * C(N, k);
      n_groups, k_test, embargo, n_bars, n_trades;
      edges : the N+1 group edges on the bar grid;
      trades dropped per split (straddlers) count list.
    """
    if "open_date" not in trades or "close_date" not in trades:
        raise ValueError("trades needs open_date/close_date columns")
    n_groups = int(n_groups)
    k_test = int(k_test)
    embargo = int(embargo)
    if n_groups < 2:
        raise ValueError("n_groups must be >= 2")
    if not 1 <= k_test <= n_groups - 1:
        raise ValueError("need 1 <= k_test <= n_groups-1")
    if embargo < 0:
        raise ValueError("embargo must be >= 0")

    bt = pd.to_datetime(list(bar_times), utc=True)
    n_bars = len(bt)
    if n_bars < n_groups:
        raise ValueError(f"{n_bars} bars cannot form {n_groups} groups")

    df = trades.sort_values("close_date", kind="stable").reset_index(drop=True)
    open_bar = map_dates_to_bars(df["open_date"], bt)
    close_bar = map_dates_to_bars(df["close_date"], bt)
    if np.any(open_bar < 0) or np.any(close_bar < 0):
        raise ValueError("a trade starts before the first bar in bar_times")
    if np.any(close_bar >= n_bars) or np.any(close_bar < open_bar):
        raise ValueError("a trade closes after the last bar or before it opens")

    edges = _group_edges(n_bars, n_groups)
    splits = []
    dropped = []
    for combo in itertools.combinations(range(n_groups), k_test):
        lo = edges[list(combo)]
        hi = edges[[j + 1 for j in combo]] + embargo
        in_test = np.zeros(len(df), dtype=bool)
        overlap = np.zeros(len(df), dtype=bool)
        for j in combo:
            g_lo, g_hi = edges[j], edges[j + 1]
            in_test |= (open_bar >= g_lo) & (open_bar < g_hi)
        for j in combo:
            overlap |= (open_bar < edges[j + 1] + embargo) & (
                close_bar >= edges[j]
            )
        train_idx = np.flatnonzero(~in_test & ~overlap)
        test_idx = np.flatnonzero(in_test)
        splits.append((train_idx, test_idx))
        dropped.append(int(np.sum(in_test & overlap)))

    phi = (k_test / n_groups) * comb(n_groups, k_test)
    return {
        "splits": splits,
        "phi": float(phi),
        "n_groups": n_groups,
        "k_test": k_test,
        "embargo": embargo,
        "n_bars": int(n_bars),
        "n_trades": int(len(df)),
        "edges": edges,
        "dropped_per_split": dropped,
    }
