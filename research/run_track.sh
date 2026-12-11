#!/usr/bin/env bash
# Launch one executor track. Usage: run_track.sh <A|B>
set -u
TRACK="$1"
REPO="$HOME/Downloads/Algotrading"
export HERMES_HOME="$HOME/.hermes/cache/scratch/quant-exec-home"
LOGDIR="$REPO/research/logs"; mkdir -p "$LOGDIR"
case "$TRACK" in
  A) MODEL=deepseek-v4.1-flash; BRIEF="$REPO/docs/designs/briefs/trackA-deepseek.md";;
  B) MODEL=glm-5.3;             BRIEF="$REPO/docs/designs/briefs/trackB-glm.md";;
  *) echo "bad track"; exit 2;;
esac
Q="$LOGDIR/query_$TRACK.txt"
cat > "$Q" <<EOF
You are the executor for Track $TRACK of a simulation-only quantitative research project.
Your complete instructions are in this file; read it first with read_file and follow it exactly: $BRIEF
Work in $REPO. Write only to the paths the brief allows. Never place live orders, never run 'freqtrade trade', never touch exchange credentials, never run git commands that change state.
When finished, give the short final summary the brief asks for.
EOF
cd "$REPO"
START=$(date -Is)
echo "track=$TRACK model=$MODEL start=$START" > "$LOGDIR/track_$TRACK.meta"
hermes chat --query-file "$Q" --oneshot -Q -m "$MODEL" --provider opencode-go \
  -t terminal,file,skills -s local-freqtrade-batch --max-turns 200 --run-budget 5400 \
  > "$LOGDIR/track_$TRACK.out" 2>&1
RC=$?
echo "exit=$RC end=$(date -Is)" >> "$LOGDIR/track_$TRACK.meta"
exit $RC
