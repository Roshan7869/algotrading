#!/usr/bin/env bash
# Judge A/B causality probe: Track A ATR stop vs strict-causal variant, same window, 3x. SIMULATION ONLY.
set -u
cd /home/roshan/Downloads/Algotrading || exit 1
CFG=research/trackA/config_sim.json
TR=${1:-20260101-20260301}
OUT=research/judge/ab
mkdir -p "$OUT/a" "$OUT/b"
SWEEP_LEV=3 ATR_K=2.0 nice -n 10 .venv/bin/freqtrade backtesting -c "$CFG" \
  --strategy BOS_FRVP_LVN_VWAP_VolConfirmCausalATR \
  --strategy-path user_data/strategies/ssrn-2147012_stat_arb_hft \
  --timerange "$TR" --cache none --backtest-directory "$OUT/a" > "$OUT/a.log" 2>&1
echo "A rc=$?"
SWEEP_LEV=3 ATR_K=2.0 nice -n 10 .venv/bin/freqtrade backtesting -c "$CFG" \
  --strategy BOS_FRVP_LVN_VWAP_VolConfirmCausalATRStrict \
  --strategy-path research/judge/strat \
  --timerange "$TR" --cache none --backtest-directory "$OUT/b" > "$OUT/b.log" 2>&1
echo "B rc=$?"
