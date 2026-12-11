#!/bin/bash
# SIMULATION ONLY — lookahead-analysis batch for the remaining YTBT classes.
cd /home/roshan/Downloads/Algotrading
LOCK=/home/roshan/.hermes/cache/scratch/freqtrade.lock
CFG=research/swarm/work/W2A/config_oos.json
SP=research/swarm/work/YTBT/strategies
TR=20250201-20261023
for S in YTBT_ST_4H YTBT_VD_1H YTBT_VD_4H YTBT_DC_1H YTBT_DC_4H YTBT_AO_1H YTBT_AO_4H YTBT_MB_1H YTBT_MB_4H; do
  echo "=== $S ===" >> research/swarm/work/YTBT/lookahead_batch.log
  flock $LOCK nice -n 10 .venv/bin/freqtrade lookahead-analysis -c $CFG \
    --strategy-path $SP -s $S --timerange $TR \
    --minimum-trade-amount 10 --targeted-trade-amount 10 \
    --backtest-directory research/swarm/work/YTBT/runs/la_${S} \
    >> research/swarm/work/YTBT/lookahead_batch.log 2>&1
  echo "RC=$? for $S" >> research/swarm/work/YTBT/lookahead_batch.log
done
echo "LOOKAHEAD_BATCH_DONE" >> research/swarm/work/YTBT/lookahead_batch.log
