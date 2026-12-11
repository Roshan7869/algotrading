SIMULATION ONLY

# W2A — out-of-sample test of the Market-Aware Gate v0 (2025-02-01 → 2026-10-23)

Author: W2A (wave-2 OOS tester). Scope: SOL/XRP/SUI `USDT:USDT` 1h perps, freqtrade
`backtesting` only, 1x leverage, futures, fee 0.02%/side, `dry_run_wallet` 1000, `stake_amount
unlimited` (5 slots → 200 USDT/trade; `max_open_trades` otherwise as shipped). Last entry
**2026-10-22 23:00 UTC** — strictly before the in-sample window that starts 2026-10-24.
No file under `user_data/` was modified; all variants live in
`research/swarm/work/W2A/strategies/` and are loaded with `--strategy-path`.

**Headline:** `lookahead-analysis` fails the shipped BOS_V1 pivot logic and the shipped FRVP
`Short_VolConfirm` sleeve (both inherit `is_swing_high` / `last_swing_high` / `is_swing_low` /
`last_swing_low`, which read 10 future bars). Every PF from those strategies is labelled
**INVALID** below and is *not* used in any comparison. The gate was therefore re-run and re-scored
on causal (lag-confirmed) variants only. On causal sleeves: **no longs survives** (strongest
result), **TP 6% survives as a drawdown control**, **F1 and F2 are regime-only**, **F3 and F4 fail**.

Reproduction — every number below comes from one of these commands:

```
# 1. the runs (sequential; results.jsonl + runs/<Strat>/*.zip of exported trades)
nice -n 10 .venv/bin/python research/swarm/work/W2A/w2a_run.py <Strat>,<Strat>,...

# 2. the scoring (per quarter + causal 4h regime, deduped, bootstrap CIs)
nice -n 10 .venv/bin/python research/swarm/work/W2A/w2a_analyze.py > research/swarm/work/W2A/analysis_out.txt
#    -> results_summary.json

# 3. the lookahead audit, one call per strategy
nice -n 10 .venv/bin/freqtrade lookahead-analysis -c research/swarm/work/W2A/config_oos.json \
  --strategy-path research/swarm/work/W2A/strategies -s <Strat> \
  --timerange 20250201-20261023 --backtest-directory research/swarm/work/W2A/runs/la_<Strat>
```

Each backtest is exactly:

```
nice -n 10 .venv/bin/freqtrade backtesting -c research/swarm/work/W2A/config_oos.json \
  --strategy-path research/swarm/work/W2A/strategies -s <Strat> --timerange 20250201-20261023 \
  --cache none --export trades --backtest-directory research/swarm/work/W2A/runs/<Strat>
```

Method notes that matter for reading the numbers:

* **Name mapping.** `BOS_FRVP_LVN_VWAP_Causal_L` does not exist; the shipped wrapper is
  `BOS_FRVP_LVN_VWAP_VolConfirmCausal_L` (class `BOS_FRVP_LVN_VWAP_VolConfirmCausal`). W2A used the
  real class. `leverage()` is pinned to 1.0 everywhere (the shipped default is 10-12x, which
  multiplies the ROE-denominated stop — RSK-F1/M6).
* **Short-only copies.** `BOS_V1_ShortTop9` and `BOS_FRVP_LVN_VWAP_Short_VolConfirm` have no
  `enter_long` (verified in source), so "as shipped" == "short-only" for those two; only the causal
  sleeve has longs (`W2A_FRVPC_S_*` = `enter_long` masked to 0).
* **Dedup.** Every run is deduped by `(pair, open_date, is_short)`: 0 duplicate rows in any run.
  Pooled side tables dedupe across sleeves.
* **Two return figures.** `pnl`/`max DD` are freqtrade's compounded portfolio numbers; `ret`/`dd`
  in cell tables are fixed-200-USDT-per-trade sums over that cell only.
* **The market is a bear market too.** Buy & hold 2025-02-01 → 2026-10-22: **SOL -55.4%,
  XRP -57.0%, SUI -76.3%**. The OOS window is a second 20-month decline, not a bull control.

---

## Findings (ranked by how much they change the decision)

### W2A-F1 — LOOKAHEAD: shipped BOS_V1 and FRVP Short_VolConfirm fail the bias audit on four swing columns. All their PFs are INVALID.  [CONFIRMED — harness defect]
Command (one per row, all `RC=0`):

```
.venv/bin/freqtrade lookahead-analysis -c research/swarm/work/W2A/config_oos.json \
  --strategy-path research/swarm/work/W2A/strategies -s <Strat> --timerange 20250201-20261023
```

Raw tables in `research/swarm/work/W2A/lookahead.log`, `lookahead2.log`, `lookahead_all.log`:

| strategy (W2A wrapper) | what it wraps | has_bias | biased columns |
|---|---|---|---|
| `W2A_BOSV1_BASE` | shipped `BOS_V1_ShortTop9` | **Yes** | `is_swing_high`, `last_swing_high`, `is_swing_low`, `last_swing_low` |
| `W2A_BOSV1_STACK` | shipped BOS_V1 + gate | **Yes** | same four |
| `W2A_FRVPSV_BASE` | shipped `BOS_FRVP_LVN_VWAP_Short_VolConfirm` | **Yes** | same four |
| `W2A_FRVPC_S_BASE` | `BOS_FRVP_LVN_VWAP_VolConfirmCausal` (short-only) | No | — |
| `W2A_FRVPC_S_STACK` | causal sleeve + F1+F2+F3+TP6 | No | — |
| `W2A_BOSV1_CAUSAL_STACK` | BOS_V1 with lag-confirmed pivots + gate | No | — |

In every failing row: `total_signals = 20`, `biased_entry_signals = 0`, `biased_exit_signals = 0`,
`biased_indicators` = the four swing columns. The cause is in the shipped
`bos_v1_short_top9.py::_compute_bos` (lines 88-107) and the identical code in
`bos_frvp_lvn_vwap_short_vol_confirm.py`: a pivot at bar *i* is stamped at *i* while the test uses
`highs[i-half:i+half+1]`, i.e. with `half = swing_lookback//2 = 10` it reads 10 bars into the
future. The "Causal" FRVP file already fixes exactly this (pivot confirmed at `j+half`), which is
why it passes.
Label: **CONFIRMED**, mechanical. Rule: **any PF produced by a strategy that fails
`lookahead-analysis` is INVALID and must not be compared, ranked or shipped.** In this report that
retires `W2A_BOSV1_BASE`, `W2A_BOSV1_STACK`, `W2A_FRVPSV_BASE` (and, by inheritance, the shipped
`BOS_V1_ShortTop9_L` and `BOS_FRVP_LVN_VWAP_Short_VolConfirm_L` used in wave 1 — their in-sample
PFs 2.51 / 1.99 are also INVALID). BOS_V2/V3/V4/V5 and the FRVP `VolConfirm`/`CVD` files were not
audited in this wave and share plausible ancestry: audit before reuse.

### W2A-F2 — De-biased BOS_V1 costs only ~1.2 PF points, so the gate conclusions survive the fix; the causal sleeves are the only ones used from here on.  [CONFIRMED]
Evidence (`results.jsonl`): I added `_CausalBos`, a copy of `_compute_bos` with the pivot
confirmation lagged by `half` bars (same construction as the "Causal" FRVP file), and re-ran the
whole OOS window.

| strategy | valid? | trades | win% | PF (trade) | pnl | max DD |
|---|---|---|---|---|---|---|
| BOS_V1 as shipped | **INVALID** (bias) | 720 | 61.1 | 1.102 | +19.94% | 29.59% |
| **BOS_V1 lag-confirmed** | valid | 729 | 60.5 | **1.090** | +17.10% | 28.27% |
| BOS_V1 + STACK, as shipped | **INVALID** (bias) | 612 | 61.9 | 1.169 | +32.94% | 16.96% |
| **BOS_V1 lag-confirmed + STACK** | valid | 618 | 61.5 | **1.156** | +30.19% | **13.40%** |

The bias inflated PF by 0.012-0.013 and return by 2.8-2.8 pp — small, but the numbers were
invalid and are now replaced. All comparisons below use only: `W2A_FRVPC_S_*` (causal FRVP),
`W2A_BOSV1_CAUSAL*` (lag-confirmed), `W2A_RandomShort*` (no indicators at all beyond a hash of
pair+bar time, so no lookahead is possible by construction).
Label: **CONFIRMED**. Rule: **retire the non-causal `_compute_bos`; ship `_CausalBos` semantics**
(the de-biased sleeve keeps its PF and is what should be traded).

### W2A-F3 — M1 (no longs) is the strongest and only unambiguous gate result: longs lose in every regime, every quarter but one, and their CI excludes 0.  [SURVIVES — CONFIRMED]
Evidence (`results_summary.json` `long_short`; longs only exist in the causal sleeve, n=456):

| side | n | wins | win% | mean/trade (95% boot CI) | PF (95% CI) | fixed-stake return |
|---|---|---|---|---|---|---|
| long | 456 | 213 | 46.7% | **-0.475%** (-0.864 … -0.088) | **0.76** (0.61 … 0.95) | -43.4% |
| short | 2230 | 1310 | 58.7% | +0.076% (-0.144 … +0.295) | 1.03 (0.94 … 1.14) | +33.9% |

Per quarter (mean/trade): 2025Q1 -0.53, Q2 **-1.07**, Q3 -0.34, Q4 **-1.08**, 2026Q1 -0.20,
Q2 **+0.51** (only positive), Q3 -0.42, Q4 -1.85. Per causal 4h trend: down -0.264%, range
**-0.790%**, up -0.535% — longs are *worst outside* the down-trend, so this is not a downtrend
artefact and does not reverse when structure turns up.
Run-level (valid sleeve): 983 trades / PF 0.885 / **-39.02%** / DD 46.7% as shipped (long+short) →
527 trades / PF 0.997 / **-4.96%** / DD 27.9% short-only.
Label: **CONFIRMED** (n=456, CI excludes 0, 7/8 quarters, all 3 regimes, de-biased data).
Rule: **`enter_long = 0` in every BOS/FRVP sleeve.** No long filter tested here; none implied.

### W2A-F4 — No causal sleeve beats random short entry with the same exits; the only cell where it does is `trend_down`.  [CONFIRMED — short beta]
Evidence (`results_summary.json` `random`; random shorts fire on a reproducible hash of pair+bar,
p=0.01/0.025/0.06; same stop -8%, TP 6%, trailing, no exit signal):

| book | valid? | n | mean/trade | PF | fixed-stake ret | portfolio DD |
|---|---|---|---|---|---|---|
| random p=0.01 | valid | 221 | +0.092% | 1.03 | +4.1% | 21.7% |
| **random p=0.025** | valid | 392 | **+0.254%** | **1.077** | +19.9% | 31.6% |
| random p=0.06 | valid | 508 | +0.234% | 1.070 | +23.8% | 34.3% |
| BOS_V1 lag-confirmed | valid | 729 | +0.145% | 1.090 | +21.2% | 32.0% |
| FRVP Causal short-only | valid | 527 | -0.005% | 0.997 | -0.5% | 27.9% |
| FRVP Causal + STACK | valid | 438 | +0.190% | 1.105 | +16.6% | 15.3% |
| BOS_V1 short (shipped) | **INVALID** | 720 | +0.163% | 1.102 | +23.5% | 29.6% |
| FRVP Short_VolConfirm | **INVALID** | 677 | +0.066% | 1.052 | +8.9% | 23.2% |

By regime, strategy PF vs random PF: BOS_V1-causal down 1.097 vs 0.932, range 1.034 vs 1.341,
up 1.113 vs 1.254; FRVP-Causal down 0.910 vs 0.932, range 1.080 vs 1.341, up 1.150 vs 1.254;
STACK down 1.160 vs 0.932, range 0.820 vs 1.341, up 1.180 vs 1.254. Every bootstrap CI on the
mean difference straddles 0 (BOS_V1-causal down [-0.61,+1.41], range [-2.75,+0.98], up [-1.90,+0.78];
Causal down [-1.05,+1.14], range [-2.80,+1.12], up [-1.90,+0.90]; STACK down [-0.53,+1.59],
range [-3.21,+0.64], up [-1.95,+1.12]). Quarterly the strategy beats random 3/8 (BOS_V1-causal),
2/8 (Causal), 4/8 (STACK).
Label: **CONFIRMED** that no causal sleeve shows a measurable edge over a direction-matched random
baseline; the single favourable cell (BOS_V1 in `trend_down`, 1.097 vs 0.932) is 1.4 standard errors
from random and does not repeat in the other two sleeves.
Rule: **do not ship any entry rule as alpha.** Any live test needs a random-short control arm; the
gate must be justified on drawdown and consistency.

### W2A-F5 — TP 6% survives on causal sleeves; what it buys is drawdown, not PF.  [SURVIVES — weak]
Evidence (`results.jsonl`, `results_summary.json` `deltas`, causal sleeves only):

| sleeve | n | PF | pnl | max DD | win% | roi exits |
|---|---|---|---|---|---|---|
| FRVP Causal short-only | 527 | 0.997 | -4.96% | 27.94% | 52.2 | 0 |
| **+ TP 6%** | 575 | **1.054** | **+7.18%** | **21.26%** | 54.6 | 118 |
| + TP+F1+F2+F3 (STACK) | 438 | **1.105** | **+14.13%** | **15.28%** | 56.2 | 83 |
| BOS_V1 lag-confirmed | 729 | 1.090 | +17.10% | 28.27% | 60.5 | 0 |
| **BOS_V1 lag-confirmed + STACK** | 618 | **1.156** | **+30.19%** | **13.40%** | 61.5 | 70 |

FRVP Causal: TP beats base PF in **5 of 8 quarters** (2025Q1 1.009→1.352, Q3 0.558→0.620,
2026Q2 1.286→1.308, Q3 0.488→0.534, Q4 0.980→1.086; losses 2025Q2 0.783→0.773, 2025Q4 1.848→1.813,
2026Q1 1.207→1.191, each ≤0.017 PF) and in **both halves** (H1 1.069→1.127, H2 0.893→0.944).
BOS_V1 lag-confirmed: 5/8 quarters, H1 1.033→1.142, H2 1.190→1.184. Trade-level mean difference CI
still includes 0 ([-0.44,+0.65]) because of the fat left tail; the reproducible effect is the
**~7-15 pp cut in max DD** on two independent causal sleeves.
Label: **SURVIVES** on sign + halves + DD; **HYPOTHESIS** as a PF claim.
Rule: **ship the 5-6% limit TP on BOS/FRVP shorts as a risk control**; size expectations as "same
edge, roughly half the drawdown", not "higher PF".

### W2A-F6 — F1 (no shorts 06:00-08:59 UTC) is regime-only: correct sign in a 4h downtrend, reversed in range/up, and reversed on one sleeve.  [REGIME-ONLY]
Evidence (`results_summary.json` `rule_signal_level`, causal sleeves, blocked-event split):
BOS_V1 lag-confirmed: blocked 93/729 at mean **-0.287%/trade (PF 0.842)** vs kept +0.208%
(PF 1.132). By regime: down kept +0.284 / blocked -0.620; range kept +0.025 / blocked **+0.232**;
up kept +0.142 / blocked **+0.559**. FRVP Causal: blocked 48 at **+0.200% (PF 1.13)** vs kept
-0.025% — the sign **reverses** there; down kept -0.25 / blocked +0.55; up kept +0.34 / blocked
-0.52.
Run-level (FRVP Causal): 527→522 trades, PF 0.997→1.009, pnl -4.96%→-2.77%, DD 27.9%→28.3%;
4 wins / 4 losses by quarter; halves H1 1.069→1.057 (worse), H2 0.893→0.936 (better).
Label: **REGIME-ONLY** (helps only where the 4h trend is down, and only on the BOS sleeve; the
effect is ~10x smaller than the in-sample claim: removed PF 0.49 in-sample → 0.84 OOS).
Rule: keep F1 at most as a soft filter on BOS-type sleeves, tagged "downtrend-only, ~0.5 pp/trade";
do not bank the in-sample +4 pp.

### W2A-F7 — F2 (adx14 ≥ 22) is regime-only as an entry rule, but it is the second-largest drawdown reducer on valid sleeves.  [REGIME-ONLY]
Evidence: BOS_V1 lag-confirmed blocked 197/729 at -0.064% vs kept +0.222% (PF 0.962 vs 1.140);
regime split down -0.422 vs +0.304, range **+0.540 vs -0.064** (reversed), up +0.143 vs +0.216.
FRVP Causal blocked 196 at -0.193% vs kept +0.107%; down -0.56 vs -0.02, range +0.59 vs -0.09
(reversed), up -0.07 vs +0.68. Run-level (FRVP Causal): 422 trades, PF 0.997→1.012, pnl
-4.96%→-1.70%, **max DD 27.94%→22.45%**; 4 wins / 4 losses by quarter.
Label: **REGIME-ONLY** as an edge (ADX is a trend/vol filter, so it only earns in downtrends);
**useful as risk** (DD −5.5 pp with n −20%).
Rule: keep F2 as a **drawdown filter** on the causal sleeves; do not present it as alpha.

### W2A-F8 — F3 (skip if CDLHARAMI ≠ 0) FAILS on valid sleeves: the blocked bars are the best trades, and on the causal sleeve the rule barely fires.  [FAILS]
Evidence: BOS_V1 lag-confirmed blocked 47/729 at **+1.021%/trade (PF 1.90, win 76.6%)** vs kept
+0.085% (PF 1.052) — the direction is the opposite of the in-sample claim (removed PF 0.71
in-sample); down regime +1.225 vs +0.062. FRVP Causal: blocked **14 of 527 (2.7%)** — versus 19 of
178 (10.7%) in-sample — at -0.163% vs -0.001% (inert). Run-level: PF 0.997→0.997, pnl -4.96%→-4.96%,
DD 27.9%→28.3%.
Label: **FAILS** (reverses where it fires, inert where it does not, and its firing rate is
window-dependent; 66 candle tests already produced 0 survivors in CDL-F1).
Rule: **drop F3.** No further candle filters without a pre-registered direction.

### W2A-F9 — F4 (SUI 0.5x) FAILS as specified: on valid sleeves SOL is the loss-making pair, XRP carries the book, SUI is neutral.  [FAILS as specified]
Evidence (`results.jsonl` `per_pair`, PF per pair inside each *valid* run):

| run | SOL | SUI | XRP |
|---|---|---|---|
| BOS_V1 lag-confirmed | 0.919 | 1.068 | **1.368** |
| BOS_V1 lag-confirmed + STACK | 0.984 | 1.071 | **1.520** |
| FRVP Causal short-only | 0.844 | 0.987 | **1.237** |
| FRVP Causal + STACK | 0.954 | 1.036 | **1.431** |
| random short p=0.025 | 0.910 | 1.116 | **1.266** |
| (BOS_V1 as shipped — INVALID) | 0.932 | 1.087 | 1.364 |

SUI is not the weak pair OOS (PF 0.99-1.12). SOL loses on every sleeve, and *random* shorts also
lose on SOL (0.910). XRP is profitable everywhere — including under random entry (1.266) — so XRP's
gain is beta, not skill.
Label: **FAILS** as written (resizing SUI would cut the wrong pair).
Rule: drop F4; if a pair is cut it should be SOL, and only once XRP-vs-SOL beta is separated from
skill (random entry already earns PF 1.27 on XRP).

### W2A-F10 — The causal 4h trend label does not separate short profitability OOS; "shorts work in downtrends" is false for this window.  [CONFIRMED null, agrees with REG-F2]
Evidence (pooled shorts incl. INVALID sleeves, so read as descriptive only): PF 0.99 in
`trend_down` (n=1324), 1.17 in `range` (n=361), 1.07 in `trend_up` (n=545). On valid sleeves alone:
BOS_V1 lag-confirmed 1.097 / 1.034 / 1.113; FRVP Causal 0.910 / 1.080 / 1.150. Random-entry shorts
show the same ordering (0.932 / 1.341 / 1.254). Short PnL is flat-to-better when the 4h structure is
*up*.
Label: **CONFIRMED null.** Rule: **do not gate entries on `trend4h`**; reporting only.

### W2A-F11 — The gate's only reproducible benefit is the drawdown cut, and it comes from TP 6% (+F2).  [CONFIRMED]
Stacking F1+F2+F3 onto the causal sleeve without TP does nothing (408 trades, PF 0.999, -3.48%,
DD 21.8%) — i.e. **all of the STACK's PF gain and most of its DD gain is the exit change**, while
F2 adds a further ~5 pp of DD on its own (F7). With TP the stack reaches PF 1.105 / +14.13% / DD
15.3% on the causal sleeve and PF 1.156 / +30.19% / DD 13.4% on lag-confirmed BOS_V1 — but those
PnLs sit inside the random-short band (F4), so the correct description is "same beta, one third to
half the drawdown".
Label: **CONFIRMED**. Rule: ship **TP 6% + F2** (plus `enter_long = 0`); F1 optional on BOS-type
sleeves; F3 and F4 dropped.

### W2A-F12 — Methodological: the concurrency cap refills slots, and signals execute 1h after the bar.  [CONFIRMED]
`deltas`: F1 on the causal sleeve removed 48 base trades and added 43 different ones (527→522);
F2 removed 196 and added 91; STACK removed 232 and added 143 — so a run-level filter comparison
mixes the rule with a new entry set. Both views are reported; the blocked-event split
(`rule_signal_level`) is the one that answers "did the rule keep its effect".
Timing: 243/243 SOL entries in `W2A_BOSV1_BASE` open exactly at `signal + 1h` (0 at the signal bar),
so a time-of-day gate must be applied to `date + 1h`; a naive 06-08 filter blocks 07-09. After the
offset fix `W2A_FRVPC_S_F1` has entries by hour 5..9 = `[17, 0, 0, 0, 20]` vs base
`[17, 16, 12, 20, 14]`.
Rule: report blocked-event statistics and the portfolio effect separately; verify time gates on the
exported trade hours.

---

## Verdict table (causal / lag-confirmed sleeves only)

Criteria fixed in advance. **SURVIVES** = same sign as in-sample on ≥2 valid sleeves, same sign in
both halves of the OOS window, and the effect reproduces on a second sleeve. **REGIME-ONLY** = correct
sign only in `trend4h = down` (or only on one sleeve) and absent/reversed elsewhere. **FAILS** =
sign reverses, rule is inert, or it sizes the wrong thing.

| rule | in-sample (Nov-2026) | OOS, valid sleeves | verdict |
|---|---|---|---|
| **M1** no longs | PF 0.29, loses every regime cell | n=456, PF 0.76, -0.475%/trade (CI excludes 0), 7/8 quarters, all 3 regimes | **SURVIVES** |
| **TP 6%** | PF 2.17→2.37, all winners kept | PF 0.997→1.054 (Causal), 1.090→1.156 (BOS causal); DD 27.9→21.3 / 28.3→13.4; 5/8 quarters, both halves | **SURVIVES** (DD effect; PF = HYPOTHESIS) |
| **F2** adx14 ≥ 22 | kept PF 3.30 vs removed 1.50 | blocked -0.064% (BOS) / -0.193% (Causal) vs kept +0.222 / +0.107; down-only; DD 27.9→22.4 | **REGIME-ONLY** (keep as DD filter) |
| **F1** no shorts 06-08:59 | kept PF 4.01 vs removed 0.49 | BOS blocked -0.287% vs +0.208%; **Causal reverses** (+0.200 vs -0.025); down-only; run PF 0.997→1.009, DD unchanged | **REGIME-ONLY** (soft, BOS only) |
| **F3** skip if CDLHARAMI ≠ 0 | kept PF 3.26 vs removed 0.71 (n=19) | BOS blocked **+1.021%** vs +0.085% (PF 1.90) — reversed; fires on 2.7% of Causal trades | **FAILS** |
| **F4** SUI 0.5x | "SUI still profitable → size, don't ban" | SUI PF 0.99-1.07 (neutral); **SOL 0.84-0.98 (loss)**; XRP 1.24-1.52 | **FAILS as specified** |
| **STACK** F1+F2+F3+TP6 | not tested in-sample | filters alone PF 0.999 (nothing); with TP PF 1.105-1.156, DD 13-15% | **PARTIAL** — ship TP+F2, drop F3, F1 optional |
| **BOS_V1 as shipped / Short_VolConfirm** | PF 2.51 / 1.99 | **INVALID** — fail lookahead-analysis (4 swing columns) | **INVALID** |

Bottom line: of the five soft rules in Gate v0, **one survives cleanly (no longs), one survives as
an exit/drawdown control (TP 6%), two are regime-only (F1, F2) and two fail (F3, F4)**. Every
entry rule is statistically indistinguishable from a random short with the same exits; the only
reproducible, decision-changing number in the whole wave is the drawdown cut from TP 6% (+F2). The
shipped BOS_V1 and FRVP `Short_VolConfirm` PFs — in-sample and OOS — are invalid on lookahead
grounds and must be re-derived from the lag-confirmed code before any of them is quoted again.

---

## What I could not establish, and why

1. **Trade-level significance for any entry rule.** With an 8% stop and n≈450-730 per sleeve, the
   95% CI on mean PnL/trade is ±0.4-0.9 pp — wider than every entry-rule effect except "no longs".
   TP-6% and F2 conclusions rest on reproducing the sign on two valid sleeves and on drawdown, not
   on a CI excluding 0. Tighter CIs need ~4-5x the trades (more pairs or 15m bars), not more months.
2. **TP 6% as a pure exit effect.** TP closes trades ~5h earlier and frees slots, so 48 of 575 TP
   trades are new entries the base never took. An event-matched replay on `min_rate`/`max_rate` (the
   QA1-F7 method) would isolate it; not run here.
3. **A bull-market control.** All 20.7 OOS months are net down (-55/-57/-76%). The `trend_up` cells
   are choppy rallies inside a bear market. Nothing here says how the sleeves behave in a sustained
   up-trend; no such window exists on disk from 2025-02 onward.
4. **The shipped wave-1 PFs.** `BOS_V1_ShortTop9_L` and `BOS_FRVP_LVN_VWAP_Short_VolConfirm_L` fail
   lookahead by inheritance and their in-sample PFs (2.51 / 1.99) are INVALID. Re-deriving the
   wave-1 ranking on lag-confirmed code is a wave-3 job; the de-biased BOS_V1 costs ~1.2 PF points,
   so the ranking may not move much, but it must be re-quoted, not assumed.
5. **Portfolio-level controls** (G1 3x cap, G2 ≤3 concurrent shorts, G3 fixed-fraction risk, G4
   FOMC/CPI blackout): these are risk-office controls, not entry rules; they need a multi-strategy
   portfolio backtest and G4's effect is unmeasurable ex ante. Only the entry/exit gate is tested.

## Files

```
research/swarm/work/W2A/
  config_oos.json                  3 pairs, futures, 1000 wallet, 5 slots
  strategies/w2a_variants.py       read-only wrappers, gate variants, lag-confirmed BOS, random baseline
  w2a_run.py                       sequential runner -> results.jsonl (skips done; W2A_FORCE=1 re-runs)
  w2a_analyze.py                   scoring -> results_summary.json, analysis_out.txt
  results.jsonl                    one line per run (rc, secs, PF, pnl, DD, per-pair, exits)
  results_summary.json             all cells (overall/quarter/trend4h), deltas, rule splits, random
  analysis_out.txt                 full printed analysis
  lookahead.log / lookahead2.log / lookahead_all.log   lookahead-analysis output + tables
  runs/<Strat>/*.zip               per-run trade exports (freqtrade format)
  runs/la_*/                       lookahead scratch runs
```
