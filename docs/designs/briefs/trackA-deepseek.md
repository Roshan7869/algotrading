# Track A brief — implementation & leverage-invariance test (executor: deepseek-v4.1-flash)

Read first: ~/Downloads/Algotrading/docs/designs/robust-research-v2.md (sections 1, 3, 4) and skill local-freqtrade-batch.
Repo: ~/Downloads/Algotrading (branch lookahead-fix-p1). Python/freqtrade: ~/Downloads/Algotrading/.venv/bin/.
SIMULATION ONLY: never run `freqtrade trade`, never add exchange keys, never edit config files that exist today. No git commit/push/reset/checkout.

## Allowed write paths (only these)
- user_data/strategies/ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal_atrstop.py (new)
- research/trackA/ (new dir: configs, scripts, logs, results)

## Tasks
A1. Data audit. For SOL, XRP, SUI print first/last bar and row count of the 1h futures, mark and funding feathers in user_data/data/binance/futures and in user_data/backtest_results/sol-xrp-sui-30d-20261122/data/futures/. Write research/trackA/data_audit.csv. State which design partitions (TRAIN, VALIDATION, HOLDOUT B) have full funding/mark coverage.

A2. New causal strategy file (do not edit the original). Subclass `BOS_FRVP_LVN_VWAP_VolConfirmCausal` into class `BOS_FRVP_LVN_VWAP_VolConfirmCausalATR` with:
  - `use_custom_stoploss = True`; set `stoploss = -0.30` as a hard floor in leveraged terms (it must stay wider than the ATR stop at every leverage tested; if k·ATR × leverage would exceed 30%, report how many trades hit the floor instead of the ATR stop);
  - custom_stoploss: stop at entry_price ∓ k·ATR14, where ATR is read from the last candle with date ≤ trade.open_date_utc (causal); convert with `stoploss_from_absolute(stop, current_rate, is_short=trade.is_short, leverage=trade.leverage)`; trailing: once favourable move ≥ 1.5·ATR, trail at k·ATR from the best close — implemented in price terms, not leveraged %;
  - disable the inherited `trailing_stop` (set False) so the leveraged trailing no longer fires;
  - `atr_k` as a class attribute read from env `ATR_K` (default 2.0);
  - `leverage()` returns float(env `SWEEP_LEV`) capped at max_leverage (copy pattern from ~/.hermes/cache/scratch/swarm/la/wrap/LevWrap.py);
  - a second class `BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase` adding the NoChase short filter exactly as in LevWrap.py `BosCausalNoChaseLev`.
  Read the parent's existing `custom_stoploss` (≈ line 370) first and say in your report whether it is reusable.

A3. Sim config: copy ~/.hermes/cache/scratch/swarm/la/config_la_bos.json to research/trackA/config_sim.json, set `"dry_run": true`, explicit `"fee": 0.0005`, keep wallet 1000, isolated, max_open_trades 3, stake unlimited. Add `"export": "trades"`.

A4. Verification before any sweep:
  - `freqtrade lookahead-analysis` on both new classes, timerange 20260201-20260517 (flags per skill). has_bias must be No.
  - Prove the override: run 3x and 12x for V0-equivalent (`BOS...CausalATR` with ATR_K=1000 is NOT acceptable; instead run the original via LevWrap `BosCausalLev`) and confirm trade lists differ; record effective leverage from trade export.
  - Prove the stop fires: in a 3x run, count exits with exit_reason in {stop_loss, trailing_stop_loss}; print 5 examples with entry, exit, ATR at entry, and the realised price distance / ATR ratio (must be ≈ k for stop exits).

A5. Leverage-invariance sweep (falsifies or supports H0) on timerange 20251104-20260517 (VALIDATION) only:
  - classes: BosCausalLev (V0), CausalATR (V1, ATR_K=2.0), CausalATRNoChase (V2, ATR_K=2.0)
  - leverage 3, 6, 12, 24
  Output research/trackA/invariance.csv columns: variant, lev, pairs, start, end, trades, wins, losses, win_rate, pf, expectancy_pct, max_dd_account, fees_paid, funding_paid, n_stop_exits, mean_hold_h. Every row must come from a trade export file whose path is in a `source` column.
  PF undefined (0 losses) → write "n/a".

A6. Write research/trackA/REPORT.md: commands run (exact), files created, the invariance table, whether H0 is supported (PF/trades/win-rate spread across 3/6/12x ≤ 10%?), anomalies, and anything you could not do. Do not interpret beyond the numbers.

## Hard rules
- Report only numbers present in files you wrote; cite the file.
- If a step fails, record the error verbatim and continue with what is independent; do not invent results.
- Do not touch HOLDOUT B (any timerange after 2026-05-31) or TRAIN (2025-03-01 → 2025-11-01). This track uses VALIDATION (20251104-20260517) only.
- Background long runs and poll; each 3-pair, 6-month backtest should take < 3 min.
- Final chat answer: ≤ 40 lines summary + path to REPORT.md.
