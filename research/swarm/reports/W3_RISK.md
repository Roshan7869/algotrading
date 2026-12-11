SIMULATION ONLY

# W3_RISK — the risk constitution for the SOL/XRP/SUI perp book

Owner question: "write the risk constitution — every constraint and limit, WHEN it applies and in
which situation — with numbers measured from our own data."

Scope: shorts on SOL/XRP/SUI USDT perps, 1h, isolated margin. All numbers below were measured
on this host, 2025-02-01 → 2026-11-23 (21 months, 15,840 1h bars per pair), from
`user_data/data/binance/futures/` (read-only) and the existing OOS backtest
`work/W2A/runs/W2A_BOSV1_CAUSAL_STACK/` (de-biased code, 618 trades, 2025-02-01 → 2026-10-23).
Scripts: `research/swarm/work/W3/risk/{00_load,01_vol,02_corr_fund_liq,03_funding_prem,
04_kelly_equity,05_equity_kill,06_final}.py`, logs in `work/W3/out/`. No bot was started, no
order was placed, nothing outside `research/swarm/` was written.

Context that binds every rule below (from the wave record, cited):
- No causal sleeve beats random shorting with identical exits OOS (W2A-F4, SYNTHESIS_W1_v2 Part B).
  The book is **short-beta exposure with a drawdown governor**, not selection edge. Risk rules
  therefore govern a beta container, not an alpha engine.
- Longs lose in every regime tested (W2A-F3: n=456, PF 0.76, CI excludes 0). `enter_long = 0`
  everywhere (SYN2 S1, SHIP).
- Both tested windows are bear markets (SOL −55%, XRP −57%, SUI −76% OOS). **No bull-regime
  control exists on disk.** Every "trade normally" below carries that caveat.

Validation of the measurement harness itself (`05_equity_kill.py`): my event-driven
mark-to-market reconstruction of the OOS book finishes at **1302.0 USDT vs the freqtrade
wallet feather's 1302.8** (diff 0.06%); maxDD −18.05% (mine, MTM) vs −16.48%
(wallet MTM) vs 13.40% (freqtrade's account-DD metric — it understates MTM drawdown; use MTM).

---

## PART 1 — THE MEASURED BASE (what the data says the book is exposed to)

### 1.1 Realized volatility (1h, EWMA halflife 42h) — `01_vol.py` §A

| pair | q50 %/h | q75 | q90 | q95 | q99 | max |
|---|---|---|---|---|---|---|
| SOL | 0.699 | 0.860 | 1.058 | 1.208 | 1.713 | 2.317 |
| XRP | 0.643 | 0.826 | 1.045 | 1.356 | 2.065 | 3.332 |
| SUI | 0.897 | 1.121 | 1.371 | 1.563 | 2.124 | 3.553 |

In the 24 worst index-hours, ewma_vol runs 1.6–2.1× its all-sample mean (§E). SUI is
structurally the most volatile pair (q50 0.90 vs 0.64–0.70).

### 1.2 Adverse 1h moves (gap vs prior close, within one bar) — `01_vol.py` §B

Short-adverse = up-gap. Frequency per pair per year (15,840 bars ≈ 0.58 pair-years each):

| threshold | SOL | XRP | SUI |
|---|---|---|---|
| ≥2% | 259/yr | 254/yr | 499/yr |
| ≥4% | 24.3/yr | 34.8/yr | 70.8/yr |
| ≥7.33% (=12x liq dist) | 1.7/yr | 4.4/yr | 7.7/yr |

Worst observed single bars: SOL **+15.86%** and XRP **+21.61%** (both 2025-03-02 15:00–16:00),
SUI **+13.69%** (2025-04-09 17:00). The 2025-03-02 event hit **all three pairs within the same
two hours** (+21.6/+15.9/+7.6 then +15.8/+14.4/+9.7) — a short book eats its worst hour on every
pair simultaneously (event anatomy in `06_final.py` §B). 2025-04-09 repeated the pattern at
+12.0/+10.5/+13.7. Two coordinated squeezes in 21 months, both outside any local news archive.

Downside (long-adverse): 2025-10-10 21:00 printed SUI low **−81.6%** vs the prior close (wick to
0.5669 from 3.076, close back at 2.52), XRP −52.8%, SOL −28.2% the same hour. One bar, all pairs,
full recovery within 3h. This kills every long thesis (already dead per W2A-F3) and proves the
exchange can print a bar 3.5–10× wider than any stop we run.

### 1.3 Adverse 4h excursion from any bar close — `01_vol.py` §C

| pair | q90 | q95 | q99 | max |
|---|---|---|---|---|
| SOL | 2.48% | 3.27% | 5.42% | 27.94% |
| XRP | 2.33% | 3.19% | 5.76% | 35.10% |
| SUI | 3.08% | 4.22% | 7.29% | 22.14% |

A short opened at a random hour sees ≥4% against it within 4h on 2.7–5.6% of hours.

### 1.4 Correlation and effective bets — `02_corr_fund_liq.py` §A–C

Hourly-return correlation, full window: SOL/XRP **0.800**, SOL/SUI 0.787, XRP/SUI 0.766.
24h-window correlation: q95 0.94–0.95, **>0.90 during 17.7–21.2% of all hours**.
Conditional: in 24h-index < −10% selloff hours (1.1% of hours) corr rises to 0.798–0.855; in
+10% squeeze hours 0.713–0.874; in all-3-vol-spike hours 0.815–0.850.

Effective number of independent bets (participation ratio on the 3×3 return corr): **1.34**
overall, **1.26 in selloff hours, 1.25 in vol-spike hours** — diversification across these three
pairs is worth ~1.3 bets at the price level, and collapses toward 1.25 exactly when it matters.
RSK-F4's PnL-level effective N across pairs was 2.43 — higher only because entries are
staggered in time, which a correlation-spike situation removes. **Risk-budget the book as ONE
bet in selloffs/vol-spikes, ~2 bets in normal hours.**

### 1.5 Funding — `03_funding_prem.py` §A–B (per-print, 8h cadence, 2,027 prints SOL)

| stat | SOL | XRP | SUI |
|---|---|---|---|
| mean rate per 8h print | −0.000001 (−0.06%/yr) | +1.7e-05 (+1.83%/yr) | +2.7e-05 (+3.00%/yr) |
| prints ≤ −3bp (shorts crowded) | 22 (≈32/yr) | 4 total | 6 (≈9/yr) |
| prints ≤ −5bp | 12 (≈17/yr) | 0 | 0 |
| 72h funding P&L of a short, q95 | +0.078% | +0.087% | +0.085% |

Funding is **income** for this short book (net +2.77 USDT over 618 OOS trades, ~1% of edge —
`05_equity_kill.py` §F). It is not a cost risk. It IS a **squeeze signal**: in SOL hours with
funding ≤ −5bp (n=98), forward-24h return is mean **+1.77%**, q95 **+11.15%**, q99 **+13.99%**,
max +14.73% — the crowded-short tail is exactly the short-squeeze tail (§B).

### 1.6 Premium/mark dislocation — `03_funding_prem.py` §C, true 1h-mark segment (2026-04-07+, n=5,521)

|prem| ≥1% on 0.24–0.33% of hours, ≥3% on 0.07%, max 3.2% (SOL) / 3.8% (SUI). Mark dislocation is
rare and small; funding feeds on it, not on fantasy gaps. (Pre-2026-04 the 8h mark makes premium
unmeasurable — that segment is excluded, not averaged in.)

### 1.7 Liquidation distance vs measured gaps — `02_corr_fund_liq.py` §F, `06_final.py` §A

Isolated, MMR 1%: distance = 1/L − 1%. Bars in 21 months whose 1h up-gap exceeded it:

| L | liq dist | bars over it (47,520 pair-hours) | verdict |
|---|---|---|---|
| 1 | 99.0% | 0 | safe by construction |
| 2 | 49.0% | 0 | safe |
| 3 | 32.3% | 0 | safe |
| 4 | 24.0% | 0 | safe |
| 6 | 15.7% | **3** (2025-03-02 SOL/XRP) | borderline — gap-through happened |
| 12 | 7.33% | **25** | rejected: ~1 bar/20 months/book |
| 18 | 4.56% | worse | rejected outright |

**The binding constraint on leverage is the 2025-03-02/2025-04-09 coordinated squeeze, not
drawdown.** Requiring liq distance ≥ 2× the worst measured 1h up-gap (SOL 15.9%, XRP 21.6%,
SUI 13.7%) gives L ≤ 3.0 (SOL), ≤ 2.3 (XRP), ≤ 3.5 (SUI). This is stricter than RSK-F2's 6x
because the 21-month window contains bars 2–3× worse than the 30-day window RSK measured.

### 1.8 The OOS book's own behaviour (`04_kelly_equity.py`, `06_final.py` §C–F)

618 trades, 61.5% win, mean +0.250%/trade-of-stake at ~20% stake (wallet/5), +30.2% total,
maxDD 13.4% (freqtrade account metric) / 16.5% (wallet MTM) / **18.05% (my MTM reconstruction)**.
Loss distribution: q1 −8.11% (the 8% stop), mean win +3.01%, mean loss −4.15%, skew −0.50.
Worst day −4.27%, worst week −5.39%, worst 7-day −7.24%. Days ≤ −2%: 0.9/month; weeks ≤ −5%:
2 in 90. **Longest underwater stretch: 6,077h = 253 days; 88.7% of all hours sat ≥2% below a
prior peak; 63.4% ≥5% below; the book was below some prior peak 94.9% of the time.** Anyone
funding this book must sign up for eight straight months in drawdown as the *median
experience*, not the tail.
Concurrency: 0 positions 39% of hours, 1: 26%, 2: 20.3%, **3: 14.7% — always three distinct
pairs, never stacked same-pair** (`06_final.py` §F). Peak gross ≈ 0.6× equity.

### 1.9 Sizing math — `04_kelly_equity.py` §B

Per-equity per-trade: mean +0.0499%, sd 0.8183% → per-trade Sharpe **0.061**. Full Kelly =
mean/var = **7.45 (745% of equity)** — a number with no operational meaning — and the bootstrap
95% CI on full Kelly is **[−176%, +1814%]**, which spans zero. **Kelly is not identifiable at
this Sharpe and sample size. Fractional Kelly is therefore NOT the sizing method; fixed
fraction is**, scaled to a drawdown tolerance (linear in stake, MAR-flat — RSK-F7), with one
measured overlay (vol-spike half-stake, below).

---

## PART 2 — THE SITUATION MATRIX

Action scale: TRADE = full size; REDUCE = half stake; SHORTS OFF = manage exits only, no new
entries; FLAT = close everything; KILL = close everything and halt the process until human re-arm.
"Frequency" is measured on 2025-02-01 → 2026-11-23 unless noted.

| # | Situation | Action | Trigger (numeric, causal — computable at the decision hour) | Measured frequency | Enforced by | Status |
|---|---|---|---|---|---|---|
| S1 | Downtrend (1h EMA50<EMA200, close<EMA50) | TRADE (shorts) | regime label on last closed 1h bar | SOL 36.7% / XRP 42.1% / SUI 42.4% of hours (`01_vol.py` §D) | none needed — the book's native state | MEASURED |
| S2 | Uptrend (EMA50>EMA200, close>EMA50) | TRADE (shorts) — **but see caveat** | regime label | 22.3–27.7% of hours (§D) | none | MEASURED in-window (W2A-F10: short PnL flat-to-better in 4h-up structure); **no true bull window exists on disk — treat as ASSUMED beyond choppy rallies** |
| S3 | Range | TRADE (shorts) | neither label | ~35% of hours (§D) | none | MEASURED |
| S4 | Vol spike (single pair) | REDUCE to 0.5× stake on that pair | pair ewma_vol(42h) > q90: SOL >1.058%/h, XRP >1.045%/h, SUI >1.371%/h | 10% of hours per pair; P(1h up-gap ≥4%) jumps 9–23× inside the spike (SOL 1.83% vs 0.11%, XRP 2.84% vs 0.13%, SUI 4.10% vs 0.44% — `06_final.py` §G) | `custom_stake_amount()` reading the same EWMA series | **MEASURED — the only overlay that improved BOTH return (+11.2 USDT, 1302.0→1313.2) and maxDD (18.05→15.32%) in the OOS replay (`05_equity_kill.py` RULE D)** |
| S5 | Vol spike, all 3 pairs | REDUCE all; treat as ONE bet | all-3 ewma_vol > own q90 | 6.1% of hours (`01_vol.py` §D) | `custom_stake_amount()` + `confirm_trade_entry()` | MEASURED (corr 0.815–0.850 in these hours, effective bets 1.25) |
| S6 | Funding extreme (crowded shorts) | REDUCE to 0.5× at ≤ −3bp; block new entries at ≤ −5bp on that pair | last funding print (8h cadence) | SOL ≤−3bp 32/yr, ≤−5bp 17/yr; XRP 4 prints total; SUI 9/yr (`03_funding_prem.py` §A). Would have touched 7 (−3bp) / 5 (−5bp) of 618 OOS entries | `confirm_trade_entry()` (block) + `custom_stake_amount()` (halve) | MEASURED trigger + MEASURED squeeze tail (fwd-24h mean +1.77%, q95 +11.2% in SOL ≤−5bp hours); in-window P&L cost of the gate: −37 USDT of 1302 (−2.8%) — cheap tail insurance |
| S7 | Correlation spike | third pair OFF (max 2 different-pair shorts) | 24h rolling corr of any two held/open pairs > 0.90 | >0.90 on 17.7–21.2% of hours per pair; selloff hours corr 0.798–0.855 | `confirm_trade_entry()` pair-count + corr series | MEASURED trigger; in-window effect ~neutral (final 1301 vs 1302, 22 entries blocked) but 2025-03-02 anatomy (all-3 squeeze same hour) is the justification |
| S8 | Exchange / data outage | KILL (supervisor), positions to manual review | no fresh 1h candle for that pair for ≥3h, OR no fill/quote stream for ≥10min while positions open | **0 gaps in the local feathers** (`01_vol.py` §F) — live outages are unmeasurable from backtest data | **external supervisor** (heartbeat + REST `/stopbuy`, `/forceexit`); freqtrade cannot enforce its own data outage | ASSUMED (trigger), MEASURED (absence in backtest data) |
| S9 | Tier-1 news print | SHORTS OFF (no NEW entries) from 4h before to 2h after the print; existing positions keep stops | calendar: FOMC, CPI, NFP, PPI (Dec 2026: NFP Dec 4, FOMC Dec 9 19:00 UTC → block 12:00–20:00, CPI Dec 10 13:30 → block 12:30–16:30, PPI Dec 15) | 4 events/month ≈ 4–6% of hours blocked (NEWS.md §4; dates VERIFIED by NEWS from federalreserve.gov/bls.gov) | `confirm_trade_entry()` time gate, or cron `/stopbuy` windows | ASSUMED as a risk control (NEWS: 1 of 10 worst trades had news; headlines lag bars — effect unmeasured; cost is a few % of entry hours) |
| S10a | Drawdown ≥ 8% from peak | SHORTS OFF (no new entries) until DD recovers above −8% | MTM equity vs running peak | OOS book spent 5,460h (36.2%) below −8%; the 8% block caps replay maxDD at 8.31% (vs 18.05%) at a cost of 295 USDT / 23% of window return (`05_equity_kill.py` RULE A, `06_final.py` §C) | **freqtrade `MaxDrawdown` protection** (lookback, stop_duration) approximates it; exact MTM-peak logic needs code | MEASURED (cost and benefit both) |
| S10b | Drawdown ≥ 15% from peak | KILL: FLAT + halt, human re-arm | MTM equity vs running peak | OOS book crossed −15% for 584h (3.9%); freqtrade account-metric (13.4%) never saw the MTM 18% — **use MTM** | external supervisor (equity watcher + `/forceexit`), because freqtrade's own DD metric understates MTM | MEASURED |
| S10c | Daily loss ≤ −4% (MTM) | SHORTS OFF for the rest of that UTC day | rolling 24h book MTM P&L | 2 of 629 OOS days (0.1/month). **Note: a −2% daily stop (0.9/month) measured NEGATIVE — final 1149 vs 1302 and maxDD −20.77% (worse) — blocking re-entries after losing days hurts a mean-reverting short book; do NOT ship −2/−3% stops as expectancy rules** | `confirm_trade_entry()` day-gate (code) | MEASURED (negative for −2/−3%; −4% shipped as behavioural breaker, ASSUMED benefit) |
| S10d | Weekly loss ≤ −5% | REDUCE all stakes 0.5× for the next week | rolling 7d book MTM P&L | 2 of 90 OOS weeks | `custom_stake_amount()` (code) | ASSUMED (behavioural; measured fire-rate) |
| S11 | Liquidation proximity | banned by construction (see R5–R7); at 1x liq distance is 99% | n/a | 0 bars in 21 months threaten a 1x short | `leverage()` callback + config | MEASURED |

Situations S10c/S10d fire on the **book's** MTM equity, which requires the external supervisor
(or a single multiplexed bot) to compute — freqtrade protections see per-strategy realized
trades, not book MTM. That is the single biggest enforcement gap in this stack.

---

## PART 3 — THE RULES (the constitution)

Each rule: WHEN / WHAT / NUMBER / test / enforcement / MEASURED-ASSUMED. Ordered by how much
damage it prevents.

**R1 — No longs. `enter_long = 0` in every sleeve.** WHEN: always. WHAT: removes the losing
side. NUMBER: longs n=456 OOS, PF 0.76, −0.475%/trade, CI excludes 0 (W2A-F3); the 2025-10-10
bar (SUI −81.6% wick) is what a long book eats. Test: any long entry in a run = fail. Cost: one
line per sleeve. MEASURED. Native: strategy code (already SHIP per SYN2 S1).

**R2 — Default leverage 1x; hard ceiling 3x; 6x/12x/18x rejected.** WHEN: always; step-ups per
R12. WHAT: caps gap-liquidation risk. NUMBER: liq distance must exceed 2× worst measured 1h
up-gap → L ≤ 3.0 (SOL), ≤ 2.3 (XRP), ≤ 3.5 (SUI) (`02_corr_fund_liq.py` §F + §1.7); at 12x,
25 bars in 21 months blew through the liq distance; RSK-F1 additionally shows L>1 is not the
same strategy (edge retained 80% at 3x, 44% at 6x). Test: `leverage()` returns >1 in a run =
fail. Cost: callback exists (`LevWrapped` pattern). MEASURED (frequency table) + ASSUMED (the
2× safety factor). Native: `leverage()` callback.

**R3 — Per-trade risk cap: 0.8% of equity (at 1x, 10% stake, 8% stop).** WHEN: every entry.
WHAT: the loss if the stop fills. NUMBER: stop in force OOS = 8% (distribution §1.8: loss q1
−8.11%, mean loss −4.15%); 10% stake × 8% = 0.8% equity; SYN2-G3's rule — always size from the
stop actually in force, never a wrapper constant. Test: stake × stop > 0.8% = fail. Cost:
`custom_stake_amount()` or fixed `stake_amount`. MEASURED.

**R4 — Sizing method: fixed fraction at 10% stake, vol-spike overlay, no Kelly.** WHEN: every
entry. WHAT: stake selection. NUMBER: full Kelly = 745% of equity with 95% CI [−176%, +1814%]
— **not identifiable; do not deploy any Kelly fraction** (§1.9). Fixed fraction is linear
(RSK-F7), so stake sets the return/DD level: OOS at ~20% stake → maxDD 18.05%, so **10% stake →
≈9.0% expected maxDD; with the vol-spike overlay (which cut maxDD by 15% proportionally:
15.32/18.05) ≈7.7%** — just inside the R8 8% entry-block, i.e. at 10% stake the block still
fires on bad windows (that is its job). Vol-spike half-stake (S4) is
the only overlay with measured positive effect on return AND drawdown (final 1313 vs 1302;
maxDD 15.32 vs 18.05). Continuous ATR/vol targeting
remains NOT deployed (RSK-F7: hurts 4 of 5 sleeves and the book). Test: replay DD at tolerance.
Cost: ~30 LOC `custom_stake_amount()` + EWMA series in the dataprovider. MEASURED (Kelly
non-identifiability, overlay effect); the 10% level itself is a tolerance choice — ASSUMED.

**R5 — Concurrency: ≤3 positions, ≤2 different pairs once S7 fires, never 2 in one pair.**
WHEN: every entry decision. WHAT: portfolio heat. NUMBER: the OOS book held 3 distinct pairs
14.7% of hours and never stacked a pair (`06_final.py` §F); all-3-short is one factor bet
(SYN2-F3: V1 family held all three 29.6% of hours); effective bets 1.34 falling to ~1.25 in
stress. Gross notional ≤1.0× equity at 1x (SYN2-G2; measured book peak 0.6×). Test: any hour
with >3 positions or gross >1.0× = fail. Cost: `confirm_trade_entry()` book-state check —
**only valid if the book is ONE process; freqtrade has no cross-bot netting** (SYN2-G2/F12, ARC).
MEASURED. Native: partially (`max_open_trades`), the 2-pair-when-correlated leg needs code.

**R6 — Funding gate (S6).** WHEN: pair funding ≤ −3bp (halve) / ≤ −5bp (block new shorts).
WHAT: crowded-short squeeze risk. NUMBER: trigger rates §S6; conditional fwd-24h +1.77% mean /
+11.2% q95 in SOL crowded hours; in-window cost −2.8% of book return. Test: replay with/without
gate. Cost: funding series into `confirm_trade_entry()` (freqtrade exposes funding_rate in
dataprovider). MEASURED trigger; ASSUMED transfer to XRP/SUI (only 4/6 prints ever hit −3bp
there — the gate is effectively SOL-only).

**R7 — Correlation gate (S7).** WHEN: 24h rolling corr between any two pairs with open/entry
positions > 0.90. WHAT: blocks the third pair. NUMBER: fires 17.7–21.2% of hours; replay ~
neutral (1301 vs 1302, 22 blocks); justification is the 2025-03-02 all-pair squeeze. Test:
replay. Cost: corr series in entry logic (~20 LOC). MEASURED trigger, ASSUMED benefit (the
replay can't show it; the event anatomy does).

**R8 — Drawdown governor (S10a/S10b).** WHEN: book MTM DD from peak. WHAT: entry block at
−8%, kill at −15%. NUMBER: OOS book spent 36.2% of hours below −8% and 3.9% below −15%;
entry-block caps replay maxDD at 8.31% for −23% of window return; the book's natural maxDD is
18% MTM. At R4's 10% stake the expected maxDD is ≈9%, so the −8% block WILL fire in every deep
drawdown and stay armed for weeks (the 20%-stake book spent 253 consecutive days underwater) —
that is the intended behaviour: it converts a deep drawdown into a flat-and-wait, at the
measured price of ~23% of window return. Test:
replay. Cost: `MaxDrawdown` protection approximates the −8% leg natively (per-strategy,
realized-only — **understates MTM**); the −15% kill and true MTM peak need the external
supervisor. MEASURED (both the cost and the cap), ASSUMED (hysteresis design).

**R9 — Calendar blackout (S9).** WHEN: 4h before → 2h after tier-1 prints. WHAT: no new
entries; stops unaffected. NUMBER: 4 events/month, ~4–6% of hours; measured effect nil (NEWS:
headlines lag bars; 1/10 worst trades) — shipped as cheap gap insurance, not edge. Test: entries
inside blackout = fail. Cost: `confirm_trade_entry()` time gate + a monthly event table (NEWS
`events.md` already VERIFIED for Dec 2026: NFP Dec 4, FOMC Dec 9 19:00 UTC, CPI Dec 10 13:30,
PPI Dec 15). ASSUMED as risk control, MEASURED event dates.

**R10 — Daily/weekly behavioural stops (S10c/S10d).** WHEN: book MTM day ≤ −4% → no new entries
that UTC day; week ≤ −5% → half stakes next week. WHAT: caps the human reaction to a bad day,
not the market. NUMBER: −4% days: 2 in 629 (0.1/month); −5% weeks: 2 in 90. **−2%/−3% daily
stops measured NEGATIVE (final 1149, maxDD worse) and are explicitly not shipped.** Cost:
day-gate in `confirm_trade_entry()`. ASSUMED (behavioural), MEASURED fire-rates and the
negative result for tighter stops.

**R11 — Stop in force: 8% with trailing (OOS configuration), never wider than 2× realised MAE.**
WHEN: every position. WHAT: loss floor. NUMBER: OOS stop distribution q1 −8.11% (stop fills),
mean loss −4.15%; trailing on (the OOS run's `trailing_stop=True`); TP6 remains a DD control
(W2A-F5: DD 27.9→21.3, 28.3→13.4 at flat expectancy). A 1h up-gap of 15.9–21.6% exists
(§1.2), so the stop is a floor, not a guarantee — which is exactly why R2 bans >3x. Test:
`stoploss` config per sleeve. Cost: existing strategy code. MEASURED.

**R12 — Leverage ladder (the only permitted step-ups).** WHEN: all conditions must hold.
WHAT: L rises 1x → 2x → (never above 3x; XRP never above 2x).
Step 1x→2x requires: (a) BOSFIX re-scores show a causal sleeve with OOS expectancy CI excluding
zero vs a random-short arm (today none does — W2A-F4); (b) the price-space stop re-parameterised
per RSK rec 7 (stop = max(4%/L, 1.5×ATR%)); (c) 3 months of paper/live tracking with MTM maxDD
< 8% and gap-through-stop count = 0; (d) liq distance at 2x (49%) ≥ 2× worst measured 1h
up-gap (satisfied for all pairs). Step 2x→3x repeats (c) at 2x and caps SUI/SOL at 3x, XRP at
2x. ANY breach of R8's −15% kill drops the book one rung permanently. NUMBER: gap table §1.7.
Cost: config + re-backtest matrix. ASSUMED (forward-looking gates), MEASURED (the ceiling
arithmetic).

**R13 — Minimum capital: 1,000 USDT.** WHEN: at launch. WHAT: makes R3/R8 operationally
meaningful. NUMBER: at 1,000, stake 10% = 100 USDT ≥ 20× Binance's 5-USDT min notional
(ASSUMED exchange constant, not verifiable from local data); risk unit 0.8% = 8 USDT > fees+spread
on a 100-USDT notional (0.1% RT ≈ 0.10 USDT); the −8%/−15% DD thresholds (80/150 USDT) are
measurable against position noise; below ~300 USDT the min-notional and fee granularity
distort fixed-fraction sizing. Test: dry-run wallet size. ASSUMED (arithmetic stated; the
5-USDT min notional is an exchange constant, not measured locally).

**R14 — One process, or one subaccount per pod + external aggregator.** WHEN: always. WHAT:
makes R5/R8/R10 enforceable at all. NUMBER: freqtrade has no cross-bot netting; the docs forbid
two bots on one leveraged account (SYN2-G2 enforcement row, ARC Part C); REST surface is
`/status`, `/stopbuy`, `/forceexit`. Test: two bots sharing one leveraged account = fail. Cost:
the largest line item — a supervisor process (heartbeat, MTM equity, DD kill, outage kill)
that owns the kill switch. ASSUMED (architecture), MEASURED (REST surface from local docs).

**R15 — Random-short control arm beside every paper/live test.** WHEN: any forward test.
WHAT: the gate that justifies the book's existence as beta. NUMBER: W2A-F4 — random 534 entries
matched the causal family OOS; the book is drawdown-governed beta, so the control arm is the
only way to notice when even that stops working. Test: control arm PF within CI of book PF =
book still "works as beta"; control arm beats book = kill. Cost: one extra strategy + config.
MEASURED requirement (SYN2 Part D).

---

## PART 4 — WHAT FREQTRADE ENFORCES NATIVELY vs WHAT NEEDS CODE

| Rule | Native freqtrade | Needs code / external |
|---|---|---|
| R1 no longs | yes — strategy `enter_long=0` (exists) | — |
| R2 leverage caps | yes — `leverage()` callback | — |
| R3 risk per trade | partially — `stake_amount`/`custom_stake_amount` | stop-in-force audit per sleeve |
| R4 vol-spike overlay | no | `custom_stake_amount()` + EWMA feed (~30 LOC) |
| R5 concurrency | partial — `max_open_trades` | 2-pair-when-corr>0.90 leg → `confirm_trade_entry()` |
| R6 funding gate | no | `confirm_trade_entry()` + funding dataprovider (~20 LOC) |
| R7 correlation gate | no | `confirm_trade_entry()` + corr series (~20 LOC) |
| R8 DD governor | partial — `MaxDrawdown` protection (realized, per-strategy, understates MTM) | true MTM-peak block + −15% kill → external supervisor |
| R9 calendar blackout | partial — `protections` has no calendar type | `confirm_trade_entry()` time gate + event table |
| R10 daily/weekly stops | partial — `StoplossGuard`/`CooldownPeriod` approximate the *intent* | book-MTM day gate needs the supervisor |
| R11 stop/trailing/TP6 | yes — existing strategy code | — |
| R12 ladder | yes mechanically (`leverage()`) | the *conditions* are process rules (human gate) |
| R8/S8/S10 kill switch | **no** | external supervisor: heartbeat, MTM equity, `/stopbuy`, `/forceexit` |
| R14 architecture | no | supervisor process (systemd) |
| R15 control arm | yes — second strategy in the same backtest/paper config | — |

Protections worth configuring day one (native, cheap): `MaxDrawdown` (R8 first leg),
`StoplossGuard` (pause a pair after 3 stop-outs in 48h — the measured re-entry churn from
RSK-F1), `CooldownPeriod` 4h per pair.

---

## PART 5 — WHAT I COULD NOT ESTABLISH

- **Whether the entry-blocking rules help in a window that matters.** The kill-button replay
  runs on ONE equity curve from ONE de-biased strategy in ONE bear market. DD-kill cost 23% of
  return there; its value is in the unobserved regime where a short book does NOT recover
  (bull flip). No such window exists locally (both windows are declines).
- **True intrabar path.** Gap stats use 1h high/low; a stop can be jumped inside the bar. The
  2025-10-10 SUI wick (−81.6% in one bar, full recovery) is the measured proof such paths
  exist; 5m data would refine, not change, the ladder ceiling.
- **Live outage frequency.** The local feathers have zero gaps; real outages are unmeasurable
  from backtest data. S8's trigger is engineering judgment.
- **Funding-gate transfer to XRP/SUI.** Only SOL ever printed ≤ −5bp. The gate is measured for
  SOL and assumed identical elsewhere.
- **Exact maintenance margin.** MMR 1% (0.5% sensitivity in RSK-F2); real Binance brackets depend
  on notional. Both tabulated in `02_corr_fund_liq.py` §F.
- **Any bull-regime behaviour.** Every "trade normally" in S2 covers choppy rallies only
  (W2A-F10); what this book does in a real uptrend is unknown and R12 refuses to find out with
  size.
- **News effect.** NEWS measured headlines lagging bars; the blackout is gap insurance with
  unmeasured effect, priced at ~4–6% of entry hours.

---

## PART 6 — REPRODUCTION

```
cd ~/Downloads/Algotrading
nice -n 10 .venv/bin/python research/swarm/work/W3/risk/00_load.py          # merge feathers -> out/*_1h_merged.feather
nice -n 10 .venv/bin/python research/swarm/work/W3/risk/01_vol.py          # vol/gap/regime/outage/flash-crash
nice -n 10 .venv/bin/python research/swarm/work/W3/risk/02_corr_fund_liq.py# corr, eff bets, funding hours, liq table
nice -n 10 .venv/bin/python research/swarm/work/W3/risk/03_funding_prem.py# funding prints, squeeze conditioning, premium
nice -n 10 .venv/bin/python research/swarm/work/W3/risk/04_kelly_equity.py # per-trade dist, Kelly CI, wallet DD stats
nice -n 10 .venv/bin/python research/swarm/work/W3/risk/05_equity_kill.py  # MTM reconstruction + all rule replays
nice -n 10 .venv/bin/python research/swarm/work/W3/risk/06_final.py        # gap liq freq, event anatomy, underwater, census
```
Logs: `work/W3/out/{01_vol,02_corr,03_funding,04_kelly,05_kill,06_final}.log`.
Inputs read (read-only): `user_data/data/binance/futures/{SOL,XRP,SUI}_USDT_USDT-{1h,8h}-futures/
-mark/-funding_rate.feather`, `work/W2A/runs/W2A_BOSV1_CAUSAL_STACK/backtest-result-*.zip`
(trades + wallet feather), `reports/{RSK,W2G,NEWS,SYNTHESIS_W1_v2,W3_MARKET_READINESS_BRIEF}.md`.
No file under `user_data/` was modified; no freqtrade process was started.

SIMULATION ONLY
