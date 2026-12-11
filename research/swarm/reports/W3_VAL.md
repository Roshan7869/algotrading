SIMULATION ONLY

# W3-VAL — the pre-registered validation protocol (gates before dry-run and live)

Author: W3-VAL (validation-protocol designer). Scope: `freqtrade backtesting` /
`freqtrade lookahead-analysis` and pandas/scipy analysis only, all flock-wrapped;
no live/bot commands, no credentials, nothing outside `research/swarm/` written.
Every number below comes from a command in this report or from
`research/swarm/work/W3/val/out/*_gate_run.log` (full logs on disk).

---

## 0. Executive summary

The deliverable is a single gate script, `research/swarm/work/W3/val/w3_gate.py`,
that takes ONE freqtrade backtest export (a `.zip` of trades plus a JSON spec)
and prints PASS/FAIL on nine pre-registered gates. It is proven by running it on
two real exports:

| candidate | window | trades | gate verdict |
|---|---|---|---|
| `BOSFIX_NEW_BOS_V1_ShortTop9_L` (post-BOSFIX rescore, `rescore_runs/`) | 2026-10-24 → 2026-11-23 (30d) | 56 (56 shorts) | **FAIL** — 2 PASS / 6 FAIL / 1 NOT_EVALUATED |
| `YTBT_VD_4H` (YouTube VWAP+DMI 4h, `runs/`) | 2025-02-01 → 2026-10-23 (21m) | 54 (23 shorts, 31 longs) | **FAIL** — 2 PASS / 6 FAIL / 1 NOT_EVALUATED |

Neither candidate would be allowed near a dry-run. The headline of both runs is
the same: **the direction is the whole trade.** The BOS_V1 30d window is one
bear month (SOL/SUI/XRP all down; export `market_change -30.2%`); a
random-short with the IDENTICAL exit stack makes PF 2.35 and the candidate adds
only +0.09 %/trade over it (CI [-1.303, +1.441]). The VD_4H 21-month window is
a bear market (B&H -55/-57/-76%, reports/W2A.md); its 54 trades carry one
434-day SUI short opened 2025-08-14 at 3.8129, force-exited 2026-10-23 at
0.9719 for +75.0% of margin — **50% of the strategy's total profit in one
trade** — and its G2 diff vs the identical-exit random-short is CI
[-1.958, +15.304] (lower bound below zero).

The protocol's value is precisely that it kills both candidates cheaply, with
numbers, before either one reaches a dry-run.

---

## 1. The two-stage protocol

Pre-commitment, in this order, no step skipped. Each stage's inputs are produced
only by the previous stage's PASS.

**Stage 1 — backtest → dry-run gate (all nine gates):** a candidate is a
strategy-class + window + config triple whose export passes G1–G9 below. Only a
full PASS may be promoted to a freqtrade dry-run.

**Stage 2 — dry-run → live gate (operational, scored monthly):** dry-run tracks
the live-tape itself (fees/slippage/funding real, fills simulated). It is
scored on the same G2/G3/G4 statistics with n accumulating, plus two
operational gates that backtests cannot test:

- **G10 fill-reality:** after ≥ 30 dry-run entries, mean fill price minus
  bar-open price must lie within ±5 bp of zero (±5 bp ≈ half the fee budget; a
  systematic sign here is adverse selection or a broken pricing config).
- **G11 shadow-vs-live drift:** the dry-run trade stream must stay within one
  bootstrap CI of the G2-passing backtest's mean %/trade over any rolling 60
  trades (CI computed with the same seed-42 bootstrap); a breach halts
  promotion and sends the strategy back to Stage 1.

The implementation gates everything a backtest can gate; G10/G11 are stated
here because a backtest cannot produce their inputs, and a promotion decision
without them is not covered by this protocol.

---

## 2. The nine gates, with numeric thresholds and why

Every threshold below is pre-registered — chosen before running the gate on
either export — and every one is enforced in code
(`research/swarm/work/W3/val/w3_gate.py`, thresholds dict `TH`).

| id | gate | test | PASS iff | threshold & justification |
|---|---|---|---|---|
| G1 | lookahead | `freqtrade lookahead-analysis` on the exact class, config, `--timerange` of the export | `has_bias=No` | `--minimum-trade-amount 10 --targeted-trade-amount 10`; desk convention (reports/BOSFIX.md, YTBT lookahead gate; skill step 6). A pass is necessary, not sufficient: the tool misses centred-window leaks (skill warning), so G6 carries the structural defense. |
| G2 | beats-random | candidate vs an identical-exit hash-random baseline, twice: (a) candidate shorts vs random SHORTS, (b) all trades vs random DIRECTION | both bootstrap 95% CI lower bounds on the mean-%/trade diff > 0 | n_boot=10000, seed 42 (W2A/YTBT desk convention). Two baselines are mandatory because direction-only strategies (this desk's known trap, reports/W2A.md) pass a short baseline and fail a direction baseline — exactly what happened to BOS_V1 (see F1). |
| G3 | BH-family | Welch p (candidate shorts vs random shorts) placed in the family's Benjamini-Hochberg set | best-case (rank-1) q < 0.10 | q=0.10 desk convention (reports/YTBT.md; BH 1995, JRSS-B 57(1) 289–300, doi:10.1111/j.2517-6161.1995.tb02031.x). Family = every trial ever run, counted mechanically from results.jsonl files (§3). Rank-1 is the best case: if it fails, higher ranks only get worse — FAIL is definitive, PASS would still require the full p-vector. |
| G4 | DSR/PSR | Deflated Sharpe Ratio of per-trade returns at N = family trial count, V[SRₙ] from family exports | DSR > 0.95 | Bailey & López de Prado 2014, "The Deflated Sharpe Ratio", JPM 40(5) 94–107, doi:10.3905/jpm.2014.40.5.094 (SSRN 2460551). 0.95 is the repo's own bar (research/validation/gate.py criterion 4) and the paper's worked example rejects at 0.95. PSR(0) is reported alongside (it is DSR's N=1 case). |
| G5 | PBO-CSCV | Combinatorially-symmetric CV over the family variants × time blocks (S=16) | PBO < 0.30 | Bailey, Borwein, López de Prado & Zhu 2017, "The Probability of Backtest Overfitting", JCF 20(4) 39–70, doi:10.21314/JCF.2016.322 (SSRN 2326253). 0.30 is the repo gate.py threshold; pure noise probes at ~0.5–0.6 (validated below), a real edge at ~0.0. |
| G6 | WF/CV-split | declared tuning window vs evaluation window; CPCV(N=6, k=2, embargo=24 bars) | eval_start ≥ tuning_end + 7 days AND the CPCV split machinery runs on the export | A candidate scored on a window that tuned/selected it is not OOS. 7d/24h embargo covers the longest information carrier here (VD_4H's median 96h duration, p99 6404h — the 24-bar embargo plus the purge in CPCV kills the tail; the 7-day window rule catches gross reuse). |
| G7 | per-regime | causal regime (REG module, last bar CLOSED before entry: EMA50/200 + ADX≥20 + 24h slope) per cell up/down/range | every cell n ≥ 30 AND direction-matched cell CI lower > 0 AND no cell significantly worse (CI upper < 0) | n ≥ 30 keeps a Wilson 95% half-width ≤ ±18pp at p=0.5 — a cell smaller than that cannot be signed. FAIL if any cell under 30 → NOT_EVALUATED blocks PASS (same convention as repo gate.py). |
| G8 | cost-stress | post-hoc ladder on the exact export decomposition pr = sign·(open−close)/open·lev − (fee_o+fee_c)·lev + funding/stake (identity max err 7.4e-05 / 7.5e-04) | mean > 0 AND PF > 1.0 under the base stress: fee ×2 + 10 bp/side + funding at the pair's q90 | fee ×2 = 10 bp/side (taker both ways, the pessimistic live bound); 10 bp slippage is the desk's stress level; funding q90 charges each trade the pair's own 90th-percentile |8h rate| for its full holding — VD_4H's 434-day trade is charged 4.9% here. Reported alongside: fee ×2 alone, +5 bp, +20 bp. |
| G9 | sample | trade count, losing trades, distinct entry months | trades ≥ 100 AND losers ≥ 20 AND months ≥ 6 | 100 trades is the repo gate.py floor; 20 losers gives a PF CI a chance to be finite; 6 months crosses at least two funding-settlement regimes and one quarterly rollover — 1–2 months (BOS_V1) is one regime, one month-of-regime evidence. |

Missing input → NOT_EVALUATED, never PASS (repo gate.py convention). Overall
PASS only if all nine PASS.

**Repro (both candidates):**
```
.venv/bin/python research/swarm/work/W3/val/w3_gate.py \
    research/swarm/work/W3/val/spec_bosv1.json --out-dir research/swarm/work/W3/val/out
.venv/bin/python research/swarm/work/W3/val/w3_gate.py \
    research/swarm/work/W3/val/spec_vd4h.json --out-dir research/swarm/work/W3/val/out
```

---

## 3. Family trial counting (G3/G4 input)

"Every trial ever run for the family" is counted mechanically — distinct
`(results-file, strategy, timerange, lev)` rows with rc=0 matching the family
regex — from every results.jsonl on disk:

- **BOS/FRVP family** (regex `BOS|FRVP`): **m = 98** — results_rank 16 +
  results_matrix 25 + results_smoke 1 + results_rank_STALE_BTC 11 +
  W2A results.jsonl 13 + BOSFIX rescore 32 (gate log lines 18–24,
  `bosv1_gate_run.log`).
- **YTBT family** (regex `^YTBT_(ST|VD|DC|AO|MB)_[14]H$`): **m = 10** from
  `research/swarm/work/YTBT/results.jsonl`.

The STALE_BTC file is included deliberately: those runs were executed, so they
are trials, even though their data was stale (they raise the hurdle, they don't
hide it).

---

## 4. Identical-exit baselines (G2 input) — how they were built

The W2A convention (random entries with the candidate's own exit stack) is the
only honest null for entry timing. The gate needs BOTH a random-short and a
random-direction null, so I wrote four baseline classes under
`research/swarm/work/W3/val/baselines/` that inherit the candidate's code
verbatim and replace ONLY `populate_entry_trend`:

- `W3VAL_BOSV1_RS` / `W3VAL_BOSV1_RD` — inherit `user_data/strategies/bos_v1_short_top9.py::BOS_V1_ShortTop9` (the exact code the candidate export ran; the BOSFIX wrapper only pins leverage 1.0). Exits identical by construction: `bos_reversal_or_oversold` (RSI<30 or bullish BOS), SL −8%, trail 2.5% after 12%.
- `W3VAL_VD4H_RS` / `W3VAL_VD4H_RD` — inherit `YTBT_VD_4H` from `ytbt_variants.py`: custom ATR stop + TP 3R + floor −99%.

Randomness is the desk's hash-stream (pandas hash of `PAIR|SALT|date`, uniform
mod 1e5), p=0.025/bar (`W3_RAND_P`), disjoint for RD (short iff u<p, long iff
u≥1−p). Baselines were built with the candidate's own config:
`research/last30/config_last30.json` (stake 300, max_open 3, fee 0.0005) for
BOS_V1, `config_oos.json` for VD_4H — config-matched so slot competition is
the same. Build scripts: `build_baselines_last30cfg.sh` / `build_baselines.sh`,
every call `flock <scratch>/freqtrade.lock nice -n 10`.

**Purity was verified twice and re-built until clean.** The VD core leaves
`enter_long`/`enter_short` columns populated inside SIG_COLS, so the first
build leaked 2 core longs into RS and 5 core rows into RD; the fix zeroes both
columns in the override (see file header). Final exports, verified
`enter_tag ∈ {w3_random_short, w3_random_long}` on every row:

| baseline | n | shorts | PF | mean %/trade |
|---|---|---|---|---|
| `W3VAL_BOSV1_RS` (last30cfg) | 28 | 28 | 2.35 | +1.025 |
| `W3VAL_BOSV1_RD` (last30cfg) | 24 | 9 | 0.10 | −4.775 |
| `W3VAL_VD4H_RS` (config_oos) | 58 | 58 | 1.08 | +0.483 |
| `W3VAL_VD4H_RD` (config_oos) | 83 | 46 | 0.86 | −0.918 |

The leak and the fix are recorded because a baseline that contains candidate
signal is a rigged null: it drags the null toward the candidate and G2 becomes
unfalsifiable in the candidate's favor. Exit-stack inheritance was verified by
exit-reason distributions — BOS RS: 26 signal-exits + 2 force (candidate: 54+2);
VD RS: 45 stops / 10 TP / 3 force (candidate: 36/16/2) — same exit families,
same code paths.

A config-mismatch pair also exists under `runs/` (config_oos for the BOS
window): the config-matched pair above is what the gate uses.

---

## 5. Proof run 1 — `BOSFIX_NEW_BOS_V1_ShortTop9_L` (30d window)

Full log: `research/swarm/work/W3/val/out/bosv1_gate_run.log`. Header:
56 trades, 0 longs, freqtrade PF 2.406.

```
==== GATE TABLE ====
gate               status         detail
G1 lookahead       PASS           has_bias=No rc=0 118.8s 'BOSFIX_NEW_BOS_V1_ShortTop9_L: no bias detected'
G2 beats-random    FAIL           rs diff +0.090% CI[-1.303,+1.441]; rd diff +5.890% CI[+3.910,+7.747]
G3 BH-family       FAIL           m=98, Welch p=0.9003, best-case(rank-1) q_BH=1.0 vs q=0.10
G4 DSR/PSR         FAIL           SR=0.3722, PSR(0)=0.9907, DSR=0.5401 (N=98, V[SR_n]=0.01993, 16 variants)
G5 PBO-CSCV        FAIL           PBO=0.307 (S=16, T=31 day-blocks x 16 variants, 12870 combinations)
G6 WF/CV-split     FAIL           eval 2026-10-24 starts 1d after tuning end 2026-10-23, need >= 7d embargo
G7 per-regime      NOT_EVALUATED  trend_up n=1 / trend_down n=45 CI[-1.135,+1.748] / range n=10
G8 cost-stress     PASS           base stress mean +0.773% PF 1.873 (identity err 7.4e-05)
G9 sample          FAIL           trades 56/100, losers 14/20, months 2/6
OVERALL: FAIL  (2 PASS, 6 FAIL, 1 NOT_EVALUATED)
```

Stress ladder (mean %/trade, PF): as-exported +1.114/2.406 → fee×2 +1.014/2.241
→ +5 bp +0.914/2.085 → **+10 bp + funding q90 +0.773/1.873** → +20 bp
+0.573/1.612.

Reading: the after-fix PF 2.41 survives realistic costs comfortably (G8 is the
one PASS that matters — the edge is not a fee artifact), but it is not an entry
edge: +0.09 %/trade over identical-exit random shorts (CI includes 0 by a
wide margin), BH p=0.90 at rank 1 of 98 family trials, DSR 0.54 (the raw PSR
0.99 collapses to 0.54 the moment 98 trials and cross-trial variance enter),
PBO 0.31, and the window is the same month the after-fix PF was first reported
on (reports/BOSFIX.md) — the G6 gap is 1 day, not 7. This is a short-in-a-bear-
month result, not a validated edge.

---

## 6. Proof run 2 — `YTBT_VD_4H` (21-month window)

Full log: `research/swarm/work/W3/val/out/vd4h_gate_run.log`. Header: 54 trades
(23 shorts, 31 longs), freqtrade PF 1.709.

```
==== GATE TABLE ====
gate               status         detail
G1 lookahead       PASS           has_bias=No rc=0 209.9s 'YTBT_VD_4H: no bias detected'
G2 beats-random    FAIL           shorts vs RS: diff +6.081% CI[-1.958,+15.304] (n 23/58); all vs RD: diff +3.669% CI[-1.340,+9.155] (n 54/83)
G3 BH-family       FAIL           m=10, Welch p=0.1791, best-case(rank-1) q_BH=1.0 vs q=0.10
G4 DSR/PSR         FAIL           SR=0.1844, PSR(0)=0.9562, DSR=0.7171 (N=10, V[SR_n]=0.006043, 10 variants)
G5 PBO-CSCV        FAIL           PBO=0.352 (S=16, T=21 month-blocks x 10 variants)
G6 WF/CV-split     FAIL           no tuning window declared -> cannot certify OOS
G7 per-regime      NOT_EVALUATED  trend_up n=0 / trend_down n=12 / range n=11 (all under 30)
G8 cost-stress     PASS           base stress mean +1.929% PF 1.486 (identity err 7.5e-04)
G9 sample          FAIL           trades 54/100, losers 38/20, months 17/6
```

Stress ladder: as-exported +2.748/1.756 → fee×2 +2.648/1.715 → +5 bp
+2.548/1.675 → **+10 bp + funding q90 +1.929/1.486** → +20 bp +1.729/1.421.

Reading: the YTBT report's "only lead" dies the same death as everything else
on this desk, plus a concentration problem the old pipeline never surfaced: the
profit is half one trade. Top-1 trade = 50% of total profit (sum pr), top-3 =
96%; the top trade is a SUI short 2025-08-14 → 2026-10-23 (434 days, +74.97%
of margin, force-exited at backtest end — it never chose to close). Drop that
one trade and the shorts' mean falls from +6.57 %/trade to +3.46 %/trade
(seed-42 recompute: diff vs random shorts +6.08 % → +2.97 %, CI
[-3.277, +9.159] — still spans zero, now centered near the baseline).
rd" PASS-side (+5.89% CI[+3.91, +7.75]) is the same artifact in miniature: the
random-direction baseline loses −4.8%/trade in a bear window, so ANY short book
beats it — which is why the gate demands beating the SHORT baseline too.

Both G8 PASSes are honest but nearly vacuous for promotion: a strategy can be
cost-robust and still be a direction bet with no entry edge.

---

## 7. Validators validated (skill step 12)

Before trusting a gate written this week, its validators were run against a
planted signal:

- CSCV PBO (`research/validation/pbo.py`, used by G5): planted-signal probe
  `pbo_probe.py` → planted PBO **0.000** (expect < 0.1), pure-noise PBO
  **0.598** (expect 0.3–0.7) → PASS.
- DSR/PSR (`research/validation/dsr.py`, used by G4): planted edge (mean
  +0.5σ, n=200) → DSR **0.9956**; pure noise → **0.0000**; best-of-50 noise
  trials → PSR(0) **0.9734** but DSR **0.2185** — the deflation mechanism
  itself (a strategy that looks significant at rank 1 of many trials is not)
  → PASS.
- G8 identity: the decomposition reproduces every export's profit_ratio to
  max err 7.4e-05 (BOS, float compounding on 1x trades) and 7.5e-04 (VD, one
  3.9x price move) — median err 6.1e-05 — so the stress ladder moves real
  economics, not a proxy.

---

## 8. What could not be established

1. **A BOS/FRVP candidate with enough months.** G9 needs 6 months; the only
   post-fix BOS export window is 30 days (one regime, one month of funding
   prints even pre-gap). No long post-fix BOS backtest exists on disk to gate.
2. **Whether ANY causal sleeve beats random direction with identical exits on
   a true holdout.** G6 FAILs every current candidate structurally (tuning and
   evaluation overlap). Until a candidate is pre-registered on a window that
   starts ≥7d after its last tuning touch, G2's verdict on this desk is
   unchanged from W2A/YTBT: no entry edge beyond short-the-downtrend.
3. **Funding after 2026-05-06.** Local 8h funding feathers end 2026-05-06; the
   BOS window (2026-10-24→11-23) is entirely beyond it, and its export charges
   ~0.5 bp/8h (ffilled last print) — G8 therefore charges the q90 rate
   (~1 bp/8h) as the honest floor; real funding post-May-2026 is unknowable
   locally.
4. **PBO at S=16 on a 30-day window** uses day-blocks (T=31). With T=31 rows
   the CSCV split is coarse; the number is reported but its resolution is
   limited — another reason the 30d BOS export cannot clear a promotion gate
   regardless of its PF.
5. **Live fills, latency, and order-book depth** — impossible from backtest
   exports; that is Stage 2's G10/G11, not measurable here.

---

## 9. Findings (ranked by decision impact)

- **W3VAL-F1** — The after-fix BOS_V1 book beats nothing on entry timing:
  +0.09 %/trade vs identical-exit random shorts, CI [-1.303, +1.441], BH
  rank-1 q=1.0 over m=98 family trials, DSR 0.54. Claim strength: CONFIRMED
  (gate run, `bosv1_gate_run.log`). Rule implied: no promotion on a
  one-month post-fix window; require the G2 short-baseline CI before
  believing any PF.
- **W3VAL-F2** — VD_4H's "only lead" is half one trade: top-1 = 50% of total
  profit (434-day SUI short, force-exited at window end); dropping it halves
  the shorts' edge to +3.46 %/trade, CI still spanning zero. CONFIRMED
  (export + seed-42 recompute). Rule: add top-1-trade concentration to the
  sample gate (a candidate whose top trade is > 25% of gross profit is
  concentration-flagged even if n ≥ 100).
- **W3VAL-F3** — G6 is the desk's binding constraint: every current candidate
  is scored on a window that selected it (BOS gap 1d vs 7d needed; VD has no
  declared tuning window). CONFIRMED. Rule: pre-register the evaluation window
  BEFORE the rescore/patch, in the spec file, with the tuning window stated.
- **W3VAL-F4** — Cost robustness is not the bottleneck: both candidates pass
  fee×2 + 10 bp + funding q90 with PF 1.87 / 1.49. CONFIRMED. Rule: stop
  spending CPU on cost sensitivity as a promotion argument; the binding gates
  are G2/G3/G4/G6.
- **W3VAL-F5** — The random-direction baseline is nearly worthless in a bear
  window (+5.89% "win" for BOS_V1 with CI excluding 0) because any short book
  beats a random-direction book that is half-long. CONFIRMED. Rule: the SHORT
  baseline is the null that matters; report the direction baseline only as
  context.
- **W3VAL-F6** — Baseline purity is a real failure mode: the first VD
  baseline build leaked 5 core entries into the null (rigged in the
  candidate's favor). CONFIRMED (leak table in §4). Rule: every baseline
  export must verify `enter_tag` purity before its diff is reported.
- **W3VAL-F7** — The G3 family counter includes every executed trial,
  including the stale-data runs (m=98 includes the 11 STALE_BTC rows). This
  is deliberate: executed trials raise the multiple-testing hurdle whether or
  not their data was good. CONFIRMED (mechanical count). Rule: keep appending
  every run to results.jsonl; the counter is only honest if it counts
  everything.

## 10. Files

```
research/swarm/work/W3/val/
  w3_gate.py                    # the gate script (9 gates, thresholds dict TH)
  spec_bosv1.json               # candidate spec 1 (BOSFIX_NEW_BOS_V1_ShortTop9_L)
  spec_vd4h.json                 # candidate spec 2 (YTBT_VD_4H)
  baselines/w3val_bosv1_baselines.py   # identical-exit random baselines (BOS_V1)
  baselines/w3val_vd4h_baselines.py    # identical-exit random baselines (VD_4H)
  build_baselines.sh             # flock-wrapped build (config_oos)
  build_baselines_last30cfg.sh   # flock-wrapped build (config_last30, BOS-matched)
  runs/                          # baseline exports (RS/RD per candidate)
  runs_last30cfg/                # config-matched BOS baseline exports
  la_runs/<class>/la.log         # lookahead-analysis logs (G1)
  out/bosv1_gate_run.log         # proof run 1 (full gate output)
  out/vd4h_gate_run.log          # proof run 2 (full gate output)
  out/*_gate.json               # machine-readable gate results
```

Every number in §5–§6 appears in those logs; every log was produced by the
commands in §2's repro block on 2026-11-23/24 UTC.
