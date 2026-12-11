SIMULATION ONLY

# YT3 — Trading-strategy rules extracted from 10 YouTube transcripts (QuantTactics channel)

Source files: `work/YT/transcripts/{Pss9Eg4T_wY, LEsLllJUv6o, kh36Nv59H4Y, M1036x1Hobg, GpR1VOTEdHE, lxlti_EDD28, x34p8VNitkY, Ca_b0IHWoHc, iCepWPa3it4, YN25SqCFspc}.txt` — each read in full (Python `read_text()`). Transcripts are auto-captions: no punctuation, ASR garbles ("F trade"/"Freck Trade" = Freqtrade, "VWOP"/"VBUAP" = VWAP, "MASD"/"MAD" = MACD, "takerit" = take-profit, "AVAC" ≈ AVAX, "so perpetual" ≈ SOL, "30inut" = 30-minute, "Ballinger" = Bollinger, "sodt" = SOL, "sharp ratio" = Sharpe).
Convention: **UNSTATED** = the parameter/figure is never said in the transcript. Defaults are never invented; unstated parameters go into our own hyperopt space.
Cross-file check (command: Python keyword scan over the 10 files): the words *fee, slip(page), leverage, liquidat(ion), funding, margin* score **0 hits in all 10 transcripts** (only `patreon`, `hyperopt`, `walk forward` hit). So fees/slippage/funding/leverage are UNSTATED for every video below unless explicitly noted.
All backtests below were run by the video author (claimed in Freqtrade); none of the numbers are independently verifiable — strategy code is paywalled on Patreon in 9 of 10 cases.

---

## V1 — Pss9Eg4T_wY — "I Tested 5-8-13 EMA + PSAR… 96% Profit! (Full Strategy Breakdown)"
- **Date:** 2026-02-24 · **URL:** https://youtu.be/Pss9Eg4T_wY

**Indicators (params as stated):**
| Indicator | Parameter | Value | Transcript evidence |
|---|---|---|---|
| EMA ×3 | periods | 5, 8, 13 | "the 5, 8, and 13 EMA, exponential moving averages" |
| EMA stack variant | tested alternatives | 3-5-8 and 5-8-13 "and more" | "testing various Fibonacci values for the EMAs like the 358 EMAs, 5813 EMAs, and more" |
| Parabolic SAR | step / maximum | **UNSTATED** | PSAR described ("close prices above the parabolic SAR") but no step/max ever given |
| Higher-TF confirmation | timeframe | 4h | "the 4hour time frame" (see entry rules) |
| Swing lookback | candles | 5 (hyperopted) | "Swing point, look back… how many candles to look back when determining swing highs and lows" |
| SL buffer | range | 0.1%–0.8% | "adjusted by a percentage range from 0.1% to 0.8%" |
| Risk:reward | TP multiple | 3:1 | "we use a 3:1 riskreward ratio, meaning our target is three times the stop-loss distance" |
| EMA-cross validity window | bars | **UNSTATED** (hyperopt) | "EMA cross rolling window. This tests how far back the EMA crossover remains valid" |

**Entry long (all must hold on the closed signal bar; enter next candle):** (1) 5EMA crosses above 13EMA; (2) 8EMA crosses above 13EMA; (3) 5EMA > 8EMA > 13EMA; (4) 4h timeframe also has 5EMA > 8EMA > 13EMA; (5) close above Parabolic SAR. — *"One, five, EMA crosses above the 13 EMA… Two, 8 EMA crosses above the 13 EMA… 3 5 EMA greater than 8 EMA greater than 13 EMA… If the 5 EMA greater than 8 EMA greater than 13 EMA condition is also met on the 4hour time frame… Five, close prices above the parabolic SAR. Once all conditions are met, we enter the long trade on the next candle."*

**Entry short (exact mirror):** 5EMA crosses below 13EMA; 8EMA crosses below 13EMA; 5 < 8 < 13; same stack bearish on 4h; close below PSAR. Enter next candle.

**Exit:** SL = just below lowest swing low of last 5 candles (longs) / just above highest swing high of last 5 (shorts), shifted by buffer 0.1–0.8%; TP = 3× SL distance. *"we identify the lowest swing low from the last five candles and set the stop loss just a little below this level… we locate the highest swing high from the last five candles and place the stop-loss just slightly above this level."* No indicator exit, no trailing mentioned.

**Timeframe:** primary **UNSTATED** (4h confirmation is stated; the traded TF is never said). **Market:** "AVAC perpetual futures" [ASR — almost certainly AVAX]. **Test period:** "13 months of outof sample data"; walk-forward with hyperopt "with the goal of maximizing the sharp ratio" [sic — Sharpe]. **Fees/slippage:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim):** *"It delivered a 96% cumulative return with a maximum draw down of just 18%. Monthly returns ranged from minus5% to plus 30%. And it remained profitable in 9 out of 13 months… It executed an average of 7.2 trades per month… The maximum losing streak was just one month."* (No PF, win rate, or trade count given; ≈7.2×13 ≈ 94 trades implied.)

**Code paywalled:** yes — "This Strategy File: https://www.patreon.com/posts/151533990".

**Red flags:** (a) "swing low" wording is ambiguous — as narrated it is a rolling min over the last 5 closed candles (causal), but if implemented as a pivot/swing label it needs future bars → lookahead risk, must be coded as rolling min; (b) primary TF and PSAR params unstated → 2 free knobs left to the buyer; (c) single asset, single regime; (d) compounding method unstated (96% "cumulative"); (e) no fees/slippage/leverage stated; (f) walk-forward claimed but unverifiable.

**Fit score: 2/3** — dual-sided, fully causal if swing SL is coded as rolling min, and the 4h informative gate matches our setup; but primary TF and both PSAR params are UNSTATED, so it is not drop-in.

**Draft Freqtrade hypothesis (closed bars only):**
```python
# 1h primary on SOL/XRP/SUI perps; 4h informative (shifted: only CLOSED 4h candles)
inf = resample_4h();  inf['e5'],inf['e8'],inf['e13'] = EMA(inf.c,5),EMA(inf.c,8),EMA(inf.c,13)
inf[['e5','e8','e13']] = inf[['e5','e8','e13']].shift(1)      # no 4h lookahead
df['e5'],df['e8'],df['e13'] = EMA(df.close,5), EMA(df.close,8), EMA(df.close,13)
df['psar']   = SAR(df.high, df.low, accel=HYPER, max=HYPER)   # UNSTATED -> hyperopt space
df['sw_low'] = df.low.rolling(5).min();  df['sw_high'] = df.high.rolling(5).max()
n = HYPER      # EMA-cross validity window, UNSTATED -> hyperopt
x_up51 = (df.e5>df.e13) & (df.e5.shift()<=df.e13.shift());  x_up81 = (df.e8>df.e13) & (df.e8.shift()<=df.e13.shift())
recent_up = (x_up51.rolling(n).max()>0) & (x_up81.rolling(n).max()>0)     # "cross remains valid"
long  = (df.e5>df.e8) & (df.e8>df.e13) & recent_up & (inf.e5>inf.e8) & (inf.e8>inf.e13) & (df.close>df.psar)
short = (df.e5<df.e8) & (df.e8<df.e13) & recent_dn & (inf.e5<inf.e8) & (inf.e8<inf.e13) & (df.close<df.psar)
# entry next bar open; SL/TP fixed at entry:
sl_l = df.sw_low * (1 - buf);   tp_l = entry + 3.0*(entry - sl_l)      # buf hyperopt 0.001..0.008
sl_s = df.sw_high * (1 + buf);   tp_s = entry - 3.0*(sl_s - entry)
```

---

## V2 — LEsLllJUv6o — "I Tested MACD + RSI + Stochastic… 121% Profit?! (Full Strategy Breakdown)"
- **Date:** 2026-02-20 · **URL:** https://youtu.be/LEsLllJUv6o

**Indicators (params as stated):**
| Indicator | Parameter | Value | Transcript evidence |
|---|---|---|---|
| MACD | fast/slow/signal | 12, 26, 9 | "subtracting the 26 period exponential moving average EMA from the 12 period EMA… a signal line which is the 9 period EMA of the MASD" |
| RSI | period | **UNSTATED** | only "RSI… focusing on the 50 level" |
| RSI | trigger | cross above/below 50 | "When RSI crosses above 50… RSI… must cross below 50" |
| Stochastic | %K/%D periods | **UNSTATED** | never given |
| Stochastic | OB/OS thresholds | 80 / 20 (hyperopted) | "above 80, this is considered overbought… drops below 20… oversold" |
| Stochastic (long cap) | don't-overbought level | 70 | "it shouldn't climb too high into the overbought zone above 70" |
| Signal validity windows | bars for stoch/RSI/MACD | **UNSTATED** (hyperopt) | "Stochastic rolling window… If a valid signal condition happened within a defined range of previous candles, it's considered actionable" |
| ATR | period & multiplier | **UNSTATED** (hyperopt) | "ATR multiplier and risk ratio… used to set effective stop-loss and take profit levels" |
| Risk:reward | TP multiple | 2:1 | "aim for a takerit with a solid riskto-reward ratio of two… a 2:1 risk-to-reward ratio" |

**Entry long:** stoch dropped below 20 then climbed back above 20 (and not above 70), RSI crossed above 50, MACD line crossed above signal line — the three need not be same-bar thanks to the rolling window. *"First, we're looking for the stochastic oscillator to drop into the oversold zone below 20 and then climb back above 20… it shouldn't climb too high into the overbought zone above 70. Next… RSI… needs to cross above 50… Finally… a bullish crossover where the MACD line… crosses above the signal line. Once all three of these conditions are in place, we take a long position on that candlestick."*

**Entry short (mirror):** stoch rose above 80 then fell back below 80 (not below 20), RSI crossed below 50, MACD line crossed below signal line — *"we take a short position on the following candlestick."* (Note the inconsistency: longs "on that candlestick", shorts "on the following candlestick"; we code both as next-bar-open on our closed-bar rule.)

**Exit:** SL "using the ATR indicator" (multiplier UNSTATED, hyperopted); TP at 2:1 RR. No indicator exit or trailing mentioned.

**Timeframe:** **UNSTATED** (never stated — no TF mentioned anywhere). **Market:** "so perpetual futures" [ASR ≈ SOL] and "Ton perpetual futures" [TON]. **Test period:** "13 months of outof sample data", walk-forward + hyperopt. **Fees/slippage:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim):** *"It delivered a 121% cumulative return with a maximum draw down of just 15%. Monthly returns ranged from minus15% to plus 29%. And it remained profitable in 9 out of 13 months… It executed an average of 4.6 six trades per month… The maximum losing streak was just one month. On Ton perpetual futures, the strategy showed 85% cumulative returns against a 23% maximum draw down."* (≈4.6×13 ≈ 60 trades; no PF/win rate/trade count given.)

**Code paywalled:** yes — "This Strategy File: https://www.patreon.com/posts/151225446".

**Red flags:** (a) timeframe completely unstated — cannot reproduce as described; (b) three indicator param sets unstated (RSI period, stoch periods, ATR period); (c) the rolling-window "signals align within N bars" device is a curve-fit surface that quietly converts a strict 3-confirmation entry into "three loose events near each other"; (d) single asset (+1 secondary), one regime; (e) no fees/slippage/leverage; (f) small trade count.

**Fit score: 2/3** — dual-sided and causal, and the primary test asset is SOL (one of our pairs); but TF plus three core param sets UNSTATED makes it a hyperopt project, not a drop-in.

**Draft Freqtrade hypothesis (closed bars only):**
```python
# 1h primary on SOL/XRP/SUI perps (video TF UNSTATED -> we fix 1h per desk standard)
macd, macdsig, _ = MACD(close, 12, 26, 9)          # only fully-stated params in this video
rsi  = RSI(close, HYPER)                            # period UNSTATED -> hyperopt
k, d  = STOCH(high, low, close, HYPER, HYPER)       # periods UNSTATED -> hyperopt
atr  = ATR(HYPER)
w_s = w_r = w_m = HYPER                             # rolling windows, UNSTATED -> hyperopt
stoch_recover_up = (k.shift()>20) & rolling_any((k<20), w_s) & (k<70)   # "back above 20, not above 70"
rsi_up   = rolling_any((rsi>50)&(rsi.shift()<=50), w_r)                 # "crossed above 50 within window"
macd_up  = rolling_any((macd>macdsig)&(macd.shift()<=macdsig.shift()), w_m)
long  = stoch_recover_up & rsi_up & macd_up
short = mirror(stoch <80-recover, rsi_dn, macd_dn)  # stoch fell back below 80, not below 20
sl_long = close - HYPER_atrmult * atr;  tp_long = entry + 2.0*(entry - sl_long)   # 2:1 RR
```

---

## V3 — kh36Nv59H4Y — "Master VWAP & MACD Strategy – 191% Profit Backtest!"
- **Date:** 2026-02-12 · **URL:** https://youtu.be/kh36Nv59H4Y

**Indicators (params as stated):**
| Indicator | Parameter | Value | Transcript evidence |
|---|---|---|---|
| VWAP | type | rolling, NOT session/anchored | "We're not using session VWOP. We're using rolling VWOP with a minimum window of 200 bars" |
| VWAP | window | 200 bars minimum | same quote |
| MACD | fast/slow/signal | **UNSTATED** in this video | MACD described with no numbers ("When the MACD line crosses over the signal line, that's a bullish signal") |
| ATR | period | **UNSTATED** | — |
| ATR | SL multiple | 2.5 | "Stop loss is set 2.5 times the ATR below the low of the signal candle" |
| Risk:reward | TP multiple | 3:1 | "Take profit is at a 3:1 reward to risk ratio" |

**Entry long:** price closes above rolling VWAP **and** MACD line crosses above signal line (same bar; enter next candle). *"We enter a long trade when one price closes above VWAP. Two, MAXD line crosses over the signal line… When both conditions line up, we enter on the next candle."*
**Entry short:** "Shorts are simply the inverse. Price closes below VWAP. MAXDline crosses below the signal line."

**Exit:** SL = 2.5×ATR below the low of the signal candle (long) / above the high of the signal candle (short, by symmetry); TP = 3× risk. No trailing/indicator exit.

**Timeframe:** **1h, explicitly stated** — *"This strategy runs on the 1 hour time frame and uses only two indicators."* **Market:** "DOT perpetual futures". **Test period:** "13 months of outof sample data"; methodology: *"several months of insample data to run hyperopt followed by one month of outof sample data for validation. Then we roll the window forward… 12 consecutive months of outof sample performance."* **Fees/slippage:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim):** *"The performance is consistent showing a 191% cumulative return against a 17% maximum draw down. On average, monthly returns range between minus4% and plus 35%. The strategy remained profitable in 9 out of 13 months."* (No PF/win rate/trade count/fees; no buy&hold comparison.)

**Code paywalled:** yes — "This Strategy File: https://www.patreon.com/posts/150546277".

**Red flags:** (a) rolling VWAP is causal — explicitly NOT session-anchored, so no VWAP lookahead issue (this matters for our desk's known trap list); (b) MACD and ATR periods unstated; (c) "both conditions line up" is ambiguous (state + event on same bar vs a validity window — Patreon version may differ); (d) single asset (DOT perp), single regime; (e) no fees/slippage/leverage; (f) 191%/13mo with 17% DD is plausible only in a strong trend regime — regime luck suspect.

**Fit score: 3/3** — explicit 1h TF, dual-sided, fully causal rules, complete SL/TP spec; maps directly onto our SOL/XRP/SUI 1h perp setup (only MACD/ATR periods need our own hyperopt).

**Draft Freqtrade hypothesis (closed bars only):**
```python
# 1h on SOL/XRP/SUI perps; long & short; isolated margin 1-3x
tp_ = (df.high + df.low + df.close)/3
df['vwap'] = (tp_*df.volume).rolling(200).sum() / df.volume.rolling(200).sum()  # rolling, causal
df['macd'], df['macdsig'], _ = MACD(df.close)        # params UNSTATED -> hyperopt space
df['atr'] = ATR(df, HYPER)
x_up  = (df.close > df.vwap) & (df.close.shift() <= df.vwap.shift())   # close crosses above VWAP
m_up  = (df.macd > df.macdsig) & (df.macd.shift() <= df.macdsig.shift())
long  = x_up & m_up                                   # both on the same closed bar; enter next open
short = (x_dn & m_dn)                                 # exact inverse
sl_long = df.low - 2.5*df.atr        # "2.5 ATR below the low of the signal candle"
tp_long = entry + 3.0*(entry - sl_long)
# note: no regime gate in the video -> we add desk-standard gate (e.g. ADX or chop) before testing
```

---

## V4 — M1036x1Hobg — "DCA Martingale Trading Bot Explained (Risk Controls + Out-of-Sample Backtest)"
- **Date:** 2026-01-31 · **URL:** https://youtu.be/M1036x1Hobg
- **⚠ MARTINGALE — flagged per desk mandate (see below).**

**Indicators:** none stated — **entry trigger UNSTATED** (*"We open a base position"* — no signal condition ever given).

**Rules (parameters as stated):** base order opens the position; if price moves against it, predefined **safety orders** are added at adverse excursions to improve average entry; the cycle exits automatically at a take-profit computed on the updated average entry. Parameters enumerated: *"Base order size, the initial position size when a trade opens. Price deviation, initial safety order trigger… Safety order count, the maximum number of safety orders allowed. This is a primary risk control parameter. Safety order volume scale… This strategy uses controlled scaling such as 1.2 times to 2 times based on historical performance. Safety order step scale… At one, spacing remains fixed in percentage terms. Take profit, defines the profit target per trading cycle based on the updated average entry price. Reinvesting. When enabled, profits are reinvested into future trades."*
- Base order size: **UNSTATED** (hyperopted). Price deviation (first SO trigger): **UNSTATED**. Safety order count: **UNSTATED** (capped). Volume scale: **1.2×–2×** (range stated, final value unstated). Step scale: **UNSTATED** (1 = fixed spacing). Take-profit %: **UNSTATED**. Reinvesting: toggle, default **UNSTATED**.

**Entry long:** UNSTATED trigger, long-only averaging down. **Entry short:** none — no shorting in this design. **Exit:** TP-only on average entry; **no stop-loss mentioned anywhere**.

**Timeframe:** **UNSTATED**. **Market:** "Large market cap trading pairs… Each pair is optimized independently" — ETH, XRP, LTC perps/spot (venue unstated). **Test period:** "one full year of out-of-sample data only. No in-sample data at all" per pair; optimization on "multiple years". **Fees/slippage:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim):** *"We'll start with ETH… Out-of-sample return, 86% over the same period, buy and hold is actually down 11%. XRP. Out-of-sample return, 124%. Buy and hold, minus 12%. LTC. Out-of-sample return, 90%. Buy and hold, minus 26%."* (No DD, PF, win rate, trade count stated — notably, no drawdown figure in a DCA video.)

**Code paywalled:** yes — "The full research notes, parameter settings, and implementation details are documented on my Patreon."

**Red flags / MARTINGALE RISK (explicit):** position size grows geometrically (volume scale 1.2–2×) as price falls; the safety-order count caps the ladder, but worst case exposure = base × Σscale^k, which is many times the base risk. A single sustained trend against the ladder produces deep, long drawdowns that our fixed-fraction risk model forbids; there is **no stop-loss** — the only exit is a rebound to TP, so the "risk control" is a maximum-ladder-depth assumption, not a loss limit. Compounding via "reinvesting" further grows tail exposure. The 86–124% OOS returns vs negative buy&hold mean the whole edge can be "the market eventually bounced after falling" in that year.

**Fit score: 1/3** — rules extractable but long-only, TP-only, entry trigger and TF unstated; martingale sizing is incompatible with our fixed-fraction, regime-gated, dual-direction perp desk.

**Draft Freqtrade hypothesis (closed bars only; hard exposure cap added by us):**
```python
# NOT recommended as-is; if simulated at all, under these desk-mandated caps:
position_adjustment_enable = True
enter_long when UNSTATED-trigger        # must be supplied by us (e.g. rsi14 < 30) — video gives none
max_safety_orders = HARD_CAP (e.g. 3)   # video: "primary risk control parameter" but count UNSTATED
vol_scale in [1.2, 2.0]; step_scale HYPER; tp_pct HYPER  # video ranges
adjust_trade_position: if trade.is_open and price_dev since last fill >= dev_threshold:
    add stake * vol_scale**k, k = fills so far
RISK RULE (ours, non-negotiable): total position (base + all SOs) <= 1-3x base stake
    => martingale truncated; if ladder exhausted and adverse move continues, force-close at
       fixed-fraction SL of wallet (video has NO such stop - its absence is the main defect)
```

---

## V5 — GpR1VOTEdHE — "Why This Supertrend Strategy Works When Others Fail"
- **Date:** 2026-01-18 · **URL:** https://youtu.be/GpR1VOTEdHE

**Indicators (params as stated):**
| Indicator | Parameter | Value | Transcript evidence |
|---|---|---|---|
| Supertrend | length | 11 | "we set the super trend indicator with a length of 11 and an ATR multiplier of four" |
| Supertrend | ATR multiplier | 4 | same quote |
| Momentum (TV-style) | period | **UNSTATED** | "Momentum above zero implies buying pressure. Momentum below zero implies selling pressure" — no period given |
| Chop (Choppiness Index) | period | **UNSTATED** | "chop is below 50" — period never given |
| Chop | threshold | 50 | "we only trade when chop is below 50, meaning the market is trending" |
| ATR | period | **UNSTATED** | — |
| ATR | SL multiple | 2.5 | "Stop-loss [snorts] at 2.5 time ATR" |
| Risk:reward | TP multiple | 2.5:1 | "Take profit at a 2.5:1 reward to risk ratio" |

**Entry long:** close crosses/moves above the Supertrend line **and** momentum > 0 **and** chop < 50; open next candle. *"we wait for the closing price to move above the super trend line… check the momentum indicator and make sure it is above zero… the chop indicator and confirm that it is below 50… Once all three conditions are met, we open a long position on the next candle."*
**Entry short:** exact inverse — *"Price below super trend implies we only look for shorts"*; close below Supertrend, momentum < 0, chop < 50.

**Exit:** SL at 2.5×ATR; TP at 2.5:1 RR, taken on candle close beyond target — *"once any candle closes above our target level, we immediately exit the trade and lock in the profits."* No trailing/indicator exit mentioned.

**Timeframe:** **1h, explicit** — *"using a 1-hour time frame over the past year"*. **Market:** "near perpetual futures" [NEAR]. **Test period:** past year; *"optimized using 8 months of insample data and then validated on four months of outof sample data."* **Fees/slippage:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim):** *"After optimization, the strategy delivered a total return of 287%. While a simple buy and hold approach during the same period resulted in a loss of 69%. The maximum draw down was 18%… I've also tested this strategy on other crypto pairs and you can see the results here."* (No PF/win rate/trade count; the extra-pair results are shown but not narrated.)

**Code paywalled:** yes — "This Strategy File: https://www.patreon.com/posts/148503596".

**Red flags:** (a) momentum & chop periods unstated (2 free knobs); (b) single asset, and 287% vs B&H −69% screams a strongly trending-down year — the edge may be "the market trended and we had shorts on"; no direction-matched baseline given; (c) no fees/slippage/leverage; (d) "tested on other pairs" shown but not quantified in transcript.

**Fit score: 3/3** — explicit 1h, dual-sided, fully causal, and the chop<50 filter is exactly the kind of regime gate our desk runs; Supertrend 11/4 stated; only momentum/chop/ATR periods need our hyperopt.

**Draft Freqtrade hypothesis (closed bars only):**
```python
# 1h on SOL/XRP/SUI perps; 4h optional regime backup; isolated margin, 1-3x
st_dir, st_line = supertrend(df, period=11, mult=4)          # stated
df['mom']  = df.close - df.close.shift(HYPER)                 # TV Momentum; period UNSTATED -> hyperopt
df['chop'] = 100*log10(TR.rolling(HYPER).sum() /
                (high.rolling(HYPER).max() - low.rolling(HYPER).min())) / log10(HYPER)  # period UNSTATED
long  = (df.close > st_line) & (df.close.shift() <= st_line.shift()) & (df.mom > 0) & (df.chop < 50)
short = (df.close < st_line) & (df.close.shift() >= st_line.shift()) & (df.mom < 0) & (df.chop < 50)
sl_l = entry - 2.5*atr;  tp_l = entry + 2.5*(entry - sl_l)   # 2.5:1 RR, per video
exit when bar CLOSES beyond tp (video rule), or SL hit
```

---

## V6 — lxlti_EDD28 — "The Most Powerful Freqtrade DCA Bot Strategy"
- **Date:** 2026-01-05 · **URL:** https://youtu.be/lxlti_EDD28
- **⚠ MARTINGALE — flagged per desk mandate.**

**Indicators (params as stated):** RSI — period **UNSTATED** (hyperopted: "RSI period… the look back window used to calculate the RSI"); threshold 30 given as the worked example (*"When the RSI drops below 30, the bot opens an initial position"*), final value hyperopted ("RSI threshold… the RSI value used to trigger trade entries"); trigger type also hyperopted ("RSI condition… Whether RSI is below a threshold, crossing below it, or crossing above it").

**Rules (worked example, verbatim):** *"the bot opens an initial position with 100 USDT, the take-profit is set to 5%. Meaning the trade will close when the price moves 5% above the average entry price. Now, if the price keeps going down, let's say it drops another 2%. The bot adds 200 USDT… If the price drops even further, for example another 4%. The bot adds 400 USDT."* — i.e. base 100 USDT; SO1 +200 at −2%; SO2 +400 at a further −4% (ambiguous: cumulative-from-entry vs incremental-from-last-fill; flag). Volume doubles per level in the narration (martingale ×2). TP fixed % above average entry (worked value 5%). Hyperopt space: base order size, safety order ratio, price deviation initial, max safety orders, safety order volume scale, safety order step scale, TP target %, RSI condition/period/threshold.

**Entry long:** RSI < threshold (worked: 30). **Entry short:** none — long-only. **Exit:** TP-only at fixed % above average entry; **no stop-loss mentioned**.

**Timeframe:** **30-minute, explicit** — *"we'll be running this strategy on the 30inut time frame"*. **Market:** "large market cap cryptocurrencies… Each trading pair was optimized separately" — SOL/USDT, LTC/USDT, DOGE/USDT (spot implied; venue unstated). **Test period:** *"In sample data, 3 years… out of sample data one year"*; per-pair results on one year OOS only. **Fees/slippage:** not mentioned. **Leverage:** UNSTATED (spot-style).

**Reported results (verbatim):** *"sodt [SOL]… The strategy shows a 53% profit… buy and hold is actually down 34%… LTC/USDT. Over one year of out of sample data, the strategy makes 50%. While buy and hold is down 25%… Doge USDT. Here the strategy returns 54%. compared to minus 62% for buy and hold."* (No PF, no trade count, no drawdown figure stated.)

**Code paywalled:** yes — "This Strategy File: https://www.patreon.com/posts/147464104".

**Red flags / MARTINGALE RISK (explicit):** doubling safety-order sizes (100→200→400…) is textbook martingale; with TP-only exit and no SL, the win rate is structurally ~100% by construction and says nothing about edge; the risk is a long un-bounced drawdown where exposure doubles each step — unbounded relative to our fixed-fraction sizing. Also: 30m TF (not our 1h), long-only, "smooth equity curve" narrative without a DD figure, results vs buy&hold only (falling-market DCA profiting from bounces in a down year), no fees.

**Fit score: 1/3** — martingale, TP-only, long-only, 30m; the SOL 53%-vs-−34% result is the only desk-relevant datum, and it is methodology-incompatible as a direct port.

**Draft Freqtrade hypothesis (closed bars only; only under our caps):**
```python
# If simulated at all: 1h resample of the idea, fixed-fraction capped.
rsi = RSI(close, HYPER_period)                     # period UNSTATED -> hyperopt
enter_long when rsi < HYPER_thresh                 # worked example: 30
position_adjustment_enable = True
max_safety_orders = HARD_CAP (video: hyperopt, unbounded narrated)   # desk cap <=2
vol_scale HYPER (video narration doubles = martingale -> cap at 1.0-1.2 for us)
tp_pct HYPER (worked 5%);  tp_price = avg_entry*(1+tp_pct)          # exits whole cycle
DESK RISK RULE: no SL in video -> we MUST add fixed-fraction SL; total ladder <= 3x base
```

---

## V7 — x34p8VNitkY — "ALMA + MACD Strategy: Why This Works Better (Real Backtest Results)"
- **Date:** 2025-12-27 · **URL:** https://youtu.be/x34p8VNitkY

**Indicators (params as stated):**
| Indicator | Parameter | Value | Transcript evidence |
|---|---|---|---|
| ALMA | length / sigma / offset | all **UNSTATED** | "tune the ALMA using three key settings: length, offset, and sigma" — no values given; all three are hyperopt knobs |
| MACD | fast/slow/signal | **UNSTATED** | "we look for the MACD line to cross above the signal line" — no numbers in this transcript |
| ATR | period | **UNSTATED** | — |
| ATR | SL multiple | 3 | "we'll set the stop loss at three times the ATR" |
| Risk:reward | TP multiple | 2.5:1 | "set our takerit at 2.5 times our risk. This gives us a solid riskto-reward ratio" |

**Entry long:** candle **closes above the ALMA line** AND MACD line crosses above signal line; enter on confirmation. *"Step one, look at the ALMA and wait for the candle to close above the line… Step two… see the MACD line cross above the signal line. Once both of these conditions are met… that's when you take a buy position."*
**Entry short:** **NOT described** — only the buy side is narrated (title/description also only claim buy signals).

**Exit:** SL 3×ATR; TP 2.5× risk. No trailing/indicator exit mentioned.

**Timeframe:** **1h, explicit** — *"I'm running this back test on BCH futures using the 1 hour time frame."* **Market:** BCH futures. **Test period:** *"an 8-month optimization period… then a 4mon out of sample test"* (plus a full-year aggregate). **Fees/slippage:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim):** *"The strategy achieved a total return of 155%. clearly beating the market which returned about 52% over the same period. At the same time, the maximum draw down was only 13%… Even during the 4-month out of sample test, it continued to perform strongly, gaining around 50% and moving steadily higher."* (No PF/win rate/trade count.)

**Code paywalled:** yes — "This Strategy File: https://www.patreon.com/posts/146764520".

**Red flags:** (a) ALMA has 3 free params + MACD 3 more, all left to hyperopt — large curve-fit surface, and the "best" values are exactly what's paywalled; (b) long-only presentation; (c) single asset (BCH) in a period where "the market returned about 52%" — i.e. a bull window where long-only trend-following is flattered; buy&hold comparison is the only benchmark; (d) no fees/slippage/leverage; (e) 13% DD claim with 155% return lacks trade-level support.

**Fit score: 2/3** — explicit 1h, causal close-cross logic, ATR exits fully specified; but long-only as presented and every entry-indicator parameter is UNSTATED.

**Draft Freqtrade hypothesis (closed bars only):**
```python
# 1h on SOL/XRP/SUI perps; short side added by us (mirror), video gives longs only
alma = alma(close, window=HYPER, sigma=HYPER, offset=HYPER)     # all UNSTATED -> hyperopt
macd, macdsig, _ = MACD(close, HYPER, HYPER, HYPER)             # UNSTATED -> hyperopt
long  = (df.close > alma) & (df.close.shift() <= alma.shift()) & (macd > macdsig) & (macd.shift() <= macdsig.shift())
short = mirror(long)                                            # OUR extension, not in video
sl_l = entry - 3.0*atr;  tp_l = entry + 2.5*(entry - sl_l)      # 3xATR SL, 2.5:1 RR (stated)
```

---

## V8 — Ca_b0IHWoHc — "DCA + Martingale Crypto Bot Strategy (Full Tutorial)"
- **Date:** 2025-12-14 · **URL:** https://youtu.be/Ca_b0IHWoHc
- **⚠ MARTINGALE — flagged per desk mandate; this video has the most explicit arithmetic of the three DCA videos.**

**Indicators:** Bollinger Bands for entry — *"a Ballinger band entry activated when price rebounds from the lower band"* — BB period/std **UNSTATED**.

**Rules (all numbers stated in the worked example):** base order 50 USDT; first safety order 75 USDT; max 5 safety orders; initial price deviation 3%; volume scale 2.0; step scale 2.0; TP % above average entry (candidates 1%, 1.5%, 2% — "let the data decide" via hyperopt; final value UNSTATED). Ladder arithmetic, verbatim: *"If price drops 3%, the first safety order activates at 75 USDT… the second safety order triggers not at another 3%. But at 6% total deviation… the second safety order doubles in size from 75 USDT to 150 USDT… the next level triggers at 12% and the volume scale doubles the order to 300 USDT. The fourth safety order arrives at 24%. with a size of 600 USDT and the deepest level triggers at 48%. requiring a final purchase of 1,200 USDT… this configuration can tolerate a maximum 48% draw down… total capital required for one complete trade cycle is roughly 2,400 USDT."* Entry long-only (spot averaging down); **no stop-loss** — TP-only exit.

**Timeframe:** **UNSTATED**. **Market:** "Doge Spot using Binance" (spot, not perp). **Test period:** hyperopt over *"3 years of historical data"*, then *"a one-year out of sample back test"*. **Fees/slippage:** not mentioned. **Leverage:** none (spot).

**Reported results (verbatim):** *"The result shows a 45.9% total profit with a 100% win rate while the market dropped 56.7% during the same period."* (Trade count, PF, DD not given.)

**Code paywalled:** yes — "This Strategy File: https://www.patreon.com/posts/145813091".

**Red flags / MARTINGALE RISK (explicit):** volume scale 2.0 with step scale 2.0 means position size doubles at each 2×-widening price level — total cycle capital 2,400 USDT on a 50 USDT base (48:1 leverage on the base in effect), tolerating a 48% adverse move. The "100% win rate" is a structural artifact of having no stop-loss (every cycle ends at TP or is still open); it is not evidence of edge. DOGE fell 56.7% in the window — one more leg down than 48% and a ladder wipes ~all cycle capital. This is the exact unbounded-exposure profile our fixed-fraction rule exists to prevent. Spot long-only, TF unstated, fees unstated.

**Fit score: 1/3** — best-documented martingale arithmetic of the set (useful as a stress-test fixture), but spot long-only martingale with no SL is incompatible with our perp desk risk model.

**Draft Freqtrade hypothesis (closed bars only; fixture use only):**
```python
# Use as a RISK STRESS-TEST fixture, not a candidate: replay on SOL/XRP/SUI 1h shorts regime.
entry: close rebounds off lower BB (BB period/std UNSTATED -> hyperopt)   # "price rebounds from the lower band"
ladder = [(3%, 75U), (6%, 150U), (12%, 300U), (24%, 600U), (48%, 1200U)]  # stated, vol_scale=step_scale=2.0
tp_pct in {1, 1.5, 2} above avg_entry (hyperopt, final UNSTATED)
exit: TP only (no SL in video)
stress test: compute max ladder exposure vs wallet; simulate one 50%+ adverse trend on SOL
  -> expect near-total loss of cycle capital; quantify why desk caps exposure at fixed fraction
```

---

## V9 — iCepWPa3it4 — "This VWAP + DMI Algo Made 444% With Freqtrade (Full Strategy Reveal)"
- **Date:** 2025-11-30 · **URL:** https://youtu.be/iCepWPa3it4

**Indicators (params as stated):**
| Indicator | Parameter | Value | Transcript evidence |
|---|---|---|---|
| VWAP | type | rolling (not session) | "we're introducing the rolling VWAP" |
| VWAP | min window | 200 bars | "In the input tab, we set the minimum window size bars to 200" |
| DMI (+DI/−DI/ADX) | period | 14 | "We'll be using the default setting of 14" |
| ADX | trend threshold | 20 | "When ADX is above 20, it means the market is trending… below 20… sideways" |
| ATR | period | **UNSTATED** | — |
| ATR | SL multiple | 2.5 | "subtracting 2.5 times the average true range ATR from the closing price of the signal candle" |
| Risk:reward | TP multiple | 3:1 | "For our take-profit, we use a 3:1 reward to risk ratio" |
| Trend filter (optional) | 200 EMA, VWAP-cross validity window, ADX threshold, risk ratio, ATR multiplier | **UNSTATED** (hyperopt) | "The main parameters we'll optimize include trend filter enabled, whether to use the 200 EMA VWAP cross window, how long a VWAP cross remains valid while ADX waits to confirm. A DX threshold… Risk ratio and ATR multiplier" |

**Entry long:** price crosses above rolling VWAP **and** +DI > −DI **and** ADX > 20; open next candle. *"First, we look for the price to cross above the VWAP… Second… the positive directional indicator above the negative directional indicator… Third… the ADX is above 20… Once all three conditions are aligned, we open a long position on the next candle."*
**Entry short:** price crosses below VWAP, −DI > +DI, ADX > 20, next candle.

**Exit:** long SL = signal-candle close − 2.5×ATR; short SL = signal-candle close + 2.5×ATR; TP 3:1 RR, taken on close ("once any candle closes at or above our target level, we immediately exit"). No trailing mentioned.

**Timeframe:** **1h, explicit** — *"This strategy runs on the 1 hour time frame."* **Market:** "STX perpetual futures". **Test period:** "over the past year"; *"optimized using 8 months of insample data, then validated with 4 months of outof sample data."* **Fees/slippage:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim):** *"The strategy achieved a total return of 444%. In comparison, the market returned about 59% during the same period. The maximum draw down was 25%."* (No PF/win rate/trade count. A "pair optimized version" across multiple pairs is advertised but not quantified.)

**Code paywalled:** yes — "This Strategy File: https://www.patreon.com/posts/144722783".

**Red flags:** (a) single asset (STX perp) in a +59% market — 444% likely leans on long trend capture; (b) 25% max DD is high for a claimed 3:1-RR system; (c) the hyperopt list includes a "VWAP cross validity window" — same curve-fit device as V2; (d) no fees/slippage/leverage; (e) rolling VWAP is causal (good — not the anchored-VWAP trap).

**Fit score: 3/3** — explicit 1h, dual-sided, ADX>20 regime gate matches our regime-gated mandate, rolling VWAP (causal) with stated window, DMI 14 stated, SL/TP fully specified; only the ATR period is unstated.

**Draft Freqtrade hypothesis (closed bars only):**
```python
# 1h on SOL/XRP/SUI perps; long & short; regime gate = ADX
tp_ = (df.high+df.low+df.close)/3
df['vwap'] = (tp_*df.volume).rolling(200).sum() / df.volume.rolling(200).sum()   # rolling, 200 min bars
df['plusDI'], df['minusDI'], df['adx'] = ADX(df, 14)                # stated: default 14
df['atr'] = ATR(df, HYPER)                                         # period UNSTATED -> hyperopt
x_up = (df.close > df.vwap) & (df.close.shift() <= df.vwap.shift())
long  = x_up & (df.plusDI > df.minusDI) & (df.adx > 20)            # optional validity window HYPER
short = x_dn & (df.minusDI > df.plusDI) & (df.adx > 20)
sl_l = df.close - 2.5*df.atr;  sl_s = df.close + 2.5*df.atr        # from signal-candle close
tp = 3.0 * (entry - sl)                                            # 3:1 RR; exit on bar close at/above tp
```

---

## V10 — YN25SqCFspc — "Algo Trading Research Using Google Antigravity, Gemini 3, and Freqtrade"
- **Date:** 2025-11-25 · **URL:** https://youtu.be/YN25SqCFspc

**Indicators (params as stated):**
| Indicator | Parameter | Value | Transcript evidence |
|---|---|---|---|
| SMA | periods | 50 and 200 | "It adds the SMA 50 and SMA 200 indicators" |
| ADX (variant 2) | period | **UNSTATED** | "the AI adds the ADX calculation" — no period |
| ADX (variant 2) | threshold | optimized 20–40, default 25 | "a new parameter called ADX mean which can be optimized between 20 and 40 with a default value of 25… the minimum trend strength required before entering" |

**Entry long:** SMA50 crosses above SMA200 ("the classic golden cross"); variant 2 additionally requires ADX > threshold. *"a buy rule when the SMA 50 crosses above the SMA 200… ADX must be above the ADX mind [min] threshold."* **Entry short:** **none** — long-only as generated. **Exit:** SMA50 crosses back below SMA200 ("death cross") — indicator exit only; **no SL/TP mentioned anywhere**.

**Timeframe:** **UNSTATED**. **Market/asset:** **UNSTATED**. **Test period:** **UNSTATED** — the video is an AI-workflow demo (Antigravity IDE + Gemini 3 generating and backtesting the strategy file); backtests run via "f trade back testing command", results read from log output. **Fees/slippage:** not mentioned. **Leverage:** UNSTATED.

**Reported results (verbatim):** *"From the back test results, we got 28 trades with around 12.88% total profit and about 25.48% draw down."* (variant 1) and *"the total number of trades dropped from 28 down to 16 trades… the overall profit dipped slightly to around 10.23%. But… the draw down improves significantly dropping from about 25% down to 18.11%."* (variant 2, +ADX filter). No PF, no win rate, no market/period context.

**Code paywalled:** no dedicated strategy-file link in this video (general channel Patreon links only); the code shown is AI-generated on screen.

**Red flags:** (a) no asset, timeframe, or test period stated — result is unreproducible as-is; (b) long-only with a lagging death-cross exit (SMA50/200 crosses exit extremely late — the 25.48% DD is consistent with that); (c) numbers are one-shot AI output presented as workflow demo, not validated research; tiny trade counts (28/16); (d) no fees/slippage/leverage/SL/TP; (e) ADX-filter result is at least directionally sensible (fewer trades, lower DD).

**Fit score: 2/3** — rules are fully stated and trivially causal on closed bars, and the ADX-gated variant is a legitimate desk baseline; but long-only, lagging exit, no SL, and zero stated test context keep it at a hypothesis-seed level.

**Draft Freqtrade hypothesis (closed bars only):**
```python
# 1h on SOL/XRP/SUI perps (TF unstated in video; desk standard applied); long-only baseline
df['sma50'], df['sma200'] = SMA(close,50), SMA(close,200)
df['adx'] = ADX(df, HYPER_period)                     # period UNSTATED -> hyperopt
golden = (df.sma50 > df.sma200) & (df.sma50.shift() <= df.sma200.shift())
enter_long  = golden & (df.adx > HYPER_thresh)       # threshold 20-40, default 25 (stated range)
exit_long   = (df.sma50 < df.sma200) & (df.sma50.shift() >= df.sma200.shift())   # death cross
# desk additions (video has none): regime gate for shorts OR mirror for short side;
# hard SL at fixed fraction; the death-cross exit must be replaced/benchmarked vs SL-only
```

---

# Cross-video summary

| # | Video | Explicit TF | Both directions | Causal (no lookahead) | Fees/lev stated | Martingale | Paywalled | Fit |
|---|---|---|---|---|---|---|---|---|
| V1 | EMA 5/8/13 + PSAR (Pss9Eg4T_wY) | no (4h gate stated) | yes | yes (if swing SL = rolling min) | no / no | no | yes | **2** |
| V2 | MACD+RSI+Stoch (LEsLllJUv6o) | no | yes | yes | no / no | no | yes | **2** |
| V3 | VWAP+MACD (kh36Nv59H4Y) | **1h** | yes | yes (rolling VWAP, not anchored) | no / no | no | yes | **3** |
| V4 | DCA Martingale (M1036x1Hobg) | no | long-only | n/a | no / no | **YES ⚠** | yes | **1** |
| V5 | Supertrend+Momentum+Chop (GpR1VOTEdHE) | **1h** | yes | yes | no / no | no | yes | **3** |
| V6 | RSI DCA (lxlti_EDD28) | 30m | long-only | n/a | no / no | **YES ⚠** | yes | **1** |
| V7 | ALMA+MACD (x34p8VNitkY) | **1h** | long-only shown | yes | no / no | no | yes | **2** |
| V8 | DCA+Martingale DOGE (Ca_b0IHWoHc) | no | long-only spot | n/a | no / spot | **YES ⚠ (explicit 2× ladder)** | yes | **1** |
| V9 | VWAP+DMI (iCepWPa3it4) | **1h** | yes | yes (rolling VWAP) | no / no | no | yes | **3** |
| V10 | Golden cross + ADX (YN25SqCFspc) | no | long-only | yes | no / no | no | no file link | **2** |

## Recommended test order for our desk (1h SOL/XRP/SUI perps, regime-gated, closed bars)
1. **V9 (VWAP+DMI/ADX)** — best-specified regime-gated dual-direction system; rolling VWAP 200 + ADX 20 gate ports as-is to our pairs.
2. **V3 (VWAP+MACD)** — simplest fully-causal 1h dual-direction core; test with and without a desk ADX/chop gate.
3. **V5 (Supertrend 11/4 + chop<50)** — regime gate built in; needs only momentum/chop/ATR periods from our own hyperopt.
4. V1, V2, V7, V10 — secondary: causal but under-specified (V1/V2/V7) or long-only baselines (V10, V7).
5. V4, V6, V8 — martingale/DCA family: **do not port as strategies.** Extracted rules are for risk stress-testing only; their shared defect (TP-only exit, no stop-loss, geometric position growth) is exactly what our fixed-fraction rule forbids.

## Common defects across the set (desk-level findings)
- **Fees, slippage, funding, liquidation, leverage are never mentioned in any of the 10 transcripts** (keyword scan, 0 hits). On perps with taker fees + funding, claimed returns (96–444%) are upper bounds.
- Every backtest is single-asset (AVAX?, SOL/TON, DOT, ETH/XRP/LTC, NEAR, SOL/LTC/DOGE, BCH, DOGE, STX, unstated) and every comparison is either buy&hold or nothing — no direction-matched baseline, so regime luck is unquantified in all 10.
- No video reports PF, win rate, or trade count together with return/DD; monthly-return ranges and "profitable in 9/13 months" are the only distributional evidence given (V1–V3).
- "Walk-forward" is claimed in V1, V2, V3 (and 8-month-in/4-month-out in V5, V7, V9) but no equity/trade logs are public — code is paywalled in 9/10, so every number above is an unverifiable author claim.
- Recurring curve-fit device: a hyperopted "signal validity window" that lets events fire within N bars of each other (V1, V2, V9) — it converts strict multi-condition entries into loose ones and must be re-fit by us, not assumed.
- Lookahead audit: all 10 stated rule sets are computable on closed bars EXCEPT the "swing low/high" wording in V1 (safe only if implemented as rolling min/max over the last N closed candles — coded that way above) and the martingale family V4/V6/V8 (no lookahead issue but unbounded exposure).

## What could not be established
- Final optimized parameter values for anything the author hyperopted (all behind Patreon): V1 PSAR step/max, cross window; V2 RSI/stoch/ATR periods, windows; V3/V7 MACD & ATR periods, ALMA length/sigma/offset; V5 momentum/chop/ATR periods; V9 ATR period, validity window; V4/V6/V8 ladder values beyond the worked examples. All marked UNSTATED; our hyperopt spaces are specified in the hypothesis blocks.
- Whether any backtest included exchange fees, funding, or slippage — not stated anywhere; must be assumed absent and re-tested by us with futures fee/funding settings on.
- Leverage/margin mode for all perp videos (V1, V2, V3, V5, V9) — unstated; our tests cap at 1–3x isolated.
- Trade-level results (PF, win rate, trade count, exit-reason mix) for all 10 — never disclosed in transcripts; only aggregate returns/DD quoted above.
- True assets for V1 ("AVAC" ≈ AVAX) and V2 ("so" ≈ SOL) — ASR garble; noted, not silently corrected.
