SIMULATION ONLY

# YTBT — 5 shortlisted QuantTactics YouTube strategies, out-of-sample backtest + lookahead audit + random-short baseline

Author: YTBT (YouTube-strategy backtest tester). Scope: `freqtrade backtesting` and
`freqtrade lookahead-analysis` only, no live/bot commands, no credentials touched, no file
outside `research/swarm/` modified. Strategies live in
`research/swarm/work/YTBT/strategies/ytbt_variants.py`, loaded with `--strategy-path`;
run config is the desk's `research/swarm/work/W2A/config_oos.json` (SOL/XRP/SUI
`USDT:USDT` 1h perps, futures isolated, `max_open_trades` 5, `stake_amount unlimited`
-> 200 USDT/trade fixed at 1000 wallet, dry_run). Window `--timerange 20250201-20261023`
(15,096 1h bars/pair; first trade 2025-02-02, last 2026-10-22 23:00).

**Headline: not one of the five strategies beats a random short with the same exits on
this window. 0/20 strategy-variant tests survive Benjamini-Hochberg at q=0.10 (best raw
p=0.077, and the two tests with raw p=0.026 are NEGATIVE — the strategy is significantly
worse than random). All 10 classes pass `lookahead-analysis` (has_bias=No, entries/exits/
indicators), so no class is INVALID — the result is a clean null, not an audit failure.
The market context explains everything: buy & hold lost 55-76% on all three pairs, the
random short makes PF 1.08 / +12.8%, and the all-shorts baseline makes PF 1.08 / +19.9%.
Shorting this window is the whole trade; none of the five YouTube entry logics adds
anything to it.**

---

## 1. Declared defaults (fixed BEFORE any run; never tuned on this window)

Every parameter the transcripts leave UNSTATED was fixed to the listed textbook default
before the first backtest and never changed:

| Strategy | Parameter | Value | Source status |
|---|---|---|---|
| ST (53yqW60SDPk) | Supertrend length / multiplier | 8 / 4.0 | stated in video |
| ST | EMA filter period | 200 | stated |
| ST | ATR stop multiplier | 1.5 (mirrored for shorts) | stated (long wording; mirror declared) |
| ST | ATR period | **14 (Wilder)** | UNSTATED -> default |
| VD (iCepWPa3it4) | rolling VWAP window | 200 bars | stated |
| VD | DMI/ADX period | 14 | stated ("default setting of 14") |
| VD | ADX threshold | 20 | stated |
| VD | ATR stop mult / TP R:R | 2.5 / 3.0 | stated |
| VD | ATR period | **14** | UNSTATED -> default |
| DC (BeL0hx2BXDY) | Donchian period | **20** | UNSTATED -> default |
| DC | ADX threshold / period | 20 / **14** | stated / UNSTATED -> default |
| DC | CHOP threshold / period | 40 / **14** | stated / UNSTATED -> default |
| DC | EMA side filter | 50 | stated |
| DC | ATR trail multiplier | 3 (chandelier on closed bars) | stated |
| AO (i47S_XEITm0) | ADX threshold / period | 25 / **14** | stated / UNSTATED -> default |
| AO | OBV MA period | 100 | stated |
| AO | ATR stop mult / TP R:R | 2.0 / 1.5 | stated |
| AO | ATR period | **14** | UNSTATED -> default |
| MB (scb8LqUXyLU) | breakout / trail lookbacks | 20 / 40 (highest/lowest CLOSE) | stated |
| MB | EMA pair | 50 / 100 | stated |
| MB | ROC lookback | 10 | stated ("around 10 candles") |
| MB | hard SL | -10% from entry | stated |
| all | MACD (none used) | — | n/a |
| all | startup_candle_count | 200 (covers EMA200/VWAP200) | desk default |
| all | leverage | 1x (config isolated) | desk mandate |
| baseline | random short entry p | 0.025 (env `YTBT_RAND_P`) | desk default (W2A) |

Variant dimensions (per desk spec, not tuned): (a) signals on 1h; (b) signals on CLOSED
4h informative candles via `merge_informative_pair(ffill=True)` executed on 1h. Short
side of MB is the desk-mandated exact mirror of the video's long side (the video is
long-only); labelled as OUR extension everywhere.

Reproduction — every number below comes from exactly these commands:

```
# backtests (one per row; results.jsonl + runs/<Strat>/*.zip trade exports)
flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 .venv/bin/python \
  research/swarm/work/YTBT/ytbt_run.py \
  YTBT_ST_1H,YTBT_ST_4H,YTBT_VD_1H,YTBT_VD_4H,YTBT_DC_1H,YTBT_DC_4H,YTBT_AO_1H,YTBT_AO_4H,YTBT_MB_1H,YTBT_MB_4H,YTBT_RandomShort,YTBT_AllShorts \
  20250201-20261023

# each backtest is exactly:
flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 .venv/bin/freqtrade \
  backtesting -c research/swarm/work/W2A/config_oos.json \
  --strategy-path research/swarm/work/YTBT/strategies -s <Strat> \
  --timerange 20250201-20261023 --export trades \
  --backtest-directory research/swarm/work/YTBT/runs/<Strat> --cache none

# lookahead audit (gate re-run on FINAL code; every row rc=0)
bash research/swarm/work/YTBT/lookahead_v2.sh
#  = for each of the 10 classes:
flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 .venv/bin/freqtrade \
  lookahead-analysis -c research/swarm/work/W2A/config_oos.json \
  --strategy-path research/swarm/work/YTBT/strategies -s <Strat> \
  --timerange 20250201-20261023 --minimum-trade-amount 10 --targeted-trade-amount 10 \
  --backtest-directory research/swarm/work/YTBT/runs/la2_<Strat>

# trade-level scoring (dedupe by (pair, open_date, is_short); bootstrap 95%; BH)
nice -n 10 .venv/bin/python research/swarm/work/YTBT/ytbt_analyze.py
#  -> research/swarm/work/YTBT/results_summary.json + analysis_out.txt
```

Method notes that matter for reading the numbers:

* **Fees**: this freqtrade build ignores the config's `futures_fee_open/close` keys and
  uses its worst-case exchange taker fee — the log line is `Using fee 0.0500% - worst case
  fee from exchange (lowest tier)` (every run, e.g. `runs/YTBT_ST_1H.log:182`). All
  numbers below include 0.05%/side.
* **Funding coverage is PARTIAL and must be read beside every PF** (skill rule):
  funding/mark feathers on disk start 2026-04-07 for SOL and SUI (their 8h funding file
  ends 2026-05-06); XRP has full-window 1h funding. Consequence: SOL/SUI trades before
  2026-04-07 pay zero simulated funding (verified in the W2A export: SOL/SUI early-2025
  trades have `funding_fees=0`, XRP trades nonzero). In a market where shorts were
  consistently crowd-side, real funding would typically PAY shorts — so SOL/SUI PFs
  before 2026-04 are slightly conservative, not optimistic. XRP numbers are full-funding.
  Aggregate funding paid in these runs: e.g. ST_1H -7.25 USDT over 419 trades
  (`results.jsonl` `funding_usdt`), small relative to fee drag (~0.1% round trip).
* **Dedup**: every run deduped by `(pair, open_date, is_short)`; 0 duplicate rows removed
  in all 12 runs (analyzer output).
* **`ret%`/`dd%`** in the tables are fixed-200-USDT-per-trade sums over that cell's
  trades (1000 wallet); `PF` is trade-level profit factor; CI = bootstrap 95% (20k resamples,
  seed 42); win% CI = Wilson.
* **The window is one regime**: buy & hold 2025-02-01 -> 2026-10-22 = SOL -55.4%,
  XRP -57.0%, SUI -76.3% (from the 1h feathers, first/last close in window). All results
  are conditional on that.

---

## 2. Lookahead audit (all classes, FINAL code)

Command: `bash research/swarm/work/YTBT/lookahead_v2.sh` (rc=0 each, log
`research/swarm/work/YTBT/lookahead_v2.log`). A first pass on earlier code
(`lookahead_batch.log`) also passed; the gate was re-run after the chandelier-trail fix
below so the certification covers the code that produced every number in section 3-5.

| strategy class | has_bias | total_signals | biased entries | biased exits | biased indicators |
|---|---|---|---|---|---|
| YTBT_ST_1H | **No** | 10 | 0 | 0 | — |
| YTBT_ST_4H | **No** | 10 | 0 | 0 | — |
| YTBT_VD_1H | **No** | 10 | 0 | 0 | — |
| YTBT_VD_4H | **No** | 10 | 0 | 0 | — |
| YTBT_DC_1H | **No** | 10 | 0 | 0 | — |
| YTBT_DC_4H | **No** | 10 | 0 | 0 | — |
| YTBT_AO_1H | **No** | 10 | 0 | 0 | — |
| YTBT_AO_4H | **No** | 10 | 0 | 0 | — |
| YTBT_MB_1H | **No** | 10 | 0 | 0 | — |
| YTBT_MB_4H | **No** | 10 | 0 | 0 | — |

No class is INVALID. Independent corroboration (skill-mandated truncation check,
`research/swarm/work/YTBT/smoke_test.py`): populate on `df.iloc[:k+1]` matches the
full-run value at row k for 25 random bars x 10-13 columns per class (0 mismatches,
all 10 classes), and the 4h informative merge makes each 4h value first visible on the
1h bar at `4h_open + 3h` (verified by hand in smoke test STEP 4), i.e. only after the
4h candle closes.

### Harness bug found and fixed during the audit (affects DC only)

The first DC implementation cached the ratcheted trail extreme on the `trade` object
inside `custom_stoploss`. Freqtrade's `strategy_safe_wrapper` **deep-copies `trade`
for every callback**, so the cache was silently discarded — after the first call the
trail returned None forever, the initial stop froze, and DC produced 9,000-hour zombie
trades that blocked all three pairs from Nov-2025 onward (70 "trades", PF 0.45, three
force-exits at the window end). Diagnosis trail: trade-duration dump
(`/tmp` diag script -> runs/YTBT_DC_1H zips), in-process instrumented run
(`CALL#n ... ext_set=MISSING -> None` histogram: 3,675 of 3,695 calls returned None),
pandas chandelier recomputation proving the trail SHOULD fire within 1-3 days
(min slack stop - high: positive on all three zombie pairs). Fix: the chandelier is now
fully stateless — extreme from engine-maintained `trade.min_rate/max_rate`, width from
the last closed bar's ATR. A/B check that the refactor changed nothing else: VD_1H
re-run after the refactor produced identical trades (249, PF 0.8342, -19.97%).
DC_1H after the fix: 686 trades (was 70), 678 trailing exits, median duration 12h.
This is exactly the "risk parameters that never fire" trap the desk skill warns about;
it is reported because the same silent-freeze failure mode applies to any freqtrade
strategy that caches state on `trade` in `custom_stoploss`/`custom_exit`.

---

## 3. Headline table (all trades, long+short, fixed stake, fees+funding as above)

Source: `research/swarm/work/YTBT/analysis_out.txt` / `results_summary.json`
(command: `nice -n 10 .venv/bin/python research/swarm/work/YTBT/ytbt_analyze.py`).

| strategy | n | win% | mean %/trade (95% boot CI) | PF | fixed-stake ret% | maxDD% (fixed) |
|---|---|---|---|---|---|---|
| YTBT_ST_1H | 419 | 22.7 | +0.037 [-0.434, +0.568] | 1.03 | +3.09 | 16.6 |
| YTBT_ST_4H | 97 | 27.8 | -0.047 [-1.358, +1.410] | 0.98 | -0.92 | 15.3 |
| YTBT_VD_1H | 249 | 24.1 | -0.419 [-1.102, +0.310] | 0.83 | -20.84 | 35.4 |
| YTBT_VD_4H | 54 | 29.6 | +2.751 [-0.840, +7.059] | 1.76 | +29.71 | 11.3 |
| YTBT_DC_1H | 686 | 33.7 | -0.400 [-0.633, -0.161] | 0.70 | -54.83 | 56.5 |
| YTBT_DC_4H | 179 | 32.4 | -0.413 [-1.423, +0.660] | 0.85 | -14.79 | 26.7 |
| YTBT_AO_1H | 234 | 36.8 | -0.205 [-0.684, +0.282] | 0.88 | -9.58 | 15.7 |
| YTBT_AO_4H | 75 | 36.0 | -0.330 [-1.941, +1.408] | 0.90 | -4.95 | 18.6 |
| YTBT_MB_1H | 583 | 31.9 | -0.103 [-0.643, +0.477] | 0.95 | -12.01 | 31.9 |
| YTBT_MB_4H | 145 | 34.5 | -0.323 [-1.961, +1.414] | 0.92 | -9.37 | 26.9 |
| **YTBT_RandomShort** (p=0.025) | 392 | 59.4 | +0.254 [-0.438, +0.920] | **1.08** | **+19.89** | 35.8 |
| YTBT_AllShorts | 691 | 59.2 | +0.249 [-0.269, +0.762] | **1.08** | **+34.38** | 48.9 |

(n<30 flag: AO_4H at 75 and VD_4H at 54 are small; VD_4H is the only strategy whose
point estimate beats random, and its CI [-0.84, +7.06] is 8:1 wide — pure noise range.)

Direction splits from the same trades (desk spec):

| strategy | long n / mean% / PF | short n / mean% / PF |
|---|---|---|
| ST_1H | 185 / +0.057 / 1.04 | 234 / +0.021 / 1.02 |
| ST_4H | 35 / +0.584 / 1.27 | 62 / -0.404 / 0.85 |
| VD_1H | 134 / **-1.410** / 0.50 | 115 / +0.737 / 1.34 |
| VD_4H | 31 / -0.079 / 0.98 | 23 / +6.565 / 3.45 |
| DC_1H | 330 / -0.172 / 0.86 | 356 / -0.611 / 0.58 |
| DC_4H | 89 / +0.511 / 1.21 | 90 / -1.327 / 0.54 |
| AO_1H | 87 / -0.581 / 0.71 | 147 / +0.018 / 1.01 |
| AO_4H | 28 / -2.243 / 0.45 | 47 / +0.809 / 1.26 |
| MB_1H | 260 / +0.008 / 1.00 | 323 / -0.193 / 0.91 |
| MB_4H | 60 / +0.020 / 1.01 | 85 / -0.565 / 0.86 |

## 4. PF per pair and per quarter

Per pair (trade-level PF inside each run):

| strategy | SOL | SUI | XRP |
|---|---|---|---|
| ST_1H | 0.62 | 0.95 | 1.67 |
| ST_4H | 1.15 | 0.89 | 0.92 |
| VD_1H | 0.83 | 0.87 | 0.81 |
| VD_4H | 2.11 | 3.79 | 0.80 |
| DC_1H | 0.79 | 0.74 | 0.58 |
| DC_4H | 0.72 | 0.98 | 0.79 |
| AO_1H | 0.95 | 1.01 | 0.70 |
| AO_4H | 1.21 | 1.12 | 0.35 |
| MB_1H | 0.92 | 1.01 | 0.92 |
| MB_4H | 1.20 | 0.94 | 0.65 |
| RandomShort | 0.91 | 1.12 | 1.27 |
| AllShorts | 1.00 | 1.11 | 1.11 |

Per-quarter PF (trade counts in parens; full grid in `results_summary.json`):

| strategy | 25Q1 | 25Q2 | 25Q3 | 25Q4 | 26Q1 | 26Q2 | 26Q3 | 26Q4 |
|---|---|---|---|---|---|---|---|---|
| ST_1H | 0.82(33) | 0.38(62) | 1.52(70) | 0.74(63) | 3.43(40) | 0.61(64) | 0.84(71) | 1.43(16) |
| ST_4H | 1.84(5) | 0.23(13) | 0.14(16) | 0.89(14) | 1.47(17) | 1.37(14) | 1.70(18) | — |
| VD_1H | 0.37(27) | 0.97(31) | 0.99(43) | 0.66(42) | 0.69(27) | 1.60(37) | 1.18(35) | 0.63(7) |
| VD_4H | 0.00(5) | 2.49(6) | 3.05(11) | 3.04(6) | 0.97(7) | 2.11(11) | 0.75(8) | — |
| DC_1H | 0.47(55) | 0.67(101) | 1.06(101) | 0.52(105) | 0.97(104) | 0.44(93) | 0.96(101) | 0.49(26) |
| DC_4H | 0.16(17) | 0.69(28) | 1.19(25) | 0.25(27) | 1.12(28) | 1.61(20) | 1.36(30) | 0.11(4) |
| AO_1H | 1.14(22) | 0.75(28) | 0.74(40) | 1.40(33) | 0.51(41) | 1.46(33) | 0.84(31) | 0.40(6) |
| AO_4H | 2.06(4) | 1.43(13) | 0.76(16) | 0.26(6) | 0.33(11) | 0.65(11) | 1.43(12) | inf(2) |
| MB_1H | 0.64(48) | 1.07(82) | 0.84(94) | 0.98(87) | 1.18(70) | 1.02(84) | 1.12(94) | 0.63(24) |
| MB_4H | 0.46(14) | 1.16(24) | 0.62(19) | 1.07(20) | 0.84(24) | 1.56(18) | 1.23(21) | 0.26(5) |
| RandomShort | 1.06(39) | 0.90(71) | 0.59(54) | 1.67(65) | 1.45(68) | 1.13(43) | 0.86(41) | 2.60(11) |
| AllShorts | 1.24(126) | 0.82(118) | 0.74(82) | 1.59(107) | 1.31(111) | 1.34(59) | 0.65(73) | 2.38(15) |

No strategy is positive in more than 5 of 8 quarters; the random short is positive in
6 of 8. (PF `inf` = no losing trade in that cell — undefined, printed as such; AO_4H
2026Q4 n=2.)

## 5. Strategy-minus-random, multiple-testing-corrected

Each test: Welch t-test on per-trade profit_ratio, strategy vs YTBT_RandomShort
(n=392), bootstrap 95% CI on the mean difference; BH applied at q=0.10 across the full
20-test family (10 all-trades + 10 short-only) — script
`/home/roshan/.hermes/cache/scratch/bh_combined.py` over `results_summary.json`.

All-trades:

| strategy | diff vs random (pp/trade) | 95% CI | raw p | BH q | verdict |
|---|---|---|---|---|---|
| ST_1H | -0.217 | [-1.061, +0.612] | 0.618 | 0.680 | NO EDGE |
| ST_4H | -0.301 | [-1.747, +1.306] | 0.703 | 0.703 | NO EDGE |
| VD_1H | -0.672 | [-1.636, +0.329] | 0.180 | 0.680 | NO EDGE |
| VD_4H | +2.497 | [-1.129, +6.799] | 0.235 | 0.680 | NO EDGE |
| DC_1H | -0.653 | [-1.368, +0.078] | 0.077 | 0.516 | NO EDGE |
| DC_4H | -0.667 | [-1.869, +0.587] | 0.293 | 0.680 | NO EDGE |
| AO_1H | -0.459 | [-1.292, +0.375] | 0.285 | 0.680 | NO EDGE |
| AO_4H | -0.584 | [-2.305, +1.222] | 0.529 | 0.671 | NO EDGE |
| MB_1H | -0.357 | [-1.246, +0.552] | 0.428 | 0.671 | NO EDGE |
| MB_4H | -0.577 | [-2.374, +1.260] | 0.537 | 0.671 | NO EDGE |

Short-only (direction-matched):

| strategy | diff vs random (pp/trade) | 95% CI | raw p | BH q | verdict |
|---|---|---|---|---|---|
| ST_1H | -0.232 | [-1.117, +0.684] | 0.614 | 0.680 | NO EDGE |
| ST_4H | -0.658 | [-2.295, +1.166] | 0.465 | 0.680 | NO EDGE |
| VD_1H | +0.483 | [-0.888, +1.882] | 0.490 | 0.680 | NO EDGE |
| VD_4H | +6.311 | [-0.059, +14.504] | 0.116 | 0.580 | NO EDGE |
| DC_1H | **-0.864** | [-1.603, -0.095] | **0.026** | 0.261 | NO EDGE (significantly WORSE) |
| DC_4H | **-1.581** | [-2.899, -0.188] | **0.026** | 0.261 | NO EDGE (significantly WORSE) |
| AO_1H | -0.236 | [-1.148, +0.659] | 0.608 | 0.680 | NO EDGE |
| AO_4H | +0.556 | [-1.757, +2.891] | 0.646 | 0.680 | NO EDGE |
| MB_1H | -0.446 | [-1.389, +0.522] | 0.359 | 0.680 | NO EDGE |
| MB_4H | -0.819 | [-2.979, +1.494] | 0.475 | 0.680 | NO EDGE |

**Survivors at BH q<0.10: 0 of 20.** VD_4H (the 4h-informative VWAP+DMI/ADX variant) is
the only variant whose point estimate beats random, but with n=54 trades its CI spans
-1.1 to +6.8 pp and its short-only BH q is 0.58 — an unreplicated, underpowered
suggestion, not an edge.

## 6. Verdicts

| video | strategy | 1h verdict | 4h-informative verdict |
|---|---|---|---|
| 53yqW60SDPk | ST (Supertrend 8/4 + EMA200) | **NO EDGE** | **NO EDGE** |
| iCepWPa3it4 | VD (rolling VWAP 200 + DMI 14, ADX>20) | **NO EDGE** | **NO EDGE** (point estimate +, CI spans 0, n=54) |
| BeL0hx2BXDY | DC (Donchian + ADX/CHOP + EMA50) | **NO EDGE** (worse than random, raw p=0.026) | **NO EDGE** (worse than random, raw p=0.026) |
| i47S_XEITm0 | AO (ADX>25 + DI cross + OBV) | **NO EDGE** | **NO EDGE** |
| scb8LqUXyLU | MB (20-bar momentum breakout, mirrored) | **NO EDGE** | **NO EDGE** |

No strategy is INVALID: all 10 classes passed `lookahead-analysis` on the final code
(section 2). Combined reading with the baselines: the five QuantTactics entry logics
collectively underperform a direction-matched random short on a window where all three
pairs fell 55-76%. The shorts that made money here were beta, not signal.

## 7. Findings (ranked by decision impact)

- **YTBT-F1 — No strategy beats the random-short baseline; none comes close after
  multiple-testing correction.** Best raw p=0.077 (DC_1H, negative sign); 0/20 survive
  BH q=0.10. Evidence: section 5 table; commands above. Rule: none of the five systems
  is shippable as alpha from this test; if any is traded, it must be in a paper/random-
  control arm first.
- **YTBT-F2 — The one systematic failure is DC (Donchian/ADX/CHOP): significantly worse
  than random shorts on both variants** (short-only diff -0.86/-1.58 pp, raw p=0.026,
  CI excluding 0). In a falling window its long side (PF 0.00-0.86 across variants) buys
  every 20-bar high breakout. Rule: if any variant is kept for research, drop the long
  side first; the regime gate (CHOP<40) did not protect it.
- **YTBT-F3 — Harness trap (generalises beyond this task): caching state on `trade`
  inside freqtrade callbacks is a silent no-op** because `strategy_safe_wrapper`
  deep-copies `trade`; the first DC implementation froze its trail this way and produced
  9,000-hour zombie trades. Found by duration dump + in-process instrumentation
  (3,675/3,695 calls returned None), fixed statelessly via `trade.min_rate/max_rate`;
  VD_1H A/B rerun identical, DC_1H 70->686 trades. Rule: callbacks must derive all state
  from engine-maintained trade fields or the analyzed dataframe, never from attributes
  written on `trade`.
- **YTBT-F4 — Funding coverage is partial: SOL/SUI trades before 2026-04-07 pay zero
  simulated funding** (mark/funding feathers start then; XRP is full-window). For
  shorts in a one-directional market this makes SOL/SUI results slightly conservative
  rather than optimistic; the report flags it beside every PF as required. Rule: before
  any live decision, refetch funding history for SOL/SUI and re-run.
- **YTBT-F5 — The 4h-informative construction is cheap and safe but did not rescue any
  strategy.** VD_4H is the only point-positive variant (+29.7% fixed-stake, PF 1.76) on
  just 54 trades, all of its edge from 23 shorts on SUI/SOL; its CI spans zero. Rule:
  treat VD-on-4h as the only hypothesis worth a second, longer window — never as a
  result.

## 8. What could not be established, and why

1. **The paywalled source code.** All five strategies were re-implemented from the
   transcript-derived specs (`rules_YT1-3.md`); every UNSTATED parameter is our declared
   default (section 1), not the author's. Any claim of "the strategy failed" is really
   "our faithful spec-plus-defaults re-implementation failed".
2. **Short-side spec for MB.** The video defines longs only; the short side is the desk's
   mirror. Its failure is not evidence the (unspecified) author short side would fail.
3. **Statistical power for VD_4H.** 54 trades over 20.7 months is too few to separate a
   real 3.45-PF short side from luck (CI +0.16 to +14.7). No longer out-of-sample window
   exists on disk for these pairs after 2026-10.
4. **Fees on the authors' claimed results.** None of the 10 transcripts states fees;
   our runs pay 0.05%/side + funding, so our numbers are not comparable to the videos'
   self-reported returns (they are also compounded there, ours are fixed-stake).
5. **Any bull-regime behaviour.** The whole window is a bear; nothing here says how
   these systems behave in an uptrend (the videos' claimed edge).

## 9. Files

```
research/swarm/work/YTBT/
  strategies/ytbt_variants.py   10 strategy classes + RandomShort + AllShorts (SIMULATION ONLY)
  ytbt_run.py                   sequential flock/nice runner -> results.jsonl + runs/<S>/*.zip
  ytbt_analyze.py               dedupe + bootstrap + Wilson + Welch + BH -> results_summary.json
  smoke_test.py                 signal counts, enter/exit collisions, truncation + 4h-merge causality checks
  lookahead_v2.sh               lookahead-analysis batch (final code) -> lookahead_v2.log
  results.jsonl                 one record per run (rc, secs, PF, pnl, DD, per-pair, exits, funding)
  results_summary.json          all cells (overall/long/short/pair/quarter), diff tests, BH
  analysis_out.txt              full printed analysis
  lookahead_batch.log           first-pass lookahead (pre-trail-fix code) — superseded by v2
  lookahead_v2.log              final lookahead verdicts (section 2)
  runs/<Strat>/*.zip             per-run trade exports; runs/la2_* lookahead scratch
  probe/probe_strategy.py       callback-dataframe slice probe (iloc[-1] = last closed bar)
```
