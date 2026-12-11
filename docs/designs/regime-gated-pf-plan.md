Regime-gated PF improvement plan (simulation only)
Date: 2026-11-22. Scope: SOL/XRP/SUI USDT perps, 1h. No live orders, bots, or credential changes.

PART 1 — WHY CURRENT RESULTS CANNOT BE TRUSTED (verified defects)

D1 Lookahead in BOS swing detection (bos_frvp_lvn_vwap_vol_confirm.py:132-154, same in CVD variant)
  A swing at bar i is confirmed with highs[i+half], i.e. future bars, but is stamped at bar i and
  forward-filled from i. The .shift(1) on line 160 removes one bar, not `half` bars.
  Effect: the 6x leaders (+29.72 USDT) used information unavailable at entry. Their PF is unvalidated.
  Fix: stamp the swing level at i+half (shift last_sh/last_sl by `half`), then re-run.

D2 CVD variant is not a CVD strategy in the test window
  All three CVD files end 2026-05-19; 0 rows in Oct 10-17. cvd_has_data=0 -> fallback to the
  volume filter, which is why VolConfirm and CVD produced byte-identical results.
  Fix: refresh CVD data, or exclude CVD variants from ranking until data covers the window.

D3 Top-PF picks are small samples
  The top-3 PF strategies had 4-9 trades. PF on <30 trades is noise; one trade swings it.
  Hedge07 12x reported PF N/A (zero losses), which is not evidence of edge.

D4 Selection bias
  Strategies were ranked and re-tested on the same week. Any "best" from that week is in-sample.

D5 Inventory health
  77 of 132 completed variants placed zero trades in a week; 4 crash (missing attributes).
  Dead strategies dilute every portfolio-level conclusion.

PART 2 — ARE WE LOSING BECAUSE THERE IS NO REGIME LAYER?

Partly, and the evidence is the leverage sweep: every strategy was profitable at 6x and every one
lost at 24x on the same trades. That is a stop-distance vs leverage mismatch, not a regime problem:
stops sized for 6x get hit by normal 1h noise at 24x (liquidation/stop distance shrinks 4x).
Regime gating can raise PF; it cannot fix leverage-blind stops. Both are needed.

PART 3 — DESIGN

Layer 1 Regime classifier (causal, closed-bar only, computed on bar t-1)
  TREND   : ADX(14) > 25 and |EMA50 slope over 24 bars| > 0.5 * ATR(14)
  RANGE   : ADX(14) < 20 and BB width(20,2) below its 30-day median
  HIGHVOL : ATR(14)/close above its 90th percentile over 30 days
  else    : NEUTRAL (no new entries)
  Cross-check against strategy-kb regime_detect; disagreements logged, local label wins.

Layer 2 Strategy routing by regime
  TREND   -> BOS continuation (after D1 fix), ORB (IVB_ORB_Crypto_V2), pullback-to-VWAP entries
  RANGE   -> mean reversion: LVN/HVN fades, VWAP band reversion, Hedge07-style win-rate logic
  HIGHVOL -> leverage cap 3-6x, half size, or flat
  NEUTRAL -> no entries

Layer 3 Candle/pattern filters (only ones that can be computed on closed bars)
  Entry confirmation: bar closes beyond level (not wick), body >= 50% of range
  Rejection: long wick >= 2x body into an HVN/LVN boundary for range fades
  Avoid: entries on bars with range > 2.5 ATR (exhaustion/news bars)
  Volume: volume > 1.1 x 24-bar mean (existing) — keep, it is causal
  Each filter must be A/B tested alone; keep only those that raise PF without cutting trades >40%.

Layer 4 Leverage-aware risk
  Risk per trade fixed in USDT (e.g. 1% wallet); position size = risk / stop distance.
  Leverage is an output, not an input; hard cap 12x. Reject trades whose stop is inside
  the 0.5x-ATR noise band at the implied leverage.

Layer 5 JEV and financial-learnings ecosystem (advisory only)
  JEV classifies the follow-up action on aggregate results (data_integrity / regime_attribution /
  execution_review). This round it labelled "data_integrity" first, matching D1/D2.
  JEV never filters, sizes, or approves trades. Strategy KB stores per-regime outcomes.

PART 4 — "DARK PATTERNS" TO AUDIT ACROSS ALL STRATEGIES

  1 Future-indexed swings/pivots (centered windows, i+half)          -> confirmed in BOS
  2 Stale external data silently falling back                        -> confirmed in CVD
  3 iloc[-1] in custom_exit reading the full frame in backtests     -> check per strategy
  4 Resampled/informative merges without shift                       -> grep merge_informative_pair
  5 Zero-loss PF and <30-trade PF used for ranking                   -> exclude in ranking
  6 ROI/stop overridden by shared config                             -> forbidden by batch rules
  7 Fee/slippage of 0.05% only; no funding cost on perps             -> add funding to report

PART 5 — VALIDATION GATES (a strategy passes only if all hold)

  G1 freqtrade lookahead-analysis and recursive-analysis clean
  G2 Walk-forward: tune on 90 days, test on next 30, 3 folds, out-of-sample PF >= 1.3
  G3 >= 30 trades per fold across the three pairs
  G4 Max drawdown <= 20% at the chosen leverage
  G5 PF holds within 25% across TREND and RANGE slices (or strategy is routed to one regime only)

PART 6 — EXECUTION ORDER
  1 Fix D1 in both BOS files; re-run 6x week; compare.
  2 Run lookahead-analysis over all 132 runnable strategies; quarantine failures.
  3 Refresh CVD data or drop CVD variants.
  4 Fetch 120 days of 1h data; label regimes; compute per-regime PF per strategy.
  5 Build router strategy from survivors; run walk-forward with leverage-aware sizing.
  6 Report OOS only; in-sample numbers marked as such.
