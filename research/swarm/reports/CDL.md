SIMULATION ONLY

# CDL — candlestick pattern & candle-shape predictiveness of trade outcome

Analyst: CDL. Scope: `research/swarm/data/trades.csv`, `phase=='rank'` (749 rows), deduped by
`(pair, open_date, is_short)` → **260 independent entry events** (138 short / 122 long, 15
strategies). Plus an independent null test on raw 1h candles (SOL/XRP/SUI, 90 days).
No live code touched; pandas/TA-Lib/scipy only.

Scripts: `research/swarm/work/CDL/{patterns_trades.py, firing_and_pf.py, pf_permutation.py,
harami_stability.py, raw_candles.py}`. Raw outputs: `out_pf.txt`, `out_perm.txt`, `out_raw.txt`,
`trades_tests.json`, `raw_candle_tests.csv`.

## Baselines (the bar everything is measured against)

| direction | n | win rate [Wilson 95%] | mean profit_ratio | PF |
|---|---|---|---|---|
| SHORT | 138 | 0.645 [0.562, 0.720] | +1.31% | 2.65 |
| LONG | 122 | 0.246 [0.178, 0.329] | −1.47% | 0.26 |
| pooled | 260 | 0.458 | −0.02% | 1.003 |

All 138 shorts are net profitable, all 122 longs lose money. Direction explains essentially
everything; every test below is therefore run **inside** a direction. (Dedupe is not driving
this: mean-aggregating duplicates instead of taking the first row gives n=260, PF 0.999 vs 1.003.)

## Findings

### CDL-F1 — No candlestick pattern on the last closed 1h bar predicts trade outcome. NOISE.
11 of 18 TA-Lib patterns are **untestable** in this window: `3blackcrows, 3whitesoldiers,
invertedhammer, hangingman, darkcloudcover, piercing` fire **zero** times in 260 trades;
`hammer, shootingstar, morningstar, eveningstar, marubozu` fire ≤4 times. Only 7 patterns fire
≥8 times in a direction (`engulfing` 58, `belthold` 60, `longline` 43, `shortline` 37,
`spinningtop` 29, `harami` 19, `doji` 16).

**35 row-level tests** (pattern-fires-vs-not per direction, aligned(+1)-vs-against(−1) among
fires, prev-bar-direction, and tercile splits of body/wick/vol_z/atr/rsi). **1 survives
Benjamini-Hochberg at q=0.10** — and it is **not a candle pattern** (see F4). Re-running BH over
all 82 p-values (win-rate, t-test and Spearman endpoints pooled) still leaves exactly 1.
The best candle p-value anywhere: `cdllongline fires / long`, p=0.107 (n=14 fires, wr 0.071 vs
0.269) — i.e. nothing.
Command: `.venv/bin/python research/swarm/work/CDL/patterns_trades.py`

**Rule implied: none.** Do not gate entries on classic candle patterns in this dataset.

### CDL-F2 — A `cdlharami` veto is the only candle rule that raises PF while keeping most winners — but it is HYPOTHESIS, not CONFIRMED.
Removing the 19 trades (7.3%) whose pre-entry bar printed a harami: PF **1.003 → 1.101**
(+0.098), **111/119 winners retained (93.3%)**, trades −7.3%. Mechanism is the loss tail, not the
win rate: harami trades are 7.3% of trades but contribute **−0.294 of profit_ratio = 14% of all
gross loss** (mean −1.55%/trade vs +0.13% for the rest; wr 0.421 vs 0.461, p=0.40, i.e. no
win-rate effect).

Why it is not CONFIRMED:
- Permutation test (drop 19 random trades ×4000): observed PF sits at the **98.3rd percentile**,
  p=0.017 — but it is the best of 7 permutation-tested candidates among 28 PF rules screened, so
  ~0.5 false positives at this level are expected across the screen.
- Bootstrap 95% CI of the harami group's mean profit_ratio: **[−3.81%, +0.53%] — includes zero.**
- PF without harami has bootstrap CI [0.80, 1.52]; the 1.10 point estimate is not distinguishable.
- It does replicate in sign: both time halves (dPF +0.075, +0.141) and all three pairs (mean PR
  −1.78% SOL, −1.87% SUI, −1.25% XRP in harami vs ≈0 in the rest).
Commands: `firing_and_pf.py`, `pf_permutation.py`, `harami_stability.py`

**Rule implied: at most a paper-only experiment** — "skip the entry if CDLHARAMI ≠ 0 on the last
closed 1h bar". Costs 7.3% of trades, historically buys +0.10 PF. Needs an out-of-window test
before it is allowed anywhere near sizing.

### CDL-F3 — Every pattern-based *confirmation* filter is a trade-count shredder. NOISE / anti-pattern.
Best confirmations by PF: `longline aligns` PF 1.238 (keeps **18/119 = 15.1%** of winners),
`belthold aligns` PF 1.167 (18.5%), `longline fires` PF 1.113 (18.5%), `engulfing aligns` 0.958,
`belthold fires` 0.972, `engulfing fires` 0.933. **No confirmation rule that raises PF keeps more
than 21% of the winners.** Screening question — "raises PF AND keeps ≥70% of winners" — returns
**NONE** among the 8 confirm rules and 20 veto rules that survived the n≥30 screen.
Command: `.venv/bin/python research/swarm/work/CDL/firing_and_pf.py` (section D)

**Rule implied: none.** Higher PF bought with 80% of the winners is a smaller account, not a better one.

### CDL-F4 — Candle shape (body/wick fractions, bar direction, volume z) is null. The one BH survivor is RSI14, a non-candle feature, and it is a regime artefact.
Tercile tests on `body_frac`, `upper_wick_frac`, `lower_wick_frac`, `vol_z20`, `atr_pct`,
`rsi14`, plus prev-bar bull/bear, produced **one** BH survivor: **rsi14 top-vs-bottom tercile,
shorts** (q33=35.9, q67=43.8): high-RSI shorts wr **0.391 [0.264, 0.535]** vs low-RSI 0.761
[0.621, 0.861], p_wr=**0.00064**. But:
- its **mean profit_ratio** lift is nil (p=0.90, Spearman ρ p=0.72, mean PR +0.94% vs +0.85%) —
  the surviving signal is win-rate only, and high-RSI shorts still carry PF 2.22;
- it is **collinear with catalysts already known**: `ret_24h_pct` top vs bottom tercile on the
  same shorts, p=0.0015 (wr 0.391 vs 0.739), `dist_ema50_pct` p=0.0103;
- it is **strategy-clustered**: 26 of the 46 high-RSI shorts come from the BOS_FRVP_LVN_VWAP
  family; the pairs split 15 SOL / 11 SUI / 20 XRP, dates 2026-10-25 → 2026-11-22.
Interpretation: in a falling 30-day tape, shorts entered when price was already stretched *down*
(RSI low, 24h return negative, below EMA50) win; shorts entered into strength lose. That is the
market's direction, not candle geometry — it belongs to the breadth/momentum analyst, and it will
not survive a regime flip.
Command: `patterns_trades.py`, `firing_and_pf.py` (section E)

**Rule implied: none from this desk.** If the desk wants it, the honest form is a momentum
context filter (`ret_24h_pct`), owned by whichever analyst has that mandate — not a candle rule.

### CDL-F5 — Independent raw-candle test: patterns carry no 1h/4h/12h information. NOISE.
SOL/XRP/SUI 1h futures, 2026-08-25 → 2026-11-23, 2,160 bars each, 6,480 pooled. Unconditional
forward returns are all negative: h=1 −0.0126%/bar (σ 0.773%), h=4 −0.0514% (σ 1.525%),
h=12 −0.1536% (σ 2.553%); P(up)=0.48/0.48/0.46. The 90-day sample drifts down.

**31 pattern×horizon tests** (non-overlapping subsampling so overlapping windows do not inflate t):
**0 survive BH q=0.10.** Honest near-misses, all sub-noise: `engulfing` h=1 −0.049% vs −0.004%
(p=0.043, and it fires on 19.7% of bars so it is near-unconditional; dead at h=4/12),
`shortline` h=4 −0.200% (p=0.045), `doji` h=12 +0.275% (p=0.092), `marubozu` h=12 +1.364% on
**n=13**. Shape features on raw bars are also flat: body_frac top-vs-bottom decile p=0.39,
vol_z p=0.74, bull-vs-bear bar p=0.71.
Command: `.venv/bin/python research/swarm/work/CDL/raw_candles.py`

**Rule implied: none.** On this evidence a candle pattern has no directional edge at any horizon
that a 1h entry could monetise.

## Test accounting

| family | tests | survive BH q=0.10 | survive q=0.05 |
|---|---|---|---|
| trade-side (35 rows; 82 p-values pooled) | 35 / 82 | **1** (rsi14 tercile, short — non-candle) | 1 |
| raw candles (pattern × horizon) | 31 | **0** | 0 |
| **total** | **66** row-tests / 113 p-values | **1** | **1** |

The single survivor is not a candlestick pattern. **Zero candle-based effects survived correction
in either the trade data or the raw candles.**

## What I could not establish, and why

- **11 of 18 patterns are simply absent** from 260 deduped trades in one 30-day window
  (7 never fire). The task cannot be answered for 3blackcrows, 3whitesoldiers, invertedhammer,
  hangingman, darkcloudcover, piercing, hammer, shootingstar, morningstar, eveningstar, marubozu.
  749 undeduped rows do not help: the duplicates are the same entry events.
- **One regime only.** 30 days, falling tape, shorts 2.65 PF and longs 0.26 PF. Any pattern effect
  measured here is confounded with "the market fell"; direction-matched baselines control the
  level but not the fact that there is no second regime to test stability against.
- **n is the binding constraint, not methodology.** The harami rule (F2) rests on 19 trades and 8
  winners; its bootstrap CI includes zero. With ~7 pattern fires per 100 trades and 260 events, a
  pattern would need a ~40-point win-rate swing to be detectable — larger than any plausible
  candle edge.
- **No intra-trade pattern information.** The dataset only carries the last 1h bar *before* entry.
  Patterns that form *during* a trade (which would matter for exits) are not recoverable without
  re-running the backtests, which is out of scope.
- **Raw-candle power trade-off.** Non-overlapping subsampling is the honest choice for h=4/12 but
  drops the marubozu h=12 cell to n=13, so a real 12h effect under ~1% could not be seen.
- **Dedupe collapses 749 → 260.** Legitimate for pooling (charter rule, avoids counting one entry
  event 3×), but it means the effective sample is 1/3 of what the file suggests, and it discards
  per-strategy exit differences: I can only say "patterns did not predict the outcome of the
  event," not "patterns did not predict any strategy's handling of it." Per-strategy scanning
  (n≥25 strategies only: Aroon n=78, BOS_FRVP_CausalATR n=34, _CausalATRNoChase n=27, BOS_V4 n=27)
  produced best candle p=0.20 with no pattern consistent across strategies.
