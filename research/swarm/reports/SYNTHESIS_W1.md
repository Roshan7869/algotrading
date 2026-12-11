SIMULATION ONLY — Wave 1 synthesis (judge: Claude Opus, parent session). Authored by the parent from 8 reviewer reports
(QA1 QA2 QA3 CDL RSK REG NEWS ARC); reviewers were read-only on each other, so the parent wrote this file.

Window scored: 2026-10-24 -> 2026-11-23, SOL/XRP/SUI 1h perps. Market fell 27-31%, Fear & Greed 51 -> 11.
Everything below was selected on this window. Nothing is out-of-sample yet.

==== PART 1 — PARENT RE-MEASUREMENT (same trades.csv, rank + matrix@1x, deduped by pair/open_date/is_short)

Deduped shorts: n=178, 120 wins, PF 2.65.

  rule           kept n  wins  PF in   PF of removed   verdict
  not 06-08 UTC    158    112   4.01        0.49        HOLDS (QA3-F4)
  adx14>=22        119     86   3.30        1.50        HOLDS (QA1-F2)
  no harami        159    109   3.26        0.71        HOLDS in sign (CDL-F2, was 19 trades)
  noSUI            124     87   3.35        1.89        HOLDS but SUI still profitable -> size, don't ban
  ret_24h>-3       125     80   3.05        2.11        weak
  atr_pct<=1.6     163    111   2.97        1.39        weak
  rsi14<=45        105     80   2.69        2.58        FAILS pooled (QA1-F1/QA2-F5 are family-specific)
  vol_z20>0         98     58   1.93        3.97        REVERSES pooled (QA2-F6 does not generalise)

Corrections to reviewer claims:
  C1  REG-F4 funding gate (shorts fund>=0 PF 3.35 vs fund<0 0.97) is a duplicate-row artefact.
      Deduped: fund>=0 n=93 PF 2.97, fund<0 n=45 PF 2.28, win rate 64.5% vs 64.4%. Halves flip
      (H1 neg 17.08 / pos 1.91; H2 neg 1.99 / pos 8.86). Downgraded to NOISE.
  C2  QA2-F6 vol_z20>0 and QA1/QA2 rsi<=45 do not survive pooling across families. Keep only as
      family-local hypotheses.
  C3  QA1 "funding column degenerate (3 values)" is correct for trades.csv funding_rate; REG used its own
      funding join (funding_rate_rg). Use REG's join for any future funding test.
  C4  NEWS-F3 already showed raw-row filters inflate; the same applies to C1. Rule: every filter is
      scored on deduped events only.

==== PART 2 — CONFIRMED MECHANICAL FINDINGS (no regime assumption, fix regardless)

  M1  Longs: n=231, PF 0.29, win 25.1% (re-measured). Negative in every regime cell. Disable longs in all
      BOS/FRVP sleeves. (QA2-F1, QA3-F1, REG-F1, NEWS-F4)  NOTE: this is also the regime-bound finding most
      likely to reverse in an uptrend — see wave 2 test W2-T1.
  M2  9 Vector strategies: exit fires on the entry bar, freqtrade drops the entry silently
      (backtesting.py:1270). Fix then re-rank; counterfactual PF 0.03 -> expect retire. (QA3-F2)
  M3  V3_LateTrailMerge: RSI<45 exit bans RSI<45 entries; its PF is an artefact. (QA1-F4)
  M4  custom_stoploss dead (use_custom_stoploss unset) and trail arms at +12/+20% vs max MFE 8.4%. (QA1-F5)
  M5  FRVP ATR trail arms at 1.5 ATR with 2.0 ATR width -> stop below entry. Bug. (QA2-F2)
  M6  Stop is ROE-denominated: price stop = 4%/L. Leverage multiplies stop-outs, not edge; edge per notional
      retained 100/80/44/18/9% at 1/3/6/12/18x. 12x/18x liquidation < worst 1h bar. (RSK-F1..F3)
  M7  PairsTradingStatArb PF from 3 force_exits; own exits -18.2%. Naked directional leg. Retire. (QA3-F3)
  M8  6 classic TA strategies zero trades from BTC gate (true 1.5-17% of bars). Retire. (QA3-F8)
  M9  EnsembleStrategy crashed rc=1 — NaN row, not "flat". (QA3-F12)
  M10 Duplicates: V1==SL8==V5_Hyperopt, VolConfirm==CVD, Causal==CausalLev; top-5 = ~2 independent bets.
      (RSK-F4, REG-F7, QA2)

==== PART 3 — NULL RESULTS (do not build on these)

  candlestick patterns: 66 tests, 0 candle survivors (CDL-F1, F5)
  lexicon news sentiment: no correlation with 4h bars (NEWS-F2)
  "news before entry" filter: duplicate-row artefact (NEWS-F3)
  1h trend label for shorts: CIs overlap, halves flip (REG-F2)
  funding sign: see C1
  vol targeting vs fixed fraction: fixed fraction wins on the book (RSK-F7)

==== PART 4 — MARKET-AWARE GATE v0 (candidate, to be tested out-of-sample in wave 2)

Hard (risk office, unconditional):
  G1  leverage <= 3x all pairs (RSK cap 6x for SOL/XRP; SUI 3x; take the stricter until OOS)
  G2  portfolio: <= 3 concurrent shorts across SOL/XRP/SUI, gross notional <= 3x equity (NEWS-F1, RSK-F5)
  G3  0.2-0.4% equity risk per trade, fixed fraction
  G4  calendar blackout: no new entries FOMC Dec 9 12:00-20:00 UTC, CPI Dec 10 12:30-16:30 UTC
      (dates verified by NEWS; effect unmeasured — it is a risk control, not an edge claim)

Soft (entry filters, all HYPOTHESIS, scored in-window only):
  F1  no new shorts 06:00-08:59 UTC
  F2  shorts require adx14 >= 22
  F3  skip entry if CDLHARAMI != 0 on last closed bar
  F4  SUI stake 0.5x
  F5  longs only if a separate long sleeve passes its own OOS gate (none does today)

Exit (QA1-F7): fixed TP 5-6% on BOS shorts; only exit change that raised PF without losing winners.

==== PART 5 — THE ONE CONTESTED QUESTION

Every positive edge above is "short a falling market". The window has one regime. The decision that gates
everything else: is the book a short-beta sleeve that switches off outside downtrends, or must each rule
show edge over a random-entry short baseline (QA1-F8: random entries beat the family) before it ships?
Wave 2 answers this with data from 2025-02-01 -> 2026-10-23 (SOL/XRP/SUI 1h on disk, ~20 months, mixed regimes).
