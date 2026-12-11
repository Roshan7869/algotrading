"""B1 — trade-level performance metrics.

Each function takes a trade DataFrame in the loader format (research/
validation/loader.py) and returns a plain float, or None when the quantity
is undefined (no trades, no losses, non-positive span, ...).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def profit_factor(trades: pd.DataFrame):
    """Profit factor of a closed-trade list.

    Formula: PF = sum(profit_abs | profit_abs > 0) / |sum(profit_abs |
    profit_abs < 0)| — gross profit over gross loss in account currency,
    the same quantity Freqtrade exports as 'profit_factor'.

    Returns None when there are no trades or no losing trades: PF is
    undefined without a loss side (brief B1; a zero-loss sample says nothing
    about the denominator). With losses present and no winning trades the
    ratio is defined and equals 0.0.
    """
    if trades is None or len(trades) == 0:
        return None
    pa = trades["profit_abs"].to_numpy(dtype=float)
    gross_profit = float(pa[pa > 0].sum())
    gross_loss = float(-pa[pa < 0].sum())
    if gross_loss == 0.0:
        return None
    return float(gross_profit / gross_loss)


def expectancy(trades: pd.DataFrame):
    """Expectancy = arithmetic mean of per-trade profit_ratio.

    Formula: E[r] = (1/T) * sum(profit_ratio). This is the per-trade return
    scale on which the matched-random null (B6) and gate criterion 3 are
    stated. Note: Freqtrade's own 'expectancy' export field is a
    stake-weighted mean (sum(profit_ratio*profit_abs)/sum(profit_abs));
    this function deliberately returns the unweighted mean.
    Returns None when there are no trades.
    """
    if trades is None or len(trades) == 0:
        return None
    return float(trades["profit_ratio"].to_numpy(dtype=float).mean())


def win_rate(trades: pd.DataFrame):
    """Fraction of trades with profit_abs > 0; draws count as non-wins.

    Formula: wins / T with wins = #{profit_abs > 0}.
    Returns None when there are no trades.
    """
    if trades is None or len(trades) == 0:
        return None
    pa = trades["profit_abs"].to_numpy(dtype=float)
    return float((pa > 0).sum() / len(pa))


def wins_per_30d(trades: pd.DataFrame):
    """Winning-trade frequency per 30 days.

    Formula: wins * 30 / span_days with span_days = (max(close_date) -
    min(open_date)) in days — the sample span from first entry to last exit.
    Returns None when there are no trades or the span is not positive.
    """
    if trades is None or len(trades) == 0:
        return None
    span_days = (
        trades["close_date"].max() - trades["open_date"].min()
    ).total_seconds() / 86400.0
    if span_days <= 0:
        return None
    wins = int((trades["profit_abs"].to_numpy(dtype=float) > 0).sum())
    return float(wins * 30.0 / span_days)


def max_drawdown(trades: pd.DataFrame, base: float = 1000.0):
    """Maximum drawdown of the trade-ordered equity curve.

    State (brief B1): base wallet 1000, compounding off — each closed trade
    adds its realized profit_abs to the wallet; trades are ordered by
    close_date (stable sort; the input's own order breaks ties):

        E_t   = base + sum_{i <= t} profit_abs_i
        peak_t= max_{i <= t} E_i
        DD    = max_t (peak_t - E_t) / peak_t

    Returns the maximum relative drawdown as a fraction in [0, 1); None when
    there are no trades. Freqtrade computes its 'max_drawdown_account' on the
    same close-ordered cumulative wallet curve; with the export's
    starting_balance equal to `base` the two agree up to intra-trade
    concurrency, which a trade-ordered curve does not model.
    """
    if trades is None or len(trades) == 0:
        return None
    df = trades
    if "close_date" in df.columns:
        df = df.sort_values("close_date", kind="stable")
    equity = base + df["profit_abs"].to_numpy(dtype=float).cumsum()
    peak = np.maximum.accumulate(equity)
    dd = (peak - equity) / peak
    return float(dd.max())
