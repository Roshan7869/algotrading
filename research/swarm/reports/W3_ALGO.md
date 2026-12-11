SIMULATION ONLY

# W3-ALGO — prioritized catalog of quant analyses and algorithms to make the book market-ready

Author: W3-ALGO (wave-3 algorithm catalog). Charter: `research/swarm/CHARTER.md`, brief:
`research/swarm/W3_MARKET_READINESS_BRIEF.md`. No bot was started, no order placed, no
credential touched, no file outside `research/swarm/` modified. Every number below comes
from a probe I ran this session (commands and raw outputs in §7) or from a cited wave-1/2
report. Six probes were written for this report:
`research/swarm/work/W3/probe{1..6}_*.py` → `probe{1..6}_out.json` (raw JSON kept).

## 0. Headline

The book is short beta with a drawdown governor (W2A-F4, SYNTHESIS_W1_v2 Part E). My probes
quantify what that implies for every candidate algorithm:

1. **Execution cost decides viability.** Every causal sleeve AND the random arm flip to
   PF ≤ 1.03 at +10 bp/side of extra slippage; the base causal sleeve goes negative
   (probe6: BOS_V1 causal PF 1.09 → 0.967 at +10 bp, STACK 1.156 → 1.030, random 1.077 →
   1.016, FRVP-stack 1.105 → 0.994). The entire measured edge (+0.145 to +0.25 pp/trade)
   is smaller than a 10 bp/side execution miss. Nothing else in this catalog matters as
   much as measuring and capping slippage.
2. **The 30-day funding-sign gate does not survive out of sample.** On the full spliced
   funding series (8h to 2026-05-06 + 1h-file from 2026-04-07, 1,981 prints/pair), the
   in-sample rule "block shorts when last funding < 0" (REG-F4: PF 3.35 vs 0.97) reverses:
   fund_pos PF 1.03 vs fund_neg PF 1.15 on BOS_V1-causal; fund_neg better in 3/7 quarters,
   fund_pos better in 2/7, both positive on XRP-only (probe2/probe3). SYNTHESIS F11 is now
   CLOSED — negative. Funding stays in the cost model (measured negligible: 2.5–8.5 USDT
   per sleeve over 20.7 months at 200 USDT stakes, probe6); it is not a filter.
3. **Meta-labeling anti-predicts.** Triple-barrier labels (López de Prado 2018, ch. 3) on
   the causal sleeve's 729 shorts, walk-forward quarterly folds: mean AUC 0.49 (logreg),
   0.42 (RF) — below coin-flip; a p≥0.5 gate keeps +0.102 pp/trade while the trades it
   drops made +0.637 pp (probe3). Killed as specified.
4. **Passive limit entries are adversely selected.** At +1 bp offset 87.8% fill, but the
   missed trades averaged +0.341 pp vs kept +0.118; at +3 bp, missed +0.452 vs kept
   −0.037 (probe2/probe3). The shorts that never pull back are the winners. Use marketable
   limits (order-book top 1), not passive price improvement.
5. **Three pairs are 1.35 independent bets, not 3.** Correlation 0.766–0.798, top
   eigenvalue 85.5% of the 3×3 correlation matrix, participation ratio 1.35 (probe1).
   Assumption 5 is confirmed against the book. Risk parity across the three buys ~nothing:
   ERC weights 0.336/0.339/0.325 vs equal 1/3; portfolio vol 0.805% vs 0.807% equal-weight
   (probe5). The real lever is the gross/concurrency cap, not weight tuning.
6. **Sizing is the cheapest win.** Full Kelly on the causal sleeve is 5.0% of equity per
   trade (¼-Kelly 1.25%); the current config stakes 20% (200/1000 USDT) — 4× full Kelly
   (probe3). A 1.5%-daily-vol target with EWMA(α=0.06) sizing cuts replayed max DD
   113.6 → 42.7 pp at the cost of sum PnL 105.8 → 41.6 pp (probe2). Vol is highly
   forecastable (rv24 lag-1 autocorr 0.987, EWMA RMSE 0.9 pp/day, probe1).
7. **Drift monitoring is quantifiable now.** A CUSUM on per-trade expectancy with
   k=0.07 pp, h=30 pp has ARL₀ ≈ 226 trades ≈ 6.4 months at 35.2 trades/month; it detects
   edge→0 in ~136 trades (~3.9 months) and edge→−0.2 pp in ~85 trades (~2.4 months)
   (probe5, 800 sims/point). Smaller h values (ARL₀ 10–30, probe4) false-alarm monthly —
   do not ship those.
8. **Kronos is expensive and unevidenced on this box.** One 24-bar forecast: 219 s wall
   (~179 s excluding model load, probe4, rc=0). A full causal walk-forward at 1h/8h
   cadence ≈ 281 CPU-hours; at 4h cadence ≈ 100–590 CPU-hours. Live duty cycle at 1h
   cadence ~15% of the box, at 4h ~4% — live is feasible, research is the bottleneck. The
   May-2026 +168.8% batch was never lookahead-audited or random-compared (brief); treat
   as UNVERIFIED until the §C11 gate runs.
9. **No up-regime window exists on disk** (W2A-F3 note, REG-F6) — my EMA-label census says
   SOL was in a local up-trend 39.4% of OOS *hours* (probe1), but these are rallies inside
   a −55% decline. Every regime/meta-label/HMM question is conditional on falling tape
   until an older bull window is downloaded.

## 1. Assumption scorecard (brief §"ASSUMPTIONS EVERY WORKER SHOULD ATTACK")

| assumption | verdict | evidence |
|---|---|---|
| 1. timing edge beyond "short in a downtrend" | **NOT FOUND** — 4th consecutive null | meta-label AUC<0.5 (probe3); funding gate reversed OOS (probe2); 2-of-2 sleeve vote not better (+0.017/+0.106 pp vs sleeve +0.145, probe2); W2A-F4, YTBT-F1 |
| 2. regime gate switches shorts off fast enough to matter | **NOT SUPPORTED in-window**; monitoring yes, veto no | W2A-F10 (short PnL flat-to-better when 4h up), REG-F2; BTC+ SOL both up-trend 32.2% of OOS hours — a veto idles ⅓ of the book for no measured benefit (probe1) |
| 3. Kronos forecasts causal and add info beyond momentum | **UNVERIFIED — untested, expensive** | no lookahead audit exists (brief); cost measured: 219 s/forecast, 100–590 CPU-h per walk-forward (probe4) |
| 4. 1h signals survive realistic fees/funding/slippage | **MARGINAL — decided by slippage** | probe6: PF ≤1.03 for every sleeve AND random at +10 bp/side; funding paid negligible (2.5–8.5 USDT/sleeve, probe6) |
| 5. three correlated perps > 1.5 independent bets | **FALSE — 1.35 bets** | probe1: ρ 0.766–0.798, top eig 85.5%, participation ratio 1.35 |

## 2. Ranked catalog

Ranking metric: (expected value × probability of working) ÷ effort, with prerequisites
breaking ties. EV is scored on decision impact (would this change PF, DD, or the capital
decision?), P on my measurements plus the wave-1/2 record. Effort in dev-days for one
person on this repo; CPU numbers are measured on this box (2-core/4-thread i5-5300U,
CPU-only, flock-serialized per charter).

| rank | id | candidate | score | effort | one-line verdict |
|---|---|---|---|---|---|
| 1 | W3-C1 | Execution model & slippage control | 4.5 | 2 d | the viability gate; measured break-even at ~7–10 bp/side |
| 2 | W3-C2 | Sizing layer: vol-target × ¼-Kelly bound | 3.2 | 2 d | cheapest large decision-change: current stake is 4× full Kelly |
| 3 | W3-C3 | CUSUM drift/decay monitor | 2.4 | 2.5 d | the only defense against "the edge was the bear market" |
| 4 | W3-C4 | Kill switches (3 layers) | 2.4 | 3 d | prerequisite for any capital; numeric criteria now exist |
| 5 | W3-C5 | Single-bot sleeve multiplexer (ensemble-as-availability) | 2.0 | 2 d | G2 enforcement + failover; no alpha claim |
| 6 | W3-C6 | Rule-based regime layer (trend+vol labels + adx DD filter) | 1.6 | 1.5 d | reporting + the one surviving DD filter; HMM deferred |
| 7 | W3-C7 | BTC-trend / dominance gate, monitoring-first | 0.8 | 1.5 d | cheap insurance for the unmeasured regime; act only on Phase-1 evidence |
| 8 | W3-C8 | Correlation-aware sizing (ERC) → ship the cap instead | 0.3 | 0.5 d | measured: ERC ≈ equal-weight; the output is G2's ≤2-pair cap |
| 9 | W3-C9 | Kronos forecast gate | 0.06 | 8 d + 100–590 CPU-h | Phase-0 optional, 4h cadence, pre-registered vs momentum baseline |
| 10 | W3-C10 | Meta-labeling (triple-barrier) | 0.03 | (5 d, parked) | killed by measurement: walk-forward AUC < 0.5 |
| 11 | W3-C11 | Funding-rate / basis filter | 0 (closed) | 0 d | F11 closed negative; funding stays a cost, not a filter |

---

### W3-C1 — Execution model & slippage control (rank 1)

- **Purpose.** Keep all-in execution cost within the backtest's fee assumption; measure
  the live delta. This is the difference between a viable book and a losing one.
- **Assumption addressed.** #4 (1h signals survive realistic fees, funding, slippage).
- **When/regime.** Always on; bites hardest in high-vol bars and thin hours.
- **Inputs (causal).** Signal-bar close (t−1h), order-book top-of-book at execution, filled
  price, funding prints (already spliced, probe2), fee schedule.
- **Algorithm sketch.** (a) Marketable-limit entries: `order_types.entry=limit` with
  `entry_pricing.price_side="other"`, `use_order_book=true`, `order_book_top=1` (already
  the W2A config) — a crossing limit that fills immediately and cannot be adversely
  selected. Do NOT chase passive price improvement: measured adverse selection — missed
  trades at +1 bp offset averaged +0.341 pp vs kept +0.118; at +3 bp, missed +0.452 vs
  kept −0.037 (probe3 `limit_miss_pnl`). (b) Per-fill slippage logger:
  `slip = (fill_price / signal_close − 1) × 10⁴` bp, signed, stored with the trade.
  (c) Standing stress gate: re-run probe6 replay on every candidate book; require PF ≥ 1.0
  at +10 bp/side (STACK passes at 1.030; base sleeve fails at 0.967).
- **Numeric thresholds.** Median |slip| ≤ 3 bp/side to proceed; > 5 bp/side over ≥50 fills
  is a kill (eaten >½ the edge at the 5 bp stress level: STACK mean +0.25 → +0.15 pp).
- **Freqtrade integration.** `order_types`, `entry_pricing`/`exit_pricing` config,
  `unfilledtimeout.entry=10`, `custom_entry_price()` optional; slippage logger via
  `confirm_trade_entry`-adjacent REST `/status` poll or the trade DB (avoid heavy work in
  the callback itself — freqtrade docs warning, ARC Part C).
- **CPU cost.** Zero incremental (config + a pandas script over the dry-run DB).
- **Effort.** 2 days (probe6 replay already written).
- **Validation gate.** Phase-1 exit criterion: ≥50 fills with median |slip| ≤ 3 bp and the
  +10 bp stress replay still PF ≥ 1.0 on the sleeve's live-trade sample.
- **Kill criterion.** Median slippage > 5 bp/side over 50 fills, or live mean/trade
  < backtest mean − 10 bp with CI excluding 0 → halt, fix execution before any other work.

### W3-C2 — Sizing layer: vol-target × ¼-Kelly bound (rank 2)

- **Purpose.** Make stake size a function of measured risk instead of the flat 20%-of-
  wallet default; cut drawdown at flat-to-lower expectancy.
- **Assumption addressed.** #1 (the "edge" is beta; size it as a risk container) and the
  brief's G1/G3 risk rules.
- **When/regime.** Always on; multiplier is smallest exactly when vol is exploding
  (SUI rv24 p90 = 7.0%/day, probe1).
- **Inputs (causal).** EWMA(α=0.06) of squared 1h log returns, shifted one bar; per-sleeve
  rolling win rate and win/loss ratio (expanding window only).
- **Algorithm sketch.** `stake = equity × min(¼Kelly, 0.05) × vol_mult`,
  `vol_mult = clip(1.5 / ewma_daily_vol_%, 0.25, 1.5)`; full Kelly measured at f = p −
  (1−p)/R = 0.605 − 0.395/0.712 = **5.0% of equity** per trade (probe3 `kelly`), and the
  FRVP sleeve's Kelly is ≤ 0 (no bet). Vol is highly forecastable (rv24 autocorr 0.987;
  EWMA RMSE 0.9 pp/day vs realized mean 3.3–4.5 pp/day, probe1). Replay: DD
  113.6 → 42.7 pp for PnL 105.8 → 41.6 pp (probe2). Kelly fraction treats fat-tailed
  per-trade ratios as binary outcomes — an upper bound, hence ¼ (MacLean/Thorp/Ziemba
  2010 recommend fractional for exactly this reason).
- **Numeric thresholds.** ¼-Kelly ≈ 1.25% equity/trade; vol multiplier clipped
  [0.25, 1.5]; cap total concurrent risk at G3's stop-in-force × stake.
- **Freqtrade integration.** `custom_stake_amount()` callback (0 of 31 current strategies
  define it — ARC Part C inventory) + an `ewma_vol` column in `populate_indicators`.
- **CPU cost.** Negligible (one EWMA column).
- **Effort.** 2 days both pieces.
- **Validation gate.** Dry-run DD ≤ 15% of dry wallet over ≥8 weeks while expectancy CI
  unchanged from backtest (CUSUM quiet).
- **Kill criterion.** If vol-targeted stake reduces dry-run expectancy CI below the
  backtest band (i.e., the sizing itself starts costing more than the DD it saves),
  revert to fixed ¼-Kelly stake without the vol multiplier.

### W3-C3 — CUSUM drift/decay monitor (rank 3)

- **Purpose.** Detect, in trade-time, that live expectancy has decayed from the backtest
  prior (+0.145 pp/trade, causal sleeve) — the only honest defense against "the edge was
  a 21-month bear market".
- **Assumption addressed.** #1 (edge may not exist beyond the regime) and Phase-2
  survivability.
- **When/regime.** Runs continuously from the first live/dry trade; acts after regime
  changes, not before.
- **Inputs (causal).** Realized per-trade profit_ratio (live + dry), backtest prior μ₀
  per sleeve, sleeve trade counter.
- **Algorithm sketch.** One-sided CUSUM on per-trade expectancy:
  `Cₜ = max(0, Cₜ₋₁ + (μ₀ − xₜ − k))`, flag when Cₜ > h. Operating point **k=0.07 pp,
  h=30 pp**: ARL₀ ≈ 226 trades (≈6.4 months at 35.2 trades/month, probe5), detection
  mean 136 trades (edge→0), 85 trades (edge→−0.2 pp), 177 trades (edge halved). Grid
  measured (probe4/probe5); h≤10 gives ARL₀ 10–30 trades (false alarms monthly) —
  rejected. Requires ≥100-trade dry-run baseline before arming.
- **Numeric thresholds.** Flag = C > 30 over the sleeve's live trades; confirmation =
  rolling-100-trade mean CI < 0 (bootstrap, `research/validation/bootstrap.py`).
- **Freqtrade integration.** External supervisor script polling the dry-run/live trade DB
  (or REST `/status`); writes a state file the supervisor reads for kill actions. Not a
  strategy callback (keeps strategy code dumb — ARC-F11 pattern).
- **CPU cost.** Trivial (pure Python over ≤ a few hundred trades).
- **Effort.** 2.5 days.
- **Validation gate.** Backtest-replay test: feed the monitor the OOS trade stream with
  a synthetic post-2026-10 decay appended and verify it flags within the measured delay
  distribution.
- **Kill criterion.** A confirmed flag (CUSUM + 100-trade CI) halts new entries (via
  `/stopbuy`) and forces a Phase-0 re-audit; two confirmed flags retire the sleeve.

### W3-C4 — Kill switches, three independent layers (rank 4)

- **Purpose.** Bound maximum loss without depending on strategy code to stop itself.
- **Assumption addressed.** #4 and the brief's G1–G4 (leverage, heat, calendar).
- **When/regime.** Always armed; layer 3 (calendar) acts around tier-1 macro prints.
- **Inputs (causal).** Account equity drawdown, stop-loss exit counts, macro calendar
  (NEWS event table), CUSUM state (W3-C3).
- **Algorithm sketch.** Layer 1 (venue): exchange cancel-on-disconnect / kill switch
  (Coinbase Derivatives pattern, ARC-F4). Layer 2 (freqtrade, config-only):
  `protections`: `MaxDrawdown` (lookback 30d, `calculation_mode: "equity"`, stop 10%),
  `StoplossGuard` (4 stop-losses in 48h → 24h pair lock), `CooldownPeriod` 2h —
  verified supported by the local docs tree (ARC Part C). Layer 3 (external supervisor):
  REST `/stopbuy`, `/locks`, `/forceexit all`, driven by CUSUM and the G4 calendar
  (±N h around FOMC/CPI/NFP/PPI, SYNTHESIS Part D instantiation).
- **Numeric thresholds.** DD 10% → halve size; DD 15% → flat + halt (dry and live);
  4 stop-outs/48h → pair lock; leverage pinned 1.0 via `leverage()` (W2A already does).
- **Freqtrade integration.** `protections` config (+`--enable-protections` in any future
  protection backtest), REST API, cron-driven calendar windows.
- **CPU cost.** Negligible.
- **Effort.** 3 days (config + supervisor script + one forced drill).
- **Validation gate.** Drill test in dry-run: trigger each layer deliberately (force a
  drawdown scenario, force 4 stops, fire the calendar window) and verify the bot actually
  stops/locks. An untested kill switch does not count (ARC-F5 model-risk standard).
- **Kill criterion.** Any layer that fails its drill blocks Phase-2 entry until fixed.

### W3-C5 — Single-bot sleeve multiplexer (ensemble as availability, not alpha) (rank 5)

- **Purpose.** Run the surviving causal sleeves in ONE freqtrade process so G2 (≤2
  different-pair shorts, gross ≤1× equity) is enforceable at all, and so one broken sleeve
  does not idle the book.
- **Assumption addressed.** #1 and G2 (freqtrade has no cross-bot netting; two bots on one
  leveraged account are forbidden by the docs — SYNTHESIS F12, ARC Part C).
- **When/regime.** Structural; the vote aspect is deliberately NOT shipped.
- **Inputs (causal).** Per-sleeve entry signals on closed bars, sleeve tags
  (`enter_tag`), portfolio open-position count.
- **Algorithm sketch.** One strategy class whose `populate_entry_trend` ORs the sleeves'
  short signals with per-sleeve tags; `confirm_trade_entry` enforces ≤2 different-pair
  shorts and gross ≤1× equity before accepting. Measured basis for NOT shipping a
  confidence vote: the two causal sleeves' monthly PnL correlate 0.859, 42% shared
  events, and the 2-of-2 agreement trades are no better (+0.017/+0.106 pp vs sleeve mean
  +0.145; probe2). Union book PF 1.04.
- **Numeric thresholds.** ≤2 concurrent different-pair shorts, ≤8 total positions,
  gross ≤1.0× equity at the sized stake.
- **Freqtrade integration.** Single strategy file multiplexing sleeves;
  `confirm_trade_entry` final veto (docs warn: no heavy compute inside it);
  informative pairs unchanged.
- **CPU cost.** One populate pass instead of N — a saving versus per-bot pods.
- **Effort.** 2 days.
- **Validation gate.** Dry-run: verify the caps bind (audit hours with 3 same-direction
  signals) and that multiplexed trades match the per-sleeve backtests' entry sets.
- **Kill criterion.** If multiplexed entries diverge from per-sleeve backtests on >5% of
  events, the multiplexer is mis-sorted and blocks Phase 2 until fixed.

### W3-C6 — Rule-based regime layer: labels for reporting + the one surviving DD filter (rank 6)

- **Purpose.** Give every live trade a causal regime annotation (trend|vol|funding +
  BTC-trend) so drift analysis and post-mortems can condition on regime; keep adx≥22 as
  the only surviving drawdown filter.
- **Assumption addressed.** #2 (can a gate switch shorts off fast enough — answer:
  not justified as a veto in-window).
- **When/regime.** Labels computed always; the only ACTING piece is adx14≥22 on shorts
  (W2A-F7: DD 27.9→22.4 pp at n −20%, REGIME-ONLY as alpha, keep as risk).
- **Inputs (causal).** EMA50/200 + ADX14 on 1h (labels already causality-proven:
  `work/REG/regime.py`, 0 mismatches on 7 truncations), rv24 rolling rank, spliced
  funding print (probe2 splice), BTC 1h EMA labels (BTC feather from 2019-09, 63,181
  bars, probe1).
- **Algorithm sketch.** Ship `work/REG/regime.py`'s `classify_frame` as an informative
  column writer; log the composite label per trade. NOT shipped as entry vetoes: W2A-F10
  (4h-trend gating not justified), REG-F2 (1h trend doesn't allocate), my BTC census
  (BTC+SOL both up 32.2% of OOS hours — a veto idles ⅓ of the book, probe1).
- **Numeric thresholds.** adx14 ≥ 22 keeps; everything else is annotation-only.
- **Freqtrade integration.** `populate_indicators` columns; BTC via
  `informative_pairs()` (non-traded); funding column via the spliced series.
- **CPU cost.** Trivial (labels over 15.8k bars run in seconds; HMM for reference: 16.3 s
  per 3-state fit on 15.8k obs, probe3 — and rejected as an acting model below).
- **Effort.** 1.5 days.
- **Validation gate.** Truncation-invariance re-run (REG's causal_check) on the
  integrated column set; dry-run labels logged for 100% of trades.
- **Kill criterion.** If Phase-1 data shows shorts losing money in BTC-up months (the
  unmeasured regime), promote the BTC-trend veto from annotation to hard gate — with a
  pre-registered threshold (see W3-C7). Until then it must not block entries.
- **HMM / Markov-switching note.** HMM (hmmlearn 0.3.3 present) fits fine (16.3 s) but
  finds only negative-mean states in a window with no bull regime — any HMM shipped now
  would encode "everything is a bear" and switch late in the first real rally.
  Markov-switching AR (Hamilton 1989) needs statsmodels, which is MISSING from the venv
  and the charter forbids pip-installing into it; a hand-rolled Hamilton filter is ~2–3
  days for zero in-window actionability. DEFER both until an up-regime window is
  collected (Phase 0).

### W3-C7 — BTC-trend / BTC-dominance gate, monitoring-first (rank 7)

- **Purpose.** Cheap insurance against the one regime the book has never traded
  (sustained up-trend); collect evidence before it can veto anything.
- **Assumption addressed.** #2.
- **When/regime.** Acts (if ever) in BTC-led rallies; measures during everything else.
- **Inputs (causal).** BTC 1h closes (full coverage from 2019-09, probe1); BTC↔alt corr
  measured 0.756–0.80 (probe1). BTC-dominance series is NOT on disk — would need a public
  download to `research/swarm/work/DATA/` per charter.
- **Algorithm sketch.** Phase 1: log `btc_trend` (EMA20/50 label) alongside every trade;
  monthly report short PnL by btc_trend cell. Phase 2 promotion rule (pre-registered):
  veto shorts only if Phase-1 shorts in btc_trend=up months show mean < 0 with CI
  excluding 0 over ≥30 such trades. Dominance feed only if the trend label proves too
  coarse (dominance rises when alts fall — the same information at daily resolution).
- **Numeric thresholds.** Promotion needs n ≥ 30 up-regime trades with CI-excluding-0
  negative mean; otherwise stays a dashboard column.
- **Freqtrade integration.** `informative_pairs()` BTC/USDT:USDT 1h (non-traded);
  annotation column; optional future `confirm_trade_entry` veto.
- **CPU cost.** Negligible (one extra candle feed; keep informative list short — ARC Part C).
- **Effort.** 1.5 days (trend label + reporting); +1–2 days if a dominance feed is added.
- **Validation gate.** The promotion test itself is the gate (pre-registered above).
- **Kill criterion.** If Phase 1 cannot accumulate 30 up-regime trades within the dry-run
  window (up-regime was 32.2% of hours OOS but rallies were short — REG persistence:
  cells last median 3.5–34 h), the candidate stays unpromoted and closed at Phase-2 exit.

### W3-C8 — Correlation-aware sizing: ship the cap, not ERC (rank 8)

- **Purpose.** Size the book as what it is — ~1.35 independent bets — instead of
  pretending three pairs diversify.
- **Assumption addressed.** #5 (measured: ρ 0.766–0.798; top eigenvalue 85.5%;
  participation ratio 1.35; probe1).
- **When/regime.** Always (it is a property of the universe, not a regime).
- **Inputs (causal).** Rolling 30d correlation matrix (causal window), per-pair EWMA vol.
- **Algorithm sketch.** Measured: ERC weights 0.336/0.339/0.325 vs equal 1/3;
  portfolio vol 0.805% vs 0.807% equal-weight (probe5) — risk parity buys ~0.2% of vol
  reduction because the problem is correlation, which ERC cannot fix. Ship instead:
  (a) G2's ≤2 different-pair shorts and gross ≤1× equity (already W3-C5's multiplexer
  cap); (b) a dashboard "effective bets" number = participation ratio of the trailing-30d
  correlation matrix, refreshed daily (falls further when correlations spike in
  stress — the exact time it matters).
- **Numeric thresholds.** Effective bets < 1.5 → treat any 2-pair concurrency as ONE bet
  for sizing (halve per-pair risk); report, don't trade on, the exact number.
- **Freqtrade integration.** External supervisor dashboard (reads `/status`), not
  strategy code.
- **CPU cost.** Trivial.
- **Effort.** 0.5 days (the measurement is done; probe1/probe5 scripts exist).
- **Validation gate.** Dashboard shows the number daily in dry-run; cap enforced by
  W3-C5's multiplexer.
- **Kill criterion.** None needed — no acting component; if a future pair universe
  drops correlations below ~0.5, revisit ERC then.

### W3-C9 — Kronos forecast gate (rank 9 — Phase-0 optional, cost-gated)

- **Purpose.** Test whether Kronos (Shi et al. 2025, arXiv:2508.02739) forecasts add
  information beyond price momentum, as a pre-registered research question — not as a
  shippable gate.
- **Assumption addressed.** #3 (Kronos causal + informative). Current status:
  UNVERIFIED — the +168.8% / 1283-trade May-2026 batch (`kronos_results_20260517_074800.json`)
  was never lookahead-audited, never random-compared, never OOS (brief); the only in-repo
  integration produced 0 entries (QA3, `VectorOmni_Kronos_v2`).
- **When/regime.** Would act as a confidence gate on new entries if it survives; today it
  is offline research.
- **Inputs (causal).** Last 512 closed 4h bars OHLCV per pair; forecast horizon 6 bars
  (24h); everything strictly before the decision bar.
- **Algorithm sketch.** Pre-register: gate = P(median forecast path down) in its top
  quintile. Baseline = same gate computed from 24h momentum quantiles (the cheap
  alternative). Test: causal walk-forward on the OOS window, gate vs momentum-gate vs
  no-gate on the SAME sleeve entries. Pass = gate improves mean/trade with CI excluding
  0 AND beats the momentum version.
- **Numeric thresholds.** Pass bar above; compute budget cap 300 CPU-hours.
- **Freqtrade integration (only if it passes).** External sidecar producing a state file
  (4h cadence, ~4% box duty: 3 pairs × ~179 s per forecast per cycle, probe4);
  `confirm_trade_entry` reads the file — never computes inline (docs warning, ARC Part C).
- **CPU cost (measured).** One 24-bar forecast = 219 s wall, ~179 s excluding ~40 s model
  load (probe4, rc=0). Full walk-forward: ~281 CPU-h at 1h/8h cadence, ~100–590 CPU-h at
  4h cadence (probe4 projections). Overnight flock-serialized batches only.
- **Effort.** 8 dev-days + compute; runs behind everything else in the queue.
- **Validation gate.** (1) Causality: forecast at t uses bars ≤ t only — verified by
  construction (walk-forward) and spot-checked by truncation; (2) informativeness: beats
  the momentum-matched gate per above; (3) `freqtrade lookahead-analysis` clean on any
  strategy file that consumes the gate column.
- **Kill criterion.** Any of: fails the causality audit; does not beat the momentum
  baseline; blows the 300 CPU-h budget; or produces 0 actionable gate states (the
  VectorOmni_Kronos_v2 failure mode, QA3).

### W3-C10 — Meta-labeling with triple-barrier labels (rank 10 — killed, parked)

- **Purpose (as briefed).** Secondary classifier on top of the existing short signals:
  learn which signals to take/pass, size by probability (López de Prado 2018, ch. 3).
- **Assumption addressed.** #1.
- **When/regime.** Would act at entry; measured on the full OOS window.
- **Inputs (causal).** Entry-bar features (returns, EMA distances, rv24, RSI, ATR, volume
  z, hour), triple-barrier labels (pt/sl/H grid calibrated: 3%/3%/48h → 52.1% win,
  5%/4%/72h → 50.1%, 6%/8%/96h → 56.9% vs sleeve-realized 60.5% — probe3).
- **Algorithm sketch & result.** Quarterly walk-forward folds (min 200 train trades):
  **mean AUC 0.493 (logreg), 0.416 (RF) — at or below chance**; the p≥0.5 gate keeps
  +0.102 pp/trade while dropped trades made +0.637 pp; thr 0.55 keeps −0.064 pp; thr 0.6
  keeps n=16 at +0.662 (noise) (probe3 `meta_walkfwd_auc`, `meta_gate_thr*`).
- **Freqtrade integration.** Would have been FreqAI or an offline model + state file;
  **not built — measurement killed it first.**
- **CPU cost.** ~1 min per walk-forward (measured, RF n_jobs=2).
- **Effort.** Spent ~1 day to kill; a "proper" version (uniqueness weights, sample
  weights, embargo per AFML ch. 4-7) is 5 more days with no evidence to justify it.
- **Validation gate / kill criterion.** KILLED: walk-forward AUC < 0.5 on 5 folds. Parked
  reopen conditions: an up-regime window is collected AND features beyond price TA
  (funding, basis, BTC, Kronos) are tried; any reopen must pre-register the folds.

### W3-C11 — Funding-rate / basis filter (rank 11 — closed, do not ship)

- **Purpose (as briefed).** Block shorts when the last settled funding print is negative
  (crowded-short squeeze risk) or when perp basis is rich.
- **Assumption addressed.** #1; this was SYNTHESIS F11's OPEN question.
- **Result (this closes F11, negative).** Spliced causal series (8h feather to 2026-05-06
  + 1h feather from 2026-04-07; 1,981 prints/pair, full OOS coverage — probe2):
  fund_pos PF 1.03 (n=343) vs fund_neg PF 1.15 (n=386) on BOS_V1-causal — **sign reversed
  vs REG-F4's in-sample 3.35 vs 0.97**; FRVP sleeves dead even (1.00/1.00) or reversed
  (STACK 1.14 vs 1.07); quarterly sign flips 3-2-2 (probe3); XRP-only (the one pair with
  full-coverage funding) both cells positive (+0.548 vs +0.353 pp, probe5). Basis
  (futures−mark): median −0.2 to −0.5 bp, uncorrelated with funding (ρ 0.01–0.04), no
  trade-outcome separation (hi +0.355 vs lo +0.303 pp, probe2). Spot-basis variant is
  data-blocked anyway (SOL/SUI spot feathers absent, XRP/BTC spot ends 2026-05-16 —
  probe1).
- **What ships.** Nothing as a filter. Funding stays in the cost model — measured paid:
  2.5–8.5 USDT per sleeve over 20.7 months at 200 USDT stakes ≈ +0.002–0.011% of stake
  (probe6); SOL/SUI pre-2026-04 funding gaps stay flagged per YTBT-F4 (refetch before any
  live decision).
- **Kill criterion.** Met. Reopen only if live funding paid exceeds 5 bp/trade-equivalent
  (it is currently ~50× below that).

## 3. Phased roadmap

### Phase 0 — research gates (no capital, no keys; ~2–3 weeks calendar on this box)

| gate | content | pass condition |
|---|---|---|
| P0-1 | Slippage stress standing gate: run `work/W3/probe6_slip.py` replay on every candidate book (BOSFIX-re-scored classes now available: reports/BOSFIX.md §5) | sleeve keeps PF ≥ 1.0 at +10 bp/side AND `research/validation/gate.py` criteria re-run; honest expectation: causal STACK passes stress (1.030), most others fail |
| P0-2 | Lookahead + random-baseline audit of any sleeve promoted from the BOSFIX re-scores, incl. the 9 ssrn-2487241/4631351 classes BOSFIX patched but did not individually gate (BOSFIX §8) | `lookahead-analysis` has_bias=No AND sleeve mean/trade ≥ matched random-short arm (W2A harness) |
| P0-3 | Bull-regime control window: download SOL/SUI futures candles for a known up-regime (e.g. 2023–2024 H2) into `research/swarm/work/DATA/` via `--datadir` (public data, charter-compliant) | an up-regime window exists on disk with ≥3 months of trend_up hours; unblocks HMM/Markov-switching, meta-label reopen, BTC-gate promotion tests |
| P0-4 | Optional, budget-capped: Kronos causality + momentum-baseline walk-forward at 4h cadence (W3-C9) | ≤300 CPU-h; beats momentum gate with CI excluding 0 |
| P0-5 | Funding/basis: CLOSED by probe2/probe3 (F11 negative). Record; no further work. | — |

**Phase-0 exit (decision point, explicit).** If NO sleeve passes P0-1 + P0-2, the honest
options are: (a) run the book as a *declared short-beta risk container* (W3-C2/C3/C4/C5
stack, random-control arm beside it, no alpha claims), or (b) do not run it. That decision
belongs to the owner (SYNTHESIS Part E: "beta mandate vs edge mandate").

### Phase 1 — dry-run (paper only; ≥8 weeks, ≥100 trades)

Config: W2A's `config_oos.json` pattern — dry_run, isolated futures, 1x pinned, whitelist
union of the passing sleeves, stake = min(¼-Kelly, 5%) × vol_mult (W3-C2), ≤2
different-pair shorts (W3-C5 multiplexer), TP 6% + adx≥22 gate (the two surviving
soft rules, W2A-F5/F7), marketable-limit entries (W3-C1), protections armed (W3-C4), plus
a **random-short control arm** in a second dry-run instance with identical exits (W2A-F4
requirement, SYNTHESIS Part D).

Metrics recorded daily: per-fill slippage bp (the decisive number), funding paid, CUSUM
state per sleeve (W3-C3), regime + btc_trend labels per trade (W3-C6/C7), effective-bets
number (W3-C8), sleeve agreement counts.

**Exit to Phase 2 (ALL required):**
- ≥8 weeks and ≥100 closed trades;
- median |slippage| ≤ 3 bp/side over ≥50 fills;
- CUSUM (k=0.07, h=30) never flagged, or flagged once and cleared on the following 30 trades;
- live expectancy inside the backtest CI (rolling-100 bootstrap CI overlaps OOS prior);
- dry-run max DD ≤ 15% of dry wallet;
- every kill-switch layer passed a deliberate drill (W3-C4 gate);
- random-control comparison recorded (sleeve ≥ control, else the sleeve is beta — fine, but say so).

**Exit back to Phase 0 (ANY one):** median |slip| > 5 bp over 50 fills; rolling-100
expectancy CI < 0; CUSUM flag confirmed on the next 30 trades; live PF < 0.9 while the
random arm is ≥ 1.0 (the sleeve is worse than random — W2A's own null); DD > 15%;
a lookahead/recursive-analysis regression on any strategy change.

### Phase 2 — tiny live (4–12 weeks, capital the owner can lose entirely)

Preconditions: named owner for the kill switches (ARC-F4/F12: "a team member needs to
take ownership of a critical risk alert"); exchange-side cancel-on-disconnect enabled;
the external supervisor (REST `/stopbuy`, `/locks`, `/forceexit`) tested against the
dry instance first; 1x hard; one pair-family; ≤2 concurrent different-pair shorts; gross
≤1× equity; starting wallet ≤ 200–500 USDT.

Sizing: min(¼-Kelly ≈ 1.25% equity, vol-target multiplier clipped [0.25, 1.5]) — the
smaller of the two.

**Kill criteria (pre-registered, hard):**
- CUSUM (k=0.07, h=30) flag → `/stopbuy` for 1 week, then re-run the Phase-1 comparison; a
  second confirmed flag retires the sleeve;
- median |slip| > 5 bp/side over 50 live fills → halt and fix execution (W3-C1 kill);
- account DD > 10% → halve size; DD > 15% → flatten and return to Phase 0;
- 3 consecutive weeks of live expectancy below the random control arm → retire the sleeve
  (it failed W2A's own null in live conditions);
- any strategy-file change must re-pass `lookahead-analysis` before deployment (CI gate;
  the BOS_V1 lesson, W2A-F1/BOSFIX).

**Exit:** after 12 weeks — promote (size ×2 maximum, still inside G1/G2) on CUSUM-quiet
evidence, or retire. No third option.

## 4. What I could not establish, and why

1. **Whether any entry timing edge exists.** Four independent nulls now (W2A-F4, YTBT-F1,
   my meta-label and funding probes). Absence of evidence over 20.7 bear-market months —
   an up-regime window (P0-3) is the only way to change the conditioning set.
2. **Real slippage.** No live or dry-run fills exist (the book has never run in real
   time, brief). My +5/+10/+15/+20 bp stresses bound the problem but cannot measure it;
   Phase 1 exists to produce this number.
3. **Kronos informativeness.** Not testable within this report's budget (100–590 CPU-h);
   prior claims unverified (the May-2026 batch was never audited). Kept as P0-4.
4. **BTC-dominance effects.** No dominance series on disk; the trend label is a proxy.
5. **Markov-switching AR.** statsmodels missing from the venv and installs are forbidden
   (charter rule 4); hand-rolled filter deferred with HMM until P0-3 data exists — in a
   window with no bull regime, both would only learn "bear".
6. **Portfolio-level G1–G4 effects.** Still requires the multi-sleeve portfolio backtest
   nobody has run (SYNTHESIS Limits); Phase 1's dry-run is the first honest measurement.
7. **Meta-labeling with non-price features** (funding, basis, BTC, Kronos) — the price-TA
   version is dead (AUC < 0.5); reopening is gated on P0-3 + pre-registration, not on
   optimism.

## 5. Assumption-to-candidate map (summary)

- A1 timing edge → C10 (killed), C11 (closed), C9 (parked), C5-vote (rejected) — all null.
- A2 regime gate → C6 (labels + adx DD filter ship; vetoes rejected), C7 (monitoring-first).
- A3 Kronos → C9 (Phase-0 optional, budget-capped, pre-registered).
- A4 costs → C1 (rank 1), C11-cost-half (funding stays in cost model), probe6 stress gate.
- A5 independence → C8 (1.35 bets measured; cap shipped, ERC rejected).

## 6. Reproduction (all commands run this session, all read-only)

```
cd /home/roshan/Downloads/Algotrading
nice -n 10 .venv/bin/python research/swarm/work/W3/probe1_data.py       # inventory, corr, vol, regimes -> probe1_out.json
nice -n 10 .venv/bin/python research/swarm/work/W3/probe2_trades.py     # funding gate OOS, basis, vol-target replay, limit fills -> probe2_out.json
nice -n 10 .venv/bin/python research/swarm/work/W3/probe3_meta.py       # triple-barrier, meta-label walk-forward, Kelly, CUSUM v1, HMM -> probe3_out.json
nice -n 10 .venv/bin/python research/swarm/work/W3/probe4_cusum_kronos.py # CUSUM grid v1, Kronos smoke timing -> probe4_out.json
nice -n 10 .venv/bin/python research/swarm/work/W3/probe5_port.py       # honest CUSUM ARL, ERC, union book, XRP funding -> probe5_out.json
nice -n 10 .venv/bin/python research/swarm/work/W3/probe6_slip.py       # slippage stress, funding paid -> probe6_out.json
nice -n 10 /home/roshan/kronos/venv/bin/python /home/roshan/kronos/smoke.py  # Kronos single-forecast timing (219 s, rc=0)
```

Inputs (read-only): `user_data/data/binance/futures/{SOL,XRP,SUI,BTC}_USDT_USDT-1h-futures.feather`
+ `-1h-mark`, `-8h/1h-funding_rate` feathers; W2A trade exports
`research/swarm/work/W2A/runs/{W2A_BOSV1_CAUSAL,W2A_BOSV1_CAUSAL_STACK,W2A_FRVPC_S_BASE,W2A_FRVPC_S_STACK,W2A_RandomShort}/*.zip`;
`research/validation/gate.py` (7-criteria gate, cited by inspection);
`user_data/strategies/kronos_chromadb/` (Kronos strategy classes exist; the May-2026
batch runner `run_kronos_batch.py` + `kronos_results_20260517_074800.json` read, quoted).
No freqtrade backtest was run for this report; no file under `user_data/` was modified.

## 7. Key measured numbers (file → number)

| number | value | source |
|---|---|---|
| OOS B&H | SOL −55.8 / XRP −57.5 / SUI −76.5 % | probe1_out.json `*_bh_oos_pct` |
| pair correlations (1h) | SOL-XRP 0.798, SOL-SUI 0.783, XRP-SUI 0.766; eff bets 1.35 | probe1 `corr_1h_full`, `corr_eig` |
| daily vol | SOL 3.49 / XRP 3.28 / SUI 4.46 % mean; lag-1 autocorr 0.987 | probe1 `rv24_*` |
| trend-up share (full OOS, EMA labels) | SOL 39.4%, BTC 42.3%, both 32.2% | probe1 `*_trend_share_oos`, `both_btc_sol_trendup_share_pct` |
| funding gate OOS | BOSV1: pos PF 1.03 (n=343) vs neg 1.15 (n=386); quarterly 3-2-2 flips | probe2 `fundgate_*`, probe3 `fundgate_quarterly_BOSV1` |
| basis | median −0.2..−0.5 bp, corr w/ funding 0.01–0.04, trade split +0.355 vs +0.303 | probe2 `basis`, `basis_split_*` |
| vol-target replay | PnL 105.8→41.6 pp, maxDD 113.6→42.7 pp, mult mean 0.47 | probe2 `voltgt_replay_*` |
| limit fills | +1bp 87.8% / +2bp 76.0% / +3bp 62.8%; missed trades +0.341..+0.452 pp vs kept | probe2 `limit_fill_shorts`, probe3 `limit_miss_pnl` |
| sleeve overlap | 306 shared events (42% of BOSV1), monthly corr 0.859, vote n=306 not better | probe2 `sleeve_overlap`, `vote_2of2` |
| triple-barrier win rates | 52.1 / 50.1 / 56.9 % across pt/sl/H grid vs sleeve 60.5% | probe3 `tb_*`, `sleeve_actual` |
| meta-label walk-forward | logreg AUC 0.493, RF 0.416; gate keeps +0.102 vs dropped +0.637 pp | probe3 `meta_walkfwd_auc`, `meta_gate_thr0.5` |
| Kelly | full 5.0% equity/trade (¼ = 1.25%); FRVP ≤ 0 | probe3 `kelly_*` |
| CUSUM ARL₀ / delays | h=30: ARL₀ 226 tr; detect edge→0 in 136 tr, →neg in 85 tr (~2.4–3.9 mo) | probe5 `arl0_*`, `delay_*` |
| HMM fit | 16.3 s / 15.8k obs, 3 states, all means negative | probe3 `hmm_sol_24hret` |
| ERC | weights .336/.339/.325; port vol 0.805 vs 0.807% equal | probe5 `erc_weights`, `portvol_*` |
| union book | 950 tr, PF 1.04, monthly Sharpe 0.22, worst month −88.7 pp | probe2 `union_book`, probe5 `union_monthly*` |
| slippage stress | PF at +10 bp/side: causal 0.967, STACK 1.030, random 1.016, FRVP-stack 0.994 | probe6 `*_slip10bp_side` |
| funding paid | 2.5–8.5 USDT per sleeve / 20.7 mo | probe6 `*_funding_paid_*` |
| Kronos cost | 219 s single 24-bar forecast; walk-forward 281–591 CPU-h projected | probe4 `kronos_smoke`, `kronos_research_cost` |
| STACK monthly Sharpe | 0.88 (0 bp) → 0.18 (+10 bp/side) | probe6 `stack_monthly_sharpe_*` |

## 8. References (opened this session)

- López de Prado, M. (2018). *Advances in Financial Machine Learning*, Wiley — ch. 3
  triple-barrier & meta-labeling, ch. 4–7 sampling/embargo. Content verified via
  https://mlfinpy.readthedocs.io/en/latest/Labelling.html (quotes the chapter directly).
- Bailey, D. H. & López de Prado, M. (2014). "The Deflated Sharpe Ratio: Correcting for
  Selection Bias, Backtest Overfitting and Non-Normality", *Journal of Portfolio
  Management* 40(5). https://ssrn.com/abstract=2460551 (abstract + PDF extract opened).
- Maillard, S., Roncalli, T. & Teiletche, J. (2008). "On the Properties of
  Equally-Weighted Risk Contributions Portfolios", SSRN 1271972.
  https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1271972 (opened).
- MacLean, L. C., Thorp, E. O. & Ziemba, W. T. (2010). "Long-term capital growth: the
  good and bad properties of the Kelly and fractional Kelly capital growth criteria",
  *Quantitative Finance* 10(7), DOI 10.1080/14697688.2010.506108 — full text opened at
  https://escholarship.org/content/qt5mr5k8qj/qt5mr5k8qj.pdf.
- Hamilton, J. D. (1989). "A New Approach to the Economic Analysis of Nonstationary Time
  Series and the Business Cycle", *Econometrica* 57(2), 357–384.
  https://www.jstor.org/stable/1912559 (record opened).
- Shi, Y. et al. (2025). "Kronos: A Foundation Model for the Language of Financial
  Markets", arXiv:2508.02739. https://arxiv.org/abs/2508.02739 (abstract + method opened;
  local weights `/home/roshan/kronos/weights/`).
- Repo-internal (self-cited, verified this session): `reports/W2A.md`, `reports/REG.md`,
  `reports/YTBT.md`, `reports/BOSFIX.md`, `reports/SYNTHESIS_W1_v2.md`, `reports/ARC.md`,
  `research/validation/gate.py`.

SIMULATION ONLY
