SIMULATION ONLY

# SYNTHESIS_W1_v2 — corrected wave-1 synthesis (W2G resolutions + W2A out-of-sample)

Author: SYN2 (wave-1 correction pass). Supersedes SYNTHESIS_W1.md, which is kept unmodified as
the audit trail. Inputs: SYNTHESIS_W1.md (original), W2G.md (adversarial review, F1-F17),
W2A.md (out-of-sample 2025-02-01 → 2026-10-23), and the eight reviewer reports
(QA1 QA2 QA3 CDL RSK REG NEWS ARC).

What this file does:
1. Resolves every W2G finding (table in Part A). Every W2G number was re-measured before
   acceptance; its citations are self-reports. Commands are quoted in Part A and in the
   reproduction block at the end. Corrections I made to W2G (and to W2A) are listed in Limits.
2. Folds in the W2A out-of-sample verdicts, including the lookahead invalidation of the
   shipped BOS_V1 and FRVP Short_VolConfirm code (Part B).
3. Rewrites the in-sample Part 1, the mechanical findings, and the Market-Aware Gate (Parts C-E)
   under the corrected method: mean-aggregation pre-registered, keeper range published,
   significance carried per row, leverage default 1x, risk sized from the stop actually in force.
4. Every BOS-derived wave-1 number is marked **PENDING BOSFIX re-score** — a separate worker is
   re-running them on de-biased (lag-confirmed) code.

Status labels used: CONFIRMED (reproduced by me or mechanically evidenced), HYPOTHESIS
(in-sample only), REGIME-ONLY (sign holds only in one regime/sleeve), FAILS (sign reverses,
inert, or sizes the wrong thing), INVALID (produced by code that fails lookahead-analysis),
PENDING BOSFIX (number exists but is derived from non-causal code and awaits re-scoring).

---

## Part A — Resolution of W2G findings (F1-F17)

Re-measurement environment: read-only pandas over existing result files; no freqtrade backtests
were run for this document. Base commands (all executed, all `nice -n 10`):

```
.venv/bin/python research/swarm/work/SYN2/rm1_pool.py        # pool, keepers, filters, hours, stops, longs
.venv/bin/python research/swarm/work/SYN2/rm2_selfreports.py  # QA1 simulator, permutation+BH, CIs, probe, REG funding
.venv/bin/python research/swarm/work/SYN2/rm3_w2a_reg.py      # W2A summary spot-checks, longs by regime cell
.venv/bin/python research/swarm/work/SYN2/rm4_heat.py        # portfolio heat (all-3-pairs-short), W2A rule splits
```

| W2G id | Verdict | What changed | Evidence (re-measured) |
|---|---|---|---|
| F1 "random beats family" | **ACCEPTED** | Claim struck. Part 5 no longer offers "each rule must beat random" as a branch; the gate becomes one pre-registered OOS expectancy test against a random-short control arm. W2A then ran that test: no causal sleeve beats random shorting with identical exits, in-sample or OOS. | Re-ran QA1's own simulator (`rm2`): random 534 entries, per-pair PF **4.83 / 1.53 / 1.17**, mean-of-pairs 2.51, **pooled 2.01**, avg +0.804%/trade; family same rule **PF 2.10, avg +1.118%/trade**. The 2.51 came from `agg(...pf=("pf","mean"))` at baseline_exits.py:88 vs pooled at :99 — reproduces exactly. W2A-F4 OOS: random p=0.025 +0.254%/trade PF 1.077 vs best causal sleeve +0.190% — CIs straddle 0. |
| F2 unstated dedupe keeper | **ACCEPTED** | Dedupe rule pre-registered: **mean-aggregation** of `profit_ratio` across sleeves per (pair, open_date, is_short) event. The file-order keeper is retained only as the W1 audit trail. Every PF is now published with the keeper range and 2 significant figures. | `rm1`: file-order 178/120 PF **2.65**; mean-agg PF **2.73**; sorted-by-(open_date,strategy) 118 wins PF **2.52**; min-PR 107 wins PF **1.65**; max-PR 136 wins PF **4.46**. Keeper sleeve composition confirmed pathological: V3 35, ATR 21, NoChase 20, V4 20 vs V1 12. |
| F3 G2 contradicts RSK-F5 | **ACCEPTED** | G2 rewritten: one process, ≤**2** concurrent different-pair shorts (never 3), gross notional ≤**1.0×** equity at 10% stake, and the stop the notional is measured against is stated per sleeve. Old "≤3 shorts, ≤3× equity" struck. | `rm4` per-strategy heat: V1/SL8/V5 have all three pairs short **213 h = 29.6%** of the 720 h window (reproduces RSK exactly; V4 is worse at 40.6%). Pooled across strategies 87.2% of hours — the cap binds or the book is one factor bet most of the time. |
| F4 06-08 rule fitted | **ACCEPTED** | F1 demoted to **REGIME-ONLY** (BOS sleeves, downtrend only, ~0.5 pp/trade). QA3-F4 is no longer cited as corroboration — the windows differ. W2A independently found it regime-only and sign-reversed on the causal FRVP sleeve. | `rm1`: 06–08 removes 20 trades (8 wins, PF 0.49, −0.236); QA3's actual 06–11 bucket removes 40 trades at **PF 1.21 (+0.105) — profitable, not a filter**; hour 08 alone is 13 trades, 4 wins, −0.168; inside 06–08 XRP is +0.061 (PF 1.85), SUI −0.177, SOL −0.120. W2A-F6: blocked −0.287% (BOS-causal) but FRVP-Causal blocked **+0.200% vs kept −0.025% (reversed)**; regime split helps only in 4h downtrends. |
| F5 no CI/p-value; correction inverts ranking | **ACCEPTED** | p/q and the joint cost row added to every filter verdict. In-sample BH survivors are 06–08 and harami only; adx and no-SUI fail the document's own screen and are demoted to unconfirmed preferences. (W2A then killed harami OOS — see F8 row below and Part B.) | `rm2` permutation (4000 draws, one-sided, random same-size subsets) + BH at q=0.10: 06–08 p=0.0002 **q=0.002 PASS**; harami p=0.0050 **q=0.020 PASS**; adx≥22 q=0.129 FAIL; noSUI q=0.111 FAIL; atr≤1.6 q=0.111 FAIL; ret24>−3 q=0.211 FAIL; rsi≤45 q=0.544 FAIL; vol_z20>0 q=0.957 FAIL. Same pass/fail set as W2G; my draw values differ slightly (Limits). Joint row (`rm1`): F1+F2+F3+F4 keeps n=64 (36%), PF 7.71, sum +1.199 vs +1.974 unfiltered (**−39% of PnL**); +ret24 n=45, +0.788 (−60%). |
| F6 DSR never mentioned | **ACCEPTED** | One DSR line added to Parts 1 and D: underlying book DSR 0.753 at the mildest trial count (13); nothing in wave 1 clears a deflation gate; every rule conditional on wave 2. Wave 2 ran and nothing cleared it there either. | RSK-F8 table (not re-runnable without the validation toolkit; quoted): top-5 DSR 0.605–0.753, deduped book 0.753 < 0.95. |
| F7 G1 relaxes RSK default | **ACCEPTED** | G1 rewritten: **default 1x**; V3 at 1x; SL4-class at 3x; 6x is a hard ceiling only for the V1-family/FRVP and only after the price-denominated stop re-run (RSK rec 7). The cost of 3x is now stated: 47.6% of trades stop out and only 80% of the price-space edge is retained. | RSK-F1 (quoted, mechanically sourced): edge per notional retained 100/80/44/18/9% at 1/3/6/12/18x; stop-exit share 3.4%→47.6% at 3x. |
| F8 G3 stop arithmetic wrong | **ACCEPTED** | G3 rewritten: risk-per-trade = stake × the stop **actually in force in that sleeve**, sized from realised MAE, never from the wrapper constant. Stops in force measured and published per sleeve. | `rm1`: pooled 1x stop_loss exits — matrix@1x n=9 median PR −4.1% (the LevWrapped −4%); rank n=72 median PR −2.4% (≈−2.27% price), min −15.2%; per-strategy medians SL6 −6.1%, SL4 −4.1%, ATR/NoChase −2.1% (2×ATR), plus the 15% stat-arb and the never-binding 8% — ≥5 distinct policies confirmed. At 10% stake the rank sleeves risk 0.2–0.8% (ATR) up to 0.8%+ (8% stop), not the flat 0.2–0.4% the old G3 implied. |
| F9 M2 counterfactual wrong | **ACCEPTED** | "Counterfactual PF 0.03" struck; "expect retire" struck. The co-fire defect itself is kept (independently evidenced). Vector family verdict changed to: never traded in wave 1; unblocked sign **not evaluable**; fix then re-rank. | `rm2` re-measured QA3's own artefact (`work/QA3/bt/backtest-result-2026-11-23_13-16-21.zip`): 15 trades, 4 wins, **PF 0.479**, sum profit_ratio −3.71%, −11.13 USDT; **10 of 15 open and close on the same bar at exactly −0.100%** (fee only); 13/15 exit `beacon_target_long`. The probe tested enter-and-exit-on-one-candle, not the exit logic. |
| F10 filters never scored jointly | **ACCEPTED** | Joint row and PnL/winner cost published next to the individual rows (see F5 row above). W2A then measured the same stack OOS: filters alone do nothing (408 trades, PF 0.999); all the stack's PF gain is the TP exit. | `rm1` joint row (n=64, PF 7.71, −39% PnL) + W2A results.jsonl (`W2A_FRVPC_S_STACK_F1F2F3`: 408 trades, PF 0.9993, −3.48%). |
| F11 C1 funding closure premature | **ACCEPTED (PARTIAL)** | C1's "NOISE (duplicate-row artefact)" downgraded to **OPEN**. The denominator (138, not 178) is now stated; the surviving PF gap (2.97 vs 2.28) is reported as open, not closed; the "halves flip" is identified as one 8-trade cell. The funding question cannot be closed on this pool — REG never classified the 40 matrix@1x events. No funding gate is shipped. | `rm2` on `work/REG/trades_regime.csv` deduped: rank shorts 518 rows → **138 events**; fund≥0 n=93 PF **2.97** wr 64.5%, fund<0 n=45 PF **2.28** wr 64.4%; H1 fund_neg **n=8** PF 17.08 vs H2 fund_neg n=37 PF 1.99 — the "flip" is the n=8 cell; H2 (n=69) agrees with REG's direction. |
| F12 ARC dropped; G2 unenforceable | **ACCEPTED** | Enforcement row added to the gate (Part D): freqtrade has **no cross-bot netting**; the docs state "you can't run 2 bots on the same account with leverage"; the REST surface is `/status`, `/stopbuy`, `/forceexit`. G2 is only shippable as (a) a single bot multiplexing sleeves, or (b) one account/subaccount per pod plus an external aggregator. Unenforceable rules are removed or marked NOT ENFORCED with a named owner requirement. | ARC Part C (quoted; verified against the local docs tree by ARC). |
| F13 M1 denominator wrong | **ACCEPTED** | M1 reworded: raw 231 rows PF 0.29 → **deduped 122 events, 29 wins, PF 0.25**, negative in **9 of 10** deduped regime cells (the exception is n=4, not the raw-row 8/10 with n=2 and n=4 exceptions). Conclusion unchanged and now OOS-confirmed — this is the strongest result in the programme. | `rm1`/`rm3`: file-order dedup 122/29/PF 0.254 (mean −1.55%/trade); mean-agg PF 0.259; 9/10 cells negative on the deduped set. W2A-F3: OOS n=456, PF 0.76, −0.475%/trade, CI [−0.866, −0.088] excludes 0, 7/8 quarters, all 3 regimes, de-biased code. |
| F14 transcription errors | **ACCEPTED** | M8 corrected: BTC gate true on **1.5–2.5%** of bars for five strategies, **16.7%** for Supertrend. M10 corrected: V1==SL8==V5_Hyperopt **on shorts only**; V5_Hyperopt has 73 rows (18 longs) vs 55 for the other two. | `rm1`: V5 73 rows/18 longs/55 shorts; SL8 55 rows/0 longs; V1 matrix@1x 55 shorts with 55/55 shared (pair,open_date) keys with V5's rank shorts. |
| F15 G4 incomplete/hard-coded | **ACCEPTED** | G4 generalised to "no new entries ±N h around tier-1 macro prints", instantiated for December with all four events: FOMC Dec 9 (19:00 UTC statement, block 12:00–20:00), CPI Dec 10 (13:30 UTC, block 12:30–16:30), **NFP Dec 4, PPI Dec 15** (both omitted in W1). Still a risk control with unmeasured effect, now with a stated refresh owner. | W2G's ET→UTC conversions re-checked arithmetically: Dec 9 14:00 ET = 19:00 UTC ✓; Dec 10 08:30 ET = 13:30 UTC ✓. NFP/PPI from NEWS' own verified event table. |
| F16 no interval on 2.65 | **ACCEPTED** | Headline now published with cluster bootstrap CI and the effective-sample caveat (178 events ≈ 11 enter_tags, ~2 independent families, RSK-F4 effective N 2.01 — every iid CI is optimistic, including the significance tests). | `rm2` bootstrap (4000 draws): iid [1.75, 4.09]; cluster by enter_tag **[1.64, 5.09]**; cluster by pair [1.89, 3.68]. W2G's own runs: [1.80,4.12]/[1.64,5.17]/[1.89,3.68] — same conclusion (Limits). |
| F17 Part 5 non-discriminating | **ACCEPTED** | Part 5 rewritten as the single binding question: does any sleeve clear a pre-registered DSR/PSR bar out of sample against a random-short control arm? (Both old branches led to the same test, so the branch choice was free.) Capacity consequence stated: if shorts switch off outside downtrends the book is flat ~46% of the time (REG: trend_down 54.5% of 30d hours). Feasibility verified on disk. | `rm1`: SOL/SUI 1h feathers have **15,846 bars from 2025-02-01** (15,120 in the OOS window); funding coverage confirmed by splice: 8h funding to 2026-05-06 + 1h funding from 2026-04-07 covers the full window (XRP 1h funding runs from 2020). W2A ran exactly this test — verdict in Part B. |

W2G block-by-block: **all four blockers accepted and fixed**; all eight majors accepted (F11
accepted-partial: open, not closed); all five minors accepted with two numeric corrections
(F13 cell count, F16 CI draw values) recorded in Limits.

---

## Part B — W2A out-of-sample verdicts, folded in (2025-02-01 → 2026-10-23)

W2A's headline: `freqtrade lookahead-analysis` fails the shipped BOS_V1 pivot logic and the
shipped FRVP `Short_VolConfirm` sleeve — both stamp a swing pivot at bar *i* while testing
`highs[i-half:i+half+1]`, i.e. **reading 10 future bars** (`bos_v1_short_top9.py::_compute_bos`,
verified by me at lines 88–107; the same construction in the FRVP short file). I verified the
lookahead tables in `work/W2A/lookahead_all.log` (W2A_BOSV1_BASE: has_bias **Yes**, biased
indicators `is_swing_low, last_swing_low, is_swing_high, last_swing_high`) and the de-biased
runs in `results.jsonl`.

**Rule adopted: any PF produced by code that fails lookahead-analysis is INVALID and must not
be compared, ranked or shipped.** Consequences:

- `BOS_V1_ShortTop9_L` wave-1 PF **2.51 — INVALID**. `BOS_FRVP_LVN_VWAP_Short_VolConfirm_L`
  wave-1 PF **1.99 — INVALID**. In-sample and OOS uses both struck.
- Every wave-1 number derived from BOS/FRVP sleeves is marked **PENDING BOSFIX re-score**
  throughout Parts C–E. This includes the whole Part C filter table, the M-item PFs attached to
  BOS/FRVP strategies, and the Gate's in-sample effect sizes. The mechanical defect findings
  (exit-veto, dead trail, ROE stop, duplicates) are code-level and stand regardless.
- Scale of the bias, measured by W2A on de-biased code (OOS): PF inflation ≈ **0.012–0.013**
  and ≈2.8 pp of return on BOS_V1 — small, but the invalid numbers may not be quoted while the
  fix is pending. BOS_V2/V3/V4/V5 and the FRVP VolConfirm/CVD files were **not** audited and
  share plausible ancestry: audit before reuse.
- The only numbers from wave 1 that are NOT pending are: the long/short split (M1 — direction,
  not pivot, dependent; and it is the one result W2A confirms OOS on de-biased code), the
  non-BOS mechanical autopsies (M7 PairsTrading, M8 BTC-gate six, M9 Ensemble crash), and the
  null results that do not depend on BOS entries (CDL raw-candle tests, NEWS sentiment nulls).

### Verdict table (W2A, causal/lag-confirmed sleeves only; run-level values verified by me in results.jsonl)

| rule | wave-1 in-sample status (corrected) | OOS on valid sleeves | verdict |
|---|---|---|---|
| **M1 no longs** | CONFIRMED, deduped n=122 PF 0.25, 9/10 cells negative | n=456, PF 0.76, −0.475%/trade (CI excludes 0), 7/8 quarters, all 3 regimes; longs worst *outside* downtrends (range −0.79%, up −0.54%) so not a downtrend artefact | **SURVIVES — ship `enter_long = 0` everywhere** |
| **TP 6%** | HYPOTHESIS (PF replay) | PF 0.997→1.054 (FRVP-causal), 1.090→1.156 (BOS-causal); **max DD 27.9→21.3 / 28.3→13.4**; 5/8 quarters both sleeves, both halves; trade-level CI includes 0 | **SURVIVES as a drawdown control only** — "same beta, one third to half the drawdown", not "higher PF" |
| **F2 adx14≥22** | demoted (fails in-sample BH q≈0.13) | blocked −0.064%/−0.193% vs kept +0.222%/+0.107%; sign reverses in `range`; DD 27.94→22.45 (−5.5 pp) with n −20% | **REGIME-ONLY — keep as a drawdown filter, not alpha** |
| **F1 no shorts 06–08:59** | demoted (REGIME-ONLY, see F4 row) | BOS-causal blocked −0.287% vs kept +0.208%; **FRVP-causal reverses (+0.200 vs −0.025)**; run PF 0.997→1.009, DD unchanged; effect ~10× smaller than in-sample | **REGIME-ONLY — optional soft filter on BOS sleeves in downtrends; do not bank +4 pp** |
| **F3 skip if CDLHARAMI≠0** | passed in-sample BH (q=0.020) | BOS-causal blocked **+1.021%/trade (PF 1.90)** vs kept +0.085% — **reversed**; fires on only 2.7% of causal trades (inert); run PF/pnl/DD unchanged | **FAILS — dropped**; no candle filters without pre-registered direction (consistent with CDL's 0/66) |
| **F4 SUI 0.5x** | "size, don't ban" | SUI PF 0.99–1.07 (neutral); **SOL 0.84–0.98 (loss on every sleeve)**; XRP 1.24–1.52 but random entry also earns 1.27 on XRP — XRP is beta | **FAILS as specified — dropped** (resizing SUI cuts the wrong pair; SOL is the candidate, pending SOL-vs-XRP beta separation) |
| **STACK F1+F2+F3+TP6** | not tested in-sample | filters alone: PF 0.999, nothing; with TP: PF 1.105–1.156, DD 13–15% | **PARTIAL — ship TP6+F2(+`enter_long=0`); F1 optional; F3, F4 dropped** |
| **BOS_V1 as shipped / Short_VolConfirm** | PF 2.51 / 1.99 | fail lookahead-analysis on 4 swing columns | **INVALID — PENDING BOSFIX re-score** |

Two OOS facts that reframe everything:

1. **No causal sleeve beats random short entry with the same exits.** Random p=0.025:
   +0.254%/trade, PF 1.077, fixed-stake +19.9%. Best causal sleeves: BOS_V1 lag-confirmed
   +0.145%, FRVP-Causal+STACK +0.190%. Every bootstrap CI on the difference straddles 0. The
   one favourable cell (BOS-causal in `trend_down`, PF 1.097 vs random 0.932) is 1.4 standard
   errors and does not repeat in the other sleeves.
2. **The OOS window is another bear market.** Buy & hold 2025-02-01 → 2026-10-22:
   **SOL −55.4%, XRP −57.0%, SUI −76.3%** (my re-measurement to the 10-23 close gives
   −55.2/−56.9/−76.1 — same numbers, one extra day). There is **no bull-market control** on
   disk from 2025-02 onward; `trend_up` cells are choppy rallies inside a decline.

---

## Part C — In-sample re-measurement (PENDING BOSFIX, kept for the audit trail)

Pool: `trades.csv`, phase=rank ∪ matrix@1x → 1016 rows (785 shorts, 231 longs) → **178 short
events**. Command: `rm1_pool.py`. All values below are in-sample, one regime, partly
lookahead-contaminated, and every one is **PENDING BOSFIX re-score**.

Dedupe (pre-registered): mean `profit_ratio` per event. Book PF **2.73**; keeper range across
defensible keepers **PF 1.65–4.46** (wins 107–136); W1's file-order keeper gives 120 wins,
PF 2.65. Cluster bootstrap CI on the file-order book: **[1.64, 5.09]** (by enter_tag; iid CI
[1.75, 4.09] is optimistic). Underlying book DSR 0.753 at 13 trials — nothing here clears a
deflation gate.

Filter rows on the 178 events (kept PF / removed PF; permutation p and BH q from `rm2`):

| rule | kept n/wins | kept PF | removed PF | p / q(0.10) | in-sample verdict |
|---|---|---|---|---|---|
| not 06-08 UTC | 158/112 | 4.01 | 0.49 | 0.0002 / **0.002 PASS** | survives screen; OOS: REGIME-ONLY |
| no harami | 159/109 | 3.26 | 0.71 | 0.0050 / **0.020 PASS** | survives screen; OOS: FAILS |
| adx14≥22 | 119/86 | 3.30 | 1.50 | 0.0807 / 0.129 FAIL | unconfirmed preference; OOS: REGIME-ONLY (DD filter) |
| noSUI | 124/87 | 3.35 | 1.89 | 0.0555 / 0.111 FAIL | unconfirmed preference; OOS: FAILS as specified |
| atr_pct≤1.6 | 163/111 | 2.97 | 1.39 | 0.0505 / 0.111 FAIL | unconfirmed |
| ret_24h>-3 | 125/80 | 3.05 | 2.11 | 0.1585 / 0.211 FAIL | unconfirmed |
| rsi14≤45 | 105/80 | 2.69 | 2.58 | 0.4759 / 0.544 FAIL | fails (family-specific in QA1/QA2, not pooled) |
| vol_z20>0 | 98/58 | 1.93 | 3.97 | 0.9573 / 0.957 FAIL | **reverses pooled** |

Joint cost of the four soft filters (F1+F2+F3+F4): keeps n=64 (36% of events), PF 7.71,
sum +1.199 vs +1.974 unfiltered — **the stack costs 39% of the in-sample PnL**; adding
ret24>−3 costs 60%. A higher PF bought with deleted winners is a smaller account, not a better
one (QA1-F1/CDL-F3, now applied to the synthesis's own recommendation set). OOS, the same
filters without TP do nothing at all (PF 0.999).

Funding split (denominator now stated): on the 138 deduped rank events with regime joins,
fund≥0 PF 2.97 (n=93) vs fund<0 PF 2.28 (n=45), win rates 64.5/64.4 — **OPEN, not closed**.
The W1 "halves flip, downgrade to NOISE" rested on an 8-trade cell (H1 fund_neg PF 17.08,
n=8); H2 (n=69) agrees with REG's direction. The 40 matrix@1x events were never
regime-classified. No funding gate ships; the join must be extended before this is decidable.

Corrections carried from W2G and verified: see the F13/F14 rows in Part A.

---

## Part D — Market-Aware Gate v1 (corrected)

Hard rules (risk office, unconditional). Each rule now states its enforcement point; a rule
without one does not ship.

| id | rule | enforcement |
|---|---|---|
| G1 | **Leverage default 1x.** V3 at 1x; SL4-class at 3x; 6x is a hard ceiling, V1-family/FRVP only, and only after the stop is re-parameterised in price space (RSK rec 7). 12x/18x rejected outright (liquidation inside the worst observed 1h/5m bar). Cost of 3x, stated: 47.6% of trades stop out, 80% of price-space edge retained. | strategy `leverage()` callback; verified per file (W2A pins 1.0). |
| G2 | **Portfolio heat:** one process; ≤**2 concurrent different-pair shorts** (never 3 — the V1 family holds all three pairs short 29.6% of hours); total concurrent positions ≤8 (RSK-F5); **gross notional ≤1.0× equity** at 10% stake/1x, measured against the stop in force per sleeve. | **Not enforceable as three pair-bots**: freqtrade has no cross-bot netting and the docs forbid two bots on one leveraged account. Ship as a single bot multiplexing sleeves, or one subaccount per pod + external aggregator watching `/status`, acting via `/stopbuy`, `/locks`, `/forceexit`. Named owner required; until the enforcement process exists this rule is **NOT ENFORCED** and is labelled as such. |
| G3 | **Risk per trade = stake × the stop actually in force in that sleeve** (measured: matrix wrapper −4.0%; SL4/SL6 −4.1/−6.1%; ATR sleeve ≈−2.1%; rank default 8% never binds in-sample; stat-arb 15%). Size from realised MAE, not from a wrapper constant. At 10% stake that is 0.2–0.8% equity per trade depending on sleeve — the old flat "0.2–0.4%" band described a stop most sleeves do not run. | stake_amount config + per-sleeve stop audit each re-score. |
| G4 | **Calendar blackout:** no new entries ±N h around tier-1 macro prints. December instantiation: FOMC Dec 9 (block 12:00–20:00 UTC; statement 19:00 UTC), CPI Dec 10 (12:30–16:30 UTC; print 13:30 UTC), **NFP Dec 4, PPI Dec 15** (both added). Risk control with unmeasured effect; refresh from the NEWS event table each month. | `confirm_trade_entry()` time gate or cron-driven `/stopbuy` windows; owner named. |

Soft entry/exit rules (post-OOS labels):

| id | rule | status after W2A |
|---|---|---|
| S1 | `enter_long = 0` in every BOS/FRVP sleeve | **SHIP** — only entry-side rule that survives OOS (and it survived with CI excluding 0). |
| S2 | TP 6% limit on BOS/FRVP shorts | **SHIP as drawdown control** (OOS DD 27.9→21.3, 28.3→13.4). Expect "same beta, half the drawdown", not higher PF. |
| S3 | adx14≥22 on shorts | **KEEP as drawdown filter only** (DD −5.5 pp, n −20%); regime-only as an edge; never cite as alpha. |
| S4 | no shorts 06:00–08:59 UTC | **OPTIONAL**, BOS-type sleeves in 4h downtrends only, ~0.5 pp/trade; reverses on FRVP-causal and outside downtrends; apply to `signal+1h` (W2A-F12 offset) or it blocks the wrong hours. |
| S5 | harami veto | **DROP** (reverses where it fires OOS). |
| S6 | SUI 0.5x | **DROP** (SUI is neutral OOS; SOL is the losing pair; XRP's gain is beta — random entry earns PF 1.27 there). |
| S7 | long sleeve | none passes (S1 is the negative result about longs); a long sleeve needs its own OOS gate in an up-regime that does not exist on disk. |

Every live/paper test of this book must carry a **random-short control arm** with identical
exits (W2A-F4): the gate is justified on drawdown and consistency, not on entry alpha.

---

## Part E — The one question, restated and answered as far as the data allows

W1 asked a question that did not discriminate between actions ("short-beta sleeve vs each rule
must beat random" — both branches led to the same wave-2 test). W2G-F17 replaced it with the
binding form, W2A ran it, and the answer is in:

**Does any sleeve clear a pre-registered statistical bar out of sample against a
direction-matched random baseline? No.** No causal sleeve beats random short entry with the
same exits over 20.7 months; every entry-rule difference CI straddles 0; the book's DSR never
cleared 0.95 in-sample and nothing OOS changes that. What the book demonstrably is:
short-directional exposure with a drawdown governor (TP 6% + adx≥22 + no longs) that cuts max
DD by roughly half at unchanged expectancy, and a long side that loses in every regime tested.
Capacity note: if shorts were switched off outside downtrends, the book would be flat ~46% of
the time (REG census) — and W2A-F10 shows gating on the 4h trend label is not even justified,
since short PnL is flat-to-better when the 4h structure is up.

What wave 2 did not and cannot settle: a bull-market control. Both the in-sample window and
the full OOS window are declines (SOL −55%, XRP −57%, SUI −76% over the OOS span). "No sleeve
beats random shorting" is established for falling and choppy-falling tape only.

---

## Every number changed vs SYNTHESIS_W1.md, with source

| # | W1 value | v2 value | source |
|---|---|---|---|
| 1 | "Deduped shorts n=178, 120 wins, PF 2.65" presented as the number | PF 2.65 kept as audit trail; pre-registered mean-agg book PF **2.73**; keeper range **1.65–4.46**; cluster CI **[1.64, 5.09]** | rm1/rm2 (W2G-F2/F16) |
| 2 | Part 1 table: point estimates only, adx "HOLDS", rsi "FAILS pooled" as final words | p/q added per row; BH survivors are 06–08 (q 0.002) and harami (q 0.020) only; adx/noSUI/atr/ret24 demoted to unconfirmed | rm2 permutation+BH (W2G-F5) |
| 3 | (absent) joint cost of F1+F2+F3+F4 | n=64, PF 7.71, +1.199 vs +1.974 (**−39% PnL**); +ret24 −60% | rm1 (W2G-F10) |
| 4 | C1/REG-F4 funding "duplicate-row artefact → NOISE" | **OPEN**: 138-event denominator; fund≥0 2.97 vs fund<0 2.28; "flip" is one n=8 cell; matrix@1x never classified | rm2 on trades_regime.csv (W2G-F11) |
| 5 | M1 "n=231, PF 0.29, negative in every regime cell" | deduped **n=122, 29 wins, PF 0.25**, negative **9/10** cells (exception n=4); OOS n=456 PF 0.76 CI excludes 0 | rm1/rm3 + W2A-F3 (W2G-F13) |
| 6 | M2 "counterfactual PF 0.03 → expect retire" | struck; probe re-measured **PF 0.479** but 10/15 same-bar fee-only exits → **not evaluable**; co-fire defect retained | rm2 on QA3 probe zip (W2G-F9) |
| 7 | M8 "BTC gate true 1.5–17% of bars" | **1.5–2.5%** (five strategies), **16.7%** Supertrend | QA3-F8 as written (W2G-F14) |
| 8 | M10 "V1==SL8==V5_Hyperopt" | true **on shorts only**; V5 has 73 rows (18 longs) vs 55 | rm1 (W2G-F14) |
| 9 | G1 "leverage ≤3x all pairs" | **default 1x**; V3 1x; SL4-class 3x; 6x ceiling only after price-stop re-run; 3x cost stated (47.6% stop-outs, 80% edge retained) | RSK rec/F1 (W2G-F7) |
| 10 | G2 "≤3 concurrent shorts, gross ≤3× equity" | **≤2 different-pair shorts; gross ≤1.0× equity at 10% stake**; one process; stop basis stated; enforcement row added (no cross-bot netting; single bot or subaccount per pod; named owner) | rm4 heat (29.6% verified) + ARC Part C (W2G-F3/F12) |
| 11 | G3 "0.2–0.4% equity risk = stake × 4% stop" | risk from the **stop in force**: rank sleeves median −2.4% PR (policies from ≈−2.1% ATR to −15%), matrix wrapper −4.1%; 10% stake risks ~0.2–0.8%+ per sleeve; size from realised MAE | rm1 stop-exit medians (W2G-F8) |
| 12 | G4 two hard-coded dates | generalised to ±N h around tier-1 prints; **NFP Dec 4 and PPI Dec 15 added** | W2G-F15/NEWS calendar |
| 13 | F1 "no shorts 06–08, HOLDS (QA3-F4)" | **REGIME-ONLY**; QA3 corroboration struck (06–11 bucket is profitable, PF 1.21; XRP positive inside 06–08; hour-08-driven); OOS reverses on FRVP-causal; ~0.5 pp/trade not +4 pp | rm1 + W2A-F6 (W2G-F4) |
| 14 | F2 "adx≥22 HOLDS" (entry filter) | **REGIME-ONLY**, keep as DD filter (OOS DD −5.5 pp); fails in-sample BH | rm2 + W2A-F7 (W2G-F5) |
| 15 | F3 harami "HOLDS in sign" | **FAILS** — passes in-sample BH, reverses OOS (+1.021% blocked, PF 1.90); dropped | rm2 + W2A-F8 |
| 16 | F4 "SUI stake 0.5x" | **FAILS as specified** — SUI neutral (0.99–1.07), SOL the loser (0.84–0.98), XRP beta (random earns 1.27); dropped | W2A-F9 |
| 17 | Exit "fixed TP 5–6% raises PF, keeps winners" | TP 6% **drawdown control** (DD 27.9→21.3 / 28.3→13.4); PF claim HYPOTHESIS (trade-level CI includes 0) | W2A-F5 |
| 18 | (absent) lookahead status | BOS_V1_ShortTop9_L PF 2.51 and Short_VolConfirm_L PF 1.99 **INVALID**; all BOS-derived wave-1 numbers **PENDING BOSFIX re-score**; non-audited BOS_V2–V5/FRVP siblings must be audited before reuse | W2A-F1/F2; defect verified at source by me |
| 19 | Part 5 "random entries beat the family (QA1-F8)" | struck; family beats random **in-sample** on matched estimators (2.10 vs 2.01 pooled; +1.118 vs +0.804%/trade) and is **indistinguishable from random OOS** | rm2 simulator re-run (W2G-F1) + W2A-F4 |
| 20 | Part 5 binary question | replaced by the pre-registered OOS DSR/PSR gate question (answered "no sleeve clears it") + capacity note (~46% flat if regime-gated) | W2G-F17 |
| 21 | (absent) DSR/multiple-testing caveat | book DSR 0.753 at 13 trials; nothing clears a deflation gate; all rules conditional on wave 2 | RSK-F8 (W2G-F6) |
| 22 | (absent) OOS window context | OOS is net-down for all pairs (SOL −55.4%, XRP −57.0%, SUI −76.3%): no bull-market control exists | W2A method notes; re-measured −55.2/−56.9/−76.1 to 10-23 close (rm1) |

Not changed: the eight Part-1 filter rows' arithmetic (reproduced exactly), the null results
(Part 3 of W1: candles 0/66, news-sentiment null, duplicate-row artefacts), and the mechanical
findings M3–M7, M9 (code-level defects independent of the pivot bias; their BOS-attached PF
values are nonetheless PENDING BOSFIX).

---

## Limits (corrections made to W2G and W2A during re-measurement)

Corrections to **W2G**:

1. **F5 p/q values.** W2G reports 4,000-draw randomisation p/q (06–08 q=0.002; harami 0.032;
   adx 0.136; noSUI 0.178; atr 0.234; ret24 0.279; rsi 0.530; volz 0.948). My re-run
   (one-sided random-same-size-subset PF test, 4,000 draws, seed 20261123) gives the identical
   pass/fail set but different draw values (q: 0.002, 0.020, 0.129, 0.111, 0.111, 0.211,
   0.544, 0.957). W2G did not specify its statistic; I publish mine and quote W2G's alongside.
   No conclusion changes. Both are in-sample randomisation tests on clustered data and are not
   evidence of edge.
2. **F13 cell count.** W2G quotes REG's "8/10 cells negative (exceptions n=2 and n=4)" from
   raw rows. On the deduped 122-event set I measure **9/10** negative cells (the only
   non-negative cell is `trend_down|low_vol|fund_neg`, n=4, mean +0.001; the raw n=2 cell is
   one deduped event and is negative). W1's "every regime cell" remains wrong either way.
3. **F16 CI draw values.** My bootstrap: iid [1.75, 4.09], enter_tag-cluster [1.64, 5.09],
   pair-cluster [1.89, 3.68]; W2G: [1.80, 4.12], [1.64, 5.17], [1.89, 3.68]. RNG noise, same
   conclusion. Also W2G says "10 enter_tags"; the 178-event keeper has **11** distinct
   `enter_tag` values — 10 if the stat-arb `spread_short` tag is excluded as a different family.
4. **F8 stop magnitudes.** W2G quotes price moves (−3.999%, −2.268%, −14.994%); I measured
   the same exits on profit_ratio (−4.1%, −2.4%, −15.2% — fee-inclusive). Same trades
   (n=9 matrix@1x, n=72 rank), same ≥5 policies, same conclusion.
5. **F17 data inventory** verified exactly (SOL/SUI 15,846 bars from 2025-02-01; funding splice
   covers the window) — no correction needed, recorded here because it was a self-report.

Corrections to **W2A**:

6. **Side-table transcription drift.** W2A's markdown reports pooled shorts n=2230, 1310 wins,
   +0.076%/trade; its own `results_summary.json`/`analysis_out.txt` say **n=2239, 1311 wins,
   +0.064% CI [−0.154, +0.279]**. PF 1.03 and all conclusions unchanged; I quote the JSON
   values. (The long row matches exactly: n=456, PF 0.76, CI excludes 0.)
7. **Reproducibility note.** `results.jsonl` shows the first two `W2A_BOSV1_CAUSAL*` attempts
   crashed (rc=1, `NameError: np not defined`) before a successful fixed re-run; the final rows
   are the valid ones. Consistent with W2A's account, worth recording for anyone re-running.
8. **Buy & hold end date.** W2A measures B&H to 2026-10-22 (−55.4/−57.0/−76.3%); to the 10-23
   close I get −55.2/−56.9/−76.1%. Same statement either way.

What I could not establish:

- The **BOSFIX re-scores** themselves (a separate worker owns that run). Every BOS-derived
  number here is pending, including the in-sample filter table's exact values after de-biasing.
- Whether **any funding gate** helps OOS — W2A tested only the entry/exit gate; the funding
  question remains open on a 138-event denominator (F11).
- A **bull-market control** — no such window exists on disk from 2025-02 onward; every "longs
  lose / shorts flat" statement is conditional on falling tape.
- **Portfolio-level controls** (G1/G2/G3/G4 effects) need a multi-strategy portfolio backtest
  that nobody has run; only the entry/exit gate has OOS evidence.
- **Trade-level significance for any entry rule**, in either direction: with an 8% stop and
  n≈450–730 per sleeve the CI on mean PnL/trade (±0.4–0.9 pp) is wider than every effect except
  "no longs".

---

## Reproduction

```
nice -n 10 .venv/bin/python research/swarm/work/SYN2/rm1_pool.py
nice -n 10 .venv/bin/python research/swarm/work/SYN2/rm2_selfreports.py
nice -n 10 .venv/bin/python research/swarm/work/SYN2/rm3_w2a_reg.py
nice -n 10 .venv/bin/python research/swarm/work/SYN2/rm4_heat.py
```

Inputs read (read-only): `research/swarm/data/trades.csv`, `work/REG/trades_regime.csv`,
`work/QA1/family_unique.csv` + `baseline_exits.py` (re-executed as a pandas replay),
`work/QA3/bt/backtest-result-2026-11-23_13-16-21.zip`, `work/W2A/{results.jsonl,
results_summary.json, analysis_out.txt, lookahead_all.log}`,
`user_data/data/binance/futures/{SOL,XRP,SUI}_USDT_USDT-1h-futures.feather` and funding
feathers, `user_data/strategies/bos_v1_short_top9.py`. No file under `user_data/` was
modified; no freqtrade backtest was run for this document; scratch outputs live in
`research/swarm/work/SYN2/`.

---

## The single most important open question for the owner

**Do you want short-beta exposure, or do you want selection edge — because the data says this
book is the first and not the second, and the two mandates imply different capital decisions.**
Across 20.7 out-of-sample months no causal sleeve distinguishes itself from a random short
with the same exits; the only reproducible machinery is a drawdown governor (no longs, TP 6%,
adx≥22) that halves drawdown at flat expectancy, and both tested windows are bear markets, so
no up-regime behaviour is known. If the mandate is beta: size it as a risk container (1x, ≤2
pairs, ≤1.0× equity, TP6+F2) with a random-short control arm running beside it, and say so —
no alpha claim. If the mandate is edge: the book currently earns zero, and the next dollar
should go to the BOSFIX re-scores, a funding-gate OOS test on a full-denominator join, and
finding/collecting an up-regime window, not to sizing any wave-1 rule.

SIMULATION ONLY
