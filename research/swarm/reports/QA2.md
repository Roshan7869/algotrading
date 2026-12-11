SIMULATION ONLY

# QA2 — BOS_FRVP_LVN_VWAP family: why PF sits near 1, and what to change

Analyst: QA2. Data: `research/swarm/data/trades.csv` phase=`rank`, reconciled against
`trades_lev1.csv` and `research/last30/results_rank.jsonl`. Window 2026-10-24 → 2026-11-22,
3 pairs (SOL/SUI/XRP), 1x leverage. All scripts: `research/swarm/work/QA2/s1..s11*.py`.
Nothing was run against an exchange; backtest JSONL/CSV + pandas only.

## 0. Data reconciliation (matters for every number below)

`trades.csv` `phase=="rank"` holds **749 rows / 15 runs**, but `results_rank.jsonl` scored
**20 strategies**. Five strategies were mis-filed into `phase=="matrix"` at `leverage==1`
(same window, verified `open_date` range 2026-10-24 → 2026-11-22):
`BOS_FRVP_LVN_VWAP_Short_VolConfirm_L` (42), `BOS_V1_ShortTop9_L` (55), `BOS_V2_Short_SL4_L` (60),
`BOS_V2_Short_SL6_L` (56), `BOS_V3_LateTrailMerge_L` (54) = 267 rows.
`s10_final.py` recomputes on the reconciled 1016-row 1x pool. **The variant in the question
(`Short_VolConfirm`) is precisely one of the missing five — it is absent from `trades.csv`'s rank
phase, which is why a naive family pass over `trades.csv` never sees the PF 2.4 member.**
(`V5_Hyperopt_VolConfirm` and `V1_ShortTop9_VolConfirm` are *not* duplicates, but their post-filter
subsets collapse to the identical 32 trades — see F12 warning.)

Dedupe map (`s2_family.py`, signature = (pair, open_date, is_short) tuple per strategy):
7 names → **5 distinct trade sets**. `CVD == VolConfirm` (52 rows, identical),
`CausalLev == Causal` (54 rows, identical). Unique sets: VolConfirm 52, Causal 54, ATR 90,
ATRNoChase 78, Short_VolConfirm 42.

| strategy | n | WR | PF | mean | sum | longs/shorts | maxDD |
|---|---|---|---|---|---|---|---|
| VolConfirm (= CVD) | 52 | 55.8% | 1.29 | +0.42% | +22.1% | 13/39 | 4.77% |
| VolConfirmCausal (= CausalLev) | 54 | 53.7% | 1.23 | +0.34% | +18.2% | 14/40 | 4.82% |
| VolConfirmCausalATR | 90 | 41.1% | 1.01 | +0.01% | +1.1% | 24/66 | 6.95% |
| …ATRNoChase | 78 | 39.7% | 0.84 | −0.16% | −12.8% | 24/54 | 5.67% |
| **Short_VolConfirm** | 42 | **73.8%** | **2.38** | +1.00% | **+42.2%** | 0/42 | **2.48%** |

## 1. Findings, ranked by impact on PF / winning-trade count

### QA2-F1 — The longs are the entire "PF near 1" story. PF 0.23, 24 of 102 unique entries, all of the loss.
Evidence (`s4_stats.py` / `s6_filters.py`, pooled 4 unique sets, deduped by entry = 102 unique):
shorts n=78, 42 wins, WR 53.8% [42.9,64.5], **PF 1.98 [1.18,3.44]**, sum **+62.4%**;
longs n=24, 4 wins, WR **16.7% [6.7,35.9]**, **PF 0.23 [0.02,0.65]**, sum **−32.0%**.
Row-level (dups not removed, 274 rows) the same split is 75 longs at WR 21.3% / PF 0.27 /
−97.9% vs 199 shorts at 55.3% / PF 1.65 — the longer count is duplicated entries, the direction
split is the same. Every single family name shows it:
VolConfirm longs PF 0.28 vs shorts 1.99; Causal 0.27 / 1.90; ATR 0.27 / 1.48; NoChase 0.27 / 1.28.
Mechanism (`bos_frvp_lvn_vwap_vol_confirm.py:321-341`): the long branch is the mirror of the short
branch (`long_partial_confluence` = bullish BOS + 3-of-4 bullish pillars + `volume_confirm_long`)
but the exit is asymmetric in the wrong direction — longs must survive to RSI>70 or a bearish BOS,
which in a down-trending tape never arrives: the 19 `rsi_ob_or_bearish_bos` exits are **100% losers,
mean −3.36%, held 35 h on average** (the longest hold in the book, `s4_stats.py`).
Label: **CONFIRMED** (survives bootstrap vs the direction-matched baseline and is consistent across
all 4 independent trade sets).
Rule: `can_short = True`, delete `populate_entry_trend`'s long block. Family pooled PF 1.29 → 1.98
with 42 of 45 wins retained.

### QA2-F2 — The ATR variant's stop is ~4x *tighter* than the 8% it replaced, and it re-classifies 23 of 42 good RSI exits into −2.4% stop-outs.
Evidence (`s8_atr.py`, `s9_fix.py`): ATR enters a **superset** of Causal (90 ⊇ 54, 0 Causal entries
missing). Initial stop = `2*ATR14` at entry, mean **2.14% price** (p10 1.32 / p50 2.07 / p90 2.79),
vs the parent's `stoploss=-0.08` = 8% price at 1x. Hold time collapses 25.5 h → 11.1 h.
Exit re-classification on the **54 identical entries**:
19/42 `rsi_os_or_bullish_bos` survive; **12 become stop_loss, 11 become trailing_stop_loss**;
on those 54 entries ATR PF 1.20 vs Causal 1.23 — the exits are roughly neutral *on shared entries*.
The PF damage is in the trades the freed slots allow: the 36 entries ATR takes that Causal does not
are WR 27.8%, **PF 0.73, sum −9.9%**. That cohort is what drags 90-trade PF to 1.01.
Second, a genuine design bug (`bos_frvp_lvn_vwap_vol_confirm_causal_atrstop.py:86,192-198`):
`trail_arm_atr = 1.5` but the trail width is `k = atr_k = 2.0*ATR`, so the moment the trail arms the
stop sits **0.5·ATR (≈0.54%) on the losing side of entry** — any stall after a 1.6% favourable move
is booked as a small loss. Observed: trail exits capture **19.6% of a 3.40% MFE**, giving back
2.73% each (`s9_fix.py`).
Label: **CONFIRMED** for the stop-width mechanism (arithmetic from the source + matched-entry
re-classification); **HYPOTHESIS** for the "freed slots admit bad trades" half (slot ordering is
unobservable in this data).
Rule: `trail_arm_atr` must be ≥ `atr_k` (arm at 2.0–2.5·ATR when the trail is 2.0·ATR), or set
`atr_k = 1.0` with `trail_arm_atr = 1.5`. Do not ship ATR at k=2.0/arm=1.5.

### QA2-F3 — NoChase deletes the *best* cohort. The 1–3 ATR 24 h fall band is the edge, not the trap.
Evidence (`s9_fix.py`, per-row `fall = -ret_24h_pct/atr_pct`): on ATR shorts (n=66) the chase rows
(n=25) are mean **+1.46%, PF 3.40, sum +36.6%**; the non-chase rows are mean **−0.24%, PF 0.77**.
Removing them costs ATR shorts +26.9% → NoChase shorts **+12.9%** (PF 1.48 → 1.28), and on the
pooled unique set the same band is n=26, WR 69%, **PF 3.30 [1.35,11.76]**, +41.7%, and holds in both
halves of the window (1H PF 2.68 / 2H PF 3.83, `s11_validate.py`).
For longs the same band is −0.72% — the filter is directional, not universal.
Mechanism: `fall ∈ (1,3] ATR` ≈ "the down-move is real (>1 ATR) but not exhausted (<3 ATR)" —
momentum continuation. NoChase (`…atrstop.py:208-219`) forbids exactly that state, i.e. it forbids
shorting strength-into-weakness and leaves only the exhausted (>3 ATR, PF 1.32) and flat (<0, PF 1.06)
cases.
Label: **CONFIRMED** (bootstrap vs baseline, both halves, arithmetic re-derivation of the strategy's
own rule).
Rule: invert it — require `-(close-close[24])/atr14 ∈ (1,3]` on the short side; drop NoChase as written.

### QA2-F4 — Short_VolConfirm's PF 2.38 is a *loss-reduction* result, not a profit result; and it is NOT better exits on the same entries.
Evidence (`s3_dir.py`, `s10_final.py`): gross profit/gross loss — VolConfirm all 99.0/76.9;
VolConfirm shorts-only **90.1/45.3** (PF 1.99, net +44.8%); Short_VolConfirm **72.9/30.7**
(PF 2.38, net **+42.2%**). SV *earns less* (GP 72.9 < 90.1) and *loses less* (GL 30.7 < 45.3);
net is 2.6 points **worse**, max DD halves (4.77 → 2.48).
On the 24 entries both files took, SV was **worse**: mean +0.73% vs +1.47%, PF 1.95 vs 2.36
(exit reasons differ on 22 of 24). SV's edge is entirely selection: the 18 entries SV alone took are
PF 3.01 (+1.38% mean), while the 28 VolConfirm entries SV skipped are PF 0.74 (−0.47%, 13 of them
longs). Those 18 are *re-entries* that VolConfirm never reached because it was still holding — SV
exits at RSI<35 vs the parent's RSI<30 (`bos_frvp_lvn_vwap_short_vol_confirm.py:262`).
Label: **CONFIRMED** (gross P/L decomposition is exact); the "re-entry timing" attribution is
**HYPOTHESIS**.
Rule: none directly — but stop crediting SV's exits. SV's real content is F1 (short-only) plus
7.5 RSI points of earlier exit; a 42-trade sample carrying +42% on that is fragile.

### QA2-F5 — Entry RSI separates wins from losses more sharply than anything else. RSI14 ≤ 45 → 71% WR / PF 2.57.
Evidence (`s5_feats.py` wins-vs-loss t-test, BH-corrected over 14 features; `s11_validate.py`):
shorts entered with `rsi14 ≤ 40` n=42, 31 wins, WR 73.8% [58.9,84.7], **PF 2.76 [1.33,7.21]**;
`40–50` n=20, WR 40.0%, PF 1.36; `50–70` n=16, WR 18.8%, PF 1.22. Baseline shorts PF 1.98.
`rsi14 ≤ 45` n=52, 37 wins, 71.2% [57.7,81.7], PF 2.57 [1.39,5.39]. Both halves: 1.62 / 3.36.
Mechanism: the exit is `rsi < 30 | bullish BOS`. Entering at RSI 38 puts the profit-taking exit 8
points away and it fires while price is still falling; entering at RSI 55 means the trade must first
travel 25 points of oscillator against the exit trigger, by which time the BOS has usually flipped.
Label: **CONFIRMED** as an observation (BH-significant, both halves, out-of-family replication in
F11); **HYPOTHESIS** as a mechanism — part of it is the exit rule, so it is not a free-standing
"oversold" edge.
Rule: gate shorts on `rsi14 <= 45` (not `<= 40`; 40 costs 10 trades for +0.19 PF).

### QA2-F6 — Volume confirmation must be *positive* z, not just "above a 24 h mean".
`s5_feats.py` bands on unique shorts: `vol_z20 ≤ 0` n=19, WR 31.6%, **PF 0.19, −42.2%**;
`vol_z20 > 0` n=72, WR 56.9%, PF 2.61 [1.52,4.75], +76.2%. The source's test is
`volume*1.1 > volume_ma24` (`…vol_confirm.py:262`), which passes plenty of low-participation bars —
19 of 78 shorts came in on a *below-median* volume bar and those 19 lost 42% of stake.
Label: **CONFIRMED** (both halves 1.75 / 3.44; BH 0.004).
Rule: replace with `vol_z20 > 0` in the volume-confirm function.

### QA2-F7 — High-ATR entries are pure loss. ATR% > 1.6 → PF 0.56 and 0.00 in the top two buckets.
`atr_pct` bands (unique shorts): ≤0.8 n=39 PF 3.09; 0.8–1.2 n=88 PF 1.53; 1.2–1.6 n=58 PF 2.41;
1.6–2.2 n=10 PF **0.56**; >2.2 n=4 PF **0.00**, −6.33% mean. Combined the 14 trades above 1.6% ATR
cost −32.5% of stake on a 1.3–3.0% stop — the stop is ATR-scaled so volatile entries take enormous
risk for the same signal quality.
Label: **CONFIRMED** for the sign (BH 0.004); n=14 in the bad bucket, so treat the magnitude as
indicative.
Rule: `atr_pct <= 1.6` entry filter (or size down when ATR% > 1.6).

### QA2-F8 — Don't enter after the dump is already 3%+ deep on 24 h.
`ret_24h_pct` bands (unique shorts): < −6% n=20 PF 0.47; −6…−3 n=38 PF 0.90; **−3…0 n=102 PF 3.34**;
0…+3 n=31 PF 1.08; > +3 n=8 PF 0.00. This is the *coarse* version of F3 and is not redundant with it:
F3 uses ATR-normalised fall, F8 uses raw percentage, and the stack test shows adding F8 to F3-style
filters still adds (+0.5 PF on 30 trades) — but that subset is small, so I keep the ATR-normalised
form (F3) as the shipped rule and F8 as corroboration.
Label: **HYPOTHESIS** (direction consistent, both halves, but the bucket edges are in-sample).
Rule: `ret_24h_pct > -3` (equivalent to F3's `<3 ATR` cap at typical ATR).

### QA2-F9 — SUI is the only pair that loses money short, and it carries 40 of the 75 longs.
Per pair (`s4_stats.py`): SOL PF 2.04 (+61.8%), XRP 1.69 (+55.2%), **SUI PF 0.53 (−88.5%)**.
Shorts only: SOL 2.39, XRP 2.28, **SUI 0.92** (−7.3%). SUI also absorbs 40/75 longs at 15% WR.
Short-only minus SUI: n=55, WR 58.2%, **PF 2.95 [1.60,6.21]**, +65.5% — the single largest
single-condition gain available. Under the full stack SUI is still the laggard (PF 1.34 vs 5.18 SOL,
10.18 XRP).
Label: **CONFIRMED** as a fact about this window; **NOISE-risk** as a permanent rule — 30 days, one
regime, and SUI's longs are the real cause (see F1). Ship it as a *size* rule, not a ban.
Rule: `leverage/pair_whitelist` — cap SUI at 0.5x stake while SUI short-PF < 1.0 on a rolling 30 d.

### QA2-F10 — Exit-side: two leaks, one worth fixing (the trail), one not the problem (the stop).
Exit economics, deduped family rows (`s9_fix.py`):

| exit | n | MFE | realised | capture |
|---|---|---|---|---|
| rsi_os_or_bullish_bos | 45 | 4.02% | +2.03% | 50.6% |
| trailing_stop_loss | 24 | 3.40% | +0.67% | **19.6%** |
| stop_loss | 24 | 0.80% | −2.27% | — |
| rsi_ob_or_bearish_bos (long exit) | 6 | 1.41% | −3.69% | — |

Stop-outs are **not** premature: their mean MFE over the whole (censored) trade life is 0.80%, i.e.
they never went anywhere. A fixed stop/target grid (`s7_exits.py`, bounds from `mfe/mae`, shorts)
peaks at PF 2.14 (stop 4% / target 6%) vs 1.98 realised — a ~8% relative improvement, inside the
noise of 78 trades. **Widening the stop is not the win.**
The trail is: 24 exits gave back 2.73% each = **65.5% of stake** left on the table, against a
+33.7% family total. Recovering half of that give-back moves the deduped family from +33.7%/PF 1.28
to **+66.5%/PF 1.59** (`s9_fix.py`).
Label: **CONFIRMED** for the give-back measurement; **HYPOTHESIS** for the recovery (a trail cannot
recover half the give-back without knowing the peak; it is an upper bound on the fix, and `mae/mfe`
are censored at exit so re-simulating a wider stop from this file is invalid).
Rule: (a) ATR trail `atr_k` 2.0 → 1.0 with `trail_arm_atr` 1.5 → 2.0 (arm *after* the trail can no
longer be a loss); (b) delete the `rsi_ob_or_bearish_bos` long exit — moot once F1 removes longs;
(c) leave the initial stop alone.

### QA2-F11 — The stack: PF 3.53 [1.81,8.57] on 46 trades, 34 wins — PF up, win *count* down.
`s11_validate.py`, unique entries: `shorts & rsi14<=45 & vol_z20>0 & atr_pct<=1.6`
n=46, WR 73.9%, **PF 3.53, CI [1.81,8.57]**, sum +69.8%, 34 wins vs 42 for plain short-only
(78 trades). Add `ret_24>−3` (F8): n=30, WR 76.7%, PF 5.15 [2.30,18.9], +59.8%, 23 wins;
then `pair!=SUI`: n=23, PF 7.11 — **do not ship that**: 23 trades, CI [2.8,39].
Halves: 1H PF 1.68 (n=19), 2H PF 5.84 (n=27) — the effect is **concentrated in November**, so the
high PF is partly regime.
Out-of-family replication (`s10_final.py`): `BOS_V1_ShortTop9_VolConfirm_L` PF 2.13 → 3.09 (n=32,
84% WR); `BOS_V5_Hyperopt_L` PF 1.31 → 5.28 (n=19); `…ATRNoChase_L` PF 0.84 → 2.62 (n=26, −12.8% →
+26.4%). Consistent sign in four independent strategies = the filters are not family-specific.
Label: **HYPOTHESIS** — BH-corrected and CI-clear of 1, but selected on the same 30 days it is scored
on, and the win-count trade-off is real.
Rule: ship `rsi14<=45 & vol_z20>0 & atr_pct<=1.6` as a *confluence* filter (it removes losing trades,
it does not find new ones). If headcount matters more than PF, ship only F1 + F3, which keep 78
shorts at PF ~2.

### QA2-F12 — Weekday/hour and candle-pattern effects in this window are NOISE. Do not encode them.
`weekday` looks spectacular (`s5_feats.py`: Mon PF 0.18, Thu PF 11.06, Fri 4.75) and `hour_utc`
block 2 (02–05 UTC) PF 0.17. Both are the *same* effect as F1/F9 seen through a calendar key — the
Nov drawdown and the SUI longs cluster there — and 7 buckets × 3 pairs leaves ≤35 trades per cell.
`grep`-level check: no mechanism in the strategy source reads weekday/hour. Separately, after the
F11 filter, `BOS_V5_Hyperopt_VolConfirm` and `BOS_V1_ShortTop9_VolConfirm` collapse to the
**identical 32 trades** (verified set equality), so any post-filter comparison of those two is
double-counting.
Label: **NOISE**.
Rule: none.

## 2. What I could not establish

- **Whether a wider stop helps.** `mae_price_pct`/`mfe_price_pct` are censored at the actual exit, so
  any "what if the stop were 4%" back-calculation from this file is invalid (I only report the
  bracketed grid in F10 as a bound, not a result). Needs a re-run with `stoploss` swept.
- **Whether the RSI-45 filter is an entry edge or an exit artefact.** It is entangled with the
  `rsi<30` exit; separating them requires a backtest with the exit held fixed.
- **The 18 SV-only re-entries.** Slot/ordering effects are not recoverable from a trade list; I can
  show they exist and are profitable (PF 3.01) but not why freqtrade chose them.
- **Anything about `matrix` leverage** — out of scope here by charter (leverage questions only).
- **Out-of-sample behaviour.** Every filter in F5–F11 was chosen on the same 30 days it is scored on.
  The half-split in F11 is the only stability check; a 60-day re-run on a different regime is required
  before these become strategy code rather than hypotheses.

## 3. Answers to the two questions, in one line each

- **Why most sit near PF 1:** because 5 of the 7 names are one strategy ± one filter, all long+short
  on 3 pairs in one down-trending month. The longs (PF 0.27) and SUI (PF 0.53) drag every member to
  ~1.0, and the two variants that were supposed to help — the ATR stop (F2) and NoChase (F3) — each
  remove or re-time the profitable part.
- **Why Short_VolConfirm reaches 2.38:** it deletes the long side entirely (PF 0.27 cohort → gone,
  halving gross loss 45.3 → 30.7 and DD 4.77 → 2.48) and its RSI<35 exit frees the slot 7 points
  earlier, admitting 18 re-entries that happen to be PF 3.01. Gross profit actually *falls*
  (90.1 → 72.9); PF rises because the denominator falls faster.

## 4. Concrete patch list (priority order)

1. `populate_entry_trend`: delete the long block. (`can_short` already True.) → family PF 1.29 → 1.98.
2. `_compute_volume_confirm`: `vol_z20 > 0` instead of `volume*1.1 > volume_ma24`.
3. Entry gate: `rsi14 <= 45`, plus `atr_pct <= 1.6`.
4. Invert NoChase: require `-(close-close[24])/atr14 ∈ (1,3]` for shorts.
5. `…atrstop.py`: `atr_k = 1.0`, `trail_arm_atr = 2.0` (never arm a trail that is wider than the move).
6. `pair_whitelist`/stake: SUI at ≤0.5x until its rolling short PF is > 1.
7. Leave the initial stop and the RSI exit alone; they are the best-behaved parts of the system.
