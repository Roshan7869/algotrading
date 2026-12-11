SIMULATION ONLY

# NEWS — crypto news & sentiment feed for SOL / XRP / SUI (30 d to 2026-11-23)

Built: `research/swarm/work/NEWS/feed.py` (feed), `analyze.py` (moves & trades),
`stats.py` (every number below), `events.md` (calendar).
Data: `research/swarm/news/{news,fng,market_ctx,fetch_log}.jsonl`.
Window: 2026-10-24 00:00 → 2026-11-23. **Snapshot: 2026-11-23 07:45 UTC, 1,925 items**
(the feed is live — a later re-run picks up new articles and all counts drift; the numbers
below are reproducible only against this snapshot).

---

## 0. What runs, and what it produced

```
.venv/bin/python research/swarm/work/NEWS/feed.py --rebuild   # pull + normalise + append
.venv/bin/python research/swarm/work/NEWS/analyze.py          # 4h moves + worst trades
.venv/bin/python research/swarm/work/NEWS/stats.py            # census, filters, tests
```

18 public endpoints, no keys, no logins: CoinDesk, Cointelegraph (+ tag pages for
solana/xrp/sui), Decrypt, The Block, CryptoSlate, BeInCrypto, AMBCrypto, DL News, Protos,
Bitcoin.com, The Defiant, U.Today, CoinGape, Google News RSS (5 topical + 16 week-bucketed
queries), plus alternative.me Fear & Greed (JSON) and Binance futures funding/OI (read-only).
Each row is `{ts_utc, source, title, url, assets_mentioned, sentiment_score}` plus
`ts_precision`, `summary`, `publisher`, `sent_terms`, `raw_score`; dedupe key is the
normalised URL (utm/ref params stripped, host lowercased, trailing slash dropped).

| source | rows total | in window | with exact timestamp |
|---|---|---|---|
| gnews:sol | 422 | 422 | 278 |
| gnews:market | 389 | 389 | 268 |
| gnews:xrp | 329 | 329 | 211 |
| gnews:macro | 150 | 150 | 132 |
| gnews:sui | 119 | 119 | 78 |
| cointelegraph | 117 | 46 | 46 |
| thedefiant | 100 | 100 | 100 |
| utoday | 98 | 98 | 98 |
| dlnews | 40 | 2 | 2 |
| decrypt | 37 | 37 | 37 |
| coindesk | 26 | 26 | 26 |
| coingape | 20 | 20 | 20 |
| theblock | 20 | 20 | 20 |
| ambcrypto | 16 | 16 | 16 |
| beincrypto | 12 | 12 | 12 |
| bitcoincom | 10 | 10 | 10 |
| cryptoslate | 10 | 10 | 10 |
| protos | 10 | 10 | 10 |
| **total** | **1,925** | **1,816** | **1,374 (75.7 %)** |

1,925 unique URLs, 0 duplicates, 276 distinct publishers. A back-to-back re-run adds **0 rows**
(verified); a re-run 40 minutes later added 110, which is the live feed working as intended.
Aux streams: `fng.jsonl` 90 daily rows, `market_ctx.jsonl` 2,040 funding/OI rows.
Asset tagging in-window: BTC 597, market-wide 416, SOL 416, XRP 387, ETH 132, SUI 93 refs.

**Sentiment scorer is crude and I am not selling it as more than that.** A hand-written lexicon
of ~180 terms (+2.6 … −3.0), two-word phrases resolved first ("rate cut", "record high", "token
unlock"), amplitude modifiers (×0.5–1.6), two-token negation lookback (×−0.7), score squashed to
[−1,1] with tanh(raw/4). No sarcasm, no entity scope, no stance detection; it scores the
*headline + summary*, not the article. It is a bag-of-words feature, nothing else.

---

## 1. Findings, ranked by what they would change PF or winning-trade count

### NEWS-F1 — These 30 days are one market-wide deleveraging, not three asset stories. Any
asset-level risk model for {SOL, XRP, SUI} is one position, not three.
**Evidence.** 30-day return: SOL −29.7 % (102.22→71.85), XRP −26.8 % (1.2862→0.9414),
SUI −30.2 % (0.9533→0.6655). Fear & Greed 51 (Oct 24) → 11 "Extreme Fear" (Nov 23), low 10 on
Nov 15, mean 28.3. Of the 10 largest |4h| moves across the three symbols, **all 10 had at least
one peer moving ≥2.5 % in the same direction in the same bar and 9 of 10 had both** (the
exception is XRP +5.48 % on Nov 15: SUI +3.98 % counted, SOL +2.21 % just under the bar).
The 30 per-symbol top-10 bars occupy only **16 distinct timestamps**; five of those carry all
three symbols and four more carry two. The biggest down-bars came with open interest down
4–10 % in the same 4h (SUI 2026-11-05 16:00: −6.33 %, OI −9.72 %; SOL same bar: −5.26 %,
OI −10.42 %; XRP same bar: −4.74 %, OI −4.27 %) — forced exits, not fresh shorts.
`nice -n 10 .venv/bin/python research/swarm/work/NEWS/analyze.py` (part3 block),
`… work/NEWS/stats.py` (`market_30d`, `fng`).
**Label: CONFIRMED** as a description of these 10 moves (n=10); the generalisation "news never
explains crypto moves" is NOT established.
**Rule.** One portfolio-level exposure cap across {SOL, XRP, SUI}; do not let three "diversified"
bots hold three correlated shorts. In the matrix phase each extra symbol multiplied the same
trade instead of diversifying it.

### NEWS-F2 — Lexicon sentiment has no usable 4h or daily predictive power. Do not wire it into
entry logic as a directional signal.
**Evidence.** Correlation of asset-tagged news sentiment with the *same* 4h bar return:
SOL +0.069 (n=82 bars), XRP −0.208 (n=78), SUI +0.096 (n=45) — three different signs, none
significant at these n. Daily correlation: SOL +0.091, XRP +0.335, SUI +0.013 (n=21–31). In-window
mean sentiment was roughly neutral for all three (SOL +0.02, XRP −0.02, SUI −0.02) while the
assets fell 27–30 %, which alone shows the lexicon is not tracking price. `stats.py` (census) +
`analyze.py` (`baseline` block).
**Label: CONFIRMED (as a null).**
**Rule.** None for entry. At most use it as a *regime tag* (e.g. F&G < 20 = cut size), never as
a signal.

### NEWS-F3 — The "skip trades that have news before entry" filter is an artifact of duplicate
strategy rows. It looks like +PF and is worthless.
**Evidence.** Raw rank set (749 rows): PF 1.201, win 53.1 %, mean +0.255 %. Trades whose asset
had ≥1 exact-timestamp item in [entry−6h, entry+1h] lose more often — 41.9 % (CI 36.8–47.1,
n=351 losers) vs 33.7 % (CI 29.2–38.4, n=398 winners), Fisher p=0.023 — and dropping them lifts
PF to **1.297** (n=558, win 56.1 %). After de-duplicating by (pair, open_ts, is_short) the same
set is 260 unique events with PF 0.986, and the same filter gives **0.987** at ≥1 item and
**0.962** at ≥2. The apparent edge existed only because the duplicated losers were the same
trade counted 7–8 times. `stats.py` → `filter_with_dupes` vs `filter_deduped`.
**Label: CONFIRMED (artifact demonstrated).**
**Rule.** None — do not ship the filter. Any future news feature must be tested on the deduped
event set, or it will just re-learn which strategy was cloned.

### NEWS-F4 — The worst trades are not news events: 8 of the 10 worst unique losers are LONGS
opened into the cascade, 9 of 10 with no asset-specific headline in the 6h before entry.
**Evidence.** Worst 10 unique events (deduped): 8 long, 2 short; 9/10 had **0** asset-tagged
exact-timestamp items in [−6h, +1h]; the one exception (SUI 2026-11-13 14:00, −7.04 %) had 3
items at mean sentiment −0.40, i.e. news that *contradicted* the long. Baseline probability of
having such news is 37.5 % (CI 34.1–41.0) — the losers are not news-selected. Their pre-entry
state is the tell: `ret_24h_pct` = +3.21, +3.08, +3.12, +1.89, +1.70, +1.84, +1.37 % for the
longs (buying a 24h bounce) and −11.81 %, −3.24 % for the two shorts (selling capitulation).
Longs overall: n=231, win 25.1 %, mean −1.45 %; shorts n=518, win 65.6 %, mean +1.02 %.
`analyze.py` (part4), `stats.py` (`worst10_dedup`, `cascade_long_check`).
**Label: CONFIRMED (descriptive).** The causal sub-claim "buying the bounce is the loss engine"
does NOT survive correction — see F5.
**Rule.** No news filter; instead tag entries by 24h momentum state and forbid new longs while
the symbol is below a falling EMA50/200 and the 24h return is positive.

### NEWS-F5 — What actually separates wins from losses in this window is 24h momentum on the
SHORT side, and it survives BH correction; the long-side mirror does not.
**Evidence.** Binomial tests of each side's win-rate by 24h-return bucket vs that side's base
rate, BH-corrected across 11 tests: shorts after a **+1…+4 % 24h bounce** win 30.0 % (n=40,
p=1e-5, q=0.0001); shorts after a **−4…−1 % 24h pullback** win 77.6 % (n=254, p=4e-5, q=0.0002);
shorts after +4 % win 21.4 % (n=14, q=0.003). Longs after +1…+4 %: win 17.8 % (n=101) but
q=0.169 — **not significant**, so the long-side story stays a hypothesis. Removing shorts
entered after ≤−8 % 24h (n=25, mean −1.88 %) raises the short book from +1.02 % to +1.16 % per
trade. `research/swarm/work/NEWS/bucket_bh.py` → `bh_momentum.txt` (full table).
**Label: HYPOTHESIS** — one regime (30 days, all three symbols down 27–30 %), modest n, no
out-of-sample test. Directionally it says "the losers are mean-reversion entries against a
trend", which is what F1 predicts, but it is not a validated edge.
**Rule.** Candidate entry blocks: no *short* when 24h return > +1 %, no *long* when 24h return
> +1 % in a downtrend. Validate on the matrix phase and out-of-sample before shipping.

### NEWS-F6 — Feed quality is good enough for day-level work, not for tight-window attribution.
76 % of in-window items carry a real timestamp; the other 24 % are Google News' bare 08:00:00
UTC placeholder and are excluded from ±6h matching.
**Evidence.** 1,374 of 1,816 in-window rows are exact; all 442 day-precision rows come from
Google News (25–36 % of each gnews query). Only 58.5 % of SOL 4h bars, 54.1 % of XRP bars and
44.8 % of SUI bars have any exact-timestamp asset news within ±6h at all, so "no news" in this
report means "nothing detected", not "nothing published". `stats.py` (census), `analyze.py`
(`baseline`).
**Label: CONFIRMED.**
**Rule.** For any news study needing ±1h precision, add a second dated source (paid API or the
publisher's own dated archive) before trusting a null result.

---

## 2. The 10 largest absolute 4h moves (2026-10-24 → 2026-11-23)

4h bars built from the 1h feather files (`resample('4h', origin='epoch', label='right', closed='right')`);
`ret_pct` is close-to-close. Funding in bp per 8h from Binance funding history; ΔOI over the prior 4h.

| bar close (UTC) | sym | 4h move | vol z | funding | ΔOI 4h | peers same dir ≥2.5 % | asset news ±6h (exact) | day-level news ±24h |
|---|---|---|---|---|---|---|---|---|
| 2026-10-29 20:00 | SUI | **−7.78 %** | 2.2 | +1.0 bp | −3.19 % | 2 (SOL −5.65, XRP −4.73) | 0 | 1, sent −0.91 |
| 2026-11-21 04:00 | SUI | **−6.90 %** | 2.6 | −0.6 bp | −5.85 % | 2 (SOL −4.24, XRP −3.72) | 0 (73 market-wide items available) | 5, sent +0.12 |
| 2026-11-05 16:00 | SUI | **−6.33 %** | 3.9 | +0.5 bp | −9.72 % | 2 (SOL −5.26, XRP −4.74) | 0 | 6, sent −0.33 |
| 2026-10-29 20:00 | SOL | **−5.66 %** | 3.3 | +1.0 bp | −2.11 % | 2 (XRP −4.73, SUI −7.78) | 0 | 22, sent +0.13 |
| 2026-11-15 04:00 | XRP | **+5.48 %** | 2.9 | −0.0 bp | +2.46 % | 1 (SUI +3.98, SOL +2.21) | 2 (1 before, 1 after) | 27, sent −0.22 |
| 2026-11-14 16:00 | SUI | **−5.38 %** | 2.9 | −0.5 bp | −3.61 % | 2 (SOL −4.22, XRP −3.56) | 2 (1 before, 1 after) | 9, sent +0.01 |
| 2026-11-05 16:00 | SOL | **−5.26 %** | 4.9 | +0.9 bp | −10.42 % | 2 (XRP −4.74, SUI −6.33) | 0 | 16, sent −0.08 |
| 2026-11-13 04:00 | SUI | **−4.87 %** | 1.1 | +0.9 bp | −4.67 % | 2 (SOL −3.96, XRP −2.92) | 3 (all after the bar) | 11, sent −0.06 |
| 2026-11-04 16:00 | SUI | **+4.84 %** | 2.1 | +1.0 bp | +3.91 % | 2 (SOL +4.43, XRP +2.91) | 0 | 5, sent −0.49 |
| 2026-11-05 16:00 | XRP | **−4.74 %** | 4.1 | +1.0 bp | −4.27 % | 2 (SOL −5.26, SUI −6.33) | 0 | 11, sent +0.02 |

News attached to the two bars that had any: XRP 11-15 03:07 "XRP Falls to 89 Cents on Coinbase,
Its Lowest Since November 2024" — that is the *low* being printed before the bounce, not a cause;
SUI 11-14 16:35 "SUI token drops 5.73 % in 4 hours…" — a price report *about* the move.
**Interpretation: in this sample the headlines lag the bar, they do not precede it.** Seven of
ten bars had no asset-specific item within ±6h of the fill, while market-wide news flowed in
three of them (Nov 21 had 73 exact items in the window, none tagged SUI — that day the story was
Bitcoin/risk-off).

Per-symbol top 10 (|ret| %): SOL −5.66, −5.26, +4.43, −4.24, −4.22, −3.96, −3.56, −2.88, −2.86,
+2.86 · XRP +5.48, −4.74, −4.73, −3.72, −3.59, −3.56, −3.23, −3.17, −3.07, −2.92 · SUI −7.78,
−6.90, −6.33, −5.38, −4.87, +4.84, +4.66, −4.26, +4.07, +3.98.
Those 30 bars fall on only 16 distinct timestamps — five carry all three symbols, four carry two.
The clustering is the point, not the individual bars.

## 3. The 10 worst rank-phase trades (deduped)

Raw `phase=='rank'` worst-10 contains only 3 distinct events (7 duplicate rows) — dedupe first.
"news before" = asset-tagged items with exact timestamps in [entry−6h, entry+1h].

| # | strategy | sym | dir | open (UTC) | P/L | exit | held | RSI14 pre | 24h ret pre | news before |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | PairsTradingStatArb_L | XRP | long | 2026-11-06 02:00 | **−15.18 %** | stop_loss | 109 h | 28.8 | −7.01 % | 0 |
| 2 | BOS_V5_Hyperopt_L | SUI | long | 2026-11-05 07:00 | −8.09 % | stop_loss | 8 h | 54.3 | +3.21 % | 0 |
| 3 | BOS_FRVP_LVN_VWAP_VolConfirm_L | SUI | short | 2026-11-21 08:00 | −7.45 % | rsi_os_or_bullish_bos | 26 h | 34.6 | −11.81 % | 0 |
| 4 | BOS_FRVP_LVN_VWAP_VolConfirm_L | SUI | long | 2026-11-09 16:00 | −7.34 % | rsi_ob_or_bearish_bos | 68 h | 65.6 | +1.84 % | 0 |
| 5 | BOS_V4_4H_Validation_L | SOL | long | 2026-10-28 20:00 | −7.32 % | bos_reversal_or_overbought | 28 h | 65.2 | +1.89 % | 0 |
| 6 | BOS_V4_4H_Validation_L | XRP | long | 2026-11-04 20:00 | −7.27 % | bos_reversal_or_overbought | 28 h | 57.7 | +1.70 % | 0 |
| 7 | BOS_V5_Hyperopt_L | SUI | long | 2026-11-13 14:00 | −7.04 % | bos_reversal_or_overbought | 24 h | 62.7 | +3.12 % | 3 (sent −0.40) |
| 8 | BOS_V4_4H_Validation_L | SUI | long | 2026-11-04 12:00 | −6.45 % | bos_reversal_or_overbought | 28 h | 62.2 | +3.08 % | 0 |
| 9 | BOS_FRVP_LVN_VWAP_VolConfirm_L | SUI | short | 2026-11-03 07:00 | −6.20 % | rsi_os_or_bullish_bos | 26 h | 30.4 | −3.24 % | 0 |
| 10 | BOS_V5_Hyperopt_L | SOL | long | 2026-11-04 21:00 | −6.12 % | bos_reversal_or_overbought | 21 h | 56.2 | +1.37 % | 0 |

Did news precede them? **No, and not by a small margin: 1 of 10 vs a 37.5 % base rate.** What
preceded them was a 24h counter-trend bounce — 7 of the 8 longs opened with a positive 24h return
(+1.37 % to +3.21 %) and most at overbought RSI (62–66). The two stop-outs were the exceptions:
#1 bought XRP at RSI 28.8 (still oversold) hours before the Nov 5–6 cascade; #2 bought SUI at
RSI 54.3 eight hours before the −9.7 % OI flush. The two shorts were sold *into* capitulation
(24h −11.8 %, −3.2 %), the mirror error. Only #7 had relevant news and it was bearish while the
bot went long.

## 4. Event calendar

Full table with sources and VERIFIED/INFERRED labels: `research/swarm/work/NEWS/events.md`.
Short version: **FOMC Dec 8–9 (statement Dec 9, 14:00 ET, SEP meeting)** and **CPI Dec 10,
08:30 ET** are the two hard-dated macro risks; Nov employment Dec 4; PPI Dec 15. **SUI unlock
early December (Dec 1 or Dec 3 depending on tracker), ≤0.5 % of market cap — not a catalyst.**
**There is no pending ETF *decision* for SOL, XRP or SUI** — all three have live spot ETFs; the
last live filing, VanEck's JitoSOL ETF (SR-NASDAQ-2026-016), was withdrawn 2026-10-14 and its
Nov 15 deadline lapsed. The remaining ETF dates (GraniteShares 3x effective 2026-11-30, Cboe BZX
comment deadline 2026-12-10) are administrative, not approval events.

## 5. Verified vs inferred

- **Verified by my own execution:** every count, return, correlation, PF, win-rate, p/q value
  above (scripts + `stats.json`); feed behaviour on re-run; the 30-day price series, funding and
  OI values; the news timestamps exactly as the feeds publish them.
- **Verified from primary external documents:** FOMC and CPI/NFP dates (federalreserve.gov,
  bls.gov), Sui release/protocol state (github.com/MystenLabs/sui), existence of the spot ETFs
  (SEC filings / issuer pages), the JitoSOL withdrawal (SEC SRO docket).
- **Inferred:** SUI unlock size and date (four trackers disagree by up to 3×); GraniteShares and
  Roundhill dates (one secondary source each); any claim of *causation* between a headline and a
  bar — the feed cannot establish it, and my evidence points the other way (headlines lag bars).

## 6. What I could not establish

1. **Whether news moves these assets at all.** Most bars have no exact-timestamp asset news
   within ±6h, so the study is underpowered by construction; a null here is not evidence of no
   effect. Needs a first-party dated archive (CoinDesk/CoinTelegraph API tier) or 1-minute
   windows around a hand-labelled catalyst set.
2. **A validated news-based entry filter.** The only candidate that looked good (F3) died on
   dedupe; F5's momentum buckets are one-regime and not causally tied to news.
3. **Anything on SUI's unlock impact.** 93 SUI-tagged items in 30 days, ≤0.5 %-of-mcap unlocks,
   no pre/post window with enough events.
4. **Whether the near-zero correlation reflects "news doesn't matter" or "this lexicon is bad".**
   Bag-of-words cannot separate those; it needs ~200 human- or LLM-labelled headlines to measure
   scorer accuracy first.
5. **Google News completeness.** 100-item cap per query and day-granularity on 24 % of items; the
   true article count for these symbols over 30 days is certainly far larger than 1,816.
