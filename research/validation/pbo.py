"""B4 — probability of backtest overfitting via CSCV.

Source: D. H. Bailey, J. M. Borwein, M. Lopez de Prado, Q. J. Zhu (2017),
"The Probability of Backtest Overfitting", Journal of Computational Finance
20(4), pp. 39-70. Combinatorially Symmetric Cross-Validation (CSCF/CSCV):
the observation rows of M are split into S contiguous blocks; every way of
choosing S/2 blocks as the training set (the complement is the test set)
is evaluated; the in-sample-best variant is ranked out-of-sample; PBO is
the frequency with which that variant ranks at or below the out-of-sample
median.
"""

from __future__ import annotations

import itertools
from math import comb

import numpy as np
from scipy.stats import rankdata


def _sharpe_from_sums(sums: np.ndarray, sumsq: np.ndarray, counts: np.ndarray):
    """Non-annualized Sharpe = mean / std (population) from block aggregates.

    mean = sum/T; var = sumsq/T - mean^2; Sharpe = mean/sqrt(var), with
    var clipped at 0 and Sharpe defined as 0.0 when var == 0 (degenerate,
    constant-return column — the paper's ranking needs a finite value).
    The annualization factor cancels in within-split ranking, so the
    per-period Sharpe is used directly.
    """
    mean = sums / counts
    var = np.clip(sumsq / counts - mean ** 2, 0.0, None)
    std = np.sqrt(var)
    safe_std = np.where(std > 0.0, std, 1.0)
    return np.where(std > 0.0, mean / safe_std, 0.0)


def pbo_cscv(M, S: int) -> dict:
    """Probability of backtest overfitting on a per-block return matrix.

    Algorithm (Bailey, Borwein, Lopez de Prado & Zhu 2017, sec. 4, "CSCV"):
      1. Split the T rows of M (T time-blocks x n variants of per-block
         returns) into S even, contiguous blocks.
      2. For each of the C(S, S/2) combinations J of S/2 blocks:
           train = blocks in J, test = the remaining S/2 blocks;
           rank variants by train Sharpe; n* = argmax (ties by column
           order — deterministic);
           omega = test-set rank of n* (0 = best), from ordinal ranks of
           descending test Sharpe;
           relative rank lambda = omega / (n - 1);
           logit = ln(lambda / (1 - lambda)); lambda = 0 -> -inf,
           lambda = 1 -> +inf.
      3. PBO = fraction of combinations with logit > 0, i.e. the
         train-best below the test median (code: np.mean(logits > 0.0)).

    The logit distribution itself is returned (the paper reports it as the
    overfitting assessment; ±inf entries mark rank-0 / rank-(n-1) outcomes).

    Sign convention (Bailey et al. 2017, sec. 4; confirmed by extreme cases
    and by the mlfinlab CSCV implementation): overfitting for a combination
    means the train-best variant UNDERPERFORMS the test median, i.e. omega >
    (n-1)/2, lambda > 1/2, logit > 0. PBO is the fraction of combinations
    with logit > 0. If the train-best is always the test-best (lambda = 0,
    logit = -inf) there is no overfitting and PBO = 0; if it is always the
    test-worst (lambda = 1, logit = +inf) PBO = 1.

    Parameters: M — (T, n) array-like, n >= 2; S — even, 2 <= S <= T.
    """
    M = np.asarray(M, dtype=float)
    if M.ndim != 2:
        raise ValueError("M must be 2-D (T blocks x n variants)")
    T, n = M.shape
    if n < 2:
        raise ValueError("CSCV needs >= 2 variants (columns of M)")
    S = int(S)
    if S < 2 or S % 2 != 0:
        raise ValueError("S must be even and >= 2")
    if S > T:
        raise ValueError("S cannot exceed the number of rows T")
    if not np.isfinite(M).all():
        raise ValueError("M contains non-finite returns")

    edges = np.round(np.linspace(0, T, S + 1)).astype(int)
    if np.any(np.diff(edges) == 0):
        raise ValueError(f"S={S} yields empty blocks over T={T} rows")
    sums = np.empty((S, n))
    sumsq = np.empty((S, n))
    counts = np.empty(S)
    for j in range(S):
        block = M[edges[j]:edges[j + 1]]
        sums[j] = block.sum(axis=0)
        sumsq[j] = (block ** 2).sum(axis=0)
        counts[j] = block.shape[0]

    combos = list(itertools.combinations(range(S), S // 2))
    logits = np.empty(len(combos))
    lambdas = np.empty(len(combos))
    for c, combo in enumerate(combos):
        test = tuple(set(range(S)) - set(combo))
        tr_s = sums[list(combo)].sum(axis=0)
        tr_q = sumsq[list(combo)].sum(axis=0)
        tr_t = counts[list(combo)].sum()
        te_s = sums[list(test)].sum(axis=0)
        te_q = sumsq[list(test)].sum(axis=0)
        te_t = counts[list(test)].sum()
        sharpe_tr = _sharpe_from_sums(tr_s, tr_q, tr_t)
        sharpe_te = _sharpe_from_sums(te_s, te_q, te_t)
        best = int(np.argmax(sharpe_tr))
        omega = int(rankdata(-sharpe_te, method="ordinal")[best]) - 1
        lam = omega / (n - 1)
        lambdas[c] = lam
        if lam <= 0.0:
            logits[c] = -np.inf
        elif lam >= 1.0:
            logits[c] = np.inf
        else:
            logits[c] = float(np.log(lam / (1.0 - lam)))

    return {
        "pbo": float(np.mean(logits > 0.0)),
        "logits": logits,
        "lambdas": lambdas,
        "n_combinations": len(combos),
        "n_combinations_expected": comb(S, S // 2),
        "S": S,
        "n_variants": int(n),
        "T": int(T),
    }
