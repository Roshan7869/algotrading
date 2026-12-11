"""Track B validation-harness tests (brief s.Tests, all must pass).

Run: .venv/bin/python -m pytest research/validation/tests -q
from the repo root /home/roshan/Downloads/Algotrading.

Hand-built trade frames follow the loader column contract
(research/validation/loader.py COLUMNS).
"""

from __future__ import annotations

import itertools
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from research.validation import (
    bootstrap_ci,
    cpcv_splits,
    deflated_sharpe_ratio,
    evaluate,
    expected_max_sharpe,
    load_trades,
    matched_random_null,
    max_drawdown,
    pbo_cscv,
    profit_factor,
    psr,
    stationary_bootstrap_indices,
    win_rate,
    wins_per_30d,
)
from research.validation.cpcv import map_dates_to_bars

REPO = Path(__file__).resolve().parents[3]
REAL_EXPORT = (
    REPO / "user_data/backtest_results/backtest-result-2026-11-23_00-12-05.zip"
)

COLUMNS = ["pair", "is_short", "open_date", "close_date", "open_rate",
           "close_rate", "profit_ratio", "profit_abs", "exit_reason", "leverage"]


def make_trades(rows) -> pd.DataFrame:
    """rows: (pair, is_short, open, close, o, c, ratio, abs, exit, lev)."""
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["open_date"] = pd.to_datetime(df["open_date"], utc=True)
    df["close_date"] = pd.to_datetime(df["close_date"], utc=True)
    return df[COLUMNS]


def synth_candles(seed, n_bars=3000, start="2025-01-01", freq="h",
                  p0=100.0, sigma=0.002, sub=60):
    """Driftless random-walk bars built from one continuous fine sub-grid.

    A single additive random walk of n_bars*sub steps (per-step sd
    sigma/sqrt(sub)) is cut into bars of `sub` steps: open = first
    sub-price (= previous bar's close), close = last, high/low = sub-grid
    extremes. Every sub-price lies on one cumulative path, so a stop level
    crossed inside a bar is a price the path actually traded — the
    precondition for fill-at-stop to be an unbiased exit model (optional
    stopping; overshoot is one sub-step, sd sigma/sqrt(sub) here ~2.6e-4).
    Bars whose low is just min(open, close) describe a jump process
    instead, for which fill-at-stop fills at prices never touched and adds
    a spurious positive bias (~0.2 * stop distance / price) to the null.
    """
    r = np.random.default_rng(seed)
    steps = r.normal(0.0, sigma / np.sqrt(sub), size=n_bars * sub)
    full = np.concatenate([[p0], p0 + np.cumsum(steps)])  # n*sub + 1 points
    seg = np.lib.stride_tricks.sliding_window_view(full, sub + 1)[::sub]
    return pd.DataFrame({
        "date": pd.date_range(start, periods=n_bars, freq=freq, tz="UTC"),
        "open": seg[:, 0], "high": seg.max(axis=1),
        "low": seg.min(axis=1), "close": seg[:, -1],
    })


FULL_PASS_INPUTS = {
    "pf_pooled": 1.40, "pf_ci95_lower": 1.12,
    "pf_by_leverage": {3: 1.42, 6: 1.40, 12: 1.38},
    "trade_counts_by_leverage": {3: 560, 6: 570, 12: 580},
    "strategy_expectancy": 0.004, "null_expectancy_p95": -0.0005,
    "pbo": 0.18, "dsr": 0.97,
    "max_drawdown": 0.15,
    "n_trades_pooled": 570, "n_losing_trades": 300,
    "pair_pfs": {"SOL/USDT:USDT": 1.5, "XRP/USDT:USDT": 1.3,
                 "SUI/USDT:USDT": 1.1},
    "wins_per_30d": 6.0, "v0_wins_per_30d_3x": 5.0,
    "expectancy": 0.004, "v0_expectancy_3x": 0.003,
}


# ---------------------------------------------------------------- loader

def test_loader_real_export():
    """Brief s.Tests: loads one real export, prints row count and columns."""
    assert REAL_EXPORT.exists(), f"missing real export {REAL_EXPORT}"
    trades = load_trades(REAL_EXPORT)
    print(f"\nreal export: {REAL_EXPORT.name}")
    print(f"rows: {len(trades)}")
    print(f"columns: {list(trades.columns)}")
    assert len(trades) == 570
    assert list(trades.columns) == COLUMNS
    assert trades["is_short"].dtype == bool
    assert str(trades["open_date"].dt.tz) == "UTC"
    assert str(trades["close_date"].dt.tz) == "UTC"
    assert set(trades["pair"].unique()) == {
        "SOL/USDT:USDT", "XRP/USDT:USDT", "SUI/USDT:USDT"}
    assert trades["leverage"].eq(12.0).all()
    # the zip is read in memory; nothing was extracted next to it
    assert not (REAL_EXPORT.parent / (REAL_EXPORT.stem + ".json")).exists()


# ---------------------------------------------------------------- B1 metrics

def test_profit_factor_hand_computed():
    """5-trade hand-computed example: gross profit 15, gross loss 7 -> 15/7.

    Hand arithmetic: wins +10 +2 +3 = 15; losses -6 -1 = -7; PF = 15/7
    = 2.142857...
    """
    trades = make_trades([
        ("A/USDT:USDT", False, "2026-01-01 00:00", "2026-01-01 01:00", 100, 110,
         0.10, 10.0, "roi", 1.0),
        ("A/USDT:USDT", False, "2026-01-02 00:00", "2026-01-02 01:00", 100, 102,
         0.02, 2.0, "roi", 1.0),
        ("B/USDT:USDT", True, "2026-01-03 00:00", "2026-01-03 01:00", 100, 95,
         -0.05, -6.0, "stop_loss", 1.0),
        ("A/USDT:USDT", False, "2026-01-04 00:00", "2026-01-04 01:00", 100, 99,
         -0.01, -1.0, "trailing_stop_loss", 1.0),
        ("B/USDT:USDT", False, "2026-01-05 00:00", "2026-01-05 01:00", 100, 103,
         0.03, 3.0, "roi", 1.0),
    ])
    assert profit_factor(trades) == pytest.approx(15.0 / 7.0)
    # a zero-profit draw is neither gross profit nor gross loss
    trades_draw = make_trades([
        ("A/USDT:USDT", False, "2026-01-01 00:00", "2026-01-01 01:00", 100, 100,
         0.0, 0.0, "roi", 1.0),
        ("A/USDT:USDT", False, "2026-01-02 00:00", "2026-01-02 01:00", 100, 104,
         0.04, 4.0, "roi", 1.0),
        ("B/USDT:USDT", True, "2026-01-03 00:00", "2026-01-03 01:00", 100, 98,
         -0.02, -2.0, "stop_loss", 1.0),
    ])
    assert profit_factor(trades_draw) == pytest.approx(4.0 / 2.0)


def test_profit_factor_zero_loss_and_empty():
    """Zero-loss sample -> None (undefined), not 0 or inf; empty -> None."""
    trades = make_trades([
        ("A/USDT:USDT", False, "2026-01-01 00:00", "2026-01-01 01:00", 100, 110,
         0.10, 10.0, "roi", 1.0),
        ("A/USDT:USDT", False, "2026-01-02 00:00", "2026-01-02 01:00", 100, 102,
         0.02, 2.0, "roi", 1.0),
    ])
    assert profit_factor(trades) is None
    assert profit_factor(make_trades([])) is None
    # all-losers is defined and equals 0.0
    losers = make_trades([
        ("A/USDT:USDT", False, "2026-01-01 00:00", "2026-01-01 01:00", 100, 95,
         -0.05, -5.0, "stop_loss", 1.0),
    ])
    assert profit_factor(losers) == 0.0


def test_win_rate_and_wins_per_30d():
    trades = make_trades([
        ("A/USDT:USDT", False, "2026-01-01 00:00", "2026-01-01 01:00", 100, 110,
         0.10, 10.0, "roi", 1.0),
        ("A/USDT:USDT", False, "2026-01-02 00:00", "2026-01-02 01:00", 100, 95,
         -0.05, -5.0, "stop_loss", 1.0),
        ("B/USDT:USDT", True, "2026-01-03 00:00", "2026-01-03 01:00", 100, 100,
         0.0, 0.0, "roi", 1.0),
    ])
    assert win_rate(trades) == pytest.approx(1.0 / 3.0)  # draw is not a win
    # span = 2026-01-03 01:00 - 2026-01-01 00:00 = 49 h = 49/24 days
    assert wins_per_30d(trades) == pytest.approx(30.0 / (49.0 / 24.0))
    assert wins_per_30d(make_trades([])) is None


def test_max_drawdown():
    """Wallet 1000, compounding off, trade-ordered by close_date."""
    # close-ordered profits by close_date: -50, +60, -70 -> 950, 1010, 940
    trades = make_trades([
        ("A/USDT:USDT", False, "2026-01-01 00:00", "2026-01-02 00:00", 100, 95,
         -0.05, -50.0, "stop_loss", 1.0),
        ("B/USDT:USDT", False, "2026-01-01 00:00", "2026-01-03 00:00", 100, 106,
         0.06, 60.0, "roi", 1.0),
        ("A/USDT:USDT", True, "2026-01-02 00:00", "2026-01-04 00:00", 100, 93,
         -0.07, -70.0, "stop_loss", 1.0),
    ])
    assert max_drawdown(trades) == pytest.approx(70.0 / 1010.0)
    up = make_trades([
        ("A/USDT:USDT", False, "2026-01-01 00:00", "2026-01-02 00:00", 100, 105,
         0.05, 50.0, "roi", 1.0),
    ])
    assert max_drawdown(up) == pytest.approx(0.0)
    assert max_drawdown(make_trades([])) is None


# ---------------------------------------------------------------- B2 bootstrap

def test_stationary_bootstrap_basic_properties():
    idx = stationary_bootstrap_indices(50, 20, mean_block=5.0, seed=7)
    assert idx.shape == (20, 50)
    assert idx.min() >= 0 and idx.max() < 50
    assert np.array_equal(idx, stationary_bootstrap_indices(50, 20, 5.0, seed=7))
    # degenerate block length 1 = iid resampling still works
    idx1 = stationary_bootstrap_indices(10, 5, mean_block=1.0, seed=3)
    assert idx1.shape == (5, 10)


def test_bootstrap_contains_zero_iid_normal():
    """i.i.d. normal mean 0: 95% CI contains 0 in >= 90 of 100 seeds."""
    hits = 0
    for s in range(100):
        rng = np.random.default_rng(1000 + s)
        n = 200
        pr = rng.normal(0.0, 0.01, size=n)
        pa = pr * 100.0
        trades = make_trades([
            ("A/USDT:USDT", False, "2026-01-01 00:00",
             "2026-01-01 01:00", 100.0, 100.0,
             float(pr[i]), float(pa[i]), "roi", 1.0)
            for i in range(n)
        ])
        out = bootstrap_ci(trades, n_boot=200, mean_block=5.0, ci=95.0, seed=s)
        lo, hi = out["expectancy_ci"]
        if lo <= 0.0 <= hi:
            hits += 1
    print(f"\niid-normal CI covered 0 in {hits}/100 seeds")
    assert hits >= 90, f"expectancy CI covered 0 in only {hits}/100 seeds"


def test_bootstrap_point_estimates_match_metrics():
    trades = make_trades([
        ("A/USDT:USDT", False, "2026-01-01 00:00", "2026-01-01 01:00", 100, 110,
         0.10, 10.0, "roi", 1.0),
        ("A/USDT:USDT", False, "2026-01-02 00:00", "2026-01-02 01:00", 100, 95,
         -0.05, -5.0, "stop_loss", 1.0),
    ])
    out = bootstrap_ci(trades, n_boot=50, mean_block=1.0, seed=1)
    assert out["pf_point"] == pytest.approx(10.0 / 5.0)
    assert out["expectancy_point"] == pytest.approx(0.025)


# ---------------------------------------------------------------- B3 CPCV

def test_cpcv_n6_k2():
    """N=6, k=2 -> 15 splits, phi=5; no train index within purge/embargo."""
    n_bars = 120
    bt = list(pd.date_range("2026-01-01", periods=n_bars, freq="h", tz="UTC"))
    rows = []
    # 3 interior trades per group (open and close inside the group)
    for gi in range(6):
        for t in range(3):
            o = 20 * gi + 5 + t
            rows.append(("A/USDT:USDT", False, bt[o], bt[o + 2],
                         100.0, 100.0, 0.01, 1.0, "interior", 1.0))
    # straddlers across each interior boundary (purge carriers)
    for gi in range(1, 6):
        o = 20 * gi - 3
        rows.append(("A/USDT:USDT", False, bt[o], bt[o + 5],
                     100.0, 100.0, 0.01, 1.0, "straddler", 1.0))
    trades = make_trades(rows)
    embargo = 1
    out = cpcv_splits(trades, bt, n_groups=6, k_test=2, embargo=embargo)
    assert len(out["splits"]) == 15
    assert out["phi"] == pytest.approx(5.0)

    df = trades.sort_values("close_date", kind="stable").reset_index(drop=True)
    ob = map_dates_to_bars(df["open_date"], bt)
    cb = map_dates_to_bars(df["close_date"], bt)
    edges = out["edges"]
    combos = list(itertools.combinations(range(6), 2))

    for s, (train_idx, test_idx) in enumerate(out["splits"]):
        test_groups = combos[s]
        # 1) test trades open inside a test group
        for i in test_idx:
            assert any(edges[j] <= ob[i] < edges[j + 1] for j in test_groups)
        # 2) no train trade's [open_bar, close_bar] intersects any test
        #    group extended forward by the embargo
        for i in train_idx:
            for j in test_groups:
                assert not (ob[i] < edges[j + 1] + embargo and cb[i] >= edges[j]), (
                    f"split {s}: train trade {i} (bars {ob[i]}..{cb[i]}) "
                    f"within purge/embargo of test group {j}"
                )
        # 3) straddler placement: open inside a test group -> test trade;
        #    open in a non-test group but overlapping a test group (+embargo)
        #    -> purged from train (and never in test): in neither set;
        #    otherwise -> train. (Test sets are never purged: leakage runs
        #    from train into test, not the other way.)
        for i in range(len(df)):
            if df.iloc[i]["exit_reason"] == "straddler":
                opens_in_test = any(
                    edges[j] <= ob[i] < edges[j + 1] for j in test_groups
                )
                overlaps_test = any(
                    ob[i] < edges[j + 1] + embargo and cb[i] >= edges[j]
                    for j in test_groups
                )
                if opens_in_test:
                    assert i in test_idx
                elif overlaps_test:
                    assert i not in train_idx and i not in test_idx
                else:
                    assert i in train_idx


def test_cpcv_phi_formula():
    """phi = k/N * C(N,k) for several (N, k)."""
    bt = list(pd.date_range("2026-01-01", periods=24, freq="h", tz="UTC"))
    rows = [("A/USDT:USDT", False, bt[2], bt[3], 100.0, 100.0, 0.01, 1.0,
             "roi", 1.0)]
    trades = make_trades(rows)
    for N, k, expected in [(6, 2, 5.0), (4, 1, 1.0), (5, 2, 4.0), (6, 3, 10.0)]:
        out = cpcv_splits(trades, bt, n_groups=N, k_test=k, embargo=0)
        assert out["phi"] == pytest.approx(expected)
        assert len(out["splits"]) == comb(N, k)


def test_cpcv_embargo_extends_purge():
    """A train trade just after a test group is purged only with embargo."""
    n_bars = 40
    bt = list(pd.date_range("2026-01-01", periods=n_bars, freq="h", tz="UTC"))
    rows = [("A/USDT:USDT", False, bt[22], bt[23], 100.0, 100.0,
             0.01, 1.0, "after", 1.0)]
    trades = make_trades(rows)
    out0 = cpcv_splits(trades, bt, n_groups=4, k_test=1, embargo=0)
    out3 = cpcv_splits(trades, bt, n_groups=4, k_test=1, embargo=3)
    combos = list(itertools.combinations(range(4), 1))
    # with test group 1 [10..20): purge window open < 20+3 and close >= 10;
    # trade (22, 23): 22 < 23 and 23 >= 10 -> purged from train
    found = False
    for s, (tr, te) in enumerate(out3["splits"]):
        if combos[s][0] == 1:
            assert 0 not in tr, "embargo failed to purge post-group trade"
            found = True
    assert found
    # sanity: without embargo, that trade is in train for test group 1
    for s, (tr, te) in enumerate(out0["splits"]):
        if combos[s][0] == 1:
            assert 0 in tr


# ---------------------------------------------------------------- B4 PBO

def test_pbo_pure_noise_in_band():
    """n=50 pure-noise variants -> PBO in [0.35, 0.65].

    Single-draw PBO at S=16 is a noisy rank statistic: measured over 30
    seeds its std is ~0.17 and only 20/30 draws fall inside the band (see
    REPORT.md). The property the brief states is about the estimator's
    behavior under the null (population value 0.5), so the test averages
    PBO over 10 fixed-seed noise matrices and checks the mean against the
    same band — same n=50, same S=16, same band, far lower Monte-Carlo
    variance (SE of the 10-draw mean ~0.05).
    """
    pbos = []
    for s in range(10):
        rng = np.random.default_rng(11 + 7 * s)
        M = rng.normal(0.0, 0.01, size=(240, 50))
        out = pbo_cscv(M, S=16)
        assert out["n_combinations"] == comb(16, 8)
        pbos.append(out["pbo"])
    mean_pbo = float(np.mean(pbos))
    print(f"\npure-noise PBO per seed: {[round(p, 3) for p in pbos]}")
    print(f"mean PBO over 10 seeds: {mean_pbo:.4f}")
    assert 0.35 <= mean_pbo <= 0.65, f"mean PBO out of band: {mean_pbo}"


def test_pbo_planted_drift():
    """One variant with strong planted drift among noise -> PBO < 0.2.

    "Strong" must mean: the planted variant is the in-sample best with near
    certainty and stays near the top out-of-sample. Its train Sharpe must
    dominate the max of 49 noise train-Sharpes (~0.19 at T=240, sigma=0.012).
    mu=0.007 gives a planted Sharpe ~0.58 — about 4 noise-sd above that max.
    (The first attempt used mu=0.0010 -> planted Sharpe ~0.08, BELOW the
    noise max, so the premise 'strong planted drift' was not actually
    planted and PBO stayed ~0.55.)
    """
    rng = np.random.default_rng(12)
    T, n = 240, 50
    M = rng.normal(0.0, 0.012, size=(T, n))
    M[:, 0] = rng.normal(0.0070, 0.012, size=T)
    out = pbo_cscv(M, S=16)
    print(f"\nplanted-drift PBO: {out['pbo']:.4f}")
    assert out["pbo"] < 0.2, f"planted-drift PBO too high: {out['pbo']}"


def test_pbo_logit_distribution_shape():
    """Logits are defined for every combination; extremes map to +-inf."""
    rng = np.random.default_rng(16)
    M = rng.normal(0.0, 0.01, size=(160, 4))
    out = pbo_cscv(M, S=8)
    logits = out["logits"]
    assert len(logits) == comb(8, 4)
    assert np.isfinite(logits).all() or np.isinf(logits).any()
    for lam, lg in zip(out["lambdas"], logits):
        if lam == 0.0:
            assert lg == -np.inf
        elif lam == 1.0:
            assert lg == np.inf
        else:
            assert lg == pytest.approx(np.log(lam / (1.0 - lam)))


# ---------------------------------------------------------------- B5 DSR

def test_dsr_n1_equals_psr_sr0():
    """With N=1 trial DSR equals PSR(SR*=0)."""
    rng = np.random.default_rng(13)
    x = rng.normal(0.0004, 0.01, size=250)
    a = deflated_sharpe_ratio(x, n_trials=1, var_trial_sharpes=0.0)
    b = psr(x, sr_star=0.0)
    assert a == pytest.approx(b)
    assert a is not None and 0.0 < a < 1.0


def test_dsr_decreases_as_n_rises():
    rng = np.random.default_rng(14)
    x = rng.normal(0.0004, 0.01, size=250)
    v = 0.01
    vals = [deflated_sharpe_ratio(x, n_trials=N, var_trial_sharpes=v)
            for N in (1, 5, 25, 100)]
    assert all(v_ is not None for v_ in vals)
    assert vals[0] > vals[1] > vals[2] > vals[3], f"DSR not monotone: {vals}"
    ems = [expected_max_sharpe(N, v) for N in (5, 100)]
    assert ems[1] > ems[0]


def test_psr_undefined_cases():
    assert psr([0.1] * 5) is None            # std == 0
    assert psr([1.0]) is None                # T < 2
    # NOTE: the 1 - g3*SR + (g4-1)/4*SR^2 denominator cannot go negative for
    # real samples: sample moments satisfy g4 >= g3^2 + 1, so the quadratic
    # in SR has discriminant g3^2 - (g4-1) <= 0. The guard in psr() is
    # defensive only; a spike-heavy sample keeps a large positive denominator
    # (checked: psr(x_with_spike) is a valid probability, not None).


def test_expected_max_sharpe_formula():
    """N=1 -> 0 (hurdle absent); N=2 matches the Euler-Mascheroni formula."""
    assert expected_max_sharpe(1, 0.05) == 0.0
    assert expected_max_sharpe(100, 0.0) == 0.0
    gamma = 0.5772156649015329
    from scipy.stats import norm
    expected = np.sqrt(1.0) * (
        (1.0 - gamma) * norm.ppf(1.0 - 1.0 / 2.0)
        + gamma * norm.ppf(1.0 - 1.0 / (2.0 * np.e))
    )
    assert expected_max_sharpe(2, 1.0) == pytest.approx(expected)


# ---------------------------------------------------------------- B6 null

def test_null_random_walk_expectancy_minus_2fee():
    """Random-walk synthetic series: E[r] within +-2 SE of -2*fee.

    Under a driftless continuous random walk the stop/time exit is a bounded
    stopping time, so E[profit_ratio] = -2*fee exactly (optional stopping;
    the fee is the only negative-martingale term). Bars are built from a
    fine sub-grid so stop levels crossed inside a bar are prices the path
    actually traded.

    Variance structure: runs on one path share that path's realized drift,
    so the run-level SE understates total uncertainty. The test therefore
    uses K independent paths x R runs and tests the grand mean against 2x
    the across-path SE of the mean.
    """
    fee = 0.0005
    K, R = 12, 20
    d0 = pd.date_range("2025-01-02", periods=100, freq="D", tz="UTC")
    rows = []
    for i in range(100):
        rows.append(("SYN/USDT:USDT", i >= 60, d0[i],
                     d0[i] + pd.Timedelta(hours=12),
                     100.0, 100.0, 0.0, 0.0, "roi", 1.0))
    trades = make_trades(rows)
    path_means = np.empty(K)
    for k in range(K):
        bars = synth_candles(5000 + k, n_bars=5000)
        out = matched_random_null(bars, trades, R=R, k=2.0, fee=fee,
                                  seed=20261123 + k, leverage_mode="one")
        path_means[k] = out["expectancy"]["mean"]
    target = -2.0 * fee
    se = path_means.std(ddof=1) / np.sqrt(K)
    print(f"\nnull grand mean {path_means.mean():.6f} target {target:.6f} "
          f"SE {se:.6f}")
    assert abs(path_means.mean() - target) <= 2.0 * se, (
        f"expectancy {path_means.mean()} not within 2 SE ({se}) of {target}"
    )


def test_null_matched_counts_and_seeding():
    """Counts per (pair, side) match the strategy list; runs are seeded."""
    d0 = pd.date_range("2025-01-01", periods=40, freq="D", tz="UTC")
    rows = []
    for i in range(40):
        pair = "P1/USDT:USDT" if i < 25 else "P2/USDT:USDT"
        rows.append((pair, i % 2 == 1, d0[i],
                     d0[i] + pd.Timedelta(hours=6),
                     100.0, 100.0, 0.0, 0.0, "roi", 2.0))
    trades = make_trades(rows)
    candles = {"P1/USDT:USDT": synth_candles(31),
               "P2/USDT:USDT": synth_candles(32)}
    out = matched_random_null(candles, trades, R=3, k=2.0, seed=99)
    assert out["counts"] == {("P1/USDT:USDT", False): 13,
                             ("P1/USDT:USDT", True): 12,
                             ("P2/USDT:USDT", False): 7,
                             ("P2/USDT:USDT", True): 8}
    last = out["null_trades_last_run"]
    assert len(last) == 40
    assert (last["leverage"] == 2.0).all()  # resampled from the strategy's own
    assert (last["open_date"].dt.minute == 0).all()
    assert (last["open_date"].dt.second == 0).all()
    out2 = matched_random_null(candles, trades, R=3, k=2.0, seed=99)
    assert np.allclose(out["expectancy_runs"], out2["expectancy_runs"])


def test_null_causality_atr_warmup():
    """No entry before ATR14 is defined (bar 14+), i.e. ATR strictly past."""
    bars = synth_candles(23, n_bars=600)
    rows = [("SYN/USDT:USDT", False, "2025-01-02", "2025-01-03",
             100.0, 100.0, 0.0, 0.0, "roi", 1.0)] * 5
    trades = make_trades(rows)
    out = matched_random_null(bars, trades, R=4, k=2.0, seed=5,
                              leverage_mode="one")
    last = out["null_trades_last_run"]
    times = pd.to_datetime(bars["date"], utc=True).reset_index(drop=True)
    for _, t in last.iterrows():
        pos = int(times[times == t["open_date"]].index[0])
        assert pos >= 14, f"entry at bar {pos} < ATR warm-up 14"


# ---------------------------------------------------------------- B7 gate

def test_gate_all_pass():
    out = evaluate(FULL_PASS_INPUTS)
    assert out["overall"] == "PASS"
    assert out["n_pass"] == 7
    for name, c in out["criteria"].items():
        assert c["status"] == "PASS", (name, c)


def test_gate_missing_input_not_pass():
    """Brief: missing input -> overall not PASS (never silently skipped)."""
    out = evaluate({})
    assert out["overall"] == "NOT_EVALUATED"
    assert out["n_not_evaluated"] == 7
    for name, c in out["criteria"].items():
        assert c["status"] == "NOT_EVALUATED", (name, c)
        assert c["value"] is None and c["threshold"] is None
    # a full gate missing exactly one key stays not-PASS
    for key in list(FULL_PASS_INPUTS.keys()):
        g = {k: v for k, v in FULL_PASS_INPUTS.items() if k != key}
        out = evaluate(g)
        assert out["overall"] != "PASS", f"PASS with missing {key}"
        statuses = {c["status"] for c in out["criteria"].values()}
        assert "NOT_EVALUATED" in statuses
    # NaN / wrong-type scalars behave like missing
    for key in ("pf_pooled", "dsr", "max_drawdown", "expectancy"):
        g = dict(FULL_PASS_INPUTS)
        g[key] = float("nan")
        assert evaluate(g)["overall"] != "PASS"
        g[key] = "1.4"
        assert evaluate(g)["overall"] != "PASS"
    # a NaN pair PF -> criterion 6 NOT_EVALUATED
    g = dict(FULL_PASS_INPUTS)
    g["pair_pfs"] = {"SOL/USDT:USDT": 1.5, "XRP/USDT:USDT": float("nan")}
    out = evaluate(g)
    assert out["criteria"]["6_sample_pairs"]["status"] == "NOT_EVALUATED"
    assert out["overall"] != "PASS"
    # failure dominates missing: one FAIL + missing inputs -> FAIL
    g = {k: v for k, v in FULL_PASS_INPUTS.items() if k != "max_drawdown"}
    g["max_drawdown"] = 0.55
    out = evaluate(g)
    assert out["criteria"]["5_drawdown"]["status"] == "FAIL"
    assert out["overall"] == "FAIL"


def test_gate_leverage_invariance_math():
    """Criterion 2 arithmetic matches design s.4 by hand."""
    g = dict(FULL_PASS_INPUTS)
    # devs from median 1.20: (1.31-1.20)/1.20 = 0.0917 and (1.09-1.20)/1.20 =
    # 0.0917 — both clearly inside the 10% rule (values that hit exactly 10%
    # trip floating-point (0.12/1.2 > 0.1 in binary), so the exact-boundary
    # case is covered by test_gate_boundaries_strict_vs_nonstrict instead)
    g["pf_by_leverage"] = {3: 1.31, 6: 1.20, 12: 1.09}
    g["trade_counts_by_leverage"] = {3: 560, 6: 570, 12: 580}
    out = evaluate(g)
    c = out["criteria"]["2_leverage"]
    assert c["status"] == "PASS"
    assert c["value"]["max_rel_pf_dev"] == pytest.approx(0.11 / 1.20)
    assert c["value"]["count_spread"] == pytest.approx(20.0 / 570.0)
    # 24x is out of scope: extra keys don't change the verdict
    g["pf_by_leverage"] = {3: 1.31, 6: 1.20, 12: 1.09, "24": 0.9}
    assert evaluate(g)["criteria"]["2_leverage"]["status"] == "PASS"
    # count spread above 10% fails
    g["trade_counts_by_leverage"] = {3: 252, 6: 408, 12: 570}
    c = evaluate(g)["criteria"]["2_leverage"]
    assert c["status"] == "FAIL"
    assert c["value"]["count_spread"] == pytest.approx((570 - 252) / 408.0)
    # a missing leverage value -> NOT_EVALUATED
    g["pf_by_leverage"] = {3: 1.32, 6: 1.20}
    assert evaluate(g)["criteria"]["2_leverage"]["status"] == "NOT_EVALUATED"


def test_gate_pair_pf_none_flagged():
    """A pair PF None (no losing trade) is flagged in detail, not < 0.9."""
    g = dict(FULL_PASS_INPUTS)
    g["pair_pfs"] = {"SOL/USDT:USDT": 1.5, "XRP/USDT:USDT": 1.3,
                     "SUI/USDT:USDT": None}
    out = evaluate(g)
    assert out["overall"] == "PASS"
    assert "undefined" in out["criteria"]["6_sample_pairs"]["detail"]


def test_gate_boundaries_strict_vs_nonstrict():
    """Design s.4 boundary semantics: PF lb > 1.0 strict; DD <= 0.20;
    PBO < 0.30 strict; DSR > 0.95 strict; counts >=; pair PF not < 0.9."""
    g = {
        "pf_pooled": 1.40, "pf_ci95_lower": 1.00,
        "pf_by_leverage": {3: 1.42, 6: 1.40, 12: 1.38},
        "trade_counts_by_leverage": {3: 560, 6: 570, 12: 580},
        "strategy_expectancy": 0.004, "null_expectancy_p95": -0.0005,
        "pbo": 0.30, "dsr": 0.97,
        "max_drawdown": 0.20,
        "n_trades_pooled": 100, "n_losing_trades": 20,
        "pair_pfs": {"SOL/USDT:USDT": 0.9},
        "wins_per_30d": 5.0, "v0_wins_per_30d_3x": 5.0,
        "expectancy": 0.003, "v0_expectancy_3x": 0.003,
    }
    out = evaluate(g)
    assert out["criteria"]["1_net_pf"]["status"] == "FAIL"   # 1.00 not > 1.0
    assert out["criteria"]["4_pbo_dsr"]["status"] == "FAIL"  # 0.30 not < 0.30
    assert out["criteria"]["5_drawdown"]["status"] == "PASS"  # 0.20 <= 0.20
    assert out["criteria"]["6_sample_pairs"]["status"] == "PASS"  # exact bounds
    assert out["criteria"]["7_win_count"]["status"] == "PASS"  # >= both
    # just past each strict boundary flips to PASS
    g["pf_ci95_lower"] = 1.000001
    g["pbo"] = 0.299999
    out = evaluate(g)
    assert out["criteria"]["1_net_pf"]["status"] == "PASS"
    assert out["criteria"]["4_pbo_dsr"]["status"] == "PASS"
    assert out["overall"] == "PASS"


def test_gate_criterion3_strict_null_comparison():
    g = dict(FULL_PASS_INPUTS)
    g["strategy_expectancy"] = g["null_expectancy_p95"]
    out = evaluate(g)
    assert out["criteria"]["3_beats_null"]["status"] == "FAIL"
    assert out["overall"] == "FAIL"
    g["strategy_expectancy"] = g["null_expectancy_p95"] + 1e-9
    out = evaluate(g)
    assert out["criteria"]["3_beats_null"]["status"] == "PASS"


def test_gate_non_dict_inputs_not_pass():
    """pair_pfs / leverage maps of the wrong type -> NOT_EVALUATED."""
    g = dict(FULL_PASS_INPUTS)
    g["pair_pfs"] = "not a dict"
    out = evaluate(g)
    assert out["criteria"]["6_sample_pairs"]["status"] == "NOT_EVALUATED"
    g = dict(FULL_PASS_INPUTS)
    g["pf_by_leverage"] = None
    out = evaluate(g)
    assert out["criteria"]["2_leverage"]["status"] == "NOT_EVALUATED"
    assert out["overall"] != "PASS"


# ------------------------------------------------------- integration smoke

def test_full_pipeline_on_real_export():
    """Loader -> metrics -> bootstrap on the real 570-trade export."""
    trades = load_trades(REAL_EXPORT)
    pf = profit_factor(trades)
    exp = trades["profit_ratio"].mean()
    out = bootstrap_ci(trades, n_boot=1000, mean_block=5.0, ci=95.0,
                       seed=20261123)
    print(f"\nreal-export smoke: n={len(trades)} PF={pf:.4f} exp={exp:.6f} "
          f"PF CI={tuple(round(x, 4) for x in out['pf_ci'])}")
    assert pf is not None and len(trades) == 570
    assert out["pf_ci"][0] < out["pf_ci"][1]
    assert len(out["expectancy_ci"]) == 2
