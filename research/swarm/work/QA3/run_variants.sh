#!/usr/bin/env bash
# QA3: run every variant at 1x over the rank window; append machine-readable summary.
set -u
cd /home/roshan/Downloads/Algotrading
OUT=research/swarm/work/QA3/variants_out
mkdir -p $OUT
export SWEEP_LEV=1
for f in research/swarm/work/QA3/variants/V_*.py; do
  name=$(basename "$f" .py)
  echo "=== $name"
  nice -n 10 .venv/bin/freqtrade backtesting \
    --config research/last30/config_last30.json \
    --strategy "$name" --strategy-path research/swarm/work/QA3/variants \
    --timerange 20261024-20261123 --cache none \
    --backtest-directory $OUT > "$OUT/$name.log" 2>&1
  grep -E "^\│ *$name|Rejected Entry" "$OUT/$name.log" | tail -2
done
