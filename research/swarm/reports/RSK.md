SIMULATION ONLY

# RSK — Risk & leverage desk
Scope: `phase=='matrix'` rows of `research/swarm/data/trades.csv` (3,101 trades, 5 strategies × {1,3,6,12,18}x)
+ `research/last30/results_matrix.jsonl` + 5m/1h futures candles for SOL/XRP/SUI.
Scripts: `research/swarm/work/RSK/{explore,overlap,mech,rows,invariance,corr_heat,corr2,gap,sizing3,expectancy,cap,pairs,val}.py`
All runs with `~/Downloads/Algotrading/.venv/bin/python`. Nothing was executed against an exchange.

---

## F1 — Leverage is not a free multiplier: the stop is ROE-denominated, so the price stop is 4%/L. **CONFIRMED**

**Claim.** PF, trade count and win-rate at L>1 are not the 1x strategy scaled — they are a *different strategy*. The
leveraged wrapper keeps a margin-space stop of ≈−4% of stake, therefore the price stop = **4.00%/L**.

**Evidence.**
1. Median price move at every `stop_loss` exit × leverage is a constant (`invariance.py`, section C):

| L | stop exits | median price move | median × L |
|---|---|---|---|
| 1 | 9 | −3.999% | −4.00 |
| 3 | 160 | −1.329% | −3.99 |
| 6 | 447 | −0.661% | −3.97 |
| 12 | 800 | −0.330% | −3.96 |
| 18 | 971 | −0.221% | −3.98 |

2. Stop-exit share of trades rises 3.4% (1x) → 47.6% (3x) → 77.9% (6x) → 90.7% (12x) → 93.2% (18x) (`cap.py`).
3. Win rate falls monotonically, 75% → 63% → 53% → 45% → 38% (median of 5 strategies, `expectancy.py`).
4. Edge per unit **notional** (mean `profit_ratio/leverage`) collapses 1.010% → 0.808% → 0.444% → 0.180% → 0.088%
   i.e. **100% / 80% / 44% / 18% / 9% of the 1x edge retained**.
5. Trade count inflates 2.2–5.0×: 42–60 trades at 1x → 94–298 at 18x. The 1x trade set is a **strict subset**
   (100% of 1x keys present at every L, `overlap.py`); the extra trades are **re-entries after a stop-out**.
   Those marginal trades are weak: PF 1.07–1.27 at 18x for the V1/SL family, **0.82 for V3** (`invariance.py` B).

**Rule implied.** Never quote a leveraged PF as "the same strategy with more juice". Any L>1 run must be re-graded on
its own PF, and the per-strategy leverage cap in F6 applies.

---

## F2 — Liquidation distance vs observed excursion: 12x+ is inside the worst single candle of the window. **CONFIRMED**

Liquidation distance in price ≈ `1/L − mmr` (mmr 1.0% conservative, 0.5% alt-tier; fees ignored, so these are upper bounds).

| L | stop `4/L` | liq @mmr1% | worst MAE seen | worstMAE/liq | worst 5m bar 4.21% | worst 1h bar 7.84% |
|---|---|---|---|---|---|---|
| 1 | 4.000% | 99.00% | 7.894% | 0.08 | 0.04× | 0.08× |
| 3 | 1.333% | 32.33% | 4.646% | 0.14 | 0.13× | 0.24× |
| 6 | 0.667% | 15.67% | 3.776% | 0.24 | 0.27× | **0.50×** |
| 12 | 0.333% | 7.33% | 3.776% | 0.51 | 0.57× | **1.07×** |
| 18 | 0.222% | 4.56% | 3.776% | 0.83 | **0.93×** | **1.72×** |

Candle extremes over 2026-10-24→2026-11-23 (`gap.py`): worst **5m intrabar range** SOL 3.81%, XRP 3.48%, **SUI 4.21%**;
worst **1h range** SOL 5.96%, XRP 5.86%, **SUI 7.84%**.

**Reading.** At 18x the liquidation distance (4.56%) is *smaller than one 5m bar* seen in this window (4.21%) — a single
adverse bar is 93% of the way to liquidation, and any 1h move of the size already observed (7.84%) liquidates outright.
At 12x the worst observed 1h bar exceeds the liquidation distance (1.07×). At 6x the liquidation distance is **2.0×**
the worst hourly bar and 3.7× the worst 5m bar.

**Rule implied.** Leverage ceiling is set by gap risk, not by drawdown: **L such that `1/L − 0.01 ≥ 2 × worst 1h bar`
→ L ≤ 6**. 12x and 18x are rejected on this test alone.

---

## F3 — Leverage buys nothing: the stop simply takes the liquidation hit first, and MAE is censored. **CONFIRMED**

Observed worst MAE *falls* with leverage (7.89% → 3.78%) — that is **censoring**, not safety: the tighter stop closes
the trade before the excursion completes. Re-scaling the uncensored 1x excursion distribution by L (`cap.py`):

| L | % of trades whose 1x-excursion × L would breach liq (no stop) | max excursion / margin |
|---|---|---|
| 1 | 0.0% | 7.9% |
| 3 | 0.0% | 23.7% |
| 6 | **24.0%** | 47.4% |
| 12 | **63.7%** | 94.7% |
| 18 | **81.3%** | 142.1% |

Break-even leverage if the stop were removed, using the worst 1x excursion (7.89%): solve `7.89·L = 100/L − 1` → **L ≈ 3.5**.
Using the worst 5m bar (4.21%) instead: **L ≈ 4.8**. Backtests report `liquidations = 0` at every L — that is purely
the −4%/L stop doing the work, and F1 shows what that stop costs (44–91% of the edge).

**Rule implied.** Margin is not the constraint; the stop is. Do not raise L to "use capital efficiently" — the position
size is already ~20% of wallet per trade, so higher L only tightens the price stop.

---

## F4 — The "top 5" are 2 independent bets. **CONFIRMED** (portfolio heat)

`corr2.py` identical-entry overlap at 1x:

| pair of strategies | shared entries | % of smaller set |
|---|---|---|
| BOS_V1_ShortTop9_L vs BOS_V2_Short_SL4_L | 55 | **100%** |
| BOS_V1_ShortTop9_L vs BOS_V2_Short_SL6_L | 55 | **100%** |
| BOS_V2_Short_SL4_L vs BOS_V2_Short_SL6_L | 56 | **100%** |
| FRVP…VolConfirm vs V1 / SL4 / SL6 | 11–13 | 26–31% |
| V3_LateTrailMerge vs others | 9–14 | 17–29% |

They differ only in stop-loss (there is no SL4/SL6 behaviour at 1x — all three run the same entries). Hourly PnL
correlation at 1x (n=618 h): V1–SL6 **0.970**, V1–SL4 **0.854**, SL6–SL4 0.897, FRVP–V3 **0.675**, V1–FRVP 0.395, V1–V3 0.163.

Effective number of independent bets, `(Σλ)²/Σλ²` on the 1x correlation matrix:
- across 5 strategies: **2.01** (eigenvalues 3.27, 1.30, 0.29, 0.12, 0.02)
- across 3 pairs: **2.43** (1.68, 0.76, 0.56)
- across 15 strategy×pair buckets: **5.15**

Cross-pair hourly correlation at 1x: SOL–SUI 0.362, SUI–XRP 0.406, SOL–XRP 0.245 (identical at 18x within noise:
0.135/0.527/0.115 — leverage does not change co-movement, only position size).

**Rule implied.** Size and risk-budget the book as **2 books**, not 5. Drop SL4 and SL6 (they add 0 edge and 2× the
turnover). Keep FRVP+V3 as one cluster (0.675) and V1 as the other.

---

## F5 — Portfolio heat: always short, three pairs co-open a third of the time. **CONFIRMED**

At 1x (`corr_heat.py`, `pairs.py`): 100% of trades are shorts. Per strategy, mean concurrent positions 0.87–1.71,
max 3 (all three pairs). **29.6%** of the window has all three pairs short simultaneously; SOL–XRP co-open Jaccard
57.9%, SOL–SUI 57.5%, SUI–XRP 46.6% (V1 family).

Whole book of 5 at 1x (15 slots): mean **6.76** concurrent, p50 7, p90 12, p95 13, **max 15 open trades**.
Gross notional at 20% stake/trade: **3.0× equity at max**, 2.6× at p95. The same slot count at 6x is **18× equity**.

**Rule implied (portfolio-level cap).**
- max **8** concurrent positions (not 15) — the 15-slot ceiling is 2× the useful capacity of 2 effective bets;
- max **2** simultaneous *different-pair* shorts (never 3: that is one factor bet 29.6% of the time);
- max **3.0× equity gross notional**. At L=6 this means per-trade stake ≤ 3.3% equity, i.e. 6x is only usable with
  ~1/6 of the 1x stake — which restores exactly the 1x notional and makes the leverage pointless.

---

## F6 — Per-strategy and per-pair leverage ceilings. **CONFIRMED for caps, HYPOTHESIS for the ordering**

Return/drawdown from `results_matrix.jsonl` (freqtrade wallet accounting, stake = wallet/5):

| strategy | 1x | 3x | 6x | 12x | 18x | cap |
|---|---|---|---|---|---|---|
| BOS_V1_ShortTop9_L | 5.91 | 6.19 | **8.92** | 9.96 | 2.95 | **6x** (12x only if DD 16% is acceptable) |
| BOS_V2_Short_SL6_L | 5.40 | 7.04 | **8.62** | 5.77 | 2.53 | **6x** (and drop as a duplicate of V1) |
| BOS_FRVP…VolConfirm_L | 5.10 | 7.16 | **9.10** | 4.61 | 1.38 | **6x** |
| BOS_V2_Short_SL4_L | 4.71 | **5.79** | 4.83 | 2.41 | 0.96 | **3x** (drop as duplicate of V1) |
| BOS_V3_LateTrailMerge_L | **5.97** | 1.78 | 1.63 | 2.05 | 4.40 | **1x** — leverage destroys it |

Median across the five: 5.40 / 6.19 / **8.62** / 4.61 / 2.53 → the risk-adjusted optimum of the grid is **6x**,
and it is the only level that is simultaneously ≥2× the worst 1h gap (F2) and retains ≥40% of the price-space edge (F1).

Per pair (all 5 strategies pooled):

| pair | PF 1x | PF 18x | worst 1h bar | cap |
|---|---|---|---|---|
| SOL | 3.486 | 1.296 | 5.96% | **6x** |
| XRP | 2.584 | 1.324 | 5.86% | **6x** |
| SUI | **1.701** | **1.187** | **7.84%** | **3x** — weakest PF and largest gap |

**Rule implied.** 1x is the default. 6x is the hard ceiling and only for V1-family and FRVP at ≤1/6 of 1x stake.
SUI never above 3x. V3 stays at 1x.

---

## F7 — Sizing: fixed fraction is scale-invariant in return/DD; volatility targeting does not beat it. **CONFIRMED / NOISE**

Event-driven wallet sim (1000 USDT, no compounding, stake committed at open, cap 5 concurrent), `sizing3.py`.
`vol` = stake ∝ median ATR / trade ATR, clipped [0.25, 3.0].

1x, per strategy, MAR (return / max drawdown), f = 5% and 10% stake:

| strategy | fixed 5% | vol 5% | fixed 10% | vol 10% |
|---|---|---|---|---|
| FRVP | 4.59 | **6.15** | 4.69 | **6.22** |
| V1 | **4.97** | 4.16 | **5.14** | 4.23 |
| SL4 | **4.43** | 3.62 | **4.49** | 3.68 |
| SL6 | **4.55** | 3.99 | **4.72** | 4.06 |
| V3 | **5.69** | 5.20 | **5.75** | 5.24 |
| book of 5 | **4.10 / 4.15 / 4.27** (f=3/5/10%) | 3.21 / 3.26 / 3.39 | | |

Vol targeting helps **only** FRVP (+34% MAR); it hurts the other four and the book (−21%). With n=42–60 per strategy
this is **NOISE** — do not deploy it on this evidence.

Fixed fraction is linear: doubling stake doubles both return and drawdown (5 strategies at 1x: 13.67% / 3.20% DD →
27.33% / 6.04% DD, MAR 4.27 → 4.52). **MAR is flat in stake size**, so the only thing stake size buys is the level of
return/DD you want, with no change in edge.

**Rule implied.** Scale **stake fraction at 1x**, never leverage:
- risk per trade = stake × 4% stop = **0.2–0.4% of equity** (5–10% stake at 1x);
- book-level target DD ≈ 15% of the wallet per 30 days ⇒ f ≈ 10% per strategy after dropping the clones
  (3 books: 11.03% return / 2.41% DD at f=10%; 22.05% / 4.60% at f=20%);
- do not exceed f = 20% per trade: at 5 slots that is 100% of equity deployed with 3 pairs perfectly correlated.

---

## F8 — Top-5 at 1x do not survive multiple-testing deflation. **HYPOTHESIS**

`research/validation/bootstrap.py` (stationary bootstrap, 2000 resamples, mean_block 5) and `dsr.py`
(n_trials = 13 strategies with non-zero variance in the rank phase, var(trial SR) = 0.028811), `val.py`:

| strategy | n | PF | PF 95% CI | exp/trade | exp 95% CI | SR/trade | PSR | DSR |
|---|---|---|---|---|---|---|---|---|
| V3_LateTrailMerge | 54 | 2.672 | 1.124 – 8.851 | 0.495% | 0.052 – 0.995% | 0.322 | 0.996 | **0.605** |
| V1_ShortTop9 | 55 | 2.513 | 1.243 – 6.774 | 1.173% | 0.305 – 1.984% | 0.389 | 0.992 | **0.732** |
| SL6 | 56 | 2.444 | 1.211 – 6.371 | 1.130% | 0.269 – 1.973% | 0.380 | 0.993 | **0.721** |
| FRVP…VolConfirm | 42 | 2.375 | 1.136 – 7.168 | 1.005% | 0.157 – 1.880% | 0.365 | 0.985 | **0.674** |
| SL4 | 60 | 2.237 | 1.116 – 5.002 | 1.009% | 0.128 – 1.834% | 0.344 | 0.994 | **0.654** |
| deduped book (V1+FRVP+V3) | 151 | 2.494 | 1.181 – 6.952 | 0.884% | 0.179 – 1.605% | 0.351 | 1.000 | **0.753** |
| baseline: all 20 strategies, all shorts | 749 | 1.200 | 0.834 – 1.708 | 0.255% | — | — | — | — |

Every 95% PF interval excludes 1.0 and every expectancy interval excludes 0. The direction-matched baseline is
PF 1.20 with CI spanning 1.0, so the window contained **no broad short edge** — the top-5 are genuinely selected,
not "the market fell". But **DSR 0.61–0.75 < 0.95** at only 13 trials: after correcting for selection they are not
established. With n = 42–60 trades and a 30-day single regime, treat the PF numbers as a prior, not a promise.

---

## F9 — Funding is a second-order cost here, not the mechanism. **CONFIRMED**

Total funding fees per run (1000 USDT wallet, 30 days): 1.5–2.2 at 1x, 3.5–6.6 at 3x, 4.3–10.3 at 6x, 5.7–14.1 at 12x,
6.5–16.7 at 18x (max 1.7% of wallet). Per trade: 0.012% of stake at 1x vs 0.019–0.026% at 3–18x. Against expectancy
of 1.0–4.4% per trade this is ~1–2% of gross edge. Funding explains none of the PF decay in F1.

---

## Recommendations (one block, ordered)

1. **Default 1x. Hard ceiling 6x.** 6x only for V1-family + FRVP; 3x for SL4-class and SUI; 1x for V3.
2. **Reject 12x and 18x outright** — 12x liquidation distance (7.33%) is inside the worst hourly bar observed (7.84%),
   18x (4.56%) is inside the worst 5m bar (4.21%).
3. **Size risk, not leverage**: 5–10% equity stake at 1x = 0.2–0.4% equity at the −4% stop; scale return by stake
   fraction (linear, MAR-flat), never by L.
4. **Cap portfolio heat**: ≤8 concurrent positions, ≤2 same-direction pairs, ≤3.0× equity gross notional.
5. **Delete the SL4 and SL6 clones** — identical entries, 2/3 of the turnover, no added edge; the book gets a better
   MAR (4.58 vs 4.27 at 1x) with a third of the trades.
6. **Do not deploy ATR volatility targeting** on this evidence (helps 1 of 5, hurts the book by 21% MAR).
7. **Re-run the matrix only after re-parameterising the stop in PRICE space** (e.g. stop = max(4%/L, 1.5 × ATR%)) —
   that is the one change that could make L>1 additive rather than destructive. It cannot be tested here (read-only).

---

## What I could not establish

- **Whether a wider price stop at higher leverage restores the edge.** That requires re-running the backtests
  with a price-denominated stop; `user_data/strategies/` and `research/last30/` are read-only and running
  `freqtrade trade` is forbidden. F1/F3 imply it, the data cannot prove it.
- **True intrabar path.** MAE uses bar high/low on 5m candles; a stop placed at 4%/L may be jumped. All
  liquidation-vs-gap figures are therefore lower bounds on risk.
- **Exact maintenance margin.** MMR is assumed 1.0% (and 0.5% sensitivity); the real Binance bracket depends on
  position notional, which the backtest does not expose. Both cases are tabulated.
- **Which effective bet dominates.** F4 says 2 independent bets; it does not say whether V1 or FRVP+V3 should carry
  the larger weight — 30 days, all shorts, n≈150, cannot separate them.
- **DSR trial count.** Only 13 of the rank-phase strategies had non-zero return variance; the 20-strategy and
  25-run counts would deflate further, so F8's DSR values at n_trials=13 are the *mildest* correction available.
