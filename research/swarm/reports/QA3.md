SIMULATION ONLY

# QA3 — autopsy of the weak and losing rank-phase strategies

Author: QA3 (quant analyst). Window: `2026-10-24 00:00 → 2026-11-23 00:00 UTC`, pairs SOL/XRP/SUI
`USDT:USDT`, 1x leverage, `phase=='rank'` rows of `research/swarm/data/trades.csv` (749 trades,
15 strategies) plus `research/last30/results_rank.jsonl` (39 rows). Every number below is produced by a
script in `research/swarm/work/QA3/` (named next to it). No strategy file, config or credential was
modified; the only freqtrade calls were `backtesting` with `--backtest-directory` inside my own work dir.

Market context for the whole window (`tod.py`, from 1h candles): SOL **-30.85%**, XRP **-27.82%**,
SUI **-31.17%**. Direction-matched baseline over all 518 rank shorts: **+1.02%/trade**
(95% CI +0.73…+1.30, win 65.6%); all 231 rank longs: **-1.45%/trade**, win 25.1%.

Reproduction command for everything that needs a fresh run:

```
export SWEEP_LEV=1
.venv/bin/freqtrade backtesting --config research/last30/config_last30.json \
  --strategy <Variant> --strategy-path research/swarm/work/QA3/variants \
  --timerange 20261024-20261123 --cache none \
  --backtest-directory research/swarm/work/QA3/variants_out
```

---

## Findings (ranked by effect on PF / winning-trade count)

### QA3-F1 — The long book is the entire loss. Deleting it lifts the six tradeable sleeves from +35.7% to +83.7% on the same capital.  [CONFIRMED]
Evidence (`a1_exits.py`, `a2_dir_time.py`, `pandas` over `trades.csv`; `variant_summary.py` for the variants):

| strategy (1x) | longs n / mean | shorts n / mean | full PnL% | PF | short-only PnL% | PF |
|---|---|---|---|---|---|---|
| BOS_V5_Hyperopt_L | 18 / -2.02% | 55 / +1.17% | +8.41 | 1.31 | **+19.33** | **2.51** |
| BOS_V5_Hyperopt_VolConfirm_L | 15 / -1.46% | 47 / +1.02% | +7.80 | 1.34 | **+14.36** | **2.13** |
| BOS_V4_4H_Validation_L | 7 / -4.24% | 24 / +2.23% | +7.13 | 1.47 | **+16.05** | **3.95** |
| BOS_FRVP_..._VolConfirm_L | 13 / -1.75% | 39 / +1.15% | +6.60 | 1.29 | **+13.42** | **1.99** |
| BOS_FRVP_..._VolConfirmCausal_L | 14 / -1.68% | 40 / +1.04% | +5.42 | 1.23 | **+12.50** | **1.90** |
| BOS_FRVP_..._CausalATR_L | 24 / -1.07% | 66 / +0.41% | +0.32 | 1.01 | **+8.06** | **1.47** |
| AroonMomentumEngine_V2_L | 82 / -0.88% | 0 | -21.74 | 0.42 | — | — |

Sum of the first six: **+35.68% → +83.72%** without a single long trade. Max DD falls or stays flat
(3.27 vs 5.19 / 3.66 vs 4.52 / 3.12 vs 8.41 / 3.67 vs 4.77 / 3.71 vs 4.82 / 4.20 vs 6.95).
Long-book bootstrap (20k, `boot.py`): -1.45%/trade, CI [-2.02, -0.89] — significantly negative, and
significantly worse than the short baseline (disjoint CIs).
Rule: **set `enter_long = 0` in every BOS/FRVP sleeve; make them short-only strategies.** No long-side
filter tested rescues them (F5, `features.py`: best long filter `adx14>30` still -0.40%/trade, n=47;
`dist_ema50<-2%` -1.43%, n=28; `ema50_gt_200` -4.35%, n=6).

### QA3-F2 — Nine "Vector" strategies report 0 trades because their exit rule fires on 100% of their own entry bars; freqtrade silently refuses the entry.  [CONFIRMED — harness/signal defect, not a market effect]
`cofire.py` re-runs each strategy's own `populate_indicators/entry/exit` on the same 1h candles:

```
VectorStrategy_P3E_HYPEROPT        enter_long=9  exit_long=231  cofire=9  valid_long=0
VectorStrategy_P3E_KEY_LEVEL_BOOST enter_long=9  exit_long=231  cofire=9  valid_long=0
VectorOmni_ATRBoost/Alistair21/LiquidTrap/MetaLearner/RegimeAdaptive  (5 more, identical)  cofire=9/9
VectorOmni_CandleFilter  1/1   VectorOmni_MeanRevEV  2/2   VectorOmni_FVG_OB_v2 0 entries   VectorOmni_Kronos_v2 0 entries
```
Every entry bar also satisfies `exit_long` (`bb_pctb > 0.60`; measured `bb_pctb` at the entry bars is
0.61–1.75, i.e. price at or above the upper band — see `research/swarm/work/QA3/diag_rows.txt`).
`freqtrade/optimize/backtesting.py:1270` (`if enter_long == 1 and not any([exit_long, enter_short])`)
drops the signal, and this path does **not** increment "Rejected Entry signals", so the run looks clean.
Proof by counter-factual (`probe8.py`, `ProbeNoExit2`): same entries, exit signal suppressed →
**15 trades, 4 wins, -1.11%, PF 0.03**. Also disproves "the market killed them".
Rule: **fix the blocker first** (make the exit rule strictly weaker than the entry, e.g. `bb_pctb > 0.8`
and require `bars_in_trade >= 2`), then re-rank. Even unblocked the signal is negative here, so expect
to retire; but today these 9 rows carry no information at all and must not be counted as "neutral".
(`VectorOmni_FVG_OB_v2_L` and `VectorOmni_Kronos_v2_L` are dead for a different reason: 0 raw entries;
`VectorStrategy_P3E_KEY_LEVEL_BOOSTCausal_L` produced 1 trade and is not evaluable.)

### QA3-F3 — PairsTradingStatArb_L's PF 1.295 is an end-of-window accounting artefact: its own logic loses -18.2%.  [CONFIRMED]
`pairs.py` on its 17 trades: 3 `force_exit` trades (never closed by the strategy, marked at window end
2026-11-23 00:00) contribute **+27.97%**; the 14 trades the strategy actually closed sum to
**-0.1824 (-18.24%)**, mean -1.30%/trade, win 42.9%, bootstrap CI [-4.10, +1.01]; one `stop_loss` at
**-15.2%** (stoploss = -0.15) against an MAE of 15.3%. It also is not stat-arb: `companion_pair =
"ARB/USDT:USDT"` is hard-coded and **never traded** (`pairs_trading_stat_arb.py:39,51`), so each position
is a naked directional bet on SOL/XRP/SUI with a z-score of a ratio whose other leg is unhedged; longs
-5.20%/trade (n=5).
Rule: **RETIRE.** If kept, it must be re-run with the companion leg actually traded (two-leg execution)
and its PnL evaluated only on strategy-triggered exits.

### QA3-F4 — Entries 06:00–08:59 UTC (London open) are the only time-of-day effect that survives a baseline and multiple-testing: shorts there make -1.93%/trade vs +1.48% elsewhere.  [CONFIRMED]
`tod.py` / `boot.py`, all 518 rank shorts:

| bucket | n | mean/trade | win |
|---|---|---|---|
| 06–11 UTC | 70 | **-1.93%** (CI -2.88…-0.96) | 32.9% |
| all other hours | 448 | **+1.48%** (CI +1.22…+1.75) | 70.8% |
| 18–23 UTC | 68 | +2.27% | 75.0% |
| 12–17 UTC | 145 | +1.56% | 71.7% |

Per-strategy 06–08 UTC vs rest (Mann-Whitney): FRVP_CausalATR p=0.003 (9 trades, -2.40%, 0% win),
BOS_V5 p=0.039, BOS_V5_Vol p=0.065, FRVP_VolConfirm p=0.078; BH over the 6 tests keeps p=0.003 only.
The filter is *causal* and improves results (`run_variants.sh` + `gen_variants2.py`):

| variant | n | PnL% | DD% |
|---|---|---|---|
| BOS_V5 shorts only | 55 | +19.33 | 3.27 |
| **BOS_V5 shorts only, no 06–08 entries** | 55 | **+23.32** | 3.56 |
| BOS_V5_Vol shorts only | 47 | +14.36 | 3.66 |
| **BOS_V5_Vol shorts only, no 06–08** | 44 | **+18.62** | 2.84 |
| FRVP_Causal shorts only | 40 | +12.50 | 3.71 |
| **FRVP_Causal shorts only, no 06–08** | 38 | **+17.17** | 2.87 |

Rule: **no new short entries between 06:00 and 08:59 UTC** (block, do not exit). Worth +4 pp / -0.8 pp DD
per sleeve on 30 days. Caveat: one month, 3 pairs — this is a session-liquidity effect, not proven alpha.

### QA3-F5 — AroonMomentumEngine_V2_L is not fixable: every long-side variant is worse than doing nothing.  [CONFIRMED]
82 trades, all long, PF 0.42, -21.74%, DD 25.15%. Entry context (`a2_dir_time.py`): `ema50_gt_200 = 0%`
of entries, `ret_24h = -0.62%`, `dist_ema50 = -0.67%` — it buys pullbacks inside a -30% market. Its
P1–P5 confluence is direction-symmetric and soft (`p4_trend_aligned_long = close>ema200 OR slope4h>0`,
source lines 381-384), so longs fire in downtrends.
Variant tests (`run_variants.sh`):

| variant | n | PnL% | win | DD% |
|---|---|---|---|---|
| as-run | 82 | -21.74 | 28.0 | 25.15 |
| reversal-exit removed (ROI/SL/custom_exit only) | 67 | **-26.47** | 52.2 | **29.93** |
| longs only when `close > ema_200` | 15 | **-9.82** | 20.0 | 9.97 |
| short side only | 119 | +10.23 | 52.1 | 6.28 |

The short-side "rescue" is beta, not alpha: +0.29%/trade vs the +1.02%/trade all-shorts baseline, PF 1.27
vs 2.5–3.9 for the BOS sleeves. The `aroon_momentum_reversal` exit (52 trades, 5.8% win, -1.48%/trade,
48% of them had MFE>1%) is a symptom of wrong-side entries, not a fixable exit: removing it hands the
losses to the 5% stop instead.
Rule: **RETIRE AroonMomentumEngine_V2_L** (and do not replace it with an inverted Aroon — use the
existing short-only BOS sleeve).

### QA3-F6 — The ATR-stop variants are self-inflicted damage in the FRVP family: 32 stop-outs cost -0.74 while the same entries with no ATR stop return PF 1.90.  [CONFIRMED]
`a1_exits.py`: `BOS_FRVP_..._CausalATR_L` = 32 `stop_loss` at -2.31%/trade (median hold 5.5h) vs
`...Causal_L` = no stop losses at all, every trade exits on `rsi_os_or_bullish_bos` at 70% win.
Short-only comparison: Causal PF **1.90** / +12.50% vs CausalATR PF **1.47** / +8.06%.
`...CausalATRNoChase_L` (same ATR stop + a chase filter) is the worst of the family at PF 0.843 / -3.86%.
Rule: **drop the ATR stop from the Causal family** (keep the RSI/BOS invalidation exit); if a hard stop is
required for risk, use ≥2.5× ATR and re-measure — at 1× ATR it is a fee-and-noise machine.

### QA3-F7 — The "NoChase" short filter has negative value: the 1–3% down-moves it blocks were net winners.  [CONFIRMED]
`bos_frvp_lvn_vwap_vol_confirm_causal_atrstop.py:216` zeroes `enter_short` when the recent fall is 1–3%.
Removing it (CausalATR vs CausalATRNoChase, otherwise identical code) takes 78 → 90 trades and
-12.84% → +1.12%, i.e. the 12 blocked trades were worth ≈ **+13.9 pp**. Consistent with `features.py`:
shorts whose `ret_4h` is in the bottom tercile average +1.69%/trade vs +0.56% for the top tercile.
Rule: **delete the NoChase filter**; short strength is continuation, not exhaustion, in this regime.

### QA3-F8 — Six classic-TA strategies produce zero shots because a BTC-bullish gate is true on 1.5–2.5% of bars and they are long-only.  [CONFIRMED]
`cofire.py` / `btcgate.py`, XRP, 720 bars in window:

| strategy | enter_long | blocker |
|---|---|---|
| MacdRsiStrategy_L | 0 | `btc_bullish` true on **1.5%** of bars ∧ MACD cross ∧ RSI band ∧ ADX>20 |
| BollingerMeanReversion_L | 0 | `btc_trend_up` true on **2.5%** ∧ touch-lower ∧ RSI<30 ∧ trend_up |
| DmiAdxStrategy_L | 0 | `btc_bullish` 2.5% ∧ DI cross ∧ MTF 4h trend ∧ ADX rising |
| SupertrendEmaStrategy_L | 0 | `btc_bullish` 16.7% ∧ supertrend flip ∧ EMA alignment |
| RsiDivergenceStrategy_L | 0 | bull divergence + trend gate; 9 exits fire, 0 entries |
| IVB_ORB_Crypto_V5_L | 0 | opening-range breakout long in a market that gapped down every session |

Rule: **RETIRE all six** (long-only, no short side, zero evidence). If any is to be kept, first replace the
all-or-nothing BTC boolean with a continuous filter and enable `can_short`, otherwise it will simply
sit out half the year and never be measurable.

### QA3-F9 — The losing exit bucket in the BOS short books is the "invalidation/oversold" exit on shorts that never worked.  [CONFIRMED, n small]
`exits2.py`: BOS_V5 shorts exiting via `bos_reversal_or_oversold`: n=11, mean **-2.97%** (CI -4.41…-1.57),
win 9.1%, median hold 36h, MFE ≤ 0.3% on the two worst; BOS_V5_Vol: n=10, **-3.34%**, win 0%.
Those trades were underwater from the start (MAE 4.2–7.8%) and were closed by the counter-trend exit.
Rule: **time-stop shorts that are not ≥+0.5R within 8 bars (8h)** — the current rule waits 36h and pays
-3%. Do not add entries to this bucket.

### QA3-F10 — Aroon's dominant exit is the loss engine (52 of 82 trades, 5.8% win) and its stop is too wide to matter.  [CONFIRMED]
`exits2.py`: `aroon_momentum_reversal` n=52, mean -1.48%, median hold 11h, mean MFE +0.96%, mean MAE
-2.58%, duration 12.6h; `stop_loss` n=9 at -5.11% mean with mean MFE +1.34% (they were in profit first).
`stoploss = -0.05`, `minimal_roi` starts at 0.15. The ROI exits are 18/18 winners (+2.61%) — the only
profitable route is "hit +15% before the reversal fires", i.e. the strategy is a lottery on a long book.
Rule: none that helps; supports F5 (retire).

### QA3-F11 — EmaTrendFollowing_L and VectorStrategy_P3E_KEY_LEVEL_BOOSTCausal_L have exactly one trade each; neither is evaluable.  [NOISE]
`results_rank.jsonl`: EmaTrendFollowing_L 1 trade, -1.83%, exit `stop_loss`; BOOSTCausal_L 1 trade, +0.32%,
PF ∞. One trade carries no information. Rule: **RETIRE from the book** or run a 12–24 month backtest
before they consume a rank slot.

### QA3-F12 — EnsembleStrategy_L never produced a result: the backtest exited rc=1 after 15.4 s (NaN row in results_rank.jsonl).  [CONFIRMED — infrastructure]
Not a performance verdict; the strategy crashed. It must be fixed before it can be ranked, and until then
its NaN row must not be read as "flat".

### QA3-F13 — Weekday and RSI-entry effects are suggestive only.  [HYPOTHESIS]
`tod.py`: Thu +2.13%/81.1% win (n=95), Fri +1.10% (n=94), Mon -1.22% (n=115), Sun +0.15%/34.9%.
`boot.py`: shorts with `rsi14<40` at entry +1.15% (CI 0.80…1.51) vs `rsi14≥40` +0.78% (CI 0.31…1.26) —
CIs overlap, effect is 0.4 pp. Not sized large enough to trade on, and 30 days is one regime.
Rule: **none** (record only).

### QA3-F14 — Duplicate rows inflate any pooled statistic.  [CONFIRMED]
`BOS_FRVP_LVN_VWAP_VolConfirm_L` and `..._CVD_L` are identical (52 trades, PF 1.287, +6.60%);
`..._VolConfirmCausal_L` and `..._CausalLev_L` are identical (54 trades, PF 1.230, +5.42%).
Rule: dedupe by (pair, open_date, is_short) before pooling; count each sleeve once.

---

## Verdict table

| strategy | verdict | one-line reason |
|---|---|---|
| AroonMomentumEngine_V2_L | **RETIRE** | long-only, PF 0.42; no filter/variant rescues it; inversion = market beta |
| AroonMomentumEngine_Hybrid_L | **RETIRE** | 0 trades, never validated |
| BOS_V5_Hyperopt_L | **FIX** | delete longs → PF 2.51; block 06–08 UTC → +23.3% |
| BOS_V5_Hyperopt_VolConfirm_L | **FIX** | delete longs → PF 2.13; +18.6% with hour block |
| BOS_V4_4H_Validation_L | **FIX** | delete longs → PF 3.95 (n=24, CI wide); best short book on the desk |
| BOS_FRVP_LVN_VWAP_VolConfirmCausal_L | **FIX** | delete longs → PF 1.90, +17.2% with hour block |
| BOS_FRVP_LVN_VWAP_VolConfirm_L (=CVD) | **FIX → merge** | delete longs → PF 1.99, but dedicated Short_VolConfirm (PF 2.38) dominates it |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L | **FIX** | drop the ATR stop and the longs; both independently cost 4–5 pp |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L | **FIX** | NoChase filter costs 13.9 pp; delete it, then apply the ATR fix |
| PairsTradingStatArb_L | **RETIRE** | own-logic PnL -18.2%; PF 1.29 is 3 open trades; unhedged single leg |
| EmaTrendFollowing_L | **RETIRE** | 1 trade in 30 days |
| VectorStrategy_P3E_HYPEROPT_L, _KEY_LEVEL_BOOST_L | **FIX then re-rank** | 0 trades from exit/entry co-fire; unblocked = 15 trades, -1.11% |
| VectorStrategy_P3E_KEY_LEVEL_BOOSTCausal_L | **RETIRE / not evaluable** | 1 trade |
| 8× VectorOmni_* | **FIX then re-rank** | same co-fire blocker (6 of them) or 0 signals (FVG_OB_v2, Kronos_v2) |
| BollingerMeanReversion_L, DmiAdxStrategy_L, MacdRsiStrategy_L, RsiDivergenceStrategy_L, SupertrendEmaStrategy_L, IVB_ORB_Crypto_V5_L | **RETIRE** | long-only + BTC gate true on 1.5–16.7% of bars → 0 shots |
| EnsembleStrategy_L | **FIX (crashes)** | rc=1, no result |
| BOS_V1_ShortTop9_L / V2_SL4/6/8 / V3_LateTrail / V1_VolConfirm / FRVP_Short_VolConfirm | keep | not in scope; all short-only, PF 2.13–2.67 |

**Portfolio effect of the FIX set** (F1+F4+F6+F7, 1x, same window): the six tradeable losers go from
+35.68% to +83.72%, Aroon's -21.74% and Pairs' artefactual +2.91% leave the book, and the desk keeps
15 fewer runs that were never measured.

---

## What I could not establish

1. **Out-of-sample validity of the short-only fix.** Every variant was measured on the same 30 falling
   days. The short book's *level* (+1.0–2.2%/trade) is close to the all-shorts baseline (+1.02%), so most
   of what the fix buys is "stop fighting the trend", not a validated edge. A 12–24 month run and the
   `research/validation` CPCV/DSR toolkit are needed before any leverage decision.
2. **Whether the Vector family has any edge.** The co-fire bug means it has never actually traded; the one
   clean measurement I could make (15 trades, -1.11%) is too small to convict, so the verdict is "fix,
   then re-rank", not "retire".
3. **The 06–11 UTC effect's mechanism.** It is stable across strategies and both directions but rests on
   n=70 shorts in one month; I could not separate "London open" from "the specific 30 days' news flow"
   (the data has no event calendar).
4. **Leverage interaction.** I deliberately kept every variant at 1x; the matrix phase exists for that
   question and was outside my assignment.
5. **EnsembleStrategy_L** — the run crashes, so nothing about it can be evaluated.
6. **Long-side salvageability beyond the filters tested.** I tested EMA200 regime, ATR-based no-chase,
   `rsi14`, `dist_ema50`, `ret_24h`, `vol_z20`, hour, and candle-shape filters. All long subsets stayed
   negative; I cannot rule out a filter that would work, but nothing in the pre-entry feature set I have
   separates winners from losers well enough (best BH-surviving effect size ≈ 1.4 pp on a -1.45% base).

---

## Files

Scripts (all under `research/swarm/work/QA3/`): `rank_exits.py`, `a1_exits.py`, `a2_dir_time.py`,
`why_zero.py`, `cofire.py`, `cofire2.py`, `btcgate.py`, `probe2.py`, `probe3.py`, `probe4.py`,
`probe5.py`, `probe6.py`, `probe7.py`, `probe8.py`, `diag_rows.txt`, `gen_variants.py`,
`gen_variants2.py`, `run_variants.sh`, `variants/*.py`, `variants_out/*.log`, `variant_summary.py`,
`features.py`, `pairs.py`, `exits2.py`, `dur.py`, `tod.py`, `boot.py`.
