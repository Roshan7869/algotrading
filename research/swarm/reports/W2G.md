SIMULATION ONLY

# W2G — adversarial review of SYNTHESIS_W1.md

Reviewer: W2G (risk office). Read-only. I re-ran every number in Part 1 and the two most load-bearing
citations in Part 5 from `research/swarm/data/trades.csv`, `research/swarm/work/REG/trades_regime.csv`,
`research/swarm/work/QA1/{baseline_exits.py,family_unique.csv}` and `research/swarm/work/QA3/bt/`.
All commands below are inline `nice -n 10 .venv/bin/python`, no files written.

**What reproduces.** Every row of the Part 1 filter table reproduces to the last digit
(158/112/4.01/0.49; 119/86/3.30/1.50; 159/109/3.26/0.71; 124/87/3.35/1.89; 125/80/3.05/2.11;
163/111/2.97/1.39; 105/80/2.69/2.58; 98/58/1.93/3.97) and the headline 178 / 120 / PF 2.654
reproduces exactly. The arithmetic is clean; the method and the framing are not.

---

## BLOCKERS

### W2G-F1 — Part 5's premise is false: random entries do not beat the family; the 2.51 is a mean of three per-pair PFs. [BLOCKER]
Part 5 gates the whole programme on "must each rule show edge over a random-entry short baseline
(QA1-F8: random entries beat the family)". QA1 printed the random column with
`agg(...pf=("pf","mean"))` — the unweighted mean of three per-pair PFs — and the family column with a
pooled `pf(pr)` (`work/QA1/baseline_exits.py:88` vs `:99`). Re-running QA1's own simulator on the same
534 every-4th-hour entries: per-pair PFs **4.83 / 1.53 / 1.17**, mean **2.51**, **pooled 2.01**;
family entries on the same rule **PF 2.10**, avg **+1.118%/trade** vs random **+0.804%/trade**.
The family beats the random baseline on both estimators once they are computed the same way.
Fix: strike the claim; the "random beats the family" branch of the contested question collapses, and
Part 5's alternative becomes a single out-of-sample expectancy test rather than a design choice.

### W2G-F2 — The dedupe keeper is unstated and arbitrary; the headline PF is a property of the file, not of the book. [BLOCKER]
178 / 120 / PF 2.654 is obtained only by `drop_duplicates` in **file order**. Other equally defensible
keepers on the identical event set: sorted `open_date,strategy` → 118 wins / **PF 2.515**; min-PR
keeper → 107 / **1.647**; max-PR keeper → 136 / **4.457**; mean-aggregate across sleeves → **2.733**.
The file-order keeper systematically selects the pathological sleeves: V3_LateTrail 35 events, ATR 21,
NoChase 20, V4 20, against V1 only 12.
Command: `pool.query("phase=='rank' or (phase=='matrix' and leverage==1.0)")` → `groupby(key)`.
Fix: state the aggregation rule explicitly (mean `profit_ratio` across sleeves per event), report the
keeper range alongside every PF, and stop publishing three-significant-figure PFs from this pool.

### W2G-F3 — G2 authorises exactly the exposure RSK-F5 forbids. [BLOCKER]
Synthesis G2: "≤3 concurrent shorts across SOL/XRP/SUI". RSK-F5: "max **2** simultaneous
*different-pair* shorts (**never 3**: that is one factor bet 29.6% of the time)". The cited source is
quoted in the permissive direction, on the only dimension that matters. Also: RSK's other leg is
≤8 concurrent *positions*, a different quantity from ≤3 concurrent *shorts*, and the two are silently
merged. "Gross notional ≤3× equity" cannot bind under G3 (3 positions × 10% stake × 3× leverage = 0.9×).
Fix: rewrite as (a) one process, (b) ≤2 concurrent different-pair shorts, (c) gross notional ≤1.0×
equity at 10% stake, (d) state which stop the notional is measured against.

### W2G-F4 — The 06:00–08:59 rule is fitted to an hour boundary; QA3-F4's actual bucket does not replicate. [BLOCKER]
Pooled 178: block 06–08 removes 20 trades (8 wins, PF 0.49, −0.236); block **06–11** — QA3's
significant bucket — removes 40 trades at **PF 1.21, +0.105**, i.e. it is *profitable* and is not a
filter. Inside 06–08, hour **08 alone** is n=13, 4 wins, −0.168 of the −0.236 total. By pair the
removed trades are SOL n=4 (−0.120, one 0.2% win), SUI n=9 (−0.177), **XRP n=7 (+0.061, PF 1.85)**.
This is QA1-F11's "one pair cluster, do not ban hours" warning, which the synthesis drops while
labelling the rule "HOLDS (QA3-F4)".
Fix: demote F1 to HYPOTHESIS / SOL-only, and do not cite QA3-F4 as corroboration — the windows differ.

---

## MAJOR

### W2G-F5 — Part 1 carries no CI, no p-value and no correction, and correction inverts the ranking. [MAJOR]
I ran 4,000-draw randomisation tests on the eight filters and BH at q=0.10 across them:
06–08 q=0.002 **pass**; harami q=0.032 **pass**; adx≥22 q=0.136 **fail**; no-SUI q=0.178 **fail**;
atr≤1.6 q=0.234; ret24>−3 q=0.279; rsi≤45 q=0.530; vol_z20>0 q=0.948. Part 4 ships F2 (adx) and F4
(SUI) on filters that fail the document's own screen, while F3 (harami) — labelled weakly as
"HOLDS in sign, was 19 trades" — is the one that passes. Verdicts are point-estimate rankings
presented as decisions.
Fix: add p/q and bootstrap CIs per row; ship F1+F3 only; label F2/F4 as unconfirmed preferences.

### W2G-F6 — The book's own multiple-testing result is never mentioned. [MAJOR]
RSK-F8: every top-5 DSR is 0.605–0.753 (deduped book **0.753**) at the mildest trial count (13). Part 1
then applies eight more post-hoc filters to that book and Part 4 promotes four of them to rules, with
no DSR/PSR line anywhere in the synthesis. The document's most important caveat — that nothing here
clears a deflation gate — was dropped in the compression.
Fix: one line in Parts 1 and 4: "underlying book DSR 0.75 at 13 trials; every rule below is conditional
on wave 2."

### W2G-F7 — G1 relaxes RSK's default while claiming to take the stricter reading. [MAJOR]
RSK recommendation #1 is "**Default 1x.** Hard ceiling 6x", with V3 capped at 1x and SL4-class at 3x.
G1 becomes "leverage ≤3x all pairs", i.e. a 3× default, and drops the per-strategy caps entirely.
RSK-F1 prices that: at 3x, 47.6% of trades stop out and only **80% of price-space edge is retained** —
a cost G1 never states.
Fix: "default 1x; 3x ceiling; V3 1x; 6x only after the price-denominated stop re-run (RSK rec 7)".

### W2G-F8 — G3's 0.2–0.4% risk arithmetic assumes a stop the strategies do not run. [MAJOR]
G3 = "0.2–0.4% equity risk per trade" is RSK-F7's `stake × 4% stop` at 5–10% stake. But the 4% stop is
the **LevWrapped** stop; the rank-phase sleeves run `stoploss=-0.08`. Measured stop exits in the pooled
1x data: matrix@1x n=9 at median **−3.999%**; rank n=72 at median **−2.268%, min −14.994%**, across
≥5 distinct policies (4% wrapper, 8%, 6%, 4%, 2×ATR≈−2.08%, 15%, 5%). At 10% stake the rank sleeves
risk **0.8%** of equity per trade — 2× the hard cap in G3.
Fix: state the stop in price terms per sleeve and size from realised MAE, not from a wrapper constant.

### W2G-F9 — M2's "counterfactual PF 0.03" is wrong, and the probe never traded. [MAJOR]
Re-measured from QA3's own artefact (`work/QA3/bt/backtest-result-2026-11-23_13-16-21.zip`,
strategy `ProbeNoExit2`): 15 trades, 4 wins, **PF 0.479**, sum `profit_ratio` **−3.71%**
(−11.13 USDT). **10 of 15 trades open and close on the same bar at exactly −0.1000%** (fee only) and
13 of 15 exit `beacon_target_long`. The probe did not test the strategy's exit logic; it tested
enter-and-exit-on-the-same-candle.
Fix: strike "PF 0.03"; keep the co-fire defect (independently evidenced by QA3's `cofire.py` counts);
mark the counterfactual "not evaluable", not "expect retire".

### W2G-F10 — The soft filters are never scored jointly, and jointly they cost 39% of the PnL. [MAJOR]
F1+F2+F3+F4 on the 178 events: **n=64 (36% of the book), PF 7.71, total +1.199 vs +1.974 unfiltered**;
adding ret24>−3 → n=45, PF 6.51, +0.788 (−60%). That is precisely the trade QA1-F1 and CDL-F3 warn
about ("PF bought with winners is a smaller account, not a better one") applied to the synthesis's own
recommendation set.
Fix: publish the joint row and the PnL/winner cost next to the four individual rows.

### W2G-F11 — C1 compares 138 events against a 178-event document and its "halves flip" is one 8-trade cell. [MAJOR]
C1's figures reproduce exactly on `work/REG/trades_regime.csv` deduped to **138** rank-only shorts
(fund_pos n=93 PF 2.97, fund_neg n=45 PF 2.28, wr 64.5/64.4; H1 1.91/17.08, H2 8.86/1.99). But the
rest of the synthesis scores **178** events; REG never classified the 40 matrix@1x events, so the
funding question cannot be closed on the document's own pool. And the "flip" is H1 `fund_neg` **n=8**;
H2 (n=69) *agrees* with REG's direction.
Fix: state the denominator, report the surviving 2.97 vs 2.28 PF gap as open rather than NOISE, and
extend the regime join to matrix@1x before closing it.

### W2G-F12 — ARC is dropped, and its one load-bearing finding makes G2 unenforceable. [MAJOR]
Nothing from ARC appears. ARC-Part C: freqtrade has **no cross-bot netting**; the REST surface is
`/status`, `/stopbuy`, `/forceexit`; and the docs state "you can't run 2 bots on the same account with
leverage". G2 is a portfolio rule across three pair-bots with no enforcement point on this host.
Fix: add the enforcement row (single bot multiplexing sleeves, or one account per pod + external
aggregator) and a named owner; an unenforceable hard rule is worse than no rule because it reads as
covered.

---

## MINOR

### W2G-F13 — M1's universal and its denominator are both wrong. [MINOR]
"Negative in every regime cell" is 8/10 in REG (exceptions n=2 and n=4). n=231 is the **raw row** count;
on the deduped event set longs are n=122, PF 0.26. Conclusion unchanged; the two strongest forms of the
claim are not supported by the cited report.

### W2G-F14 — Two transcription errors in Part 2. [MINOR]
M8 "BTC gate true 1.5–17% of bars" garbles QA3 (1.5–2.5% for five strategies, **16.7%** for
Supertrend). M10 "V1==SL8==V5_Hyperopt" holds on shorts only: V5_Hyperopt has 73 rows (18 longs) vs 55
for the other two.

### W2G-F15 — G4's calendar is incomplete and hard-coded. [MINOR]
FOMC/CPI conversions check out (Dec 9 14:00 ET = 19:00 UTC inside 12:00–20:00; Dec 10 08:30 ET =
13:30 UTC inside 12:30–16:30). But NEWS' own event table also lists NFP Dec 4 and PPI Dec 15, both
omitted, and the rule is two literal date strings rather than "no new entries ±N h around tier-1
prints", so it will not survive the next calendar.

### W2G-F16 — No interval on the headline 2.65, and the iid interval would be too narrow anyway. [MINOR]
Bootstrap: iid **[1.80, 4.12]**; cluster by `enter_tag` **[1.64, 5.17]**; by pair **[1.89, 3.68]**.
The 178 "events" are 10 enter_tags and ~2 independent families (RSK-F4 effective N=2.01), so every
CI computed as if iid — including the eight in my F5 — is optimistic.

### W2G-F17 — Part 5 asks a question that does not discriminate between actions. [MINOR]
"Short-beta sleeve vs each rule must beat random" is a false binary: both branches lead to the same
wave-2 test, so the answer changes nothing you would do. The gate that actually binds capital is the
one RSK-F8 already posed and the synthesis omits — does any sleeve clear a pre-registered DSR/PSR bar
out of sample. Two factual notes: if shorts switch off outside downtrends the book is flat ~46% of the
time (REG: trend_down 54.5% of 30d hours), a capacity consequence never stated; and wave-2 data does
exist (SOL/SUI 1h from 2025-02-01, 15,846 bars; 8h funding to 2026-05-06 plus 1h funding from
2026-04-07 covers the full window), so the test is feasible — the framing is the problem, not the data.

---

## What I could not establish

- **Which keeper is "right".** Mean-aggregation is defensible, min/max are the bounds; the point is that
  the synthesis publishes one of five numbers as if it were the only one.
- **Whether the co-fire defect changes any ranking.** QA3's counterfactual is unusable (F9), so the
  Vector family remains unmeasured, not retired. "Expect retire" is a forecast, not a finding.
- **Any out-of-sample statement whatsoever.** Everything in Parts 1–4 is selected on the same 178
  events; my p-values are in-sample randomisation tests on clustered data and should not be read as
  evidence of edge.
- **The gross-notional rule's correct level.** It depends on which stop is in force (F8), which the
  document does not settle.
