SIMULATION ONLY. Freqtrade backtests, no live orders.
30-day leverage sweep: SOL, XRP, SUI USDT perps, 1h, 2026-10-24 to 2026-11-23

Setup
  Data: Binance public OHLCV (1h and 4h), mark prices and funding. 0 gaps in the window. BTC/ARB informative data refreshed to 2026-11-23.
  Stake: fixed 300 USDT per trade, no compounding, 1000 USDT wallet. PnL% is against the wallet.
  Market: SOL -29.7%, XRP -26.8%, SUI -30.2%. A one-way downtrend.
  Leverage: forced through generated wrapper subclasses (strat/LevWrapped.py). Each wrapper loads its parent's hyperopt params. Original strategy files were not touched.
  Leverage check: every trade's leverage matched the target.

Ranking at 1x
  Rows: 39. 38 ran, 1 failed (EnsembleStrategy: _SignalBus has no .read).
  Full table: report.py rank.
  Top 5 used for the matrix: V3_LateTrailMerge, V1_ShortTop9, V2_Short_SL6, FRVP_Short_VolConfirm, V2_Short_SL4.
  V2_Short_SL8 produced trades identical to V1_ShortTop9, so it was dropped as a duplicate.
  21 strategies made 0 trades. All of them are long-biased or long-only in a market that fell about 30%. The originals, run unwrapped, also show 0 trades, so the wrapper is not the cause.

Results per leverage: report.py matrix (raw data in results_matrix.jsonl).

Key mechanism
  Stoploss is a percentage of margin. Leverage therefore tightens the price stop: at 18x, a -8% stop sits about 0.44% from entry.
  Results: worst trade stayed at -10% of margin or better, 0 liquidations, 0 losses beyond 30% of margin.
  Cost: win rate falls and trade count rises as positions get stopped out and re-entered.

Caveats
  - One 30-day window in a single downtrend regime, sample size about 50 trades. This is not out-of-sample validation of robustness across regimes.
  - Shorts-only strategies benefit from the trend. Expect regression when the regime turns.
  - Higher leverage results depend on the bar-level stop model. Real 1h intrabar wicks and slippage at 0.4% stop distances are worse than modeled.
