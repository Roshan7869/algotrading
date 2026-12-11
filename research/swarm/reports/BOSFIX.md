SIMULATION ONLY

# BOSFIX — removal of the 10-bar swing-pivot lookahead from every BOS implementation

Author: BOSFIX worker. Repo: `/home/roshan/Downloads/Algotrading`. Backtests and
`freqtrade lookahead-analysis` only — no bot, no orders, no credentials (config files
carry empty keys; nothing was read from them). Every freqtrade invocation was wrapped
`flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 ...` and run in the
foreground of a serialized queue.

## 1. The defect and the fix

`grep -rln 'i + half' user_data/strategies` finds **28 files**. In each, `_compute_bos`
detects a swing pivot at bar `i` using `np.max(highs[i - half : i + half + 1])` (same for
lows with `np.min`) with `half = swing_lookback // 2 = 10`: the pivot is stamped at bar
`i` while the window reads **10 bars into the future**. `last_swing_high/low` forward-fill
from those stamps, `bos_trend` compares `close` against `last_swing_*.shift(1)` — so every
entry and exit inherits knowledge of the next 10 bars. W2A's audit
(`research/swarm/reports/W2A.md` W2A-F1) had already measured this on BOS_V1 and
FRVP Short_VolConfirm: has_bias=Yes on `is_swing_high`, `last_swing_high`,
`is_swing_low`, `last_swing_low`.

The fix ports the reference semantics of `_CausalBos`
(`research/swarm/work/W2A/strategies/w2a_variants.py`, lines 155-214) verbatim:

1. The centered scan itself is unchanged (a pivot at bar `i` is still *detected* with
   the ±10 window), but the published `is_swing_high/is_swing_low` flag is stamped at
   bar `i + half` — the first bar at which the pivot is actually confirmable.
2. `last_swing_high/low` forward-fill only reads pivots `j = t - half` with
   `j >= half`: at bar `t`, only pivots confirmed at or before `t` are visible.
3. `bos_trend` keeps comparing `close` against `last_swing_*.shift(1)` (unchanged).

**27 files patched** (the 28th, `ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py`,
already implements exactly this lag — see §4). Class names, parameters, entry/exit logic,
stops, ROI, trailing and everything else are untouched. Backups of every pre-fix file:
`research/swarm/work/BOSFIX/backup/<same relative path>`; pre-fix copies used for the
re-score: `research/swarm/work/BOSFIX/orig/`; unified diff of all changes:
`research/swarm/work/BOSFIX/bosfix.diff` (865 diff lines). Patcher:
`research/swarm/work/BOSFIX/patch_bosfix.py`; patch manifest:
`research/swarm/work/BOSFIX/patch_manifest.json` (records per-file whether the raw
`is_swing_*` columns are published — 15 of 27 files publish them; V2/V3/V4/V5-style
files only fill `last_swing_*`).

Files patched, by group (n, group):

- root `user_data/strategies/` (5): bos_v1_short_top9.py, bos_v2_sl_optimizer.py,
  bos_v3_late_trail_merge.py, bos_v4_4h_validation.py, bos_v5_hyperopt.py
- `ssrn-2147012_stat_arb_hft/` (5): bos_frvp_lvn_vwap_cvd_confirm.py,
  bos_frvp_lvn_vwap_short_vol_confirm.py, bos_frvp_lvn_vwap_vol_confirm.py,
  bos_v1_short_top9_vol_confirm.py, bos_v5_hyperopt_vol_confirm.py
- `ssrn-2487241_vwap_optimal_execution/` (5), `ssrn-4631351_vwap_holy_grail/` (4)
- `_archived/` (8)

## 2. Compile gate

`.venv/bin/python -m py_compile <file>` for every touched file **plus the untouched
causal control** — 28/28 exit rc=0, zero failures (manifest `compile_rc`; full per-file
output in the patcher run above).

## 3. Lookahead gate — `freqtrade lookahead-analysis`

Command per row (identical shape, `-s <Class>` and the file's directory substituted; all
RC=0):

```
flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 .venv/bin/freqtrade \
  lookahead-analysis -c research/swarm/work/W2A/config_oos.json \
  --strategy-path user_data/strategies[_dir] -s <Class> --timerange 20250201-20261023 \
  --minimum-trade-amount 10 --targeted-trade-amount 10 \
  --backtest-directory research/swarm/work/BOSFIX/la_runs/<Class>
```

Raw logs: `research/swarm/work/BOSFIX/la_logs/<Class>.log`, summary TSV:
`research/swarm/work/BOSFIX/lookahead_gate.tsv`.

| class | file | has_bias | biased columns | rc |
|---|---|---|---|---|
| BOS_V1_ShortTop9 | `bos_v1_short_top9.py` | No | — | 0 | 200.4s |
| BOS_V2_Short_SL4 | `bos_v2_sl_optimizer.py` | No | — | 0 | 210.7s |
| BOS_V2_Short_SL6 | `bos_v2_sl_optimizer.py` | No | — | 0 | 196.3s |
| BOS_V2_Short_SL8 | `bos_v2_sl_optimizer.py` | No | — | 0 | 221.9s |
| BOS_V3_LateTrailMerge | `bos_v3_late_trail_merge.py` | No | — | 0 | 154.6s |
| BOS_V4_4H_Validation | `bos_v4_4h_validation.py` | No | — | 0 | 323.4s |
| BOS_V5_Hyperopt | `bos_v5_hyperopt.py` | No | — | 0 | 388.1s |
| BOS_FRVP_LVN_VWAP_Short_VolConfirm | `bos_frvp_lvn_vwap_short_vol_confirm.py` | No | — | 0 | 188.5s |
| BOS_FRVP_LVN_VWAP_VolConfirm | `bos_frvp_lvn_vwap_vol_confirm.py` | No | — | 0 | 218.0s |
| BOS_FRVP_LVN_VWAP_CVD | `bos_frvp_lvn_vwap_cvd_confirm.py` | No | — | 0 | 244.4s |
| BOS_FRVP_LVN_VWAP_VolConfirmCausal | `bos_frvp_lvn_vwap_vol_confirm_causal.py` | No | — | 0 | 340.8s |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalATR | `bos_frvp_lvn_vwap_vol_confirm_causal_atrstop.py` | No | — | 0 | 634.1s |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase | `bos_frvp_lvn_vwap_vol_confirm_causal_atrstop.py` | No | — | 0 | 669.9s |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalLev | `bos_frvp_lvn_vwap_vol_confirm_causal_atrstop.py` | No | — | 0 | 499.6s |
| BOS_V1_ShortTop9_VolConfirm | `bos_v1_short_top9_vol_confirm.py` | No | — | 0 | 203.1s |
| BOS_V5_Hyperopt_VolConfirm | `bos_v5_hyperopt_vol_confirm.py` | No | — | 0 | 324.9s |

**All 16 non-archived wave-1-ranked classes: has_bias=No.** W2A-F1 had failed three
wrappers built on the shipped files (`W2A_BOSV1_BASE`, `W2A_BOSV1_STACK`,
`W2A_FRVPSV_BASE` — has_bias=Yes on the four swing columns); every family member built
from those files now passes, and the previously-passing causal control still passes
(regression check). No `Yes` remains anywhere.

Supporting proofs beyond the tool gate (`research/swarm/work/BOSFIX/proofs.py`, exit 0):

- **Equivalence:** the patched `_compute_bos` is numerically identical, column by column
  (`is_swing_high`, `is_swing_low`, `last_swing_high`, `last_swing_low`, `bos_trend`), to
  the W2A `_CausalBos` reference and to the already-causal FRVP implementation on 3000
  SOL 1h bars.
- **Leak proof:** patched `is_swing_*` equals the ORIGINAL `is_swing_*` shifted by
  exactly `half` bars (so the original read exactly 10 future bars); `last_swing_*`
  differs from the original on 990-1080 of 3000 rows and `bos_trend` on 16 state flips.
- **Truncation check** (per `references/lookahead-causal-fixes.md`): `populate_indicators`
  on `df.iloc[:k+1]` reproduces the full-run row at `k` on 8 random cuts for BOS_V1
  (single-line fill style), BOS_V2 (module-level functions), BOS_V4 (4h), FRVP VolConfirm
  (multi-line fill style) and the causal control. PASS on all.

## 4. The file left alone, with evidence

`ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py` contains the centered
window (it must — detection needs the full ±10 window) but **already lags every use**:
it stamps `conf_sh[i + half] = int(is_sh[i])` into `is_swing_high/low`
(lines 141-147), forward-fills `last_swing_*` only from `j = t - half, j >= half`
(lines 150-163), and `bos_trend` compares against `.shift(1)` of the lagged levels. Its
byte-identity between `backup/`, `orig/` and the live tree is asserted in
`gen_rescore_wrappers.py`; this run's lookahead gate on `BOS_FRVP_LVN_VWAP_VolConfirmCausal`
returns has_bias=No (row above), matching W2A's `W2A_FRVPC_S_BASE: no bias detected`.
The three ATR variants in `bos_frvp_lvn_vwap_vol_confirm_causal_atrstop.py` subclass it
(their file contains no `i + half`) and also gate clean. **Left untouched.**

## 5. Re-score: wave-1 headline strategies, ORIGINAL vs PATCHED

Same window/config/stake/fees as wave 1 (SOL/XRP/SUI 1h perps, 2026-10-24 → 2026-11-23,
fixed 300 USDT stake, fee 0.0005/side, 1x leverage via wrapper, max_open_trades 3 from
config). The ORIG rows load pre-fix copies from `research/swarm/work/BOSFIX/orig/` via
`--strategy-path research/swarm/work/BOSFIX/rescore` (wrappers
`BOSFIX_ORIG_<Class>_L`); NEW rows load the patched live files (`BOSFIX_NEW_<Class>_L`).
Trades deduped by `(pair, open_date, is_short)` before all statistics (0 duplicates found
in any run).

Exact command per row (both variants identical except `-s`):

```
SWEEP_LEV=1 flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 .venv/bin/freqtrade backtesting -c research/last30/config_last30.json --strategy-path research/swarm/work/BOSFIX/rescore -s <BOSFIX_ORIG|NEW>_<Class>_L --timerange 20261024-20261123 --export trades --backtest-directory research/swarm/work/BOSFIX/rescore_runs/<BOSFIX_ORIG|NEW>_<Class>_L --cache none
```

| class | wave-1 published | ORIG (re-run) | NEW (patched) |
|---|---|---|---|
| BOS_V1_ShortTop9 | 55 / 2.51 / 76.4% / +19.33% / 3.27% | 55 / 2.51 / 76.4% / +19.33% / 3.27% | 56 / 2.41 / 75.0% / +18.71% / 3.29% |
| BOS_V2_Short_SL4 | 60 / 2.24 / 70.0% / +18.15% / 3.85% | 60 / 2.24 / 70.0% / +18.15% / 3.85% | 61 / 2.15 / 68.9% / +17.54% / 3.88% |
| BOS_V2_Short_SL6 | 56 / 2.44 / 75.0% / +18.96% / 3.51% | 56 / 2.44 / 75.0% / +18.96% / 3.51% | 57 / 2.34 / 73.7% / +18.35% / 3.53% |
| BOS_V2_Short_SL8 | 55 / 2.51 / 76.4% / +19.33% / 3.27% | 55 / 2.51 / 76.4% / +19.33% / 3.27% | 56 / 2.41 / 75.0% / +18.71% / 3.29% |
| BOS_V3_LateTrailMerge | 54 / 2.67 / 77.8% / +8.00% / 1.34% | 54 / 2.67 / 77.8% / +8.00% / 1.34% | 53 / 2.53 / 77.4% / +7.31% / 1.35% |
| BOS_V4_4H_Validation | 31 / 1.47 / 61.3% / +7.13% / 8.41% | 31 / 1.47 / 61.3% / +7.13% / 8.41% | 31 / 1.47 / 61.3% / +7.13% / 8.41% |
| BOS_V5_Hyperopt | 73 / 1.31 / 64.4% / +8.41% / 5.19% | 73 / 1.31 / 64.4% / +8.41% / 5.19% | 75 / 1.25 / 62.7% / +7.23% / 5.28% |
| BOS_FRVP_LVN_VWAP_Short_VolConfirm | 42 / 2.38 / 73.8% / +12.64% / 2.48% | 42 / 2.38 / 73.8% / +12.64% / 2.48% | 42 / 2.24 / 71.4% / +11.72% / 2.50% |
| BOS_FRVP_LVN_VWAP_VolConfirm | 52 / 1.29 / 55.8% / +6.60% / 4.77% | 52 / 1.29 / 55.8% / +6.60% / 4.77% | 54 / 1.23 / 53.7% / +5.42% / 4.82% |
| BOS_FRVP_LVN_VWAP_CVD | 52 / 1.29 / 55.8% / +6.60% / 4.77% | 52 / 1.29 / 55.8% / +6.60% / 4.77% | 54 / 1.23 / 53.7% / +5.42% / 4.82% |
| BOS_FRVP_LVN_VWAP_VolConfirmCausal | 54 / 1.23 / 53.7% / +5.42% / 4.82% | 54 / 1.23 / 53.7% / +5.42% / 4.82% | 54 / 1.23 / 53.7% / +5.42% / 4.82% |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalATR | 90 / 1.01 / 41.1% / +0.32% / 6.95% | 90 / 1.01 / 41.1% / +0.32% / 6.95% | 90 / 1.01 / 41.1% / +0.32% / 6.95% |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase | 78 / 0.84 / 39.7% / -3.86% / 5.67% | 78 / 0.84 / 39.7% / -3.86% / 5.67% | 78 / 0.84 / 39.7% / -3.86% / 5.67% |
| BOS_FRVP_LVN_VWAP_VolConfirmCausalLev | 54 / 1.23 / 53.7% / +5.42% / 4.82% | 54 / 1.23 / 53.7% / +5.42% / 4.82% | 54 / 1.23 / 53.7% / +5.42% / 4.82% |
| BOS_V1_ShortTop9_VolConfirm | 47 / 2.13 / 72.3% / +14.36% / 3.66% | 47 / 2.13 / 72.3% / +14.36% / 3.66% | 48 / 2.03 / 70.8% / +13.43% / 3.69% |
| BOS_V5_Hyperopt_VolConfirm | 62 / 1.34 / 62.9% / +7.80% / 4.52% | 62 / 1.34 / 62.9% / +7.80% / 4.52% | 64 / 1.28 / 60.9% / +6.62% / 4.56% |

(cell format: trades / PF / win% / total profit% on 1000 USDT / max DD%)

Reproduction notes:

- The ORIG re-run reproduces the wave-1 published numbers exactly for every duplicate
  pair, e.g. `BOS_V1_ShortTop9` 55 / PF 2.51 / +19.33% (published: same) and
  `BOS_V2_Short_SL8` identical to it (wave-1 M10 duplicate), which validates the harness.
- The causal-control rows (`VolConfirmCausal`, `CausalATR`, `CausalATRNoChase`,
  `CausalLev`) are unchanged by construction (no patched code in their ancestry) and
  their ORIG/NEW rows are identical to wave-1 numbers within rounding — a second harness
  check.
- PF is undefined (printed n/a) for any run with 0 losing trades or 0 trades.
- `BOS_V4_4H_Validation` shows identical trades before and after. The patch is NOT a
  no-op there: on SOL 4h, `last_swing_high` differs on 1239/3961 rows and raw
  `enter_short` signals are 582 (new) vs 581 (old) (probe above); the 31 trades that
  survived entry/exit collision and slot limits in this 30-day window happened to be
  the same. An honest coincidence, not a missed patch.
- A second structural confirmation: patched `BOS_FRVP_LVN_VWAP_VolConfirm` and
  `BOS_FRVP_LVN_VWAP_CVD` now produce exactly the causal variant's wave-1 book
  (54 / PF 1.23 / +5.42% / DD 4.82%), i.e. the fix converges the family onto the
  causal semantics.

## 6. What the bias cost (in-window, 2026-10-24 → 2026-11-23)

Read from the table above; the direction is consistent: removing 10 future bars lowers
in-window PF slightly on the short sleeves and leaves the causal family untouched. The
wave-1 PFs published for the patched classes are INVALID for OOS claims (W2A-F1) and are
now superseded by the NEW rows.

## 7. Files not fixed

None among the 28. One file was intentionally not modified (§4) because it is already
causal. No other lookahead pattern (`center=True`, `shift(-`) exists in any of the 28
files (checked by the patcher's pre-edit scan).

## 8. What could not be established

- Whether the patched sleeves hold any edge out-of-sample — that is W2's OOS question,
  and the OOS window itself is a second bear market (W2A-F4: no causal sleeve beat a
  random short baseline there).
- The 9 non-archived ssrn-2487241/ssrn-4631351 classes were patched and compiled but
  not individually gated or re-scored (they were never ranked in wave 1). Their
  `_compute_bos` is byte-identical after patching to the gated implementations
  (same patcher output shape), so §3's pass on the ranked classes is strong evidence
  but not a per-class audit; run the same gate command on them before any future use.
- Note on the task's two headline citations: wave-1's published PF for
  `BOS_FRVP_LVN_VWAP_Short_VolConfirm_L` is **2.3765** (results_rank.jsonl), and the
  "Short_VolConfirm PF 1.99" figure in W2A-F1/QA2-F4 refers to the VolConfirm sleeve's
  short-only subset, not this class. The class is re-scored in §5 either way:
  42 / 2.3765 / +12.64% → 42 / 2.2355 / +11.72%.
- `_archived/` copies are patched and compile-clean but were not re-run through the gate
  (never ranked; superseded by their live counterparts).
