SIMULATION ONLY

# QA1 — BOS short family: what separates winners, and which exits/filters actually help

Analyst: QA1. Window: 2026-10-24 → 2026-11-22 (30 days, rank phase). No bot, no orders, no credentials touched.
All numbers below come from the scripts listed in §7; each finding cites its script.

## 1. Scope, data and how the family was assembled

Family requested: `BOS_V1_ShortTop9_L`, `BOS_V2_Short_SL4/6/8_L`, `BOS_V1_ShortTop9_VolConfirm_L`,
`BOS_V3_LateTrailMerge_L`.

Only two of the six exist in `phase=='rank'` (`BOS_V2_Short_SL8_L` 55 trades,
`BOS_V1_ShortTop9_VolConfirm_L` 47). The other four exist only in `phase=='matrix'` at leverage 1.0
(`BOS_V1_ShortTop9_L` 55, `SL4` 60, `SL6` 56, `V3` 54). I used **rank rows where they exist and the
matrix-lev-1 runs otherwise**; this is the only way to dissect the requested family and is flagged as a
data caveat, not a leverage question. `BOS_V1_ShortTop9_L` and `BOS_V2_Short_SL8_L` are row-for-row
identical (checked with `build_family.py`), consistent with the charter.

**Dedupe.** The six variants share entries (variant counts per entry: 1×51, 2×9, 3×1, 4×22, 5×31, 6×2).
Pooling all 327 rows to one row per `(pair, open_date, is_short)` gives **116 unique entries**. All
win/loss statistics use these 116. Per-variant tables use each variant's own rows (overlap acknowledged).

Units: `profit_ratio` is return on stake at 1x; summing trades gives stake-units of P&L. PF = gross wins /
gross losses. Fee drag measured from the data is ≈0.095% per round trip (`build_family.py`).

## 2. Family at a glance (per variant, own rows) — `variants_baseline.py`

| variant | n | wins | WR | PF (95% boot) | total | med hold |
|---|---|---|---|---|---|---|
| BOS_V1_ShortTop9_L | 55 | 42 | 76.4% | 2.51 [1.29, 6.24] | +0.645 | 960 min |
| BOS_V2_Short_SL8_L (dup of above) | 55 | 42 | 76.4% | 2.51 [1.29, 6.16] | +0.645 | 960 min |
| BOS_V2_Short_SL6_L | 56 | 42 | 75.0% | 2.44 [1.30, 5.51] | +0.633 | 840 min |
| BOS_V2_Short_SL4_L | 60 | 42 | 70.0% | 2.24 [1.20, 4.36] | +0.606 | 750 min |
| BOS_V1_ShortTop9_VolConfirm_L | 47 | 34 | 72.3% | 2.13 [1.04, 5.16] | +0.479 | 840 min |
| BOS_V3_LateTrailMerge_L | 54 | 42 | 77.8% | **2.67** [1.23, 7.23] | **+0.267** | 360 min |
| deduped family | 116 | 82 | 70.7% | 2.17 [1.34, 3.71] | +0.942 | — |
| all rank shorts (baseline) | 518 | 340 | 65.6% | 2.10 [1.70, 2.63] | +5.270 | — |

Two things stand out before any modelling: (a) **V3 has the highest PF and the lowest total profit**;
(b) **every hard stop/trail variant is within noise of the others** — the variants differ in exit
machinery that, as shown below, mostly never fires.

## 3. Findings, ranked by PF / winning-trade impact

### QA1-F1 — Entry filter `rsi14<=45 AND adx14>=22`: PF 2.17→3.79, but it costs 39 of 82 winners
- Evidence (`thresholds.py`, `final_stats.py`, `last_checks.py`): kept 48 of 116 entries, 43 wins
  (89.6%, Wilson CI 77.8–95.5%), PF **3.79** (bootstrap CI 1.71–14.4), total +0.755 (−20% vs +0.942).
  Lost: 39 winners and +0.187 of profit. Paired bootstrap ΔPF = +1.67, CI **[−0.02, +12.6]**,
  P(ΔPF>0)=0.972. Time-split is stable: H1 24 trades/22 wins/PF 4.31; H2 24/21/3.44.
- Label: **HYPOTHESIS**. RSI survives Benjamini-Hochberg (q=0.022) but ADX does not (q=0.075), the
  conjunction was chosen after seeing the data, the ΔPF interval touches zero, and only 30 days exist.
- Rule: add `rsi14<=45 & adx14>=22` to the entry. **It does not keep the winner count — it nearly halves
  it.** It is a PF/quality trade, not a free upgrade.

### QA1-F2 — `adx14>=22` alone is the cheapest PF gain: PF 3.19 with 98% of the profit and 23 fewer winners
- Evidence (`thresholds.py`, `last_checks.py`): 75 of 116 entries, 59 wins (78.7%, CI 68.1–86.4),
  PF **3.19** (CI 1.75–7.56), total +0.925 vs +0.942 base (−1.8%), 23 winners dropped. Sweep is a
  plateau, not a spike: ADX≥20 PF 2.59, ≥22 3.19, ≥25 3.28, ≥28 3.52, ≥30 3.65.
- Label: **HYPOTHESIS** (same 30-day regime; no OOS).
- Rule: require `adx14>=22`. If the desk must cut winners, this is the best exchange rate
  (−23 winners for +1.02 PF and no lost profit).

### QA1-F3 — Winners are "deep-trend, already-extended" entries; losers are shallow pullbacks in weak trends — and this is market-wide, not BOS-specific
- Evidence (`entry_screen.py`, deduped n=82 wins / 34 losses, Mann-Whitney + BH):
  - `rsi14` 41.1 vs 46.3, AUC 0.326, p=0.0034, **q=0.022**
  - `ret_24h_pct` −2.20% vs −0.53%, AUC 0.309, p=0.0012, **q=0.016**
  - `adx14` 28.9 vs 23.6, AUC 0.641, p=0.017, q=0.075
  - `dist_ema50_pct` −2.06% vs −1.60%, AUC 0.362, p=0.020, q=0.065
  - NOISE: `atr_pct` (p=0.65), `vol_z20` (p=0.12), `body_frac` (p=0.76), `funding_rate` (degenerate:
    only 3 distinct values in the whole file — unusable), `hour_utc` (p=0.31), `pair` (χ² p=0.50).
- Baseline (`variants_baseline.py`): the **same four effects, same direction, in all 518 rank shorts**
  (`rsi14` AUC 0.314 p<1e-4; `ret_24h` 0.357 p<1e-4; `adx14` 0.594 p=0.0004; `dist_ema50` 0.379 p<1e-4;
  `atr_pct` 0.502 p=0.94; `vol_z20` 0.481 p=0.47; 06–11 UTC also worst: WR 51.7%, avg −0.5%, n=118).
- Label: **CONFIRMED as a market-wide short-continuation conditional; NOT family-specific alpha.**
  These features rank *any* short in this window; they do not show the BOS entry is selecting better than
  other entries.
- Rule: use them as a regime overlay (see F1/F2), not as evidence for the BOS thesis.

### QA1-F4 — V3's 2.67 PF is an artefact: its RSI<45 exit silently bans RSI<45 entries, and its wins are 2.5× smaller
- Evidence (`variants_baseline.py`, `final_stats.py`, freqtrade source):
  - V3 avg win **+1.02%** vs V1 **+2.55%**; avg loss −1.33% vs −3.28%; total +0.267 vs +0.645;
    median hold 360 vs 960 min. PF is high because losses are tiny, not because wins are big.
  - Every one of V3's 54 entries has `rsi14` between **45.09 and 62.20** (V1 median 36.2).
  - Mechanism: `populate_exit_trend` sets `exit_short=1` whenever `rsi<45`. freqtrade skips an entry when
    the exit signal is already true on the same candle — `freqtrade/optimize/backtesting.py:1273-1274`
    (`if enter_short == 1 and not any([exit_short, enter_long])`). Verified: **0 of V1's 46 entries with
    RSI<45 appear in V3; all 9 of V1's entries with RSI≥45 appear in V3** (`final_stats.py` check).
  - Only 9 of 54 V3 entries coincide with V1; V3 is a different sample, not a controlled A/B.
- Label: **CONFIRMED** (mechanical, exact counts + source line).
- Rule: **do not rank V3 by PF.** It is a fast-turn, low-payoff strategy that accidentally inverted the
  family's best entry condition. If the desk wants the RSI<45 exit, the entry gate must be decoupled from
  it, otherwise the exit quietly becomes the entry filter.

### QA1-F5 — The entire configured risk/exit apparatus is dead code in this window
- Evidence (`variants_baseline.py`, `exits_sim.py`, freqtrade source):
  - Trailing stop is 2.5% after **+12%** (V3: 2% after **+20%**). **Max MFE in all 327 family rows is
    8.42%**; trades with MFE≥12% = **0**, MFE≥20% = 0. No trailing exit exists in the data (exit reasons
    contain no `trailing_stop_loss`, no `roi`).
  - Hard stop is 8%. **Max MAE is 7.89%**, so the 8% stop never binds: V1/SL8 have **zero** `stop_loss`
    exits. SL6 has 2, SL4 has 7 (those are the only stops that ever fire).
  - `custom_stoploss` (breakeven at +3%/+5%) never runs: `use_custom_stoploss` is absent from all four
    source files; the default is `False` (`freqtrade/strategy/interface.py:85`) and it is only called when
    true (`:460`, `:1551`). No exit reason attributable to it appears.
- Label: **CONFIRMED**.
- Rule: the live exit engine is 100% `rsi<30 or bos==1` (V1/V2/SL*) and `rsi<45` (V3) plus force_exit.
  Either enable `use_custom_stoploss=True`, lower the trail arm to something reachable (2–4%), or delete
  the dead logic so the risk plan does not describe protection that does not exist.

### QA1-F6 — Winners give back ~36% of their best excursion; losers never worked
- Evidence (`exits_sim.py`, deduped): winners' median MFE 2.95% price vs median realised +1.64% price →
  median giveback **1.09pp**, capture ratio **0.639**. Losers: median MFE **1.08%**, median MAE **3.62%**;
  11/34 losers reached +2% at some point, only 3/34 reached +3%. Winners' median hold 360 min vs losers
  1590 min (`last_checks.py`) — winners are exited fast by RSI<30, losers are held.
- Label: **CONFIRMED** (descriptive).
- Rule: this is the only structural route to *more* winners: a profit-lock at +2% would have converted
  11 of the 34 losers into small winners (exact on recorded MFE, see F7).

### QA1-F7 — A fixed take-profit at 5–6% raises PF, keeps all 82 winners, and raises total profit
- Evidence (`exits_sim.py`, exact MFE replay; TP is path-independent because max MAE 7.89% < 8% stop, so
  no stop/TP collision exists in this sample):
  | rule | wins | WR | PF | total |
  |---|---|---|---|---|
  | recorded exits | 82 | 70.7% | 2.17 | +0.942 |
  | TP 3.5% | **84** | 72.4% | 2.24 | +0.947 |
  | TP 5% | 82 | 70.7% | 2.27 | +1.021 |
  | TP 6% | 82 | 70.7% | **2.37** | **+1.106** |
  | TP 2% | **93** | 80.2% | 2.25 | +0.782 |
  TP 2% is the only setting that materially lifts the winner count (+11) but it costs 17% of the PnL;
  TP 5–6% is the best PF/PnL compromise with no winner loss.
- Label: **HYPOTHESIS** — the replay is exact for a limit target on the recorded extremes, but F8 shows
  the benefit is regime beta, and this is one 30-day window.
- Rule: add a 5–6% limit take-profit (or partial at 3%, rest at 6%) instead of relying only on RSI<30.
  If the desk's KPI is literally "PF up and winners not down", TP 3.5–6% is the only rule in this study
  that satisfies it.

### QA1-F8 — "Let winners run" looks spectacular and is pure short beta, not exit skill
- Evidence (`candles_sim.py`, `baseline_exits.py`; bar-by-bar replay on 1h candles, same 8% stop and fees):
  | rule | family entries PF / total | random entries PF / avg |
  |---|---|---|
  | actual (rsi<30 or BOS) | 2.10 / +1.296 | 2.51 / +0.008 |
  | TP 6% | 6.45 / +4.997 | **13.37** / +0.050 |
  | hold 7 days | 9.99 / +9.142 | **20.35** / +0.093 |
  | BOS only | 2.96 / +3.126 | 3.78 / +0.022 |
  Random entries (every 4th hour in the same window, 534 entries) do **better** than the family's entries
  under every rule. The huge "hold longer / target" numbers are the −28% to −31% market, not timing.
- Replay validation honesty: the "actual" replay matches 64% of trades within 0.5pp (median abs error
  0.04pp, corr 0.80), but 34% differ by >1pp, so aggregate replay totals are indicative, not exact.
  The family-vs-random comparison is internally consistent (same simulator both sides), which is what F8
  uses it for.
- Label: **CONFIRMED (baseline)** for "the exit upside is beta"; the replay-total caveat is stated.
- Rule: do not credit exit engineering for the in-window gains; any change that extends hold time will
  reverse in an up-trend. Size it as directional exposure, not alpha.

### QA1-F9 — Tightening the hard stop to 4% does not raise PF (it slightly lowers it)
- Evidence (`exits_sim.py`, paired on 55 identical entries): SL4−SL8 mean delta **−0.0005**, median 0.0000,
  wins 41 vs 42, total +0.618 vs +0.645. The 7 SL4 stop-outs would have closed, under SL8, at
  −4.5%, −4.5%, −3.5%, −4.3%, **+4.2%**, −5.8%, −7.5%. SL4 PF 2.24 vs SL8 2.51.
- Label: **HYPOTHESIS** (n=55, one regime); the *fact* that 8% never binds is CONFIRMED (F5).
- Rule: if the objective is PF, keep 8% (or no stop). If the objective is tail control, 4% caps the worst
  trade at −4.1% versus −7.5%, at the cost of ~0.27 PF. Do not claim it is a performance improvement.

### QA1-F10 — The volume-confirmation overlay subtracts value
- Evidence (`variants_baseline.py`, `entry_screen.py`, `last_checks.py`): VolConfirm PF 2.13 vs base V1
  2.51, total +0.479 vs +0.645. The 26 shared entries are identical. The overlay is not nested: it takes
  21 entries V1 never took (avg **+0.88%**, 13 wins) and misses 29 V1 entries (avg **+1.21%**, 21 wins).
  So the volume gate adds lower-quality trades and loses better ones. `vol_z20` itself is not associated
  with wins (AUC 0.41, p=0.12) and is flat in the 518-short baseline (p=0.47).
- Label: **NOISE / negative**.
- Rule: drop `volume_confirm_short` from the family; it has no support in this sample.

### QA1-F11 — SUI is the weak pair; the "06–11 UTC is bad" effect is one SUI cluster, not a session edge
- Evidence (`final_stats.py`, `last_checks.py`): SUI n=34, WR 64.7% (CI 47.9–78.5), PF **1.35**, total
  +0.139 vs SOL PF 3.24 and XRP 2.75; χ² pair×win p=0.50 (not significant). Dropping SUI → PF 2.98 but
  loses 22 winners and 15% of profit. The 06–11 UTC bucket (n=29, 19 wins, avg −0.26%, total −0.074) is
  driven entirely by 8 SUI trades (−0.194); SOL +0.072 and XRP +0.048 in that bucket are positive.
- Label: SUI drag = **HYPOTHESIS**; the hour filter = **NOISE** (it is a pair artefact; both baseline and
  family show the same hour weakness, but n is small and the sign flips by pair).
- Rule: no session filter. If risk management wants it, cap SUI position size, do not ban hours.

### QA1-F12 — Entries *without* the bearish-confirm pillar did better (shorting into a green bar)
- Evidence (`final_stats.py`): `bar_dir=+1` n=28, WR 71.4%, avg **+1.24%**, total +0.346; `bar_dir=-1`
  n=88, avg +0.68%. In the 518-short baseline the direction effect is absent/mixed (WR 61.6% green vs
  67.3% red), so this is not a market-wide effect.
- Label: **HYPOTHESIS** (n=28, no correction survives, one regime).
- Rule: split the `enter_tag` by whether the bearish-candle pillar was present and re-test; the "confirm"
  pillar may be costing fills on better entries. Do not deploy on this sample alone.

## 4. Direct answer to "raise PF **and** keep/raise the number of winning trades"

No entry filter can do both: the best PF filter (F1) removes 39 of 82 winners, and there is no feature
bucket with zero winners (RSI≥55 still wins 3/6, ADX<15 wins 10/18, SUI wins 22/34). Maximum separation
is AUC 0.36 (RSI) / 0.64 (ADX) — good enough to rank, not to cut cleanly.

Only exit changes can hold the winner count:
- **TP 3.5%**: PF 2.17→2.24, winners **82→84**, total +0.942→+0.947 (all three improve, marginally).
- **TP 5%**: PF 2.17→2.27, winners 82, total **+8%**.
- **TP 6%**: PF 2.17→2.37, winners 82, total **+17%**.
- **TP 2%**: PF 2.17→2.25, winners **82→93**, total −17% (consistency for money).

If the desk will accept fewer winners for a much higher PF, add `adx14>=22` (PF 3.19, −23 winners, −2%
profit) rather than the RSI+ADX conjunction (PF 3.79, −39 winners, −20% profit).

**Recommended program (ranked):**
1. Fix the dead exit code (F5): enable `use_custom_stoploss` or delete it; move the trail arm to a
   reachable level or remove it. Today's risk description is false.
2. Add a 5–6% take-profit (F7). This is the only change that raises PF, keeps winners, and raises PnL.
3. If PF is the priority and winner count is expendable, add `adx14>=22` (F2).
4. Drop the volume-confirm overlay (F10).
5. Do not rank V3 on PF (F4); do not claim the 4% stop improves performance (F9).
6. Treat all of the above as regime-conditional: the same exits applied to random entries in the same
   window do better (F8), and the market fell 28–31% (buy-and-hold SOL −31.5%, XRP −28.5%, SUI −31.1%).

## 5. Source-level explanation of why each pattern appears

- **Low-RSI / negative-24h / below-EMA entries win more.** Entry requires bearish BOS state plus 3 of 4
  pillars (LVN, near-VWAP, bearish candle). Bearish BOS plus near-VWAP is a *breakdown* condition, so the
  signal mechanically fires after price has already fallen; when the fall is deep (RSI 30–45, price >2%
  below EMA50, ADX high) the move continues, when it is shallow (RSI 45–55, ADX ~23) the "breakdown" is a
  pullback inside a range and mean-reverts. The 3-of-4 rule makes shallow, low-quality triggers possible
  because the bearish-confirm pillar is optional (which is also why F12's no-confirm entries appear).
- **Volume spikes at entry are bad.** The family treats high volume as confirmation, but in this window a
  volume spike at a breakdown is often capitulation; the marginal entries it keeps are worse (F10).
- **RSI<30 exit caps winners.** `populate_exit_trend` exits the short when RSI<30 — i.e. exactly when the
  short is most profitable — so it realises 64% of MFE and gives back ~1.1pp. It also explains the
  duration split: winners die fast at RSI<30, losers are held for a median 26h.
- **Trailing never arms.** A 12% price move at 1x is far outside the window's excursion distribution
  (max MFE 8.4%); the same is true for V3's 20% arm. The strategy's headline exit feature is inert.
- **The 8% stop never binds.** Max MAE 7.89% means the stop is decorative in this sample; only the 4% and
  6% variants ever stop out, which is why they differ at all.
- **V3's entry inversion.** The RSI<45 exit is also an entry veto (freqtrade conflicting-signal rule), so
  V3 can only enter on RSI≥45 bars — the opposite of the family's winning condition — and compensates by
  exiting almost immediately. Its PF is a small-loss artefact.
- **custom_stoploss never runs** because `use_custom_stoploss` is unset; the breakeven ratchet that the
  code comments describe does not exist at runtime.

## 6. What I could not establish, and why

- **Whether the BOS entry beats a generic short.** V1 PF 2.51 [1.29, 6.24] vs all rank shorts 2.10
  [1.70, 2.63]: point estimate is 20% better, intervals overlap heavily, n=55, one regime. The candle
  replay suggests family entries are no better than random entries, but that replay only matches 64% of
  recorded trades within 0.5pp, so I will not call it CONFIRMED either way.
- **Any out-of-sample validation.** There are 30 days and one direction. A time split is stable (F1:
  PF 4.31 then 3.44) but both halves are the same downtrend; that is not OOS.
- **Funding-rate effects.** `funding_rate` has only 3 distinct values in `trades.csv` and is effectively
  zero; the merge in `build_trades.py` is not carrying a usable funding series. Cannot test.
- **Path-dependent trailing-stop alternatives.** The recorded `min_rate`/`max_rate` cannot tell whether
  the favourable or adverse extreme came first. I therefore report exact TP-only and stop-only replays,
  and treat trailing results as approximations. The 1h candle replay (F8) is path-aware but has the
  validation gap above.
- **True portfolio interaction.** All variants use `max_open_trades=5`, so the realised trade sets are
  not the raw signal sets (V3 is the extreme case). Cross-variant comparisons are therefore sample
  comparisons, not controlled experiments.
- **Leverage questions.** Out of scope here; matrix rows at 3–18x were not used.

## 7. Reproduction

All scripts under `research/swarm/work/QA1/`, run with `nice -n 10 ~/Downloads/Algotrading/.venv/bin/python`:

- `build_family.py` — assemble and dedupe the family; duplicate check; fee drag.
- `entry_screen.py` — win vs loss feature screen, AUC, bootstrap CIs, BH.
- `thresholds.py` — threshold sweeps, combined filters, logistic coefficients.
- `variants_baseline.py` — per-variant stats, exit reasons, MFE/MAE, 518-short baseline, buy-and-hold.
- `exits_sim.py` — exact TP/stop replays on recorded MFE/MAE; paired variant deltas; SL4 stop-out audit.
- `candles_sim.py` — path-aware 1h exit-rule replay + validation.
- `baseline_exits.py` — random-entry baseline for exit rules; time split; Wilson CIs.
- `final_stats.py`, `last_checks.py` — per-variant filter effect, pair/hour detail, PF bootstrap CIs,
  duration split, filtered TP grid, V3 entry-suppression check.

Outputs: `family_rows.csv`, `family_unique.csv`, `exit_rules.csv` in the same directory.

SIMULATION ONLY
