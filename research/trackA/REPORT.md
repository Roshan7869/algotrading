# Track A — implementation & leverage-invariance test (executor: deepseek-v4.1-flash)

SIMULATION ONLY. No `freqtrade trade`, no exchange keys, no edits to pre-existing configs, no git
state changes. Window used: **VALIDATION 2025-11-04 → 2026-05-17 only**. TRAIN and HOLDOUT B were
not touched.

Every number below appears in a file under `research/trackA/`; the file is named next to it.
Trial count for this executor: **34 backtest invocations** = 24 on the VALIDATION window (the 12
reported rows plus 9 invalidated runs, 1 debug run and 2 V0 reproducibility runs), 5 short-window
debug/verification runs, 1 one-month smoke run, 4 inside the two lookahead analyses.

## Files created

| Path | Content |
|---|---|
| `user_data/strategies/ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal_atrstop.py` | new; `…CausalLev` (V0), `…CausalATR` (V1), `…CausalATRNoChase` (V2). Parent untouched. |
| `research/trackA/config_sim.json` | sim config (dry_run, fee 0.0005, wallet 1000, isolated, 3 slots, stake unlimited, export trades) |
| `research/trackA/data_audit.csv`, `data_audit_partitions.csv` | A1 |
| `research/trackA/invariance.csv` | A5, 12 rows, `source` column |
| `research/trackA/invariance_spread.csv` | leverage spreads over {3,6,12} |
| `research/trackA/per_pair.csv`, `exit_reasons.csv` | per-pair and exit-reason breakdown |
| `research/trackA/stop_proof.txt` | A4 stop-distance proof |
| `research/trackA/truncation_check.txt` | A4 independent causality check |
| `research/trackA/COMMANDS.md` | exact commands |
| `research/trackA/scripts/*.py`, `*.sh` | audit, runners, extraction, analysis |
| `research/trackA/results/runs/<tag>/trades.json` | the 12 trade exports cited in `invariance.csv` |
| `research/trackA/results/alt_le/`, `results/invalid_pre_slidingfix/` | superseded runs, kept for audit |
| `research/trackA/logs/*.log` | per-run freqtrade logs |

## A1 — data audit (`data_audit.csv`, `data_audit_partitions.csv`)

1h futures / mark / funding in `user_data/data/binance/futures` (`main`):

| pair | futures rows | first bar (UTC) | last bar (UTC) | mark rows (first) | funding rows (first) |
|---|---|---|---|---|---|
| SOL | 11,267 | 2025-02-01 00:00 | 2026-05-16 10:00 | 946 (2026-04-07) | 118 (2026-04-07) |
| XRP | 55,780 | 2020-01-06 08:00 | 2026-05-18 11:00 | 55,785 (2020-01-06) | 6,973 (2020-01-06) |
| SUI | 11,316 | 2025-02-01 00:00 | 2026-05-18 11:00 | 995 (2026-04-07) | 124 (2026-04-07) |

`user_data/backtest_results/sol-xrp-sui-30d-20261122/data/futures` (`bt30d`): all three pairs
1,984 futures bars, 1,984 mark bars, 249 funding bars, 2026-09-01 00:00 → 2026-11-22 15:00.

Partition coverage (bars present / expected at each series' native step, and contiguity):

| partition | futures | mark | funding |
|---|---|---|---|
| TRAIN 2025-03-01→2025-11-01 | SOL/XRP/SUI 100%, contiguous | XRP 100% contiguous; **SOL 0%, SUI 0%** | XRP 100% contiguous; **SOL 0%, SUI 0%** |
| VALIDATION 2025-11-04→2026-05-17 | XRP/SUI 100% contiguous; **SOL 99.72%** (13 hours missing, 2026-05-16 11:00–23:00) | XRP 100%; **SOL 20.32%, SUI 20.62%** | XRP 100%; **SOL 20.27%, SUI 20.62%** |
| HOLDOUT B 2026-09-01→2026-11-22 | `main` 0%; **`bt30d` 100% contiguous** | `main` 0%; **`bt30d` 100%** | `main` 0%; **`bt30d` 100%** |

So: **full funding+mark coverage exists for XRP across TRAIN and VALIDATION, and for all three
pairs in HOLDOUT B (from `bt30d`) only.** SOL/SUI funding and mark history begins 2026-04-07, i.e.
inside the last ~28% of VALIDATION; the sweep's funding figures are therefore partial (below).

## A2 — new causal strategy (`…_causal_atrstop.py`)

Parent `custom_stoploss` (line 370) read first: it returns `None` / `-0.02` / `-0.01` keyed on
`current_profit`, i.e. fixed percentages of **leveraged** return — the same defect H0 describes —
and it is dead code in the parent because `use_custom_stoploss` is unset. **Not reusable**, and
reusing it would have reproduced the H0 failure mode at a different threshold. The new file
therefore implements its own stop. The parent's `custom_exit` is likewise defined but not enabled
(`use_custom_exit` unset); all three variants keep it disabled so they stay like-for-like.

Implemented as briefed, with two documented deviations:

* `stoploss = -0.30`, `use_custom_stoploss = True`, inherited `trailing_stop = False`,
  `atr_k` from `ATR_K` (default 2.0), `leverage()` from `SWEEP_LEV` capped at `max_leverage`,
  `stoploss_from_absolute(stop, current_rate, is_short=…, leverage=…)`, trail arms at 1.5·ATR and
  trails k·ATR from the best close, all in price terms.
* **Deviation 1 (causality).** The brief says "last candle with date ≤ `open_date_utc`". Freqtrade
  shifts entry signals by one candle, so the candle timestamped `open_date_utc` *is* the entry
  candle; its high/low/close are not known at entry. The code reads the last candle with
  `date < open_date_utc` (the closed signal candle), and the trailing reference is the best close
  of candles strictly before the current one. Same rule, without one bar of within-candle
  information.
* **Deviation 2 (bug fix found during verification).** `dp.get_analyzed_dataframe` returns a
  *sliding 1000-candle window* in backtesting (`dataprovider.py:413-414`). The first version cached
  arrays by `len(df)`; the length is constant once the window is full, so the ATR/close arrays went
  stale and every later trade got the ATR of one early candle (observed: a constant
  `atr=1.6885714` for 2,601 calls and `best=None` for 4,571 of 9,023 calls in `logs/dbg_stop.log`).
  Fixed by reading the window per call and keeping only a running best close per trade. All V1/V2
  runs from before the fix are in `results/invalid_pre_slidingfix/` and are **not** in the table.

V0 in the table is `BosCausalLev` from `research/trackA/wrap/LevWrap.py` as the brief specifies; a
`BOS_FRVP_LVN_VWAP_VolConfirmCausalLev` class in the new file gives an identical trade list
(468 trades, PF 1.1081, identical PnL; `logs/compare_v0.txt`), so the class name also resolves under
`user_data/strategies/`.

## A3 — sim config

Copy of `config_la_bos.json` with `"dry_run": true`, explicit `"fee": 0.0005`, `"export": "trades"`,
wallet 1000, isolated, `max_open_trades: 3`, `stake_amount: "unlimited"`, no credentials.
Fee actually applied: trade exports carry `fee_open = fee_close = 0.0005`.

## A4 — verification before the sweep

**Lookahead gate** (both new classes, timerange 20260201-20260517, `--minimum-trade-amount 10
--targeted-trade-amount 10`):

| class | has_bias | total signals | biased entries | biased exits |
|---|---|---|---|---|
| `…CausalATR` | **No** | 10 | 0 | 0 |
| `…CausalATRNoChase` | **No** | 10 | 0 | 0 |

Sources: `results/la_CausalATR.json`, `results/la_CausalATRNoChase.json`, `logs/la_*.log`. Both
were re-run after the final code change.

**Independent truncation check** (`truncation_check.txt`): `populate_indicators` + entries + exits on
`df.iloc[:k+1]` equal the full-run values at row k for **every column** in 25 random bars of the last
1500 (ATR class 0 mismatching values, NoChase class 0), and the stop helpers (`_atr_at_entry`,
`_best_close`) agree between the truncated and full dataframe in 25/25 checks.

**Override proof** (V0, same config, only `SWEEP_LEV` changed): 3x → 468 trades, 12x → 1,035 trades;
trade lists differ (first trades: SUI 2025-11-04 08:00 vs XRP 2025-11-04 06:00); effective leverage
read back from the exports is exactly 3.0 and 12.0 (`leverage_seen` column of `invariance.csv`).

**Stop fires at k·ATR** (`stop_proof.txt`): stop exits (`stop_loss` + `trailing_stop_loss`),
realised price distance / entry ATR, measured from the anchor the strategy used:

| run | stop exits | median | p10 | p90 | within k ±10% |
|---|---|---|---|---|---|
| V1 3x | 350 | 1.997 | 1.991 | 2.000 | 99.7% |
| V1 6x | 350 | 1.997 | 1.991 | 2.000 | 99.7% |
| V1 12x | 350 | 1.997 | 1.991 | 2.000 | 99.7% |
| V1 24x | 141 | 1.998 | 1.994 | 2.000 | 100.0% |
| V2 3x/6x/12x | 293 | 1.997 | 1.991 | 2.000 | 99.7% |

Five examples (V1 3x):

```
SUI short entry=1.9895 exit=2.0128 atr_entry=0.0482 anchor=best_close dist/ATR=1.999 trailing_stop_loss
SUI short entry=2.0085 exit=1.9803 atr_entry=0.0268 anchor=best_close dist/ATR=1.998 trailing_stop_loss
SOL short entry=160.59 exit=155.378 atr_entry=1.9043 anchor=best_close dist/ATR=2.000 trailing_stop_loss
XRP short entry=2.3577 exit=2.2432 atr_entry=0.0377 anchor=best_close dist/ATR=2.000 trailing_stop_loss
SOL long  entry=164.08 exit=158.358 atr_entry=2.8614 anchor=entry      dist/ATR=2.000 stop_loss
```

## A5 — leverage-invariance sweep, VALIDATION only (`invariance.csv`)

`pairs=3`, `start=2025-11-04 00:00`, `end=2026-05-17 00:00` for every row; ATR_K = 2.0.

| variant | lev | trades | wins | losses | win_rate | pf | expectancy_pct | max_dd_account | fees_paid | funding_paid | n_stop_exits | mean_hold_h | liq | final_balance |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 3 | 468 | 224 | 244 | 47.86 | 1.1081 | 0.66 | 31.38 | 736.53 | -9.76 | 318 | 16.05 | 0 | 2030.67 |
| V0 | 6 | 755 | 321 | 434 | 42.52 | 1.0894 | 0.69 | 43.68 | 2594.80 | -23.34 | 687 | 6.19 | 0 | 2866.57 |
| V0 | 12 | 1035 | 400 | 635 | 38.65 | 1.0852 | 1.11 | 57.97 | 20868.94 | -84.61 | 1011 | 1.93 | 0 | 9412.24 |
| V0 | 24 | 1209 | 356 | 853 | 29.45 | 0.9336 | 0.08 | 97.27 | 4550.53 | -3.28 | 1199 | 0.60 | 0 | 60.22 |
| V1 | 3 | 542 | 241 | 301 | 44.46 | 1.0549 | 0.33 | 47.31 | 644.86 | -7.36 | 367 | 12.91 | 0 | 1361.95 |
| V1 | 6 | 542 | 241 | 301 | 44.46 | 1.0096 | 0.65 | 74.77 | 1182.16 | -12.44 | 367 | 12.91 | 0 | 1122.49 |
| V1 | 12 | 542 | 241 | 301 | 44.46 | 0.9519 | 1.30 | 97.61 | 1350.01 | -9.27 | 367 | 12.91 | 0 | 197.18 |
| V1 | 24 | 216 | 90 | 126 | 41.67 | 0.9314 | 1.40 | 99.99 | 1068.79 | -2.06 | 149 | 14.16 | 7 | 0.46 |
| V2 | 3 | 457 | 206 | 251 | 45.08 | 1.1258 | 0.50 | 41.68 | 626.71 | -6.31 | 306 | 13.02 | 0 | 1731.74 |
| V2 | 6 | 457 | 206 | 251 | 45.08 | 1.0804 | 1.00 | 69.61 | 1397.75 | -14.16 | 306 | 13.02 | 0 | 2062.55 |
| V2 | 12 | 457 | 206 | 251 | 45.08 | 1.0036 | 2.00 | 94.22 | 2083.62 | -17.21 | 306 | 13.02 | 0 | 1078.17 |
| V2 | 24 | 458 | 206 | 252 | 44.98 | 0.9496 | 3.74 | 99.99 | 1642.97 | -1.39 | 299 | 12.85 | 8 | 2.54 |

PF is defined for every row (losses > 0); no "n/a" was needed. `expectancy_pct` = mean per-trade
`profit_ratio` × 100 (leveraged return on stake). `max_dd_account` = the run's
`max_drawdown_account` (×100). `funding_paid` is negative = net funding received, and covers only
the funded part of VALIDATION (SOL/SUI from 2026-04-07).

Per-pair PF (`per_pair.csv`, 3x → 12x): V1 SOL 1.068 → 0.763, SUI 1.193 → 1.035, XRP 0.857 → 1.045.
Exit-reason counts (`exit_reasons.csv`) for V1 are identical at 3x, 6x and 12x
(220 stop_loss / 147 trailing / 163 rsi_os / 12 rsi_ob) and likewise for V2 (173/133/139/12).

### H0 verdict, literally

Spreads over the pre-registered gate grid {3, 6, 12} (`invariance_spread.csv`), reported under both
definitions:

| variant | PF median | PF max dev from median | PF (max−min)/median | trades dev / range | win-rate dev / range |
|---|---|---|---|---|---|
| V0 | 1.0894 | 1.72% | 2.10% | 38.01% / 75.1% | 12.56% / 21.66% |
| V1 | 1.0096 | 5.72% | 10.20% | **0.00% / 0.0%** | **0.00% / 0.0%** |
| V2 | 1.0804 | 7.11% | 11.31% | **0.00% / 0.0%** | **0.00% / 0.0%** |

* Trade count and win rate: **invariant to the bar** for V1 and V2 (542/542/542 and
  457/457/457, identical exit reasons), **not invariant** for V0 (468 → 1,035 trades, +121%;
  win rate 47.86% → 38.65%) — the churn H0 predicts.
* PF: within 10% under the design-document definition (max deviation from median) for all three;
  **above 10% under the (max−min)/median definition for V1 (10.20%) and V2 (11.31%)**, 2.10% for V0.
* So H0's mechanism is confirmed for V0 and removed by V1/V2, but **the combined "≤10% on PF,
  trades and win rate" gate is not met as written**: V0 fails on trades and win rate; V1/V2 pass on
  trades and win rate and pass PF only under the median-deviation definition. It is not a clean
  pass on all three metrics under one definition, and I am not treating it as one.
* With identical trade lists at 3x/6x/12x, PF still moves because PF is computed on PnL in a
  compounding account: per-pair PF shifts (V1 SOL 1.068 → 0.763) even though every entry and exit
  is the same trade. That is measured in `per_pair.csv`, not inferred.

## Anomalies, caveats, things to check before this is used

1. **The −0.30 `stoploss` is not a cap on realised loss.** Planned stop cost k·ATR×L > 30% of margin
   for 0 / 3 / 147 / 189 trades (V1 at 3x/6x/12x/24x), yet the number of stop exits that landed
   nearer the floor price than the designed k·ATR stop is **0 at every leverage**
   (`n_exits_at_30pct_floor`); realised per-trade losses went past −30% of margin in 1 (6x), 71
   (12x) and 100 (24x) trades (`logs/floor_check.txt`, worst −64.4% at 12x, −93.2% at 24x). The
   looser-than-floor custom stop is applied, so the floor never binds except on the entry candle.
2. **Drawdown kills the acceptance gate at every leverage, including 3x.** `max_dd_account` is
   31.4% (V0 3x), 47.3% (V1 3x), 41.7% (V2 3x) — the design's ≤20% gate fails before any of the
   edge questions matter. With 3 slots, unlimited stake and a 2·ATR stop that is 2–5% of price,
   risk per trade is ~15–40% of the account at 3x.
3. **24x is ruin, not a data point.** V1 24x stops trading on 2026-01-27 with 0.46 USDT left and
   7 liquidations; V2 24x keeps trading to 2026-05-16 with 2.54 USDT left and 8 liquidations.
   Reported, not gated.
4. **Fee totals are not comparable across leverage** (V0 12x paid 20,869 USDT of fees vs 737 at
   3x): notional scales with leverage under `stake_amount: unlimited`, so equity compounds
   differently and PF moves for that reason too.
5. **Funding coverage is partial, so funding cost is understated.** VALIDATION has funding/mark only
   from 2026-04-07 for SOL and SUI (20.3%/20.6% of 8h slots); XRP is complete. Net funding was
   *received* in every run (−1.4 to −84.6 USDT), so the understatement makes reported PnL slightly
   conservative rather than optimistic, but the amount is not a full-period figure.
6. **SOL's VALIDATION futures data ends 13 hours early** (2026-05-16 10:00), so its last bars and
   the last trade close are earlier than XRP/SUI (`per_pair.csv` `last_trade`).
7. **The ATR stop is not trailing-tested separately.** The trail arms at 1.5·ATR and uses the entry
   ATR for the whole trade; no k-sweep was run (k was fixed at 2.0 as briefed) and TRAIN was not
   used to choose k.
8. **`atr_k` / `export` note:** `export: "trades"` is the freqtrade default; trades are stored inside
   the result JSON, which is what `results/runs/<tag>/trades.json` is extracted from.

## What could not be done

* No k selection on TRAIN (out of scope for Track A; k fixed at 2.0 as briefed).
* No slippage sensitivity (+2/+5 bps) — not requested here.
* No CPCV / bootstrap / PBO / DSR — Track B.
* Funding for SOL/SUI before 2026-04-07 does not exist on disk, so it cannot be measured, only
  flagged.
* The stop-causality check cannot detect a *within-candle* read: it compares truncated vs full
  frames at the same bar, and both include that bar. The within-candle question was handled by
  construction (strict `date <`), and is listed as a known limitation of the check rather than a
  measured pass.
