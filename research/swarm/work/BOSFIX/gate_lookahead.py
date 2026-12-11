"""BOSFIX lookahead gate driver. SIMULATION ONLY.

Runs freqtrade lookahead-analysis on every non-archived BOS/FRVP class that the
wave-1 report ranks (results_rank.jsonl / SYNTHESIS_W1 / QA1-QA3), on the patched
files in user_data/strategies. Config: research/swarm/work/W2A/config_oos.json,
timerange 20250201-20261023, minimum/targeted trade amount 10 (per
local-freqtrade-batch skill step 6).

Every invocation is wrapped: flock <scratch>/freqtrade.lock nice -n 10 freqtrade ...
so backtests serialize against the other worker.

Appends one TSV row per class to work/BOSFIX/lookahead_gate.tsv:
class<TAB>file<TAB>has_bias<TAB>biased_indicators<TAB>rc<TAB>secs
Resumable: classes already present in the TSV are skipped.
"""
import re
import subprocess
import sys
import time
from pathlib import Path

A = Path("/home/roshan/Downloads/Algotrading")
FT = str(A / ".venv/bin/freqtrade")
LOCK = "/home/roshan/.hermes/cache/scratch/freqtrade.lock"
CFG = "research/swarm/work/W2A/config_oos.json"
TR = "20250201-20261023"
OUTDIR = A / "research/swarm/work/BOSFIX/la_runs"
TSV = A / "research/swarm/work/BOSFIX/lookahead_gate.tsv"
LOGD = A / "research/swarm/work/BOSFIX/la_logs"

TOP = A / "user_data/strategies"
SUB = TOP / "ssrn-2147012_stat_arb_hft"

CLASSES = [
    # (class, strategy_path)
    ("BOS_V1_ShortTop9", TOP),
    ("BOS_V2_Short_SL4", TOP),
    ("BOS_V2_Short_SL6", TOP),
    ("BOS_V2_Short_SL8", TOP),
    ("BOS_V3_LateTrailMerge", TOP),
    ("BOS_V4_4H_Validation", TOP),
    ("BOS_V5_Hyperopt", TOP),
    ("BOS_FRVP_LVN_VWAP_Short_VolConfirm", SUB),
    ("BOS_FRVP_LVN_VWAP_VolConfirm", SUB),
    ("BOS_FRVP_LVN_VWAP_CVD", SUB),
    ("BOS_V1_ShortTop9_VolConfirm", SUB),
    ("BOS_V5_Hyperopt_VolConfirm", SUB),
    ("BOS_FRVP_LVN_VWAP_VolConfirmCausal", SUB),      # untouched control
    ("BOS_FRVP_LVN_VWAP_VolConfirmCausalATR", SUB),    # inherits causal parent
    ("BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase", SUB),
    ("BOS_FRVP_LVN_VWAP_VolConfirmCausalLev", SUB),
]

TSV.parent.mkdir(parents=True, exist_ok=True)
LOGD.mkdir(parents=True, exist_ok=True)
OUTDIR.mkdir(parents=True, exist_ok=True)

done = set()
if TSV.exists():
    for line in TSV.read_text().splitlines():
        if line.strip():
            done.add(line.split("\t")[0])
print(f"gate: {len(done)} already done, {len(CLASSES) - len(done)} to run", flush=True)

for cls, path in CLASSES:
    if cls in done:
        continue
    rd = OUTDIR / cls
    rd.mkdir(parents=True, exist_ok=True)
    cmd = [
        "flock", LOCK, "nice", "-n", "10", FT, "lookahead-analysis",
        "-c", CFG,
        "--strategy-path", str(path),
        "-s", cls,
        "--timerange", TR,
        "--minimum-trade-amount", "10",
        "--targeted-trade-amount", "10",
        "--backtest-directory", str(rd),
    ]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=str(A), capture_output=True, text=True, timeout=3000)
    secs = round(time.time() - t0, 1)
    out = p.stdout + "\n=== STDERR ===\n" + p.stderr
    (LOGD / f"{cls}.log").write_text(out)
    # parse the verdict table
    has_bias, fname, biased = "?", "?", ""
    m = re.search(r"│\s*(\S+\.py)\s*│\s*" + re.escape(cls) + r"\s*│\s*(Yes|No)\s*│", out)
    if m:
        fname, has_bias = m.group(1), m.group(2)
    mb = re.search(r"│\s*\S+\.py\s*│\s*" + re.escape(cls) + r"\s*│\s*(?:Yes|No)\s*│\s*\d+\s*│\s*\d+\s*│\s*\d+\s*│\s*([^│]*?)\s*│", out)
    if mb and mb.group(1) and mb.group(1) != "—":
        biased = mb.group(1).strip()
    verdict_log = ""
    for l in out.splitlines():
        if "bias detected" in l or "no bias detected" in l:
            verdict_log = l.split(" - ", 3)[-1]
    with open(TSV, "a") as fh:
        fh.write("\t".join([cls, fname, has_bias, biased, str(p.returncode), str(secs)]) + "\n")
    print(f"GATE {cls}: has_bias={has_bias} rc={p.returncode} {secs}s log_verdict='{verdict_log}' "
          f"biased='{biased}'", flush=True)

print("GATE_DONE", flush=True)
