#!/bin/bash
# SIMULATION ONLY — build W3-VAL identical-exit baselines.
# Runs flock-wrapped freqtrade backtests for the 4 W3VAL baseline classes
# (RS + RD for the BOS_V1 candidate window and for the VD_4H window) plus
# re-verification exports for both candidates themselves.
set -u
cd /home/roshan/Downloads/Algotrading
LOCK=/home/roshan/.hermes/cache/scratch/freqtrade.lock
VENV=.venv/bin/freqtrade
CFG=research/swarm/work/W2A/config_oos.json
TR_BOS=20261024-20261123
TR_VD=20250201-20261023
SPB=research/swarm/work/W3/val/baselines
RUN=research/swarm/work/W3/val/runs
mkdir -p "$RUN"

run() {  # run <strategy> <timerange> <outdir>
  local S=$1 TR=$2 OD=$3
  mkdir -p "$OD"    # freqtrade treats a non-existent --backtest-directory
                    # path as a FILENAME PREFIX (flat <name>-<ts>.zip), so the
                    # directory must exist first for the subdir layout.
  if ls "$OD"/*.zip >/dev/null 2>&1; then echo "SKIP $S (zip exists)"; return 0; fi
  flock $LOCK nice -n 10 $VENV backtesting -c $CFG \
    --strategy-path "$SPB" -s "$S" --timerange "$TR" \
    --export trades --backtest-directory "$OD" --cache none \
    > "$OD.log" 2>&1
  local RC=$?
  echo "DONE $S rc=$RC"
}

run W3VAL_BOSV1_RS  $TR_BOS $RUN/W3VAL_BOSV1_RS
run W3VAL_BOSV1_RD  $TR_BOS $RUN/W3VAL_BOSV1_RD
run W3VAL_VD4H_RS   $TR_VD  $RUN/W3VAL_VD4H_RS
run W3VAL_VD4H_RD   $TR_VD  $RUN/W3VAL_VD4H_RD
echo "W3VAL_BASELINES_BUILT"
