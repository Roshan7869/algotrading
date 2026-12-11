SIMULATION ONLY

# YT1 — Trading-strategy rules extracted from 10 YouTube transcripts (all QuantTactics channel)

Sources: `work/YT/transcripts/<id>.txt` (auto-caption transcripts, no punctuation, ASR errors).
Policy: every parameter below is backed by a **verbatim transcript quote**; anything not said is
marked **UNSTATED** — no defaults invented. Note: standard defaults (MACD 12/26/9, RSI 14, ATR 14,
Vortex 14, RVGI 10) are **never stated in any of the 10 transcripts** and are therefore UNSTATED
everywhere they would apply. Quotes keep ASR garbles verbatim ("Sharp ratio", "the I- minus is above
the I plus" [sic] = VI− above VI+, "Frekhtrade/Freak Trade/free trade" [sic] = Freqtrade).
No backtest was run for this extraction; all performance numbers are the videos' **self-reported,
unverifiable claims** (code is Patreon-paywalled in all 10), quoted verbatim with source file cited.

---

## 0. Meta-observations (apply to all 10)

- **Same channel, same template.** 8 large-cap pairs, May 2020 → mid-2026 (~6y, bull-heavy window),
  Freqtrade, max 8 open trades / 1 slot per pair, code paywalled on Patreon in every video.
  Self-reported results, zero independent verification → every claimed edge is UNVERIFIED.
- **Compounding inflates every headline.** All are Freqtrade %-stake backtests. `85aAcgxpiJU`
  admits it openly: *"Freqtrade uses a percentage-based position sizing model. Every time you make
  a profit, your next trade is sized slightly larger… That's compounding, and over 6 years, it adds
  up dramatically. The strategy itself doesn't have to be extraordinary, it just has to be
  consistently profitable, and compounding does the heavy lifting."* Compare PF / win rate / DD at
  fixed stake — never the compounded total-return %.
- **The best timeframe is never 1h.** In all 7 videos that sweep timeframes, 1h is always the noisy,
  fee-bleeding loser *in their own numbers* (see per-video results). Sweet spots are 2h–8h. For our
  1h book: compute the signal on a **4h informative** (closed 4h bars only) and execute on 1h, or
  expect to re-tune and eat fees.
- **No fees, no slippage, no funding anywhere.** Not one video states a fee/slippage assumption;
  the three futures videos never mention leverage or funding. Four videos mention fees only
  qualitatively (quotes in per-video sections).
- **Buy & hold is the only baseline.** No direction-matched baseline, no random-entry baseline.
  Over May-2020→2026 B&H is a weak benchmark (bull-heavy window).
- **Shorts are defined in only 3 of 10** (`0FyNKOE2_Rw`, `3oNAwWjmuuo`, `53yqW60SDPk`). Our charter
  window is short-favoring ("Almost all winners are SHORTS") → those 3 are the priority queue.
- **Dedupe: there are only ~3 distinct skeletons.** Six videos are the same system with a different
  trigger: *long momentum trigger + EMA-200 gate + volume confirm + ATR stop + trend-fade exit*
  (Vortex/MACD, BB+ForceIndex, 3-candle+RVGI, EMA/MACD, RSI-momentum, BB-breakout). One is L/S
  futures trend-following (3 videos), one is SMC break-of-structure.

**Fit rubric (our setup: Freqtrade futures, SOL/XRP/SUI USDT perps, 1h primary, 4h informative ok,
long+short, 1–3x isolated, closed-bar decisions, regime-gated):**
- **3** = both-direction futures logic, every parameter stated, fully causal, mappable to 1h+4h-informative.
- **2** = mostly mappable but key parameters UNSTATED, or the video's own 1h evidence shows weakness.
- **1** = implementable but wrong direction for our regime window (long-only spot) and/or TF/noise mismatch.
- **0** = not implementable without inventing core parameters.

## 1. Summary table

| # | id | date | signal | best TF | dir | mkt | headline ret | PF | WR | maxDD | trades | paywall | fit |
|---|----|------|--------|---------|-----|-----|--------------|----|----|-------|--------|---------|-----|
| 1 | 53yqW60SDPk | 2026-07-03 | Supertrend(8, 4.0) + EMA200 | 4h | L+S | futures | 2,529% | 2.00 | 34.5% | 11% | 783 | yes | **3** |
| 2 | 3oNAwWjmuuo | 2026-07-20 | rolling VWAP + MACD, 7 filters | 4h | L+S | futures | 3,856% | 1.81 | 25.6% | 22.6% | 640 | yes | **2** |
| 3 | 0FyNKOE2_Rw | 2026-09-17 | Triple EMA 34/55/200 | 4h | L+S | futures | 3,714% | 1.52 | 30% | 23.9% | 959 | yes | **2** |
| 4 | Q0i5zc3e_Xw | 2026-10-23 | Vortex + MACD + vol | 4h | L only | spot | 6,840% | 1.62 | 34% | 21.54% | 1,713 | yes | **1** |
| 5 | 85aAcgxpiJU | 2026-08-21 | BB(40, 2.5) + ForceIndex(55) | 8h | L only | spot | 9,219% | 2.65 | 43.6% | 9.5% | n/s | yes | **1** |
| 6 | 2WSUCP-m6wA | 2026-08-03 | 3 bull candles + EMA200↑, RVGI exit | 8h | L only | spot | 5,883% | 1.58 | 39.41% | 19.09% | 807 | yes | **1** |
| 7 | Wm1Umq8ItCM | 2026-06-12 | EMA50/200 + MACD>0 | 4h | L only | spot | 2,311% | n/s | n/s | 14.3% | 1,786 | yes | **1** |
| 8 | LOOw2DQ0gpY | 2026-06-02 | SMC BOS (2nd BOS entry) | 4h | L only | spot | 4,968% | n/s | 36% | n/s | 825 | yes | **1** |
| 9 | jvKNDZ0ucSA | 2026-05-22 | RSI momentum (9-EMA on RSI) | 4h | L only | spot | 6,047% | n/s | n/s | 18.5% | 855 | yes | **1** |
| 10 | 1IC6iNOePS8 | 2026-05-14 | BB(20, 1σ) breakout + vol | 8h | L only | spot | 5,277% | 1.78 | n/s | 12.4% | 892 | yes | **1** |

n/s = not stated in transcript. "Best TF" = the video's own pick from its sweep.

---

## 2. 53yqW60SDPk — "I Tested Supertrend + EMA200 for 6 Years (Long AND Short) — It Made 2,529%"

- **Date:** 2026-07-03 · **URL:** https://youtu.be/53yqW60SDPk · **Transcript:** `work/YT/transcripts/53yqW60SDPk.txt`

**Indicators & exact parameters (quote-backed)**
- Supertrend **length 8, multiplier 4.0** — *"the supertrend indicator with a length of eight and a multiplier of 4.0"*
- EMA **200** (regime filter) — *"We only take the long signal if price is above the 200-period EMA. We only take the short signal if price is below it."*
- ATR stop, **1.5× multiplier; ATR period UNSTATED** — *"an ATR-based stop loss set at 1.5 times the average true range below entry for longs"*. Short-side stop multiplier not explicitly stated (long phrasing only) → **UNSTATED (mirror assumed)**.

**Entry long:** Supertrend flips bullish AND price > EMA200 — *"When price flips above the supertrend line, that's a long signal."*
**Entry short:** Supertrend flips bearish AND price < EMA200 — *"When it flips below, that's a short signal."*
**Exit:** Supertrend flip against the position (primary); 1.5×ATR stop (safety net) — *"The trade rides until the supertrend flips back against it."* / *"That's not the primary exit, it's just there in case price moves hard before the supertrend has a chance to react."*
**No TP.**

**Timeframe / market / test period:** 4h — *"Time frame, 4-hour candles."* Binance Futures, long+short — *"Exchange, Binance Futures because this strategy needs both long and short access."* Pairs: BTC, ETH, SOL + 5 others (description: BTC, ETH, SOL, BNB, XRP, DOGE, AVAX, ADA) — *"Pairs, eight of the highest market cap coins, BTC, ETH, SOL, and five others."* May 2020 → June 2026 — *"Time range, May 2020 to June 2026, just over six years."* Max 8 open trades.
**Fees/slippage:** not mentioned. **Funding:** not mentioned. **Leverage:** UNSTATED (futures, no number given).

**Reported results (verbatim, self-reported):**
> *"783 trades total. Win rate, 34.5%. … the profit factor, 2.00. … Max drawdown, 11%. Total return, 2,529%. $1,000 became just over 26,000. Buy and hold across the same eight pairs over the same period returned 1,489%. 358 long trades produced about 1,635% of that profit. 425 short trades produced roughly 894%."*

Also: *"Before going live with real capital, I'd recommend at least two months of paper trading first."* Single 4h TF committed deliberately — description: *"why we committed to a single 4-hour timeframe instead of optimizing across many"* (no TF sweep → less multiple-testing than the others).

**Code paywalled:** yes — https://www.patreon.com/QuantTactics/posts/162774543 (*"the full strategy code is available in the description below"*).

**Red flags:** compounding stake (2,529% headline); no fees/slippage/funding stated; long/short split claimed both-profitable but unverifiable; B&H-only baseline; Supertrend "length 8, multiplier 4.0" are aggressive non-default settings possibly tuned to the sample (no robustness sweep shown). Lookahead risk: LOW — Supertrend is causal by construction (trailing line off past bars).

**Fit: 3/3** — Both-direction futures, every parameter stated, fully causal; maps 1:1 to a 4h-informative + 1h-execution version with our pairs; the EMA200 gate is exactly a closed-bar regime gate.

**Freqtrade hypothesis (closed-bar pseudo-code):**
```python
# 4h informative (or 1h re-tuned); signals on CLOSED candles only.
# Freqtrade populate_* evaluates on the last closed bar; .shift(1) = previous closed bar.
st_trend, st_line = supertrend(high, low, close, period=8, multiplier=4.0)   # params stated
ema200 = EMA(close, 200)

flip_up = (st_trend == 1) & (st_trend.shift(1) == -1)     # bullish flip on this closed bar
flip_dn = (st_trend == -1) & (st_trend.shift(1) == 1)

enter_long  = flip_up & (close > ema200)
enter_short = flip_dn & (close < ema200)
exit_long   = flip_dn
exit_short  = flip_up
stoploss    = 1.5 * ATR(entry bar)    # ATR period UNSTATED -> fix pre-test; short-side mirror assumed
# desk mapping: SOL/XRP/SUI 1h exec + 4h informative; leverage 1-3x isolated; add funding+fees
# (video never modeled them); compare vs direction-matched short baseline in the same window.
```

---

## 3. 3oNAwWjmuuo — "I Tested This VWAP + MACD Strategy for 6 Years: 3,856% Gains?"

- **Date:** 2026-07-20 · **URL:** https://youtu.be/3oNAwWjmuuo · **Transcript:** `work/YT/transcripts/3oNAwWjmuuo.txt`

**Indicators & exact parameters (quote-backed)**
- Rolling VWAP — *"The trigger is price crossing above the rolling VWAP, the volume weighted average price."* **Rolling window length UNSTATED** — the single biggest implementation gap.
- MACD cross, recency window **5 candles**; MACD params UNSTATED — *"It has to have crossed above its signal line within the last five candles, and it still has to be above it right now."*
- MACD histogram rising — *"The MACD histogram has to be rising, meaning momentum is accelerating."*
- RSI **> 50**; RSI period UNSTATED — *"RSI has to be above 50, confirming price is in bullish territory."*
- Volume > **20-period** average — *"volume has to be above its 20-period average."*
- EMA **200** trend filter — *"We only take long trades when price is above the 200-period EMA."*
- ATR stop, **3× multiplier; ATR period UNSTATED** — *"an ATR-based stop loss at three times the average true range from entry."*

**Entry long:** close crosses above rolling VWAP + MACD crossed above signal within last 5 bars and still above + MACD histogram rising + RSI > 50 + volume > 20-bar avg + close > EMA200. Description calls it *"seven confirmation filters before entering any trade"* (the list above names six + the VWAP trigger).
**Entry short:** mirror implied but never specified — the transcript details only the long side; results report 316 short trades, so a mirrored short side exists **UNSTATED in detail** — *"I'm testing a VWAP and MACD momentum breakout strategy on Binance Futures, both long and short across 6 years of data."*
**Exit:** two consecutive closes below VWAP (long side) — *"Trades ride until price closes below the VWAP for two consecutive candles. That requirement stopped the strategy from getting shaken out on temporary dips."* Plus 3×ATR stop. **No TP.**

**Timeframe / market / test period:** 4h — *"Time frame, 4-hour candles."* Binance Futures, long+short — *"Exchange, Binance Futures."* Pairs (description): SOL, DOGE, ADA, AVAX, BNB, DOT, BTC, LINK. May 2020 → July 2026. Max 8 open trades.
**Fees/slippage:** not mentioned. **Funding:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim, self-reported):**
> *"640 trades total. Win rate, 25.6%. Only one in four trades closes as a winner. But the average winner held for over a month, while the average loser was cut in under 4 days. Total return, 3,856%. Buy and hold across the same eight pairs returned 1,099% over the same period. 324 long trades produced roughly 2,607% profit. 316 short trades added another 1,249%."*
> Description: *"$1,000 grew to $39,563: a 3,856% return, with a max drawdown of 22.6% and a profit factor of 1.81."*

**Code paywalled:** yes — https://www.patreon.com/posts/164316220 (*"The full strategy code is available in the description below."*).

**Red flags:** **lookahead risk MEDIUM on the VWAP** — causal ONLY if implemented as a trailing rolling window (or session-anchored); any centered/full-sample normalization leaks future data; window length never stated, so we cannot confirm what was run. Curve-fit smell: 7 stacked filters chosen post-hoc. Compounding; no fees/slippage/funding; B&H-only baseline; short side undocumented.

**Fit: 2/2** — Futures long+short with SOL in the pair set and shorts +1,249% in their own test, but VWAP window and MACD/RSI periods UNSTATED and the 7-filter stack smells fitted.

**Freqtrade hypothesis (closed-bar pseudo-code):**
```python
# 4h informative signals, 1h execution; everything on CLOSED bars.
N = UNSTATED  # rolling VWAP window -> must be fixed pre-test; sweep honestly & report all N
tp        = (high + low + close) / 3
vwap      = (tp * volume).rolling(N).sum() / volume.rolling(N).sum()   # TRAILING window only
macd, sig, hist = MACD(close)        # params UNSTATED
macd_x = (macd > sig) & (macd.shift(1) <= sig.shift(1))
macd_fresh = macd_x | macd_x.shift(1) | macd_x.shift(2) | macd_x.shift(3) | macd_x.shift(4)
rsi = RSI(close)                     # period UNSTATED
vol_ok = volume > SMA(volume, 20)
ema200 = EMA(close, 200)

vwap_x = (close > vwap) & (close.shift(1) <= vwap.shift(1))
enter_long  = vwap_x & macd_fresh & (macd > sig) & (hist > hist.shift(1)) \
              & (rsi > 50) & vol_ok & (close > ema200)
enter_short = MIRROR(enter_long)     # short side UNSTATED in transcript; define explicitly pre-test
exit_long   = (close < vwap) & (close.shift(1) < vwap.shift(1))   # 2 consecutive closes below
exit_short  = MIRROR(exit_long)
stoploss    = 3.0 * ATR(entry bar)   # ATR period UNSTATED
# CAUTION: if any vwap implementation uses future bars, the whole edge is fake — verify causality
# by recomputing vwap on a truncated series and asserting equality.
```

---

## 4. 0FyNKOE2_Rw — "I Tested a Triple EMA Strategy for 6 Years… It Made 3714%"

- **Date:** 2026-09-17 · **URL:** https://youtu.be/0FyNKOE2_Rw · **Transcript:** `work/YT/transcripts/0FyNKOE2_Rw.txt`

**Indicators & exact parameters (quote-backed)**
- EMA **34, 55, 200** — *"It uses three exponential moving averages, the 34, the 55, and the 200."*
- Regime rule — *"When price is above it, the market is in an uptrend. You only look for long trades. When price is below it, you're in a downtrend. You only look for shorts."*
- Second layer — *"Even if the 200 says uptrend, the 55 has to agree. Price must also be above the 55 before we consider entering. Same logic on the short side."*
- Trigger/exit — *"When the 34 crosses above the 55, that's your entry signal for a long. When it crosses back below, that's your exit."*
- ATR stop — *"As a safety net, there's an ATR-based stop loss."* **Multiplier UNSTATED; ATR period UNSTATED.**

**Entry long:** EMA34 crosses above EMA55, close > EMA55, close > EMA200.
**Entry short:** EMA34 crosses below EMA55, close < EMA55, close < EMA200 (mirror, stated: *"Same logic on the short side."*).
**Exit:** EMA34 crosses back against EMA55; ATR stop as safety net. **No TP.**

**Timeframe / market / test period:** Binance Futures, long+short — *"Exchange, Binance Futures, long and short."* Pairs (description): BTC, ETH, SOL, BNB, XRP, DOGE, AVAX, ADA. May 2020 → September 2026 — *"just over 6 years."* Max 8 open trades. Five TFs tested: *"1-hour, 2-hour, 4-hour, 8-hour, and 12-hour, keeping everything else identical."*
**Fees/slippage:** qualitative only — *"You're paying fees on every entry and exit, and the noise eats into your returns."* **Funding:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim, self-reported):**
> *"The 4-hour time frame hits the sweet spot. 959 trades, enough to be statistically meaningful. A 30% win rate sounds low, but with a profit factor of 1.52, the winners are significantly larger than the losers. … the drawdown, 23.9% on the 4 hours."* (headline 3,714% = title/description)
> 1h: *"The 1-hour result looks weak at first glance. 1,174% but look at the trade count. 4,126 trades in 6 years. That's more than one trade per day."*
> 8h/12h: *"Not because the signal quality degrades, but because there simply aren't enough trades. 278 trades over 6 years is fewer than 50 per year."* (which of 8h/12h owns the 278 is ambiguous).
> Long/short split (4h): *"long trades generated 3,597% and short trades added another 116%."*

**Code paywalled:** yes — https://www.patreon.com/QuantTactics/posts/169779489 (*"The full strategy code is available for members to download."*).

**Red flags:** ATR multiplier UNSTATED; TF sweep with post-hoc 4h pick (multiple testing); shorts contributed almost nothing (+116% vs +3,597%) yet headline sells "both directions"; compounding; fees only qualitative; B&H-only baseline; ambiguous 278-trade TF. Lookahead risk LOW (EMAs causal).

**Fit: 2/3** — Futures long+short and fully causal, but the ATR-stop multiplier is UNSTATED and their own 1h run (4,126 trades, weakest profit) says this exact signal fee-bleeds at our primary TF.

**Freqtrade hypothesis (closed-bar pseudo-code):**
```python
# closed bars only; cross conditions via shift(1)
ema34, ema55, ema200 = EMA(close,34), EMA(close,55), EMA(close,200)
x_up = (ema34 > ema55) & (ema34.shift(1) <= ema55.shift(1))
x_dn = (ema34 < ema55) & (ema34.shift(1) >= ema55.shift(1))

enter_long  = x_up & (close > ema55) & (close > ema200)
enter_short = x_dn & (close < ema55) & (close < ema200)
exit_long   = x_dn;  exit_short = x_up
stoploss    = k * ATR(entry bar)     # k UNSTATED -> fix pre-test (their language gives no number)
# desk mapping: if run at 1h expect ~1 trade/day/pair (their own 1h count) -> fee sensitivity is
# the FIRST thing to measure; alternatively signal on 4h informative, execute 1h.
```

---

## 5. Q0i5zc3e_Xw — "I Tested a 2 Indicator Strategy for 6 Years… It Beat Buy & Hold 3x"

- **Date:** 2026-10-23 · **URL:** https://youtu.be/Q0i5zc3e_Xw · **Transcript:** `work/YT/transcripts/Q0i5zc3e_Xw.txt`

**Indicators & exact parameters (quote-backed)**
- Vortex VI+/VI−; **period UNSTATED** — *"the Vortex indicator produces two lines, VI+ and VI-. VI+ measures the strength of upward price movement. VI- measures the strength of downward price movement."*
- MACD line/signal; **params UNSTATED** — *"the MACD line crossed above its signal line."*
- EMA **200** gate — *"The first gate is EMA 200, the 200-period exponential moving average. We only consider entries when price is above EMA 200."*
- Crossover recency **3 candles** — *"a fresh crossover signal has fired within the last three candles. Either VI+ crossed above VI- or the MACD line crossed above its signal line."*
- Volume filter **20-period MA of volume** — *"The current candle's volume must be higher than the 20-period moving average of volume."*
- ATR stop **× 1.5**; ATR period UNSTATED — *"the stop loss is ATR based. Average true range multiplied by 1.5."*

**Entry long (all four simultaneously):** (1) VI+ > VI−; (2) fresh VI+ or MACD bullish cross within last 3 closed bars; (3) volume > 20-bar volume MA; (4) close > EMA200 — *"All four conditions must align."* (Condition 4 restates the gate.)
**Entry short:** none — *"long only"* (description adds *"no leverage, no shorting"*).
**Exit:** (a) two consecutive bars VI− > VI+ — *"If the I- minus [sic] is above the I plus for two candles in a row, the trend has already flipped. We close immediately."* (b) close < EMA200 — *"price drops below EMA 200. The macro trend is broken. Emergency exit."* Plus 1.5×ATR stop. **No TP.**

**Timeframe / market / test period:** 4h — *"Time frame, 4-hour candles."* Binance spot, long only — *"Exchange, Binance spot, long only."* *"Pairs, eight of the most liquid cryptocurrencies"* (unnamed). May 2020 → October 2026. Max 8 open trades.
**Fees/slippage:** not mentioned. **Leverage:** none — description: *"Long only, no leverage, no shorting."*

**Reported results (verbatim, self-reported):**
> *"Total profit, 6,840%. If you had simply bought and held those same eight coins over the same period, the market returned roughly 2,016%. CAGR … 94% per year. … Sharpe ratio, 1.46. … Max drawdown, 21.54%. … Win rate, 34%. … profit factor comes in at 1.62. … Total trades, 1,713 over 6 years."*

**Code paywalled:** yes — https://www.patreon.com/QuantTactics/posts/173163086 (*"The full strategy source code is available for members to download."*).

**Red flags:** Vortex and MACD periods UNSTATED (core params missing); long-only over a bull-heavy 6y window; compounding; no fees; B&H-only baseline; redundant 4th entry condition (narrative padding). Lookahead risk LOW (all causal).

**Fit: 1/3** — Long-only spot 4h momentum with Vortex/MACD periods unstated; wrong direction for our short-favoring 30-day window.

**Freqtrade hypothesis (closed-bar pseudo-code):**
```python
n = UNSTATED   # Vortex period -> fix pre-test
vip, vim = vortex(high, low, close, n)          # +VM/-VM smoothed; causal
macd, sig, hist = MACD(close)                  # params UNSTATED
ema200 = EMA(close, 200);  volma = SMA(volume, 20)

vi_x   = (vip > vim) & (vip.shift(1) <= vim.shift(1))
macd_x = (macd > sig) & (macd.shift(1) <= sig.shift(1))
fresh  = vi_x | vi_x.shift(1) | vi_x.shift(2) | macd_x | macd_x.shift(1) | macd_x.shift(2)

enter_long = (vip > vim) & fresh & (volume > volma) & (close > ema200)
exit_long  = ((vim > vip) & (vim.shift(1) > vip.shift(1)))   # 2 consecutive bearish vortex bars
             | (close < ema200)                              # emergency exit
stoploss   = 1.5 * ATR(entry bar)   # ATR period UNSTATED
no_short   # desk note: short mirror (vim > vip etc.) is OUR extension, not theirs — label as such
```

---

## 6. 85aAcgxpiJU — "I Tested a Bollinger Bands + Force Index Strategy for 6 Years… Timeframe Made All the Difference"

- **Date:** 2026-08-21 · **URL:** https://youtu.be/85aAcgxpiJU · **Transcript:** `work/YT/transcripts/85aAcgxpiJU.txt`

**Indicators & exact parameters (quote-backed)**
- Bollinger Bands **period 40, std 2.5** — *"I'm using Bollinger Bands with a period of 40 and a standard deviation of 2.5."* (MA type of middle line UNSTATED.)
- Force Index **EMA 55** — *"Force Index with an EMA of 55 periods"*; definition — *"It multiplies price change by volume."*
- EMA **200** trend filter — *"I added an EMA 200 as a trend filter. We only go long when the big picture trend is pointing up."*
- ATR stop — *"there's an ATR-based stop loss."* **Multiplier UNSTATED; ATR period UNSTATED.**

**Entry long:** close breaks above upper BB AND close > EMA200 — *"When price breaks above the upper band, it means the market is making a real move. That's our entry signal for a long."*
**Entry short:** none (long only).
**Exit:** Force Index crosses below zero — *"When it crosses below zero, that means bullish momentum is exhausted. That's our exit signal."* Plus ATR stop. **No TP.**

**Timeframe / market / test period:** Binance Spot, long only — *"Exchange, Binance Spot, long only."* *"Pairs, eight of the most liquid cryptocurrencies"* (unnamed). May 2020 → August 2026. Max 8 open trades. Five TFs: *"1 hour … 12 hours, keeping everything else identical."*
**Fees/slippage:** not mentioned. **Leverage:** spot (1x implied; not stated).

**Reported results (verbatim, self-reported):**
> 8h: *"9,219% total profit, a CAGR of 107% per year, profit factor of 2.65, win rate of 43.6% and a max drawdown of just 9.5%. Starting from $1,000, that would have turned into over $93,000 in 6 years."*
> 12h: *"You only get 172 trades over 6 years. That's fewer than 30 trades per year."*
> 1h: *"2,105 trades in 6 years, that's almost one trade per day. A lot of noise in there."* / *"the win rate jumps from 32% to nearly 44% and why the max drawdown gets cut from 27% down to under 10%."*
> Compounding admitted: *"The strategy itself doesn't have to be extraordinary, it just has to be consistently profitable, and compounding does the heavy lifting over time."*

**Code paywalled:** yes — https://www.patreon.com/QuantTactics/posts/167268864 (*"The full strategy code is available for members to download."*).

**Red flags:** headline is admitted compounding; long-only spot; ATR multiplier UNSTATED; TF sweep post-hoc pick (8h); their own 1h run had 27% DD and 32% WR; no fees; B&H-only baseline. Lookahead risk LOW (BB/FI causal).

**Fit: 1/3** — Fully parameterized but long-only spot breakout whose 9,219% headline is admitted compounding; their own 1h evidence (32% WR, 27% DD) is poor at our TF.

**Freqtrade hypothesis (closed-bar pseudo-code):**
```python
bbmid = SMA_or_EMA(close, 40)        # MA type UNSTATED (BB middle); fix pre-test
upper = bbmid + 2.5 * STD(close, 40)
fi    = EMA((close - close.shift(1)) * volume, 55)   # Force Index, as defined in transcript
ema200 = EMA(close, 200)

enter_long = (close > upper) & (close > ema200)
exit_long  = (fi < 0) & (fi.shift(1) >= 0)          # force index crosses below zero
stoploss    = k * ATR(entry bar)    # k UNSTATED
# desk note: at 1h this fires ~daily/pair (their 1h count) — treat as fee-bleed candidate;
# the 8h variant maps to a 8h informative which our setup does not preferentially support.
```

---

## 7. 2WSUCP-m6wA — "I Tested a 3 Candle Momentum Strategy for 6 Years — It Made 5,883%"

- **Date:** 2026-08-03 · **URL:** https://youtu.be/2WSUCP-m6wA · **Transcript:** `work/YT/transcripts/2WSUCP-m6wA.txt`

**Indicators & exact parameters (quote-backed)**
- 3 consecutive bullish candles — *"The trigger is three consecutive bullish candles. Three candles in a row where each one closes higher than it opened."*
- EMA **200**, price above AND rising — *"the EMA 200, the 200-period exponential moving average. Price has to be above it and the EMA itself has to be rising."*
- RVGI exit; **length UNSTATED** — *"Trades ride until the RVGI, the relative vigor index, crosses below zero."*
- **Stop loss: never mentioned in the entire transcript → UNSTATED (no SL stated).**

**Entry long:** 3 consecutive close>open bars AND close > EMA200 AND EMA200 > EMA200 previous value.
**Entry short:** none (long only).
**Exit:** RVGI crosses below zero. **No TP, no SL stated.**

**Timeframe / market / test period:** 8h — *"Time frame, 8-hour candles."* Binance Spot — *"Exchange, Binance Spot."* Pairs (description): BTC, ETH, SOL, BNB, XRP, DOGE, AVAX, LINK. May 2020 → August 2026. Max 8 open trades.
**Fees/slippage:** not mentioned. **Leverage:** spot (1x implied; not stated).

**Reported results (verbatim, self-reported):**
> *"807 trades total. Win rate, 39.41%. Average winner held for nearly 12 days while the average loser was cut in under 6 days. Total return, 5,883%. The market returned 1,417% over the same period. The strategy outperformed buy and hold by more than four times. Profit factor, 1.58. Sharp ratio [sic], 0.76. And the max drawdown stayed below 20% for the entire 6-year run."*
> Description: *"$1,000 grew to $59,835: a 5,883% return, with a max drawdown of only 19.09%."*

**Code paywalled:** yes — https://www.patreon.com/QuantTactics/posts/165604999 (*"Strategy files"* + *"The full strategy code is available in the description below."*).

**Red flags:** no stop loss stated anywhere (position risk unbounded except by RVGI fade); RVGI length UNSTATED; long-only; 8h-tuned; compounding; no fees; B&H-only baseline. Lookahead risk LOW (all causal).

**Fit: 1/3** — Trivially causal price action, but long-only on 8h with no stop loss stated and RVGI length unstated; wrong direction for our window.

**Freqtrade hypothesis (closed-bar pseudo-code):**
```python
bull    = close > open
ema200  = EMA(close, 200)
rvgi    = RVGI(open, high, low, close, n=UNSTATED)   # n must be fixed pre-test

enter_long = bull & bull.shift(1) & bull.shift(2) \
             & (close > ema200) & (ema200 > ema200.shift(1))
exit_long  = (rvgi < 0) & (rvgi.shift(1) >= 0)
# no SL in source -> desk MUST add one (e.g. ATR-based) before any sim; that is our addition.
```

---

## 8. Wm1Umq8ItCM — "I Tested This EMA + MACD Strategy for 6 Years: 2311% Gains?"

- **Date:** 2026-06-12 · **URL:** https://youtu.be/Wm1Umq8ItCM · **Transcript:** `work/YT/transcripts/Wm1Umq8ItCM.txt`

**Indicators & exact parameters (quote-backed)**
- EMA **50** and **200** — *"We use two EMAs, the 50-period and the 200-period."* Regime: *"If price is above the EMA 200, we're in a macro bull market. If it's below, we stay flat."* (Note: EMA50's exact role in the entry is not stated beyond the pair being named.)
- MACD cross, recency **3 candles**, plus MACD **> 0**; MACD params UNSTATED — *"We only enter when the MACD line has crossed above the signal line within the last three candles, and the MACD has to be above zero."*
- ATR stop **× 1.5**; ATR period UNSTATED — *"The stop is set at 1.5 times ATR below the entry price."*

**Entry long:** MACD crossed above signal within last 3 closed bars AND MACD > 0 AND close > EMA200.
**Entry short:** none — *"If it's below, we stay flat."*
**Exit:** MACD crosses back below signal; or close crosses below EMA200 — *"The exit fires when the MACD crosses back below the signal line. If the macro trend breaks, price crosses below the EMA 200, we also exit immediately."* Plus 1.5×ATR stop. **No TP.**

**Timeframe / market / test period:** Binance spot — *"Exchange, Binance spot."* Pairs: transcript says *"eight crypto pairs"* but description says *"BTC, ETH, SOL, and BNB"* — **inconsistent (4 vs 8)**. May 2020 → March 2026. Max 8 open trades. Six TFs: *"from 1 hour all the way up to 12 hours."*
**Fees/slippage:** qualitative only — *"More trades means more fees, more slippage, and more noise."* **Leverage:** spot (1x implied; not stated).

**Reported results (verbatim, self-reported):**
> 1h: *"The 1-hour chart generated 212% total profit… It fired 7,660 trades over 6 years… And drawdown hit nearly 30%."*
> 2h: *"profit jumped to 1,743%. Trades dropped to 3,511. Drawdown fell to just 11.7%… The sharp ratio [sic]… came in at 2.12."*
> 4h: *"2,311% total profit. $1,000 became $24,000. Only 1,786 trades… Max drawdown 14.3%. Sharp ratio 1.59… Buy and hold during the same period returned about 1,700%."*
> 8h: *"8 hours climbs back to 2,667%, but sharp drops to 0.90."* (8h total return beats the crowned 4h; 4h is picked via Sharpe — a judgment call, mild cherry-pick.) 12h: *"Profit collapses to 1,218%."*

**Code paywalled:** yes — https://www.patreon.com/QuantTactics/posts/160877861 (*"the full strategy code is available in the description below"*).

**Red flags:** MACD params UNSTATED; pair-count inconsistency (4 vs 8); 8h actually beat 4h on return but was dismissed via Sharpe; long-only spot; compounding; fees only qualitative; B&H-only baseline. Lookahead risk LOW.

**Fit: 1/3** — Long-only spot; MACD params unstated; their own 1h run made 212% on 7,660 trades — pure fee-bleed at our TF.

**Freqtrade hypothesis (closed-bar pseudo-code):**
```python
ema50, ema200 = EMA(close,50), EMA(close,200)
macd, sig, hist = MACD(close)               # params UNSTATED
mx = (macd > sig) & (macd.shift(1) <= sig.shift(1))
macd_fresh = mx | mx.shift(1) | mx.shift(2)  # "within the last three candles"

enter_long = macd_fresh & (macd > 0) & (close > ema200)
exit_long  = ((macd < sig) & (macd.shift(1) >= sig.shift(1))) | (close < ema200)
stoploss    = 1.5 * ATR(entry bar)   # ATR period UNSTATED
# no short side (flat below EMA200). Desk: only worth testing as a LONG-gate in an uptrend regime.
```

---

## 9. LOOw2DQ0gpY — "I Tested Smart Money Concepts for 6 Years… It Returned 4,900%"

- **Date:** 2026-06-02 · **URL:** https://youtu.be/LOOw2DQ0gpY · **Transcript:** `work/YT/transcripts/LOOw2DQ0gpY.txt`

**Indicators & exact parameters (quote-backed)**
- Swing structure — *"Markets move in a sequence of swing highs and swing lows. When price closes above a previous swing high, the structure is confirming bullish. That's a BOS, break of structure."* / *"When price closes below a swing low in an uptrend, that's the structure breaking."* **Swing/pivot detection window (bars left/right) UNSTATED — the critical missing parameter.**
- Second-BOS entry — *"When a bullish BOS fires, we don't enter immediately. That first BOS establishes the structure. We wait for the next BOS, the second one, to actually enter. That confirms the structure is holding."*
- EMA **200** filter — *"We also only trade when price is above the 200 period EMA."*
- ATR stop **× 2**; ATR period UNSTATED — *"Stop loss set at two times ATR below entry price."*

**Entry long:** second consecutive bullish BOS while close > EMA200 (long-only; no short side described).
**Exit:** CHOCH — *"When price closes below a swing low, a change of character, we're out."* Plus 2×ATR stop. **No TP.**

**Timeframe / market / test period:** Binance spot — *"Exchange, Binance spot. Pairs, BTC, ETH, SOL, and five others."* May 2020 → March 2026. Max 8 open trades. **Eight** TFs: *"15 minutes all the way up to 12 hours."*
**Fees/slippage:** not mentioned (only *"noise eats everything"* on 15m). **Leverage:** spot (1x implied; not stated).

**Reported results (verbatim, self-reported):**
> *"The 15-minute chart, -81% 14,000 trades in 6 years."* / *"30 minutes, +225% drawdown hits 52% still too noisy."* / *"1 hour, 1,380% sharp 1.22 drawdown 23%. Starting to look real."* / *"2 hours, 2,847% sharp 1.20 drawdown under 16%."* / *"the 4-hour chart, 4,968% total profit. $1,000 became $50,000. 825 trades across 6 years, about one every 2 and 1/2 days. Win rate 36% sharp 0.82. The market returned 1,656% over the same period."* / *"6 hours, 3,662% 8 hours, 3,977% both solid but lower than 4 hours. 12 hours, 1,647%."*

**Code paywalled:** yes — https://www.patreon.com/posts/i-backtested-bos-159802425 (*"the full strategy code is in the description below"*).

**Red flags:** **HIGHEST lookahead risk of the ten** — swing highs/lows are only knowable k bars after they form; a naive pivot implementation (e.g. `shift(-k)`) silently trades on future bars, and the pivot window k is UNSTATED so we cannot audit their causality. TF sweep over 8 timeframes with post-hoc 4h pick; -81% at 15m shows extreme TF sensitivity; long-only; compounding; no fees; B&H-only baseline.

**Fit: 1/3** — Long-only BOS needing pivot confirmation whose lookback is UNSTATED; naive pivot code leaks future bars — the biggest lookahead risk of the ten.

**Freqtrade hypothesis (closed-bar pseudo-code, causality-safe):**
```python
k = UNSTATED  # pivot confirmation bars EACH SIDE -> must fix pre-test; the whole edge depends on it
# A swing high at index i is only USABLE at bar i+k (confirmation lag k) — never before.
is_ph = (high == rolling_max(high, 2*k+1, center=True))   # computed on the CENTER bar
# confirmed-as-of-t = latest is_ph whose index <= t - k   (this shift is the lookahead guard)
last_swing_high[t] = most recent confirmed pivot high as of closed bar t
last_swing_low[t]  = most recent confirmed pivot low  as of closed bar t

bos   = close > last_swing_high          # bullish break of structure on this closed bar
state = consecutive-bos counter (reset on CHOCH)
enter_long = (state == 2) & (close > EMA(close,200))     # SECOND BOS only
exit_long  = close < last_swing_low                      # CHOCH
stoploss    = 2.0 * ATR(entry bar)   # ATR period UNSTATED
# desk guard: recompute last_swing_high on a truncated series and assert it equals the
# full-series value at every bar; any mismatch = lookahead, discard the backtest.
```

---

## 10. jvKNDZ0ucSA — "I Backtested RSI Trading Strategy for 6 Years (6,047% Return)"

- **Date:** 2026-05-22 · **URL:** https://youtu.be/jvKNDZ0ucSA · **Transcript:** `work/YT/transcripts/jvKNDZ0ucSA.txt`

**Indicators & exact parameters (quote-backed)**
- RSI; **period UNSTATED** — *"I rebuilt RSI from scratch"* (no length given anywhere).
- RSI's own MA: **9-period EMA on the RSI line** — *"The RSI has its own moving average, a nine-period EMA plotted directly on the RSI line."*
- Signal A — *"When RSI crosses above that EMA and the EMA is already above 50, that's a momentum confirmation signal."*
- Signal B — *"When RSI climbs clearly above 56 and then pulls back to the 44 to 55 zone while the RSI moving average is still holding above 50. That's the retest entry."* (Lookback for "climbed above 56" UNSTATED; the 56 / 44–55 thresholds are oddly specific.)
- Conditions — *"Price must be above the 200 period EMA, and volume must be above zero."* (Volume > 0 is a no-op filter in crypto — filler.)
- Exit — *"When the 20 period EMA crosses below the 50 period EMA, the trend is over. We exit."*
- ATR stop **× 1.5**; ATR period UNSTATED — *"For the stop loss, 1.5 times ATR below entry price."*

**Entry long:** (Signal A OR Signal B) AND close > EMA200 AND volume > 0.
**Entry short:** none (long only).
**Exit:** price EMA20 crosses below EMA50. Plus 1.5×ATR stop. **No TP.**

**Timeframe / market / test period:** Binance Spot — *"Exchange, Binance Spot."* Pairs (description): BTC, ETH, SOL, BNB, XRP, DOGE, AVAX, ADA. May 2020 → March 2026. Max 8 open trades. Six TFs: *"from the 1-hour chart all the way up to 12 hours."*
**Fees/slippage:** qualitative only (1h critique) — *"Too much noise, too many fees."* **Leverage:** spot (1x implied; not stated).

**Reported results (verbatim, self-reported):**
> 1h: *"The 1-hour chart returned 2,203% profit… it generated over 3,700 trades, and the drawdown hit 36%."*
> 2h: *"2,983%. Fewer trades, drawdown improved to 24%, but the win rate sits at just under 25%."*
> 6h: *"6,222% profit, 20% drawdown, 556 trades. A strong result and very close to the top."* (6h beats the crowned 4h on total return — dismissed via risk-per-trade argument.)
> 8h: *"4,727%."* 12h: *"3,036% and the drawdown jumped to 45%."*
> 4h: *"6,047% total profit. $1,000 became over $61,000. 855 trades across 6 years… Maximum drawdown, 18.5%. The market itself returned 1,656% over the same period."*

**Code paywalled:** yes — https://www.patreon.com/QuantTactics/posts/158830613 (*"the full strategy code is available in the description below"*).

**Red flags:** RSI period UNSTATED (core param); oddly specific 56 / 44–55 thresholds (fit smell); no-op volume>0 filter (padding); 6h beat 4h on return but was argued away; long-only; compounding; fees only qualitative; B&H-only baseline. Lookahead risk LOW.

**Fit: 1/3** — Long-only spot RSI momentum with oddly specific 56/44–55 thresholds and a no-op volume filter; their own 1h run (DD 36%, >3,700 trades) is the noisiest of their sweep.

**Freqtrade hypothesis (closed-bar pseudo-code):**
```python
rsi    = RSI(close, n=UNSTATED)          # must fix pre-test
rsi_ma = EMA(rsi, 9)
ema200 = EMA(close, 200)

sigA = (rsi > rsi_ma) & (rsi.shift(1) <= rsi_ma.shift(1)) & (rsi_ma > 50)
above56_recent = (rsi > 56).rolling(M).any()     # M (lookback) UNSTATED -> fix pre-test
sigB = above56_recent & (rsi > 44) & (rsi < 55) & (rsi_ma > 50)   # "pulls back to the 44 to 55 zone"

enter_long = (sigA | sigB) & (close > ema200)   # volume>0 omitted: no-op
exit_long  = (EMA(close,20) < EMA(close,50)) & (EMA(close,20).shift(1) >= EMA(close,50).shift(1))
stoploss    = 1.5 * ATR(entry bar)   # ATR period UNSTATED
```

---

## 11. 1IC6iNOePS8 — "I Tested a Bollinger Band Breakout Strategy for 6 Years — It Made 5,277%"

- **Date:** 2026-05-14 · **URL:** https://youtu.be/1IC6iNOePS8 · **Transcript:** `work/YT/transcripts/1IC6iNOePS8.txt`

**Indicators & exact parameters (quote-backed)**
- Bollinger Bands **20-period MA, 1 standard deviation** (non-standard; usual is 2σ) — *"Bollinger Bands plot a moving average, in this case, a 20-period MA as the middle line. The upper and lower bands sit one standard deviation above and below."* (MA type UNSTATED.)
- EMA **200** filter — *"We only enter long positions when price is above the 200 period EMA. No counter trend trades."*
- Volume > **20-period** average — *"Volume must be above its 20 period average."*
- ATR stop **× 2**; ATR period UNSTATED — *"we cut it at two times ATR, the average true range."*

**Entry long:** close above upper band AND close > EMA200 AND volume > 20-bar volume MA — *"Entry. Price closes above the upper Bollinger band while sitting above EMA 200 and volume is above average. All three conditions must be true at the same time."*
**Entry short:** none (long only).
**Exit:** price crosses back below the middle band — *"Price crosses back down through the middle band. That's the signal that momentum is over… We exit clean."* Plus 2×ATR stop. **No TP.**

**Timeframe / market / test period:** Binance spot — *"Exchange, Binance spot. Eight assets, all large cap, high liquidity"* (description: BTC, ETH, SOL, BNB, XRP, and more). May 2020 → March 2026. Max 8 open trades. Six TFs: *"from the one hour chart all the way up to 12 hours."*
**Fees/slippage:** qualitative only — *"The trade frequency is low enough to keep fees manageable."* **Leverage:** spot (1x implied; not stated).

**Reported results (verbatim, self-reported):**
> 1h: *"7,600 trades, only 203% total profit, and a 43% drawdown. That's too much noise, too many fees, not enough reward."*
> 2h: *"1,009% profit, but the drawdown reached 36% and there were nearly 3,700 trades."*
> 4h: *"3,547% profit, 1,798 trades, and only 14.4% drawdown."*
> 6h: *"4,369% profit, drawdown drops to 12.8% fewer trades, better quality."*
> 12h: *"3,604 profit, only 590 trades, 16.8% drawdown."*
> 8h: *"The 8-hour chart produced 5,277% total profit. $1,000 became $53,774. 892 trades across 6 years… Maximum drawdown, 12.4%. CAGR, 98.5% per year compounded. Sharp ratio [sic], 1.04. Profit factor, 1.78."* / *"just holding the market returned around 1,647%."* / *"The worst losing streak on the 8-hour chart was 19 consecutive losses."*

**Code paywalled:** yes — https://www.patreon.com/QuantTactics/posts/158210341 (*"The full strategy code is available to download in the description below."*).

**Red flags:** non-standard 1σ bands (either genuinely better for breakouts or fitted — unknown); long-only; TF sweep post-hoc 8h pick; compounding (CAGR 98.5% "compounded" stated); fees only qualitative; B&H-only baseline; honest admission of 19-loss streak and *"in choppy or sideways conditions, it loses money."* Lookahead risk LOW.

**Fit: 1/3** — Long-only spot breakout with non-standard 1σ bands; their own 1h run (203% return, 43% DD) is the weakest 1h evidence of the ten.

**Freqtrade hypothesis (closed-bar pseudo-code):**
```python
bbmid  = SMA_or_EMA(close, 20)      # MA type UNSTATED; fix pre-test
sd     = STD(close, 20)
upper  = bbmid + 1.0 * sd           # 1 standard deviation (stated)
ema200 = EMA(close, 200);  volma = SMA(volume, 20)

enter_long = (close > upper) & (close > ema200) & (volume > volma)
exit_long  = (close < bbmid) & (close.shift(1) >= bbmid.shift(1))   # cross back through middle
stoploss    = 2.0 * ATR(entry bar)   # ATR period UNSTATED
# desk note: 1σ bands fire constantly at 1h (their 1h: 7,600 trades, 43% DD) — fee-bleed candidate.
```

---

## 12. Red-flag matrix

| id | compound-inflated headline | fees/slippage numbers | funding/leverage stated | long-only bull bias | TF sweep cherry-pick | lookahead risk | param gaps | B&H-only baseline | paywalled |
|----|----|----|----|----|----|----|----|----|----|
| 53yqW60SDPk | yes | no | no / UNSTATED lev | no (L+S) | no (single TF, deliberate) | LOW | ATR period; short-stop mirror | yes | yes |
| 3oNAwWjmuuo | yes | no | no / UNSTATED lev | no (L+S) | no (single TF) | **MED (rolling VWAP window unstated)** | VWAP window; MACD; RSI; short side | yes | yes |
| 0FyNKOE2_Rw | yes | qualitative only | no / UNSTATED lev | partial (shorts +116%) | yes (5 TFs) | LOW | ATR mult + period; 278-trade TF ambiguous | yes | yes |
| Q0i5zc3e_Xw | yes | no | spot / no leverage (stated) | yes | no (single TF) | LOW | Vortex period; MACD params; ATR period | yes | yes |
| 85aAcgxpiJU | yes (**admitted**) | no | spot (implied) | yes | yes (5 TFs) | LOW | ATR multiplier + period; BB MA type | yes | yes |
| 2WSUCP-m6wA | yes | no | spot (implied) | yes | no (single TF) | LOW | RVGI length; **no SL stated** | yes | yes |
| Wm1Umq8ItCM | yes | qualitative only | spot (implied) | yes | yes (6 TFs; 8h return>4h dismissed via Sharpe) | LOW | MACD params; pair count 4 vs 8 | yes | yes |
| LOOw2DQ0gpY | yes | no | spot (implied) | yes | yes (8 TFs) | **HIGH (swing pivots, window unstated)** | pivot window k; ATR period | yes | yes |
| jvKNDZ0ucSA | yes | qualitative only | spot (implied) | yes | yes (6 TFs; 6h return>4h argued away) | LOW | RSI period; "above 56" lookback; ATR period | yes | yes |
| 1IC6iNOePS8 | yes | qualitative only | spot (implied) | yes | yes (6 TFs) | LOW | BB MA type; ATR period | yes | yes |

Additional, all 10: self-reported numbers, code unauditable without Patreon, same channel, same
bull-heavy May-2020→2026 test window, same "8 liquid pairs, max 8 trades" template. None reports a
direction-matched baseline, none models funding, none provides trade-level data.

## 13. Desk mapping — what to test first (all HYPOTHESIS; nothing CONFIRMED — no backtest run here)

Priority for our SOL/XRP/SUI 1h perp book, short-favoring 30-day window, 1–3x isolated, fees+funding ON:

1. **H-53yq (Supertrend 8/4.0 mirror)** — only fully-parameterized, both-direction, causal, futures
   system of the ten. Test at 1h directly and as 4h-informative + 1h execution; short side is the
   side our regime favors. Add desk stop (their 1.5×ATR long-side, mirrored short) and funding.
2. **H-3oN (VWAP+MACD short mirror)** — second priority *only after* fixing the unstated VWAP window
   N and MACD/RSI periods ourselves; sweep them openly (report all N, not the best) or the result
   is our curve-fit, not theirs. Verify rolling-VWAP causality with a truncated-series assert.
3. **H-0Fy (Triple EMA 34/55/200)** — causal L/S but their own 1h evidence is fee-bleed; only test
   as 4h-informative + 1h execution with fee sensitivity first.
4. **Park the rest** (7 long-only spot systems) until an uptrend regime gate opens on our pairs;
   they share one skeleton anyway, so test the skeleton once (e.g. the fully-parameterized
   H-85a BB+ForceIndex), not six trigger variants.
5. **Never** port the compounded totals; compare PF / WR / DD at fixed stake vs the desk's
   direction-matched baseline (all shorts in window), per charter.

## 14. What could not be established, and why

- **What code actually ran.** All 10 strategies are Patreon-paywalled; no file was purchased or
  downloaded. Every parameter marked UNSTATED (Vortex/MACD/RSI/ATR/RVGI periods, VWAP window, pivot
  window k, triple-EMA ATR multiplier) cannot be recovered from the transcripts. Any re-implementation
  chooses those values ourselves and must be labeled as OUR choice, swept honestly.
- **Whether "rolling VWAP" is trailing-window or session-anchored** — transcript says only
  "rolling VWAP"; causality is verifiable only in code we don't have.
- **Fee/slippage/funding/leverage assumptions** of every backtest — never stated in any transcript;
  the three futures videos never mention leverage or funding at all.
- **Whether swing-pivot logic in LOOw2DQ0gpY is lookahead-free** — pivot confirmation window is
  unstated; their 15m −81% vs 4h +4,968% spread is consistent with either noise or a TF-sensitive
  (possibly leaky) implementation; cannot be distinguished without the code.
- **Pair list consistency** — Wm1Umq8ItCM description (BTC/ETH/SOL/BNB = 4 pairs) contradicts the
  transcript ("eight crypto pairs"); 85aAcgxpiJU and Q0i5zc3e_Xw never name their 8 pairs.
- **Which timeframe owned the 278-trade count** in 0FyNKOE2_Rw (8h vs 12h ambiguous in the transcript).
- **Any result verification** — nothing here was re-run: all performance numbers are the videos'
  own claims, quoted verbatim; treat all of them as UNVERIFIED marketing until a desk re-implementation
  reproduces or refutes them on our data.
