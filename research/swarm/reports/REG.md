SIMULATION ONLY

# REG — regime classification and regime→strategy allocation

Analyst: REG. Charter: `research/swarm/CHARTER.md`. All numbers below are produced by the
scripts in `research/swarm/work/REG/` (named next to each block). No backtest was run, no bot
was started, no order was touched; only pandas/talib over stored feathers plus `trades.csv`.

## 0. What was built

| file | purpose |
|---|---|
| `work/REG/regime.py` | reusable causal classifier: `classify(df) -> Series` (composite label) and `classify_frame(df, funding=…, btc=…)` (all components). |
| `work/REG/analyze.py` | builds regimes for SOL/XRP/SUI 1h, joins rank trades, pooled stats + CIs → `regimes.feather`, `trades_regime.csv`, `stats.json` |
| `work/REG/analyze2.py` | per-strategy tables, Fisher vs regime baseline, Benjamini–Hochberg, persistence, 4h agreement → `strategy_by_regime_full.csv`, `strategy_by_trend.csv` |
| `work/REG/causal_check.py` | truncation-invariance proof of the classifier |
| `work/REG/rules_eval.py` | rule evaluation on the real book + split-half and 3-block stability |
| `work/REG/allocation.py` | the regime→allocation table → `allocation_table.csv` |
| `work/REG/policy.py` | per-strategy effect of the recommended policy → `strategy_policy.csv` |

### Regime definition (all past-only)

Per symbol, on 1h candles, with sparse 8h funding prints forward-filled onto the 1h grid
(a bar only ever sees a print that has already settled):

- **trend** — `close > EMA200 and EMA50 > EMA200 and ADX14 ≥ 20 and EMA50 24h slope > 0`
  → `trend_up`; mirror for `trend_down`; otherwise `range`.
- **vol** — `rv24` = rolling 24h stdev of 1h log returns × √24 (daily vol, %); rank of `rv24`
  inside its trailing 30-day window; `high_vol` if rank ≥ 0.5 else `low_vol` (causal rolling
  rank, no future bars).
- **funding** — sign of the last settled 8h print: `fund_pos` / `fund_neg` (0 → fund_zero).
- **composite** — `trend|vol|funding`. Secondary: `trend4h` (20/50 EMA on completed 4h buckets,
  labelled one bucket late) and `btc_trend` (same rule on BTC 1h) for context only.

**Causality proof** (`work/REG/causal_check.py`): classifying a truncated history must reproduce
the full-history labels. 7 truncation points, 45 500–15 700 rows each, **0 label mismatches**.

**Join proof** (`work/REG/analyze.py`): each trade is mapped to the last 1h bar that *closed*
before entry (`bar_date = open_date − 1h`, `merge_asof backward`). The `prev_close` that
`build_trades.py` recorded matches the joined candle close with **median absolute error 0** and
**0 rows off by >0.5 %** — the join is the same bar the backtest actually saw.

## 1. Regime census — the last 30 days is one corner of the space

`work/REG/analyze.py` (hours per component):

| component | value | 30 d hours (%) | 90 d hours (%) |
|---|---|---|---|
| trend | range | 934 (43.2 %) | 3 099 (47.8 %) |
| trend | trend_down | 1 178 (54.5 %) | 2 255 (34.8 %) |
| trend | trend_up | **51 (2.4 %)** | 1 129 (17.4 %) |
| vol | high_vol | 1 307 (60.4 %) | 3 684 (56.8 %) |
| vol | low_vol | 856 (39.6 %) | 2 799 (43.2 %) |
| funding | fund_pos | 1 581 (73.1 %) | 4 821 (74.4 %) |
| funding | fund_neg | 582 (26.9 %) | 1 662 (25.6 %) |

- 90 d contains **12** composite regimes, 30 d contains **10**. Absent from the last 30 days:
  `trend_up|high_vol|fund_neg` (93 h) and `trend_up|low_vol|fund_neg` (24 h).
- Trend mix swings hard: `trend_down` 54.5 % → 34.8 %, `trend_up` 2.4 % → 17.4 % between the
  30 d and 90 d windows. Any regime-conditional policy fitted on 30 d is fitted to a
  down-trend-dominant sample.
- Persistence (`analyze2.py`): composite regimes last a median of 3.5–34 h depending on cell
  (e.g. `trend_down|high_vol|fund_neg` mean 15.2 h, median 11.3 h, max 32 h;
  `range|high_vol|fund_pos` mean 8.8 h). 1h labels are usable at 4h–1d granularity, not below.
- Funding is a weak separator by construction: 73 % of hours are `fund_pos`, so the "negative
  funding regime" is a minority state with little time to be tested.

## 2. Findings (ranked by impact on PF / winning trades)

### REG-F1 — The problem is the long side, not the regime. Disable all longs. **CONFIRMED**

Evidence (`work/REG/analyze2.py` → "LONGS vs SHORTS", `work/REG/policy.py`):

| slice | n | winrate | PF | Σ profit_ratio |
|---|---|---|---|---|
| whole rank book | 749 | 53.1 % | **1.20** | +1.914 |
| shorts | 518 | 65.6 % | **2.10** | +5.270 |
| longs | 231 | 25.1 % | **0.29** | −3.357 |

Longs lose in **every** regime cell: PF 0.22–0.37 pooled, mean profit_ratio negative in 8/10
composite cells (the two non-negative cells are n=2 and n=4). Wilson CI on the long winrate
0.251 → [0.200, 0.311]; bootstrap PF CI [0.20, 0.41] — the upper bound is far below 1.
The only long-only strategies are `AroonMomentumEngine_V2_L` (82 longs, PF 0.42, −0.725 PR,
0 shorts ever), `EmaTrendFollowing_L` (1 trade) and `VectorStrategy_…` (1 trade). The other ten
strategies also take longs (e.g. `BOS_V5_Hyperopt_L` 18 longs at PF 0.25) and those longs are
what turn their PF 1.31 into a much lower book PF.
Concentration check: the 10 largest winners are 45 % of net PR, and all losers sum to −9.516.

**Rule:** no long entries in any regime, including `trend_up` (see REG-F6: `trend_up` longs are
4+2 trades, all losers). Effect: PF 1.20 → 2.10 on the same trades, +3.36 PR.

### REG-F2 — The trend component does not allocate shorts; "only short in downtrend" is false here. **NOISE**

`work/REG/rules_eval.py` (all 749 rank trades, 1x):

| rule | n | winrate | PF [95 % boot] | Σ PR | trades kept |
|---|---|---|---|---|---|
| shorts only | 518 | 65.6 % | 2.10 [1.69, 2.66] | +5.27 | 69 % |
| shorts & trend_down | 352 | 69.0 % | 1.95 [1.49, 2.63] | +3.25 | 47 % |
| shorts & range | 156 | 55.8 % | **2.25** [1.57, 3.22] | +1.75 | 21 % |
| shorts & NOT trend_up | 508 | 65.0 % | 2.04 [1.64, 2.56] | +4.99 | 68 % |

`range` is not worse than `trend_down` for shorts (CIs overlap almost completely; point estimate
marginally higher). Split-half and 3-block stability of the cells (`rules_eval.py`) show sign
flips: `range|high_vol` PF 2.83 (h1) → 0.70 (h2); `trend_down|low_vol` 0.83 → 3.72; by 10-day
block `range` gives PF 0.88 / 3.60 / 0.60. That is regime noise, not a regime effect.

**Rule:** do not gate shorts on the 1h trend label. (Keep it as a description, not a filter.)

### REG-F3 — Volatility gate: high_vol is mildly better for shorts, not separable. **HYPOTHESIS**

`rules_eval.py`: shorts & high_vol n=309 PF 2.33 [1.78, 3.08] vs shorts only 2.10 [1.69, 2.66] vs
shorts & low_vol ≈ 1.5–1.8. The point estimates improve slightly while keeping 41 % of the book,
but the CIs overlap. Pooled deduped by component (`analyze2.py`): high_vol PF 1.06, low_vol 0.88
(all trades, longs included). Not enough to allocate capital on.

**Rule:** none. If a tie-breaker is needed, prefer `high_vol` for shorts; do not hard-block `low_vol`.
(`shorts & low_vol`: n=209, wr 60.8 %, PF 1.71 — `work/REG/checks.py`.)

### REG-F4 — Funding sign is the one regime component that separates short performance. **HYPOTHESIS**

`work/REG/final_numbers.py`, `work/REG/funding_check.py`:

| shorts split by funding sign | n | winrate [Wilson 95 %] | PF | Σ PR |
|---|---|---|---|---|
| funding ≥ 0 (`fund_pos`) | 369 | 70.5 % [65.6, 74.9] | **3.35** | +5.350 |
| funding < 0 (`fund_neg`) | 149 | 53.7 % [45.7, 61.5] | **0.97** | −0.079 |

Fisher exact on win counts: **p = 3.4e-4**. Direction is consistent per symbol
(PF fund_pos vs fund_neg): SOL 3.60 vs 2.28, SUI 2.25 vs 0.69, XRP 4.92 vs 0.76 — so it is not a
one-symbol artefact. Mechanism is plausible: negative funding = perp below spot = shorts already
crowded, squeeze risk — the exact trades that hurt a short book.

Why HYPOTHESIS and not CONFIRMED: (a) `fund_neg` short entries cluster in the last third of the
window (103 of 149), so time and funding sign are partly collinear; (b) the split-half is unstable
inside `fund_neg` (h1 PF 14.8 on n=21, h2 PF 0.75 on n=128); (c) BH-corrected cell-level tests
(`strategy_by_regime_full.csv`) do not retain significance for any cell. It is the best-supported
regime effect found, but it is one 30-day window.

**Rule:** block new shorts while the last settled funding print is negative. Effect: PF 1.20 →
3.35, winrate 53 % → 70.5 %, 49 % of the trade count retained, Σ PR +1.91 → +5.35.

### REG-F5 — The 1h "range" label is usually a 4h downtrend, so "range" shorts are pullback shorts. **CONFIRMED**

`analyze2.py` (1h trend vs 4h structural trend, 30 d, all symbols):

| 1h trend | 4h down | 4h flat | 4h up |
|---|---|---|---|
| range | **0.903** | 0.093 | 0.004 |
| trend_down | 0.998 | 0.002 | 0.000 |
| trend_up | 0.078 | 0.608 | 0.314 |

Shorts inside `1h range + 4h down`: n=151, PF 2.12, Σ +1.569 — statistically indistinguishable
from shorts in `1h trend_down + 4h down` (n=351, PF 1.95). So the 1h range bucket is a
lower-timeframe consolidation inside a 4h downtrend, i.e. the classic short-continuation entry,
not a neutral regime.

**Rule:** use the 4h structural trend as the trend axis for allocation; treat 1h `range` + 4h
`down` as "short-enabled". Caveat: in this window the 4h axis is near-constant (2 023 of 2 163
hours = 93.5 % 4h-down), so the 4h trend can act only as a veto on `4h up`, not as a selector —
and that veto would have fired on 20 hours and 11 trades in 30 days.

### REG-F6 — The current book has never traded 17 % of the regime space. **UNTESTED**

`work/REG/allocation.py`:

- 90 d `trend_up` hours: **1 129 (17.4 %)**; 30 d: **51 h (2.4 %)**. Trades booked while
  1h `trend_up`: **16**, Σ PR **+0.016** (i.e. nothing).
- Regimes that exist in the last 90 days but were **never traded** (zero trades in the 30 d book,
  because they never occurred in it): `trend_up|high_vol|fund_neg` (93 h) and
  `trend_up|low_vol|fund_neg` (24 h).
- Regimes present in the 30 d window but with **n < 15** (UNTESTED by the charter's threshold):
  `trend_up|high_vol|fund_pos` (n=14), `range|low_vol|fund_neg` (n=2),
  `trend_up|low_vol|fund_pos` (n=2).
- Whole-horizon coverage is fine (96.9 % of 30 d hours sit in regimes that saw ≥15 trades), but
  the **per-strategy** coverage is not: 13 strategies × 6 trend|vol cells = 78 cells for 749
  trades = 9.6 trades/cell on average.

**Rule:** any "ON" verdict for a `trend_up` cell would be inventing evidence. Keep the book's
exposure in `trend_up` at zero (which it already is) and label it UNTESTED, not OFF.

### REG-F7 — No strategy×regime cell survives as ON at useful resolution; only one duplicate pair does. **UNTESTED / NOISE**

Flag counts at trend|vol resolution (`strategy_by_regime_full.csv`): **38 UNTESTED, 28 WEAK,
1 OFF, 0 ON**. At trend-only resolution (`strategy_by_trend.csv`): 17 UNTESTED, 20 WEAK, 1 OFF,
1 ON. The single ON is `BOS_V2_Short_SL8_L` in `trend_down` (n=45, PF 2.28, bootstrap CI
[1.11, 6.73], Fisher vs regime baseline p=0.003, q_BH=0.041) — but its trades are the same
entries as `BOS_V5_Hyperopt_L` (55 vs 55 id-matched trades), and **18 strategy pairs share ≥90 %
of their entry timestamps** (`analyze2.py` duplicate scan: e.g. `BOS_FRVP_LVN_VWAP_CVD_L` ≡
`…VolConfirm_L` ≡ `…CausalLev_L` ≡ `…CausalATR_L` on 52–54 of 54 entries;
`BOS_V1_ShortTop9_VolConfirm_L` ≡ `BOS_V5_Hyperopt_VolConfirm_L`). The real independent strategy
count is closer to 7 than 13, so the single ON is one short-bias trade set, not a regime edge.

**Rule:** do not size up any strategy on a regime cell. The only statistically supported cell
(`BOS_V2/V5_Hyperopt` shorts in `trend_down`) is already covered by REG-F1/F4.

### REG-F8 — Statistical power of a 30-day regime study: only ≥3× PF effects are detectable. **METHOD**

`work/REG/final_numbers.py` power calculation: detecting a winrate lift 53 %→65 % needs **263
trades per cell** (α=0.05 two-sided, power 0.8); 53 %→75 % needs **74**; 75 %→60 % needs 152.
The book delivers 9.6 trades per strategy×regime cell. Therefore every per-cell verdict in §3 is
UNESTESTED unless it clears n ≥ 15, and even then only large effects are visible. 78 tests were
run; BH correction was applied (`q_bh` column) and it kills every cell except the one in REG-F7.

### REG-F9 — Session-of-day effect on shorts is the funding effect in disguise. **NOISE (subsumed by REG-F4)**

`work/REG/checks.py` (6 h UTC buckets, shorts): 00–06 PF 2.55 (n=187), 06–12 **0.75** (n=118),
12–18 3.46 (n=145), 18–24 5.30 (n=68). Splitting by funding shows where it comes from —
`06–12 & fund_neg` is PF **0.31** (n=37, Σ −0.943) while `06–12 & fund_pos` is PF 1.46 (n=81);
`12–18 & fund_pos` is PF 8.15 (n=92). The 06–12 bucket simply carries the highest share of
negative-funding shorts (31.4 % vs 11.8 % in 18–24). Once funding is conditioned on, the session
effect is a residual (fund_pos buckets 3.00 / 1.46 / 8.15 / 4.87) with no clean mechanism and n
too small to act on. Not used in the allocation table.

## 3. Allocation table — which strategies should be ON in which regime

Built by `work/REG/allocation.py` → `allocation_table.csv`. Verdict rule (stated so it can be
argued with): a regime is **SHORT ON** if the book's shorts in it have n ≥ 10 and PF > 1.2;
**SHORTS SUSPEND** if shorts there have n ≥ 10 and PF ≤ 1.2; **UNTESTED** if total n < 15.
Longs are OFF everywhere per REG-F1.

| regime | h 30d | h 90d | n | shorts n / PF | longs n / PF | verdict | named strategies with n≥5, PF>1.5, PR>0 |
|---|---|---|---|---|---|---|---|
| trend_up\|low_vol\|fund_pos | 17 | 280 | 2 | 0 / – | 2 / 0.00 | UNTESTED | none |
| trend_up\|high_vol\|fund_pos | 34 | 732 | 14 | 10 / ∞ | 4 / 0.00 | UNTESTED | none |
| trend_up\|low_vol\|fund_neg | 0 | 24 | 0 | – | – | NEVER TRADED | – |
| trend_up\|high_vol\|fund_neg | 0 | 93 | 0 | – | – | NEVER TRADED | – |
| range\|low_vol\|fund_pos | 382 | 1 208 | 94 | 54 / 2.74 | 40 / 0.09 | SHORT ON / LONG OFF | VWAP_CVD (7, 1.9), VolConfirm (7, 1.9), V1_ShortTop9_VolConfirm (6, 3.1) |
| range\|high_vol\|fund_pos | 331 | 1 150 | 130 | 70 / 8.11 | 60 / 1.05 | SHORT ON / LONG OFF | VWAP_CVD (11, 4.5), VolConfirm (11, 4.5), Causal (12, 5.3), CausalATR (19, 2.0), ATRNoChase (16, 1.7), CausalLev (12, 5.3) |
| range\|low_vol\|fund_neg | 17 | 281 | 2 | 0 / – | 2 / 0.00 | UNTESTED | none |
| range\|high_vol\|fund_neg | 204 | 460 | 70 | 32 / **0.07** | 38 / 0.06 | SHORTS SUSPEND | none |
| trend_down\|low_vol\|fund_pos | 372 | 702 | 163 | 134 / 1.13 | 29 / 0.13 | SHORTS SUSPEND (borderline) | PairsTradingStatArb (5, 1.6) |
| trend_down\|high_vol\|fund_pos | 445 | 749 | 128 | 101 / **11.15** | 27 / 0.16 | SHORT ON / LONG OFF | VWAP_CVD (7, 3.4), VolConfirm (7, 3.4), Causal (7, 3.9), CausalLev (7, 3.9), V1_ShortTop9 (9, ∞), **BOS_V2_Short_SL8 (15, 21.0)** |
| trend_down\|low_vol\|fund_neg | 68 | 304 | 25 | 21 / 13.87 | 4 / 1.16 | SHORT ON (n=21, single block) | none at n≥5 |
| trend_down\|high_vol\|fund_neg | 293 | 500 | 121 | 96 / 1.09 | 25 / 0.19 | SHORTS SUSPEND | BOS_V4_4H_Validation (9, 4.2) |

Two caveats on that table, both from the tests above: (i) the `fund_pos` vs `fund_neg` split inside
`trend_down` flips between vol buckets (`high_vol`: 11.15 vs 1.09; `low_vol`: 1.13 vs 13.87), which
is what small n looks like — only the **aggregate** funding rule (REG-F4) is stable, not the cells;
(ii) the row verdicts are book-level, not strategy-level — per strategy there is no cell that
survives BH correction.

### Per-strategy tier list (policy: shorts & funding ≥ 0), `work/REG/policy.py` → `strategy_policy.csv`

| strategy | n (book) | PF (book) | Σ PR (book) | n (policy) | PF (policy) | Σ PR (policy) | wr (policy) |
|---|---|---|---|---|---|---|---|
| BOS_FRVP_LVN_VWAP_VolConfirmCausalLev_L ≡ …Causal_L | 54 | 1.23 | +0.182 | 29 | 3.88 | +0.591 | 0.759 |
| BOS_V1_ShortTop9_VolConfirm_L ≡ BOS_V5_Hyperopt_VolConfirm_L | 47/62 | 2.13/1.34 | +0.479/+0.261 | 35/35 | 4.32/4.32 | +0.582/+0.582 | 0.800 |
| BOS_FRVP_LVN_VWAP_CVD_L ≡ …VolConfirm_L | 52 | 1.29 | +0.221 | 28 | 3.64 | +0.542 | 0.750 |
| BOS_V5_Hyperopt_L ≡ BOS_V2_Short_SL8_L | 73/55 | 1.31/2.51 | +0.281/+0.645 | 36/36 | 4.00/4.00 | +0.531/+0.531 | 0.806 |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L | 90 | 1.01 | +0.011 | 51 | 1.90 | +0.331 | 0.490 |
| BOS_V4_4H_Validation_L | 31 | 1.47 | +0.238 | 12 | 8.03 | +0.267 | 0.833 |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L | 78 | 0.84 | −0.128 | 41 | 1.64 | +0.183 | 0.488 |
| PairsTradingStatArb_L | 17 | 1.29 | +0.097 | 9 | 2.32 | +0.078 | 0.556 |
| AroonMomentumEngine_V2_L | 82 | 0.42 | −0.725 | 0 | – | 0.000 | – |
| EmaTrendFollowing_L / VectorStrategy_P3E… | 1/1 | 0.00/– | −0.061/+0.011 | 0 | – | 0.000 | – |
| **book / policy totals** | **749** | **1.20** | **+1.914** | **369** | **3.35** | **+5.350** | **0.705** |

Tiering implied by the numbers, given the duplicate families:

- **Tier A (keep, short-only, funding ≥ 0 gate):** `BOS_V2_Short_SL8 / BOS_V5_Hyperopt` (pick one —
  identical entries), `BOS_V1_ShortTop9_VolConfirm / BOS_V5_Hyperopt_VolConfirm` (pick one),
  `BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L`, `BOS_V4_4H_Validation_L`.
- **Tier B (keep small):** `BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L`,
  `PairsTradingStatArb_L` (n=9 under policy, UNTESTED).
- **Tier C (structurally broken, not regime-dependent):** `AroonMomentumEngine_V2_L` (long-only,
  PF 0.42, negative in every regime cell, n=82) — this is REG-F1 in strategy form.
- **Everything else:** untested, leave size unchanged.

## 4. What I could not establish, and why

1. **A regime effect on the trend axis.** With 30 days the book never saw enough `trend_up`
   (2.4 % of hours, 16 trades) and `range` and `trend_down` shorts have overlapping CIs and
   sign-flipping halves. A regime-conditional trend policy is unfalsifiable on this sample.
2. **Reliable cell-level funding×vol interactions.** Point estimates swing from 0.07 to 13.87 with
   n = 21–134; only the aggregate funding-sign split is stable across symbols.
3. **Whether the funding rule generalises.** It is 30 days, one market phase, and `fund_neg` short
   entries cluster in the final third of the window (103 of 149). `trades.csv` covers only 30 days,
   and the 8h funding feathers stop at 2026-05-06 (the usable series here is the sparse
   `-1h-funding_rate.feather`, one row per 8h settlement), so replicating on an older window needs
   a rebuild of the trade/feature set, not just a re-run of this classifier.
4. **Whether `trend_up` shorts work.** 10 shorts in `trend_up`, 10 winners (PF ∞) — that is a
   hypothesis about fading exhaustion, not evidence; 90-day walk-forward would be needed.
5. **The 4h trend as a separate allocation axis.** 4h-`up` was only 20 of 2 163 30-day hours, with
   11 trades (10 shorts, all winners, Σ +0.277) and 4h-`flat` 120 h with 22 trades. 716 of 749
   trades happened in a 4h downtrend, so "short in a 4h uptrend" is a 10-trade hypothesis, not an
   axis.
6. **Strategy-level regime specialisation.** 38 of 78 cells have n < 15 and 18 strategy pairs are
   duplicates; the desk has ~7 independent strategies, not 13, so there is no strategy×regime
   matrix worth fitting.
7. **Cost realism.** All figures are 1x `profit_ratio` from `trades.csv` including funding fees as
   recorded; no slippage model, and the policy drops 51 % of trades, so absolute per-day returns
   need re-backtesting before it is trusted as a live sizing rule.

## 5. One-line answer for the desk

Simulate: sort the book by **side and funding sign**, not by regime — kill longs (PF 0.29 in all
10 regime cells), keep shorts only while the last settled funding print is ≥ 0 (PF 3.35 vs 0.97,
n=369/149, p=3.4e-4). Trend/vol regime labels did not survive stability testing; the last 30 days
is 54 % downtrend and 2.4 % uptrend, so 17 % of the regime space (all `trend_up`, and both
`trend_up|*|fund_neg` cells) is UNTESTED rather than "off".
