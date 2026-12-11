#!/bin/bash
# SIMULATION ONLY — W3-VAL config-matched baselines for the BOS_V1 candidate.
# The candidate export (BOSFIX_NEW_BOS_V1_ShortTop9_L) ran under
# research/last30/config_last30.json (stake 300, max_open_trades 3, fee 0.0005);
# these baselines use the SAME config so counts/exposure match the candidate.
set -u
cd /home/roshan/Downloads/Algotrading
LOCK=/home/roshan/.hermes/cache/scratch/freqtrade.lock
VENV=.venv/bin/freqtrade
CFG=research/last30/config_last30.json
TR_BOS=20261024-20261123
SPB=research/swarm/work/W3/val/baselines
RUN=research/swarm/work/W3/val/runs_last30cfg
mkdir -p "$RUN"

run() {
  local S=$1
  if ls "$RUN/$S"/*.zip >/dev/null 2>&1; then echo "SKIP $S"; return 0; fi
  mkdir -p "$RUN/$S"
  flock $LOCK nice -n 10 $VENV backtesting -c $CFG \
    --strategy-path "$SPB" -s "$S" --timerange "$TR_BOS" \
    --export trades --backtest-directory "$RUN/$S" --cache none \
    > "$RUN/$S.log" 2>&1
  echo "DONE $S rc=$?"
}

run W3VAL_BOSV1_RS
run W3VAL_BOSV1_RD
echo "W3VAL_BOS_LAST30CFG_BUILT"
