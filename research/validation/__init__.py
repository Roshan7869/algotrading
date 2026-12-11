"""Track B validation harness — simulation-only statistics code.

Modules (Track B brief, docs/designs/briefs/trackB-glm.md):
    loader    — Freqtrade trade-export loader (input contract)
    metrics   — B1 PF / expectancy / win rate / wins per 30d / max drawdown
    bootstrap — B2 stationary bootstrap CIs (Politis & Romano 1994)
    cpcv      — B3 combinatorial purged CV splits (Lopez de Prado 2018 ch. 12)
    pbo       — B4 CSCV probability of backtest overfitting (Bailey et al. 2017)
    dsr       — B5 probabilistic / deflated Sharpe ratio (Bailey & Lopez de Prado 2014)
    null      — B6 matched-random entry null (design v2 s.3 arm N1)
    gate      — B7 pre-registered acceptance gate (design v2 s.4)

All randomness is seeded; no network calls; no strategies are run.
"""

from .loader import load_trades
from .metrics import (
    expectancy,
    max_drawdown,
    profit_factor,
    win_rate,
    wins_per_30d,
)
from .bootstrap import bootstrap_ci, stationary_bootstrap_indices
from .cpcv import cpcv_splits, map_dates_to_bars
from .pbo import pbo_cscv
from .dsr import deflated_sharpe_ratio, expected_max_sharpe, psr
from .null import matched_random_null
from .gate import evaluate

__all__ = [
    "load_trades",
    "profit_factor", "expectancy", "win_rate", "wins_per_30d", "max_drawdown",
    "bootstrap_ci", "stationary_bootstrap_indices",
    "cpcv_splits", "map_dates_to_bars",
    "pbo_cscv",
    "psr", "expected_max_sharpe", "deflated_sharpe_ratio",
    "matched_random_null",
    "evaluate",
]
