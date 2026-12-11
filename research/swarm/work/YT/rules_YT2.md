SIMULATION ONLY

# YT2 — Trading-strategy rules extracted from 10 YouTube transcripts (QuantTactics channel)

Source: `work/YT/transcripts/*.txt` (auto-captions, ASR errors like "Freak Trade" = Freqtrade; quoted verbatim below).
Our target setup (mapping rubric): Freqtrade futures, SOL/XRP/SUI USDT perps, 1h primary (4h informative OK), long AND short, isolated 1–3x, decisions on last CLOSED candle only, regime-gated.
Everything below is transcription of the videos' claims — none of it is independently verified. All 10 videos are from one channel whose business model is paywalled strategy files; reported results are self-selected marketing numbers.

## Summary table

| # | id | date | asset tested | TF | directions | fit 0–3 |
|---|----|------|--------------|----|-----------|---------|
| 1 | 5s8R_BBwgEk | 2026-05-06 | BTC/ETH/SOL/BNB Binance spot | 1h–12h (best 4h) | long only | 1 |
| 2 | scb8LqUXyLU | 2026-04-21 | 8 unnamed crypto pairs | 4h | long only | 2 |
| 3 | gdolsIWbmqg | 2026-04-07 | ETFs (course promo) | monthly rotation | long only | 0 |
| 4 | pVPZAWaKL4I | 2026-04-03 | 80 unnamed perpetual futures | UNSTATED | long + short | 2 |
| 5 | dCqTo1xLzdE | 2026-03-31 | ETFs (course lesson 1) | monthly rotation | long only | 0 |
| 6 | i47S_XEITm0 | 2026-03-28 | SOL perpetual futures | UNSTATED | long + short | 3 |
| 7 | iPnDUwM56YU | 2026-03-20 | DOT perpetual futures | UNSTATED | long + short | 2 |
| 8 | BeL0hx2BXDY | 2026-03-13 | ETH perpetual futures | UNSTATED | long + short | 3 |
| 9 | qbRtP3m30fU | 2026-03-03 | STX perpetual futures | UNSTATED | long + short | 2 |
| 10 | tQfZbC43uJc | 2026-02-27 | ARB (and ADA) perpetual futures | 1h + 4h informative | long + short | 2 |

---

## 1. 5s8R_BBwgEk — "I Tested a Simple Moving Average Strategy for 6 Years… It Made 6200%"
- **id**: 5s8R_BBwgEk — **date**: 2026-05-06 — **URL**: https://youtu.be/5s8R_BBwgEk
- **Indicators (exact params, quoted)**:
  - SMA 50 fast: "In this case, fast MA, 50-period SMA, slow MA, 200-period SMA." (SMA type explicit: "simple moving average" in title/strategy name "basic golden cross strategy")
  - SMA 200 slow: same quote.
  - Fixed SL 8%: "I tested a range between 5% to 20%, and the best performing result landed at 8%."
  - Nothing else: "No RSI, no MACD, no prediction, just trend following."
- **Entry (long)**: "When the 50 crosses above the 200, we enter."
- **Entry (short)**: none — long-only golden cross; no short side described anywhere in the transcript.
- **Exit**: "When the 50 crosses back below the 200, we exit." Plus the 8% fixed stop loss. No take-profit, no trailing.
- **Timeframe(s)**: "I tested a range of time frames from 1 hour all the way up to 12-hour charts" (1h, 2h, 4h, 6h, 8h, 12h); best = 4h ("the 4-hour chart … over 6,200%").
- **Market/asset**: "Exchange, Binance Spot. Pairs, BTC, ETH, SOL, BNB. Basically, large-cap, high-liquidity assets."
- **Test period**: "Time range: from May 2020 to March 2026. Max open trades: eight positions."
- **Fees/slippage**: acknowledged as a cost driver but never configured: "More trades means more fees, more slippage, and more noise." No fee %, no slippage setting stated.
- **Leverage**: none — spot, no leverage mentioned.
- **Reported results (verbatim)**:
  - 1h: "It generated over 2,800% total profit"; "Buy and hold during the same period returned about 1,643%"; "It executed 1,241 trades"; "the max drawdown was 36%".
  - 2h: "Profit was still strong, around 2,400%. Trades dropped to 593"; "Drawdown improved to about 25%."
  - 4h: "This setup achieved over 6,200% total profit with only 287 trades and just 14% drawdown."
  - 6h/8h/12h: "performance started to drop … signals become too slow."
  - No PF, no win rate stated. Author admission: "because it's trend-following, it performs best in bull or trending markets."
- **Code paywalled?**: yes — "Strategy File: https://www.patreon.com/posts/157508753".
- **Red flags**:
  - Curve-fitting/selection: SL grid-searched 5–20% and TF grid-searched 1h–12h, best combo reported post-hoc ("one specific setup completely outperformed everything else").
  - Single regime: May 2020–Mar 2026 is dominated by a historic bull; long-only trend-following on 4 large caps; author concedes bull bias.
  - Buy&hold comparison: given (1,643%) and beaten, but same single bull regime, one direction.
  - Compounding: 6-year % returns with max_open_trades=8 implies Freqtrade compounding; 6200% is not additive per-trade profit.
  - No fee/slippage settings stated.
  - Lookahead: none in the rules — SMA cross on closed bars is causal.
- **Fit score**: 1 — long-only spot trend-following with a curve-fit 8% SL; only salvageable for us as a slow 4h trend/regime gate, and it would have bled in our short-favorable last-30-day window.
- **Freqtrade draft hypothesis (pseudo-code, closed bars only)**:
```python
# 1h primary; SMA cross computed on completed candles, order fills next open (= "enter on next candle")
sma50  = SMA(close, 50)
sma200 = SMA(close, 200)
long_sig  = (sma50 > sma200) & (sma50.shift(1) <= sma200.shift(1))
enter_long = long_sig
exit_long  = (sma50 < sma200)              # indicator exit, no TP
stoploss = -0.08                            # fixed, per video
# OUR extension (not in video): mirror as short gate only under a bearish 4h regime filter;
# treat long-only source as evidence the edge is regime-dependent, not universal.
```

---

## 2. scb8LqUXyLU — "This Crypto Strategy Turned $1K Into $52K (6-Year Backtest)" (TS Momentum)
- **id**: scb8LqUXyLU — **date**: 2026-04-21 — **URL**: https://youtu.be/scb8LqUXyLU
- **Indicators (exact params, quoted)**:
  - EMA 50 and EMA 100: "We put two exponential moving averages on the chart, a 50 and a 100."
  - ROC, lookback ≈10, sign filter only: "We optimized this look back and the sweet spot came out around 10 candles. We only take trades when ROC is positive."
  - 20-candle highest-close breakout level: "We look at the highest close over the last 20 candles and we wait for the current close to cross above that level."
  - 40-candle lowest-close trailing exit: "If price closes below the lowest close of the last 40 candles, we're out … exactly double our breakout window, 40 versus 20."
  - Hard SL 10%: "After optimization, we landed on about 10% below entry."
- **Entry (long)**: "Price above the 50 EMA, the 50 above the 100, ROC positive, and a fresh 20 candle high. When all four conditions fire, that's when we go long."
- **Entry (short)**: none — recap: "4-hour chart, eight crypto pairs, long only".
- **Exit**: trailing structural exit (close < 40-candle lowest close) OR 10% hard SL, "whichever hits first". No TP.
- **Timeframe(s)**: 4-hour ("This 4-hour momentum strategy").
- **Market/asset**: "It runs on eight major crypto pairs" — pairs never named.
- **Test period**: in-sample "May 2020 through December 2023"; out-of-sample "January 2024 through March 2026. The strategy had never seen this data, not one candle."
- **Fees/slippage**: not mentioned at all.
- **Leverage**: not mentioned (no leverage stated; nothing implies futures).
- **Reported results (verbatim)**:
  - OOS: "107% total profit, 40% compound annual growth, a Sortino of 3.78, a Calmar of 14.93, and the maximum drawdown came in at 17.4% well inside a 20% risk budget. Win rate, 35% profit factor, 1.54 … over 217 trades."
  - Full 6y: "5100% total return, 97% annual growth, Calmar of 254, max drawdown 18% 595 trades."
  - "The longest losing streak in this backtest was 23 trades in a row."
- **Code paywalled?**: yes — "Full Strategy File: https://www.patreon.com/posts/156155587".
- **Red flags**:
  - Genuine in/out-of-sample split (the best methodology of the 10) — but all windows (ROC 10, breakout 20, trail 40, SL 10%) were chosen on in-sample data that includes the 2020–2021 bull.
  - Long-only trend system whose 5100% headline is dominated by the in-sample bull; Calmar 254 (full window) vs 14.93 (OOS) shows how compounding + regime inflate the headline.
  - 8 pairs unnamed; no fees/slippage; single TF.
  - 23-trade losing streak at 35% win rate — position sizing/psychological hazard.
  - Lookahead: low risk, but implementation must exclude the current bar from the 20-candle max ("last 20 candles" + "current close crosses above" only works if the level is shifted; otherwise the condition can never fire — i.e. naive code silently changes the strategy).
- **Fit score**: 2 — fully causal, real OOS split, and the breakout+filter structure ports cleanly; but long-only, 4h-native, 10% SL and unnamed pairs mean it must be re-fit and short-mirrored for our 1h SOL/XRP/SUI perps.
- **Freqtrade draft hypothesis (pseudo-code, closed bars only)**:
```python
# 4h source; draft adapted to our 1h primary (re-fit windows) or run as 4h informative gate
ema50, ema100 = EMA(close, 50), EMA(close, 100)
roc10 = close.pct_change(10)                       # ROC(10), sign only
hh20 = close.rolling(20).max().shift(1)            # exclude current bar
ll40 = close.rolling(40).min().shift(1)
enter_long = (close > ema50) & (ema50 > ema100) & (roc10 > 0) & (close > hh20)
exit_long  = (close < ll40)
stoploss = -0.10                                   # hard emergency stop
# OUR extension (not in video): mirror all conditions for shorts under a bearish
# regime gate; per-source evidence supports longs only.
```

---

## 3. gdolsIWbmqg — "Build an ETF Momentum Strategy (Python + Backtesting + Pyfolio)"
- **id**: gdolsIWbmqg — **date**: 2026-04-07 — **URL**: https://youtu.be/gdolsIWbmqg
- **Indicators (exact params, quoted)**: momentum = past returns; "The result is then smoothed over a moving window" — window UNSTATED. No indicator parameters of any kind are stated in this promo transcript. "you'll pull real market data, rank ETFs, and build a rules-based selection process."
- **Entry (long)**: unspecified beyond "rank ETFs, and build a rules-based selection process" — top-N selection with N UNSTATED.
- **Entry (short)**: none ("long only" per the course; this video doesn't even say that explicitly).
- **Exit**: unspecified — implied by periodic rotation/rebalance.
- **Timeframe(s)**: monthly rebalance implied by course outline ("Lesson 5 — Using Realistic Rebalance Dates"); exact cadence UNSTATED in this transcript.
- **Market/asset**: ETFs (equity market, not crypto).
- **Test period**: UNSTATED. **Fees/slippage**: UNSTATED. **Leverage**: none implied.
- **Reported results**: none — zero performance numbers in the entire transcript.
- **Code paywalled?**: the full course with code is paywalled: "Full course - 7 lessons, lifetime access: https://www.patreon.com/collection/2076652".
- **Red flags**: pure advertisement; no rules, no params, no results — nothing falsifiable; asset class (ETFs) unrelated to our perps.
- **Fit score**: 0 — ETF monthly rotation promo with no stated rules; nothing to port to 1h crypto perps.
- **Freqtrade draft hypothesis**: none — not actionable. (Cross-sectional momentum over only 3 perps degenerates; monthly rotation is incompatible with a 1h closed-bar framework. Not pursued.)

---

## 4. pVPZAWaKL4I — "I Tested KAMA + MACD Strategy for 1 Year — Here's What I Found"
- **id**: pVPZAWaKL4I — **date**: 2026-04-03 — **URL**: https://youtu.be/pVPZAWaKL4I
- **Indicators (exact params, quoted)**:
  - KAMA 8: "Eight KAMA. This is our fastest line."
  - KAMA 13: "13 KAMA. A mid-range line that balances sensitivity and stability."
  - KAMA 21: "21 KAMA. The slowest line. It confirms the trend direction."
  - KAMA internal smoothing constants (ER period / fast / slow): UNSTATED — transcript only gives the three periods.
  - MACD 12/26/9: "the difference between the 12-period EMA and the 26-period EMA"; "A nine-period EMA of the MACD line."
  - ATR: multiplier 2.5 stated — "subtract 2.5 times the average true range, ATR, from the closing price of the signal candle" — ATR period UNSTATED.
  - Hyperopt params (final values UNSTATED): "KAMA and MACD cross rolling window … ATR multiplier and risk ratio."
- **Entry (long)**: "One, eight KAMA crosses above the 21 KAMA … Two, 13 KAMA also crosses above the 21 KAMA … Three, MACD line crosses above the signal line … Once all three conditions are met, we enter the long trade on the next candle."
- **Entry (short)**: "The eight KAMA crosses below the 21 KAMA … the 13 KAMA also crosses below the 21 KAMA … Finally, the MACD line crosses below the signal line … we enter a short trade on the next candle."
- **Exit**: SL at signal-candle close ∓ 2.5×ATR ("For the short … adding 2.5 times the ATR to the signal candle's close price"); TP at 2:1 reward-to-risk ("we use a two to one reward to risk ratio … twice as large as the distance between your entry and stop loss"). No indicator exit, no trailing.
- **Timeframe(s)**: UNSTATED — the transcript never names the candle timeframe.
- **Market/asset**: "tested on 80 perpetual futures over one year of out-of-sample data" — the 80 contracts are never named.
- **Test period**: "one year of out-of-sample data"; exact dates UNSTATED.
- **Fees/slippage**: not mentioned. **Leverage**: UNSTATED (perps, but no leverage figure given).
- **Reported results (verbatim)**: "It delivered a 99% cumulative return with a maximum drawdown of 15%. Monthly returns ranged from -15% to +22% and it remained profitable in nine out of 12 months … It executed an average of 5.2 trades per month … The maximum losing streak was just two month." No PF, no win rate, no trade total.
- **Code paywalled?**: yes — "This Strategy File: https://www.patreon.com/posts/154664100".
- **Red flags**:
  - Timeframe never stated — the result is not reproducible from the video alone.
  - 80-pair universe unnamed; "5.2 trades per month" is presumably across all 80 pairs — extremely selective, or the aggregation is ambiguous.
  - Walk-forward claimed but all hyperopt values (cross window, ATR mult, RR) stay hidden; "profitable in nine out of 12 months" and a two-MONTH max losing streak are weak, coarse metrics.
  - No fees/slippage; no per-trade stats; one year only.
  - Lookahead: low — crossovers on closed bars, entry next candle; the "rolling window" that keeps a cross valid is causal if implemented on completed candles, but the exact semantics are paywalled.
- **Fit score**: 2 — symmetric long/short, ATR-scaled SL with RR-based TP, tested on perps, all closed-bar-computable; but TF and all tuned values unstated, so it arrives as a hypothesis shell only.
- **Freqtrade draft hypothesis (pseudo-code, closed bars only)**:
```python
kama8, kama13, kama21 = KAMA(close, 8), KAMA(close, 13), KAMA(close, 21)   # er/fast/slow UNSTATED
macd, macdsig, _ = MACD(close, 12, 26, 9)
x8_up  = (kama8  > kama21) & (kama8.shift(1)  <= kama21.shift(1))
x13_up = (kama13 > kama21) & (kama13.shift(1) <= kama21.shift(1))
m_up   = (macd > macdsig) & (macd.shift(1) <= macdsig.shift(1))
atr = ATR(close, high, low, period=UNSTATED)     # draft placeholder; verify vs paywalled file
enter_long  = x8_up & x13_up & m_up             # video allows a rolling validity window (value UNSTATED)
enter_short = x8_down & x13_down & m_down       # exact mirror
sl_long  = signal_close - 2.5*atr ; tp_long  = entry + 2*(entry - sl_long)
sl_short = signal_close + 2.5*atr ; tp_short = entry - 2*(sl_short - entry)
```

---

## 5. dCqTo1xLzdE — "Introduction to Momentum Strategy" (ETF course, Lesson 1)
- **id**: dCqTo1xLzdE — **date**: 2026-03-31 — **URL**: https://youtu.be/dCqTo1xLzdE
- **Indicators (exact params, quoted)**: momentum = "past returns"; lookback UNSTATED ("every month we calculate momentum based on past returns"). No numerical parameter appears anywhere in the transcript.
- **Entry (long)**: "One, we select a universe of ETFs. Two, every month we calculate momentum based on past returns. Three, we rank all ETFs. Four, we select the top performers. Five, we allocate capital equally among them. Six, and then we rebalance monthly." Universe, lookback, and top-N count all UNSTATED.
- **Entry (short)**: none — "in this course, we are only going long."
- **Exit**: not separately specified — implied by monthly re-ranking ("each month we rotate into the strongest ETFs").
- **Timeframe(s)**: monthly rebalance; data granularity UNSTATED.
- **Market/asset**: ETFs (not crypto). **Test period**: UNSTATED. **Fees/slippage**: UNSTATED. **Leverage**: none.
- **Reported results**: none — no performance numbers in this lesson.
- **Code paywalled?**: yes — "Full course — 7 lessons, full Python code, lifetime access: https://www.patreon.com/posts/154078688".
- **Red flags**: course teaser; the only honest statement is that momentum "does not work all the time … There will be periods where momentum strategies underperform"; nothing verifiable.
- **Fit score**: 0 — monthly long-only ETF rotation with zero stated parameters; structurally incompatible with a 1h 3-perp long/short book.
- **Freqtrade draft hypothesis**: none — same rationale as #3. (The only transferable idea — cross-sectional ranking — degenerates with 3 correlated perps.)

---

## 6. i47S_XEITm0 — "I Tested ADX + OBV Indicator Strategy... 102% Profit! (Full Strategy Breakdown)"
- **id**: i47S_XEITm0 — **date**: 2026-03-28 — **URL**: https://youtu.be/i47S_XEITm0
- **Indicators (exact params, quoted)**:
  - ADX threshold 25: "When the ADX is above 25, the trend is considered strong enough for trend-following strategies." ADX period UNSTATED.
  - +DI/−DI crossover: "positive DI crosses above negative DI" — DI periods UNSTATED; "DI cross window" is a hyperopt parameter with final value UNSTATED.
  - OBV with 100-SMA filter: "we apply a 100-period simple moving average to the OBV. When OBV is above the 100 SMA, it suggests bullish momentum."
  - ATR multiplier 2: "signal candle close minus two ATR" — ATR period UNSTATED.
  - RR 1.5: "we apply a 1.5 to one risk-reward ratio."
  - Hyperopt list (final values partly the stated 25/100/2/1.5): "ADX threshold … DI cross window … OBV MA period … ATR multiplier and risk ratio."
- **Entry (long)**: "One, ADX is above 25 … Two, positive DI crosses above negative DI … Three, OBV is above its 100-period SMA … Once these conditions are met, we enter the trade on the next candle."
- **Entry (short)**: "One, ADX is above 25 … Two, positive DI crosses below negative DI … Three, OBV is below its 100-period SMA … we enter the trade on the next candle."
- **Exit**: SL = signal close ∓ 2×ATR; TP = 1.5R with candle-close confirmation ("If a candle closes above the take profit level, we exit the trade" / "closes below" for shorts). No trailing, no indicator exit.
- **Timeframe(s)**: UNSTATED — never named in the transcript.
- **Market/asset**: "tested on SOL perpetual futures over 13 months of out-of-sample data" — our exact asset class.
- **Test period**: 13 months OOS; exact dates UNSTATED.
- **Fees/slippage**: not mentioned. **Leverage**: UNSTATED.
- **Reported results (verbatim)**: "It delivered a 102% cumulative return with a maximum drawdown of just 23%. Monthly returns ranged from minus 10% to plus 25%, and it remained profitable in nine out of 13 months … It executed an average of 2.8 trades per month … The maximum losing streak was just two month. In contrast, a simple buy-and-hold approach on SOL over the same 13-month period would have resulted in a minus 45% return."
- **Code paywalled?**: yes — "Strategy File: https://www.patreon.com/posts/154143219".
- **Red flags**:
  - Tiny sample: ~36 trades in 13 months (2.8/month) — nothing statistically firm.
  - TF unstated; ADX/DI/ATR periods unstated.
  - The buy&hold comparison (−45%) is at least direction-relevant (shorts could profit in that window), but it is still one asset over one 13-month regime.
  - No fees/slippage; "losing streak was just two month" is a months-not-trades metric.
  - Lookahead: low — DI cross and OBV level on closed bars, entry next candle. The "DI cross window" validity parameter is causal if implemented on completed candles.
- **Fit score**: 3 — the only video tested on SOL perps, both directions, built entirely from closed-bar indicators we already compute (ADX/DI/OBV/ATR); small n and unstated TF/periods keep it a hypothesis, not evidence.
- **Freqtrade draft hypothesis (pseudo-code, closed bars only)**:
```python
adx, plus_di, minus_di = ADX(high, low, close, period=UNSTATED)  # draft uses 14 (TA-Lib default) — verify
obv = OBV(close, volume) ; obv_ma = SMA(obv, 100)
di_x_up   = (plus_di  > minus_di) & (plus_di.shift(1)  <= minus_di.shift(1))
di_x_down = (plus_di  < minus_di) & (plus_di.shift(1)  >= minus_di.shift(1))
atr = ATR(period=UNSTATED)   # draft placeholder
enter_long  = (adx > 25) & di_x_up   & (obv > obv_ma)
enter_short = (adx > 25) & di_x_down & (obv < obv_ma)
sl_long  = signal_close - 2*atr ; tp_long  = entry + 1.5*(entry - sl_long)   # exit on candle CLOSE beyond tp
sl_short = signal_close + 2*atr ; tp_short = entry - 1.5*(sl_short - entry)
```

---

## 7. iPnDUwM56YU — "I Tested Supertrend + MACD + RSI... 153% Profit! (Full Strategy Breakdown)"
- **id**: iPnDUwM56YU — **date**: 2026-03-20 — **URL**: https://youtu.be/iPnDUwM56YU
- **Indicators (exact params, quoted)**:
  - Supertrend: "Supertrend length and Supertrend multiplier" are hyperopt parameters — both values UNSTATED.
  - RSI threshold 50 (baseline; final value UNSTATED): "we'll use a simple interpretation based on the 50-level midpoint … testing values like 50, 55, and 60." RSI period UNSTATED.
  - MACD line vs signal line — periods UNSTATED in this video (no 12/26/9 given here, unlike video #4).
  - Swing lookback for SL: "Swing point lookback. This defines how many candles we look back to identify the most recent swing lows" — value UNSTATED.
  - Max candle-size filter: "Maximum candle size. This helps avoid entering trades when a candle is too large" — value UNSTATED.
  - RR 1.5: "we apply a 1.5 to 1 risk-reward ratio."
- **Entry (long)**: "One, the closing price must be above the Supertrend line … Two, the RSI should be above the 50 level … Three, the MACD line must be above the MACD signal line … Once all three conditions are satisfied, we enter a long position on the next candle."
- **Entry (short)**: "the closing price should be below the Supertrend line … the RSI must be under the 50 mark … the MACD line should be below the signal line … we'll look to enter the short trade on the following candle."
- **Exit**: SL "just below the most recent swing low" (long) / "just above the most recent swing high" (short); TP 1.5R with candle-close confirmation ("If a candle closes above the take profit level, we exit the trade").
- **Timeframe(s)**: UNSTATED.
- **Market/asset**: "tested on DOT perpetual futures over 13 months of out-of-sample data."
- **Test period**: 13 months OOS; dates UNSTATED. **Fees/slippage**: not mentioned. **Leverage**: UNSTATED.
- **Reported results (verbatim)**: "It delivered a 153% cumulative return with a maximum drawdown of 27%. Monthly returns ranged from -15% to +44% and it remained profitable in 9 out of 13 months. It executed an average of 4.5 trades per month … The maximum losing streak was just two months."
- **Code paywalled?**: yes — "Strategy File: https://www.patreon.com/posts/153499229".
- **Red flags**:
  - Lookahead risk in the SL: "most recent swing low" is only knowable after a confirmation lag; if the code anchors the stop at a swing that includes bars after the signal candle (or a fractal confirmed without right-side bars), the backtest benefits from future information. The "swing point lookback" parameter hints at a rolling-min implementation (causal) but the value and semantics are unstated.
  - Supertrend params, RSI period and final threshold, MACD periods, swing lookback, max candle size — all unstated; effectively an unreproducible strategy from the video alone.
  - Single asset (DOT) over one 13-month regime; ~59 trades; no fees; no PF/win rate; no B&H comparison.
- **Fit score**: 2 — the tri-gate (trend/momentum/direction) mirrors cleanly to 1h long+short, but the swing-anchored SL needs a causal redefinition and every tuned parameter is missing.
- **Freqtrade draft hypothesis (pseudo-code, closed bars only)**:
```python
st_dir, st_line = Supertrend(high, low, close, period=UNSTATED, multiplier=UNSTATED)  # hyperopt on our data
rsi  = RSI(close, period=UNSTATED)          # threshold hyperopt 50/55/60
macd_ok_long  = macd_line > macd_signal     # MACD periods UNSTATED
swing_low  = low.rolling(L).min().shift(1)   # CAUSAL proxy for "most recent swing low" (L UNSTATED)
swing_high = high.rolling(L).max().shift(1)
big_candle = (high - low) > X * ATR          # max-candle filter, X UNSTATED
enter_long  = (close > st_line) & (rsi > 50) & macd_ok_long  & ~big_candle
enter_short = (close < st_line) & (rsi < 50) & macd_ok_short & ~big_candle
sl_long  = swing_low  ; tp_long  = entry + 1.5*(entry - sl_long)   # candle-close confirm on TP
sl_short = swing_high ; tp_short = entry - 1.5*(sl_short - entry)
# NOTE: any true "swing point" implementation must lag confirmation; rolling-min proxy above is lookahead-free.
```

---

## 8. BeL0hx2BXDY — "I Tested Donchian channel + EMA + ADX + CHOP 163% Profit! Full Strategy Breakdown"
- **id**: BeL0hx2BXDY — **date**: 2026-03-13 — **URL**: https://youtu.be/BeL0hx2BXDY
- **Indicators (exact params, quoted)**:
  - Donchian channel: "highlights the highest high and lowest low over a set period" — period UNSTATED ("Donchian period" is the hyperopt parameter).
  - ADX threshold 20: "A value below 20 suggests a weak trend or a sideways market. A value above 20 indicates a strong trend." ADX period UNSTATED; "ADX threshold" also hyperopt.
  - Choppiness index threshold 40: "A chop value above 40 indicates a choppy or sideways market … A chop value below 40 suggests that the market is trending." CHOP period UNSTATED; "Chop threshold" also hyperopt.
  - EMA 50: "Price is above the 50-period EMA." (EMA period is a hyperopt parameter with 50 as the stated value.)
  - ATR trailing multiplier 3: "we use ATR multiplied by three." ATR period UNSTATED; "ATR multiplier" also hyperopt.
- **Entry (long)**: "Price crosses above the Donchian Channel upper band … ADX is above 20 … Choppiness index is below 40 … Price is above the 50-period EMA. Once all of these conditions are met, we enter the long trade on the next candle."
- **Entry (short)**: "Price crosses below the Donchian Channel lower band … ADX is above 20 … Choppiness Index is below 40 … Price is below the 50-period EMA … we enter the short trade on the next candle."
- **Exit**: ATR trailing stop only — "we use ATR multiplied by three … When the price hits the trailing stop loss, we exit the trade." No TP, no hard SL stated.
- **Timeframe(s)**: UNSTATED.
- **Market/asset**: "tested on ETH perpetual futures over 13 months of out-of-sample data."
- **Test period**: 13 months OOS; dates UNSTATED. **Fees/slippage**: not mentioned. **Leverage**: UNSTATED.
- **Reported results (verbatim)**: "It delivered a 163% cumulative return with a maximum drawdown of just 6.85%. Monthly returns range from -1% to +25%, and it remained … profitable in 11 out of 13 months … It executed an average of 3.6 trades per month … The maximum losing streak was just one month."
- **Code paywalled?**: yes — "Strategy File: https://www.patreon.com/posts/152928187".
- **Red flags**:
  - Implementation lookahead trap: if the Donchian band is computed including the current bar, "close crosses above the upper band" can never fire — so any working code must use a shifted (previous-N-bars) band; the video never says which, and the band period is hidden anyway.
  - 163% with 6.85% max DD in 13 months is suspiciously smooth; ATR-trailing exits in backtests are sensitive to intrabar fill assumptions (which side of the candle the bot assumes) — easily optimistic.
  - Donchian period, ADX/CHOP/ATR periods all unstated (all hyperopt); single asset (ETH); trailing-only exit means gap/flash-crash risk beyond the trail; no fees.
  - Lookahead otherwise low: all four entry conditions are closed-bar-computable; entry is next candle.
- **Fit score**: 3 — regime-gated (ADX>20, CHOP<40) breakout with EMA-50 directional bias and ATR-3 trail, both directions, maps 1:1 onto our regime-gated 1h perp framework; only window/period values need re-fitting on our data.
- **Freqtrade draft hypothesis (pseudo-code, closed bars only)**:
```python
dch_hi = high.rolling(N).max().shift(1)    # N UNSTATED — hyperopt on our data; shifted = previous bars only
dch_lo = low.rolling(N).min().shift(1)
adx    = ADX(period=UNSTATED)             # threshold 20 per video
chop   = CHOP(period=UNSTATED)            # threshold 40 per video
ema50  = EMA(close, 50)
atr    = ATR(period=UNSTATED)
enter_long  = (close > dch_hi) & (adx > 20) & (chop < 40) & (close > ema50)
enter_short = (close < dch_lo) & (adx > 20) & (chop < 40) & (close < ema50)
# exit: chandelier-style trail from peak/trough using CLOSED bars:
trail_long  = max(hold_peak_close, close) - 3*atr    # exit when close < trail_long
trail_short = min(hold_trough_close, close) + 3*atr  # exit when close > trail_short
# no TP, no hard SL in source — OUR draft adds a hard cap (e.g. -6..-8%) for gap risk, flagged as our addition.
```

---

## 9. qbRtP3m30fU — "I Tested Chaikin Money Flow + EMA … 325% Profit! (Full Strategy Breakdown)"
- **id**: qbRtP3m30fU — **date**: 2026-03-03 — **URL**: https://youtu.be/qbRtP3m30fU
- **Indicators (exact params, quoted)**:
  - CMF window 40 (default 20 rejected): "The default CMF window is 20, but it can often be too sensitive … we increase the window to 40"; "we use a CMF 40".
  - CMF long threshold: "we require the CMF to cross above 0.05 or even 0.07" — ambiguous which is final; hyperopt range "from 0.03 to 0.09". Treat exact final value as UNSTATED (0.05–0.07 discussed).
  - CMF short threshold: "we wait for the CMF to cross below minus 0.05"; same ambiguity.
  - EMA 200 trend filter: "we'll be using the 200-period EMA as a trend filter."
  - ATR multiplier 2: "signal candle close minus two times ATR" — ATR period UNSTATED.
  - RR 2:1: "we apply a classic two to one risk-reward ratio."
- **Entry (long)**: "One … we use a CMF 40 … Two … require the CMF to cross above 0.05 or even 0.07 … Three … We only take trades when the closing price is above the 200 EMA … Once all three conditions are met, we enter the long trade on the next candle."
- **Entry (short)**: "we use a CMF 40 … looking for negative values … we wait for the CMF to cross below minus 0.05 … we check if the price is trading below the 200 EMA … we enter a short trade on the next candle."
- **Exit**: SL = signal close ∓ 2×ATR; TP = 2R with candle-close confirmation ("If a candle closes above the take profit level, we exit the trade and lock in our profits").
- **Timeframe(s)**: UNSTATED.
- **Market/asset**: "tested on STX perpetual futures over 13 months of out-of-sample data."
- **Test period**: 13 months OOS; dates UNSTATED. **Fees/slippage**: not mentioned. **Leverage**: UNSTATED.
- **Reported results (verbatim)**: "It delivered a 325% cumulative return with a maximum drawdown of 26%. Monthly returns ranged from minus 16% to plus 52%, and it remained profitable in 10 out of 13 months. It executed an average of 8.4 trades per month … The maximum losing streak was just 1 month."
- **Code paywalled?**: yes — "This Strategy File: https://www.patreon.com/posts/152117941".
- **Red flags**:
  - Threshold ambiguity ("0.05 or even 0.07") + hyperopt range 0.03–0.09 — the published rule is not pinned down.
  - STX is a smaller-cap perp: liquidity/slippage materially worse than SOL/XRP/SUI, so 325% on STX is weak evidence for our pairs.
  - Largest trade sample of the batch (~109 trades) but on that single small cap; no fees; TF unstated; monthly −16%/+52% swings at unstated leverage.
  - Lookahead: low — CMF uses close/high/low/volume of completed bars; crosses and EMA filter causal; candle-close TP confirmation is fine.
- **Fit score**: 2 — clean, symmetric, closed-bar volume-flow entry with a 200-EMA regime filter that matches our long/short gating; STX-only result and unpinned thresholds mean it must be re-fit and re-validated on our 1h data.
- **Freqtrade draft hypothesis (pseudo-code, closed bars only)**:
```python
cmf40 = CMF(close, high, low, volume, 40)          # window 40 per video
ema200 = EMA(close, 200)
atr = ATR(period=UNSTATED)                         # draft placeholder
cmf_x_up   = (cmf40 > 0.05) & (cmf40.shift(1) <= 0.05)     # threshold hyperopt 0.03–0.09
cmf_x_down = (cmf40 < -0.05) & (cmf40.shift(1) >= -0.05)
enter_long  = cmf_x_up   & (close > ema200)
enter_short = cmf_x_down & (close < ema200)
sl_long  = signal_close - 2*atr ; tp_long  = entry + 2*(entry - sl_long)   # candle-close confirm
sl_short = signal_close + 2*atr ; tp_short = entry - 2*(sl_short - entry)
```

---

## 10. tQfZbC43uJc — "I Tested Supertrend + ATR + ADX… 184% Profit! (Full Strategy Breakdown)"
- **id**: tQfZbC43uJc — **date**: 2026-02-27 — **URL**: https://youtu.be/tQfZbC43uJc
- **Indicators (exact params, quoted)**:
  - Supertrend: length and multiplier both UNSTATED (not even listed as named hyperopt params — the optimization list is literally missing from the transcript: "We'll focus on optimizing the following key parameters. Using Freqtrade's hyperopt feature…").
  - EMA 100 trend filter: "When the price is above the 100 EMA, we consider the market to be in an uptrend and we'll only look for long positions."
  - 4h ATR with dynamic quantile threshold: "Even though we're trading on the 1-hour chart, we'll check ATR from the 4-hour chart"; "we'll use an ATR quantile, like the 40th percentile, as a dynamic threshold." ATR period UNSTATED; quantile lookback window UNSTATED.
  - Dynamic ADX threshold: "When ATR is high, we require a higher ADX to confirm a strong trend. When ATR is low, we allow a lower ADX threshold" — the ATR→ADX mapping is UNSTATED; ADX period UNSTATED.
- **Entry (long)**: "the closing price must be above the supertrend line … the price should also be above the 100 period EMA … the ATR on the higher time frame, in this case, the 4-hour chart, is above the dynamic ATR threshold … the ADX is above the dynamic ADX threshold … we enter a long position on the next candle."
- **Entry (short)**: exact mirror — "closing price must be below the supertrend line … below the 100 period EMA … ATR on the higher time frame is above the dynamic ATR threshold … ADX … above the dynamic ADX threshold."
- **Exit**: Supertrend line as trailing stop only — "If the price closes below the supertrend, we exit the trade and lock in our profits" (short: close above). No TP, no separate hard SL.
- **Timeframe(s)**: 1-hour trading chart with 4-hour informative ATR (the only video that states both).
- **Market/asset**: "tested on ARB perpetual futures using 13 months of out-of-sample data"; second asset: "also performed well on ADA perpetual futures, delivering a 91% cumulative return with a maximum drawdown of only further confirming the robustness" — the drawdown number is missing/garbled in the transcript.
- **Test period**: 13 months OOS; dates UNSTATED. **Fees/slippage**: not mentioned. **Leverage**: UNSTATED.
- **Reported results (verbatim)**: "It delivered a 184% cumulative return with a maximum drawdown of just 15%. Monthly returns ranged from minus 9% to plus 42%. And the strategy remained profitable in eight out of 13 months. It executed an average of 3.1 trades per month … The maximum losing streak was three months, but the losses were relatively mild."
- **Code paywalled?**: yes — "This Strategy File: https://www.patreon.com/posts/151788934".
- **Red flags**:
  - Quantile-threshold lookahead risk: "ATR quantile, like the 40th percentile" over an UNSTATED window — if the percentile is computed over the full backtest (or a window that includes future bars), the volatility gate leaks future information. Must be a trailing rolling window to be causal; the video doesn't say.
  - The dynamic ADX threshold mapping is completely unspecified — the strategy as described is not reproducible.
  - Supertrend params unstated; the hyperopt parameter list is missing from the transcript entirely.
  - Two assets, both L2/smart-contract tokens (ARB, ADA), not our pairs; second result's DD figure garbled.
  - 8-of-13 profitable months is the weakest monthly consistency in the batch; supertrend-only exit = gap risk; no fees.
  - Lookahead otherwise low: closed-bar supertrend/EMA/ADX, 4h informative must be merged on completed 4h candles.
- **Fit score**: 2 — 1h primary + 4h-informative volatility gate is exactly our stack, and both directions are defined; but the dynamic thresholds are under-specified (quantile-window lookahead risk) and results are ARB/ADA-only.
- **Freqtrade draft hypothesis (pseudo-code, closed bars only)**:
```python
# 1h primary, 4h informative merged on COMPLETED 4h bars (freqtrade informative_tf)
st_dir, st_line = Supertrend(high, low, close, period=UNSTATED, multiplier=UNSTATED)  # hyperopt ours
ema100 = EMA(close, 100)
atr4h = informative_4h['atr']                                   # ATR period UNSTATED
atr_gate = atr4h > atr4h.rolling(W).quantile(0.40)               # W UNSTATED — MUST be trailing window (no full-sample quantile)
adx_thr = f(atr4h)                                               # mapping UNSTATED — draft: adx_thr = base + k*atr_z, fit on our data
adx = ADX(period=UNSTATED)
enter_long  = (close > st_line) & (close > ema100) & atr_gate & (adx > adx_thr)
enter_short = (close < st_line) & (close < ema100) & atr_gate & (adx > adx_thr)
exit_long  = (close < st_line)   # supertrend flip = trailing exit, no TP/hard SL in source
exit_short = (close > st_line)
# OUR draft adds a hard cap SL for gap risk — flagged as our addition, not in the video.
```

---

## Cross-cutting observations (all 10 videos)

1. **Channel-level selection bias**: every single video reports a profitable OOS backtest (99%–6200%). Losing strategies don't get videos; treat all numbers as upper bounds of what reimplementation on our data would give.
2. **No fees or slippage settings are stated in ANY of the 10 transcripts.** Video 1 mentions fees only as a rationale for higher timeframes. Freqtrade defaults (0.1%/0.05% taker/maker on Binance futures plus funding) may or may not have been enabled — unverifiable. For our draft tests, always set fees+funding explicitly.
3. **Timeframe UNSTATED in 5 of 8 strategy videos** (#4, #6, #7, #8, #9) — the single most basic reproducibility fact is missing from the free content in each case; all of those sell the answer via Patreon.
4. **ATR period is UNSTATED in every video that uses ATR** (#4, #6, #7, #8, #9, #10) — only multipliers are given (2, 2.5, 3).
5. **Compounding**: all multi-year % results (#1, #2) are Freqtrade compounded equity curves with multiple concurrent positions (video 1: "Max open trades: eight positions"), not per-trade additive returns; monthly-return stats in #4, #6–#10 likewise compound. OOS windows are short (1y or 13 months) with tiny trade counts (≈36–109).
6. **Lookahead inventory**: #7 ("most recent swing low" stop) and #10 (quantile window unstated) carry real lookahead risk; #8's Donchian band and #2's 20-candle high are only causal if the level excludes the current bar (shift(1)); #1, #4, #6, #9 are cleanly causal on closed bars. None use anchored VWAP or SMC structure, so no future-anchoring of that kind.
7. **Direction coverage vs our setup**: only #6 (SOL perp) tests an asset we trade. Long-only systems (#1, #2) would have bled in our short-favorable last-30-day regime; #6–#10 at least define both directions.
8. **Best candidates to draft-test first** (by fit): #8 Donchian+ADX/CHOP (regime gate is our house style), #6 ADX+OBV (SOL-native), then #10 (1h/4h stack, after pinning a causal quantile window) and #2 (short-mirrored TS Momentum on 1h).

## What could not be established (and why)

- Exact final hyperopt values for every tuned parameter behind the 8 paywalled files (cross windows, ATR periods, supertrend length/multiplier, Donchian/CHOP/ADX periods, CMF threshold, quantile window, ATR→ADX mapping) — only the values quoted in the narration are recorded above; everything else is marked UNSTATED rather than defaulted.
- The 8 pairs (#2) and 80 perps (#4) universes — never named.
- Backtest dates for the "13 months OOS"/"1 year OOS" windows (#4, #6–#10) — never given.
- Whether fees/slippage/funding were enabled in any backtest — never stated in any transcript.
- Whether the claimed walk-forward in #4, #6, #7, #8, #9, #10 was a real rolling re-optimization or a single train/test split — only #2 states its split dates explicitly.
- ADA's max drawdown in #10 — the number is literally absent from the transcript.
- The KAMA internal constants (ER/fast/slow) in #4 — periods 8/13/21 given, constants not.
