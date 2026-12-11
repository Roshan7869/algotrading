"""B5 — probabilistic and deflated Sharpe ratios.

Sources:
  - D. H. Bailey, M. Lopez de Prado (2014), "The Deflated Sharpe Ratio:
    Correcting for Selection Bias, Backtest Overfitting and Non-Normality",
    Journal of Portfolio Management 40(5), pp. 94-107.
  - PSR: D. H. Bailey, M. Lopez de Prado (2012), "The Sharpe Ratio Efficient
    Frontier", Journal of Risk 15(2).
  - Variance of the SR estimator (skew/kurtosis correction):
    E. Mertens (2002), "Normality of returns is not the issue",
    and A. W. Lo (2002), "The Statistics of Sharpe Ratios", FAJ 58(4).

PSR(SR*) answers: what is the probability that the true Sharpe exceeds the
benchmark SR*, given the observed sample skew and kurtosis? DSR applies the
same test with SR* set to the expected maximum Sharpe of N independent
trials of variance V[SR_n] — the multiple-testing-corrected hurdle.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import kurtosis, norm, skew

EULER_MASCHERONI = 0.5772156649015329


def _moments(x: np.ndarray):
    """Population mean, std, skewness gamma_3 and raw kurtosis gamma_4.

    gamma_4 is the non-excess kurtosis (normal = 3), as used in the
    Mertens/Lo variance formula below.
    """
    mean = float(x.mean())
    std = float(x.std())
    g3 = float(skew(x, bias=True))
    g4 = float(kurtosis(x, fisher=False, bias=True))
    return mean, std, g3, g4


def psr(returns, sr_star: float = 0.0):
    """Probabilistic Sharpe ratio at benchmark SR*.

    Formula (Bailey & Lopez de Prado 2012/2014):

        PSR(SR*) = Phi( (SR - SR*) * sqrt(T - 1)
                          / sqrt(1 - gamma_3*SR + (gamma_4 - 1)/4 * SR^2) )

    with SR the sample (non-annualized) Sharpe mean/std, T the sample
    length, gamma_3 the sample skewness and gamma_4 the sample kurtosis
    (normal = 3). The denominator is the Mertens/Lo asymptotic standard
    deviation of the SR estimator; the expression under the square root is
    floored: if it is non-positive (extreme skew/kurtosis with large SR)
    PSR is undefined and None is returned, as with std == 0 or T < 2.
    """
    x = np.asarray(returns, dtype=float)
    x = x[np.isfinite(x)]
    T = x.size
    if T < 2:
        return None
    mean = float(x.mean())
    std = float(x.std())
    if std <= 0.0:
        return None
    sr = mean / std
    g3 = float(skew(x, bias=True))
    g4 = float(kurtosis(x, fisher=False, bias=True))
    denom = 1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr ** 2
    if denom <= 0.0:
        return None
    z = (sr - float(sr_star)) * np.sqrt(T - 1.0) / np.sqrt(denom)
    return float(norm.cdf(z))


def expected_max_sharpe(n_trials: int, var_trial_sharpes: float) -> float:
    """Expected maximum Sharpe of N independent zero-skill trials.

    Formula (Bailey & Lopez de Prado 2014, eq. 4; the Euler-Mascheroni
    approximation to the expected max of N standard normals):

        E[max SR] ~ sqrt(V[SR_n]) * [ (1 - gamma) * Phi^-1(1 - 1/N)
                                      + gamma * Phi^-1(1 - 1/(N*e)) ]

    with gamma = 0.57721... (Euler-Mascheroni constant), e the base of the
    natural logarithm. N = 1 degenerates (Phi^-1(0) is undefined) and the
    expected max of a single trial is the trial's own Sharpe: under the
    zero-skill null that benchmark is 0, so the function returns 0.0.
    var_trial_sharpes = 0 (no dispersion across trials) also yields 0.0:
    with nothing to select over, the multiple-testing hurdle is absent.
    """
    n = int(n_trials)
    v = float(var_trial_sharpes)
    if n < 1:
        raise ValueError("n_trials must be >= 1")
    if v < 0.0:
        raise ValueError("var_trial_sharpes must be >= 0")
    if n == 1 or v == 0.0:
        return 0.0
    z1 = norm.ppf(1.0 - 1.0 / n)
    z2 = norm.ppf(1.0 - 1.0 / (n * np.e))
    return float(np.sqrt(v) * ((1.0 - EULER_MASCHERONI) * z1 + EULER_MASCHERONI * z2))


def deflated_sharpe_ratio(returns, n_trials: int, var_trial_sharpes: float):
    """Deflated Sharpe ratio (Bailey & Lopez de Prado 2014).

    DSR = PSR evaluated at SR* = expected maximum Sharpe under the null of
    N zero-skill trials with cross-trial Sharpe variance V[SR_n]:

        DSR = PSR( SR* = E[max SR] = expected_max_sharpe(N, V[SR_n]) )

    Inputs: per-trade or per-period returns; n_trials = N (the reported
    trial count of the whole campaign, design v2 s.3); var_trial_sharpes =
    V[SR_n] across those trials. Returns None when PSR is undefined.
    DSR is non-increasing in N for fixed V[SR_n] > 0: the hurdle SR* rises
    with N. With N = 1, SR* = 0 and DSR == PSR(SR* = 0) exactly.
    """
    sr_star = expected_max_sharpe(n_trials, var_trial_sharpes)
    return psr(returns, sr_star=sr_star)
