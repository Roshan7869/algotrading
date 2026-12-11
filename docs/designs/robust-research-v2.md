# Robust PF / win-count research design — v2

Status: ACTIVE. Judge/orchestrator: Claude Opus 5.5 (main Hermes session). Executors: opencode-go/deepseek-v4.1-flash (Track A), opencode-go/glm-5.3 (Track B).
SIMULATION ONLY. No live orders, no `freqtrade trade`, no bots, no exchange keys, no config with credentials.
Supersedes: ~/.hermes/cache/scratch/swarm/hypothesis-v1.md (reviewed: ~/.hermes/cache/scratch/swarm/goldfish_review_report.md, 14 blockers).

## 1. Problem, in measured terms

Strategy: `BOS_FRVP_LVN_VWAP_VolConfirmCausal` (user_data/strategies/ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py), SOL/XRP/SUI USDT perps, 1h.
Baseline 2026-02-01→2026-05-17 (nochase_filter_wf.csv): PF 1.120 @3x / 1.097 @6x / 1.053 @12x / 0.889 @24x; win rate 50.0 / 44.9 / 38.4 / 30.6 %; trades 252 / 408 / 570 / 673.

Root-cause hypothesis H0 (Judge, from code): `stoploss = -0.08` and trailing offset 0.12 are expressed on leveraged return, so price-distance stop = 8%/L (0.67% at 12x). Stop distance shrinks with leverage → noise stop-outs → win rate falls and re-entries inflate trade count. `use_custom_stoploss` is unset, so the defined `custom_stoploss` never runs.
Prediction that falsifies H0: with a price-distance (ATR) stop, PF, win rate and trade count become approximately leverage-invariant (spread ≤ 10% across 3/6/12x). If they still move with leverage, H0 is wrong.

## 2. Research basis (each rule below maps to a source)

| Design rule | Source |
|---|---|
| Stops only add value when returns are serially dependent; under a random walk a stop lowers expected return. So the stop must be tested, not assumed, and sized to volatility, not to a fixed %. | Kaminski & Lo (2014), "When do stop-loss rules stop losses?", J. Financial Markets 18 |
| Volatility-scaled stop distance (ATR) | Wilder (1978), New Concepts in Technical Trading Systems |
| Size by volatility, not by fixed leverage: risk per trade = constant, leverage derived | Moreira & Muir (2017), "Volatility-Managed Portfolios", J. Finance 72(4) |
| Crypto returns show time-series momentum at short horizons — the prior that makes a trend/BOS entry plausible at all | Liu & Tsyvinski (2021), "Risks and Returns of Cryptocurrency", RFS 34(6); Moskowitz, Ooi & Pedersen (2012), "Time series momentum", JFE 104 |
| "More winning trades" without lowering PF = raise precision of the primary signal via a secondary take/skip model, labelled with the triple barrier | López de Prado (2018), Advances in Financial Machine Learning, ch. 3 (triple-barrier, meta-labeling) |
| Purged + embargoed cross-validation; combinatorial purged CV for a distribution of OOS paths | López de Prado (2018), ch. 7 and ch. 12 |
| Probability of backtest overfitting via CSCV | Bailey, Borwein, López de Prado & Zhu (2017), J. Computational Finance 20(4) |
| Deflated Sharpe ratio: correct for number of trials, skew, kurtosis, sample length | Bailey & López de Prado (2014), J. Portfolio Management 40(5) |
| Data-snooping control across many variants | White (2000), "A Reality Check for Data Snooping", Econometrica 68(5); Hansen (2005), SPA test, JBES 23(4) |
| Higher significance hurdle when many strategies were tried (t ≈ 3) | Harvey, Liu & Zhu (2016), "...and the Cross-Section of Expected Returns", RFS 29(1) |
| CIs on PF/expectancy from dependent trade sequences | Politis & Romano (1994), stationary bootstrap, JASA 89 |

## 3. Pre-registration (frozen before any holdout is opened)

Variants (exactly these, no others count toward the decision):
- V0 base: causal strategy, fixed leverage L.
- V1 ATR stop: V0 + price-distance stop k·ATR(14) at entry, ATR trailing activation; k ∈ {1.5, 2.0, 2.5, 3.0} chosen on TRAIN only.
- V2 ATR stop + NoChase short filter (filter already chosen on Feb–Mar train).
- V3 = V2 + volatility-target sizing (risk 1% of equity per trade; leverage = risk / stop-distance, capped 10x).
- V4 = V2 + meta-label take/skip (only if Track B harness is accepted; logistic regression or depth-3 GBM, features fixed in advance: ADX14, ATR-percentile on expanding window, EMA50 slope, 24h return/ATR, hour-of-day, side).
Leverage grid for invariance test: 3, 6, 12x (24x reported, not gated).
Null arms (mandatory): N1 matched-random entries (same count per pair/side, same hold distribution, same stop and fees); N2 buy-and-hold per pair.
Trial count reported = every backtest run in this campaign, including discarded ones.

Data partitions (exact UTC, end-exclusive; embargo 512 bars ≈ 21.3 d where Kronos-length context used, else 72 bars):
- TRAIN: 2025-03-01 → 2025-11-01 (SOL/SUI first bar 2025-02-01; Feb used as warm-up).
- VALIDATION (model/parameter selection): 2025-11-04 → 2026-05-17 (inner CPCV here; includes the old Feb–May window).
- HOLDOUT B (opened once, at the end): 2026-09-01 → 2026-11-22 from user_data/backtest_results/sol-xrp-sui-30d-20261122/data/futures/ (1,984 bars/pair).
- Gap 2026-05-19 → 2026-08-31 is absent on disk; not used.
XRP extra history (from 2020-01-06) is used only as an extra robustness pair-history, never to choose parameters.

Cost model: fee 0.05%/side taker (binance futures default; config sets none — Track A must verify fee in trade export). Funding: use the 1h/8h funding feathers where present; runs without funding coverage are flagged. Slippage sensitivity: +2 bps and +5 bps per side.

## 4. Acceptance gate (all must hold, evaluated on HOLDOUT B once, plus CPCV on VALIDATION)

1. Net PF (after fees+funding, +5 bps slippage) ≥ 1.25 pooled; 95% stationary-bootstrap lower bound on PF > 1.0 (block length = mean trade duration in trades, ≥ 5).
2. Leverage invariance: |PF_L − median PF| / median PF ≤ 10% for L ∈ {3,6,12}; trade-count spread ≤ 10%.
3. Beats N1: strategy expectancy > 95th percentile of 1,000 matched-random runs.
4. PBO (CSCV, S=16 blocks on VALIDATION) < 0.30; DSR > 0.95 using the reported trial count.
5. Max drawdown (account, isolated margin, wallet 1000, max_open_trades 3) ≤ 20%.
6. ≥ 100 trades pooled, ≥ 20 losing trades, each pair PF sign-consistent (no pair < 0.9).
7. Win-count objective: wins per 30 days ≥ V0's wins per 30 days at 3x, with expectancy not lower. (Win count is a secondary objective; PF is primary.)
Kill rule: if no pre-registered variant passes, report "no edge" and stop this family. No new variants after HOLDOUT B is opened.

## 5. Tracks

Track A (DeepSeek, implementation): briefs/trackA-deepseek.md
Track B (GLM-5.3, validation harness): briefs/trackB-glm.md
Phase 2: cross-audit (each executor audits the other's output, read-only).
Phase 3: Judge re-measures every reported number, then runs the pre-registered holdout once.

## 6. Judge protocol

- No executor number is accepted until the Judge re-runs it from the executor's own command log.
- Executors never commit; the Judge reviews diffs and commits.
- Disagreement between executors is resolved by measurement, not by vote.
- Every report states: simulation only, trial count, data spans per pair.
