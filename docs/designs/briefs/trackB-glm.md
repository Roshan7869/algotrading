# Track B brief — validation harness (executor: glm-5.3)

Read first: ~/Downloads/Algotrading/docs/designs/robust-research-v2.md (sections 2, 3, 4).
Repo: ~/Downloads/Algotrading. Python: ~/Downloads/Algotrading/.venv/bin/python (numpy, pandas, scipy 1.17 available; install nothing else without recording it).
SIMULATION ONLY. You do not run strategies or backtests in this track; you build and test statistics code. No git commit/push/reset/checkout.

## Allowed write paths (only these)
- research/validation/ (new package)
- research/validation/tests/

## Input contract
A Freqtrade backtest trade export (the JSON inside a result zip, or a `.json` from `--export trades`). Write a loader `load_trades(path) -> DataFrame` with columns: pair, is_short, open_date, close_date, open_rate, close_rate, profit_ratio, profit_abs, exit_reason, leverage. Find a real export to test against with `find ~/Downloads/Algotrading/user_data/backtest_results -name '*.zip' -newer ~/Downloads/Algotrading/docs/designs/regime-gated-pf-plan.md | head`; read the zip with Python's zipfile, do not unzip in place.

## Modules (each a function with a docstring stating formula and source)
B1. metrics.py — profit_factor (returns None when no losses or no trades), expectancy, win_rate, wins_per_30d, max_drawdown on a trade-ordered equity curve (state base: wallet 1000, compounding off).
B2. bootstrap.py — stationary bootstrap (Politis & Romano 1994) over the trade sequence ordered by close_date; mean block length parameter; returns percentile CI for PF and expectancy. Seeded.
B3. cpcv.py — combinatorial purged CV split generator (López de Prado 2018, ch. 12) over bar timestamps: N groups, k test groups, purge trades whose [open, close] overlaps a test group boundary, embargo E bars after each test group. Return list of (train_idx, test_idx) and the number of backtest paths φ = k/N · C(N,k).
B4. pbo.py — CSCV probability of backtest overfitting (Bailey, Borwein, López de Prado, Zhu 2017): input matrix M (T time-blocks × n variants of per-block returns), S even; output PBO and the logit distribution.
B5. dsr.py — probabilistic and deflated Sharpe ratio (Bailey & López de Prado 2014): inputs per-trade or per-period returns, number of trials N, variance of trial Sharpes; uses skew and kurtosis; expected max Sharpe via the Euler–Mascheroni approximation.
B6. null.py — matched-random entry null: given candles (feather path) and a strategy's trade list, generate R random trade lists with the same count per (pair, side), same holding-time distribution (resampled), entries only at bar opens, applying a fixed price-distance stop k·ATR14 at entry and fee 0.05%/side; return distribution of expectancy and PF. Must be causal (ATR from bars ≤ entry). Seeded.
B7. gate.py — `evaluate(gate_inputs) -> dict` implementing the 7 gate criteria in design section 4 exactly, each returning value, threshold, pass/fail. No criterion may be silently skipped: missing input → "NOT_EVALUATED" and the overall verdict cannot be PASS.

## Tests (pytest, must pass; run with .venv/bin/python -m pytest research/validation/tests -q)
- PF: hand-computed 5-trade example; zero-loss → None.
- bootstrap: on i.i.d. normal trades with mean 0, 95% CI for expectancy contains 0 in ≥ 90 of 100 seeds.
- CPCV: N=6,k=2 → 15 splits, φ=5; no train index within purge/embargo of a test group.
- PBO: n=50 pure-noise variants → PBO in [0.35, 0.65]; one variant with strong planted drift among noise → PBO < 0.2.
- DSR: with N=1 trial DSR equals PSR(SR*=0); DSR decreases as N rises.
- null: random-entry trades have expectancy within ±2 standard errors of −2×fee on a random-walk synthetic series.
- gate: missing input → overall not PASS.
- loader: loads one real export and prints row count and columns.

## Deliverable
research/validation/REPORT.md: modules, formulas with source, exact test command and its full pass/fail output, real-export smoke result (PF, CI, trades), known limitations. Final chat answer ≤ 40 lines + path.

## Hard rules
- Report only what executed output shows. If a test fails, say so; do not weaken the test to make it pass — if you believe a test is wrong, explain why in REPORT.md and leave it failing.
- Seeds fixed; no network calls.
