#!/usr/bin/env bash
# Run one simulation backtest and extract its trade records.
# usage: run_one.sh <tag> <class> <strategy-path> <leverage> <atr_k> <timerange>
set -u
cd /home/roshan/Downloads/Algotrading || exit 1

TAG=$1; CLS=$2; SP=$3; LEV=$4; AK=$5; TR=${6:-20251104-20260517}
CFG=research/trackA/config_sim.json
OUT=research/trackA/results/runs/$TAG
LOG=research/trackA/logs/$TAG.log
mkdir -p research/trackA/logs
rm -rf "$OUT"
mkdir -p "$OUT"

START=$(date +%s)
SWEEP_LEV="$LEV" ATR_K="$AK" .venv/bin/freqtrade backtesting \
  -c "$CFG" --strategy "$CLS" --strategy-path "$SP" \
  --timerange "$TR" --cache none --backtest-directory "$OUT" \
  > "$LOG" 2>&1
RC=$?
END=$(date +%s)

# extract the trade records (the export the brief asks for) next to the log
.venv/bin/python research/trackA/scripts/extract_result.py "$OUT" "$TAG" "$LEV" "$CLS" "$AK" "$TR" >> "$LOG" 2>&1
EX=$?
echo "$TAG rc=$RC extract=$EX wall=$((END-START))s"
