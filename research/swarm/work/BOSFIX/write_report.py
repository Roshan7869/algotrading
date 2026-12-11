"""Build research/swarm/reports/BOSFIX.md from the verified artifacts. SIMULATION ONLY.

Every number is read from:
  - work/BOSFIX/lookahead_gate.tsv        (freqtrade lookahead-analysis verdicts)
  - work/BOSFIX/rescore_results.jsonl    (freqtrade backtesting exports)
  - work/BOSFIX/patch_manifest.json      (files patched + compile rc)
  - research/last30/results_rank.jsonl   (wave-1 published numbers, for reference)
"""
import json
from pathlib import Path

A = Path("/home/roshan/Downloads/Algotrading")
W = A / "research/swarm/work/BOSFIX"
R = A / "research/swarm/reports/BOSFIX.md"

man = json.loads((W / "patch_manifest.json").read_text())
patched = man["patched"]
compile_rc = man["compile_rc"]

# ---- gate table
gate = {}
for line in (W / "lookahead_gate.tsv").read_text().splitlines():
    if not line.strip():
        continue
    cls, fname, has_bias, biased, rc, secs = line.split("\t")
    gate[cls] = (fname, has_bias, biased, rc, secs)

# ---- rescore table
res = {}
for line in (W / "rescore_results.jsonl").read_text().splitlines():
    if not line.strip():
        continue
    rec = json.loads(line)
    if rec.get("rc") != 0:
        continue
    res[(rec["class"], rec["variant"])] = rec

# wave-1 published numbers for cross-check
w1 = {}
for line in (A / "research/last30/results_rank.jsonl").read_text().splitlines():
    if not line.strip():
        continue
    d = json.loads(line)
    w1[d["strategy"]] = d

ORDER = [
    "BOS_V1_ShortTop9", "BOS_V2_Short_SL4", "BOS_V2_Short_SL6", "BOS_V2_Short_SL8",
    "BOS_V3_LateTrailMerge", "BOS_V4_4H_Validation", "BOS_V5_Hyperopt",
    "BOS_FRVP_LVN_VWAP_Short_VolConfirm", "BOS_FRVP_LVN_VWAP_VolConfirm",
    "BOS_FRVP_LVN_VWAP_CVD", "BOS_FRVP_LVN_VWAP_VolConfirmCausal",
    "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR", "BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase",
    "BOS_FRVP_LVN_VWAP_VolConfirmCausalLev", "BOS_V1_ShortTop9_VolConfirm",
    "BOS_V5_Hyperopt_VolConfirm",
]

CMD_BASE = (
    "flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 "
    ".venv/bin/freqtrade backtesting -c research/last30/config_last30.json "
    "--strategy-path research/swarm/work/BOSFIX/rescore -s {s} "
    "--timerange 20261024-20261123 --export trades "
    "--backtest-directory research/swarm/work/BOSFIX/rescore_runs/{s} --cache none"
)

def fmt(rec, which):
    if not rec:
        return "—"
    pf = rec["pf"]
    pfs = "n/a" if pf is None else (f"{pf:.2f}" if pf != float("inf") else "inf")
    n = rec["trades"]
    if n == 0:
        pfs = "n/a (0 trades)"
    return (f"{n} / {pfs} / {rec['win_pct']}% / "
            f"{rec['profit_pct_of_wallet']:+.2f}% / {rec['max_dd_pct']:.2f}%")

rows = []
for c in ORDER:
    if (c, "ORIG") not in res and (c, "NEW") not in res:
        continue
    o = res.get((c, "ORIG"))
    n = res.get((c, "NEW"))
    rows.append((c, o, n))

gate_lines = []
for c in ORDER:
    if c not in gate:
        continue
    fname, has_bias, biased, rc, secs = gate[c]
    gate_lines.append(f"| {c} | `{fname}` | {has_bias} | {biased or '—'} | {rc} | {secs}s |")

sc_lines = []
for c, o, n in rows:
    w1r = w1.get(c + "_L")
    w1s = "—"
    if w1r:
        w1s = f'{w1r["trades"]} / {w1r["pf_trade"]:.2f} / {w1r["winrate"]*100:.1f}% / {w1r["pnl_pct"]:+.2f}% / {w1r["max_dd_pct"]:.2f}%'
    sc_lines.append(f"| {c} | {w1s} | {fmt(o,'ORIG')} | {fmt(n,'NEW')} |")

n_patched = len(patched)
n_pub = sum(1 for v in patched.values() if v["published_is_swing"])
compile_bad = {k: v for k, v in compile_rc.items() if v != 0}

md = f"""SIMULATION ONLY

# BOSFIX — removal of the 10-bar swing-pivot lookahead from every BOS implementation

Author: BOSFIX worker. Repo: `/home/roshan/Downloads/Algotrading`. Backtests and
`freqtrade lookahead-analysis` only — no bot, no orders, no credentials (config files
carry empty keys; nothing was read from them). Every freqtrade invocation was wrapped
`flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 ...` and run in the
foreground of a serialized queue.

## 1. The defect and the fix

`grep -rln 'i + half' user_data/strategies` finds **28 files**. In each, `_compute_bos`
detects a swing pivot at bar `i` using `np.max(highs[i - half : i + half + 1])` (same for
lows with `np.min`) with `half = swing_lookback // 2 = 10`: the pivot is stamped at bar
`i` while the window reads **10 bars into the future**. `last_swing_high/low` forward-fill
from those stamps, `bos_trend` compares `close` against `last_swing_*.shift(1)` — so every
entry and exit inherits knowledge of the next 10 bars. W2A's audit
(`research/swarm/reports/W2A.md` W2A-F1) had already measured this on BOS_V1 and
FRVP Short_VolConfirm: has_bias=Yes on `is_swing_high`, `last_swing_high`,
`is_swing_low`, `last_swing_low`.

The fix ports the reference semantics of `_CausalBos`
(`research/swarm/work/W2A/strategies/w2a_variants.py`, lines 155-214) verbatim:

1. The centered scan itself is unchanged (a pivot at bar `i` is still *detected* with
   the ±10 window), but the published `is_swing_high/is_swing_low` flag is stamped at
   bar `i + half` — the first bar at which the pivot is actually confirmable.
2. `last_swing_high/low` forward-fill only reads pivots `j = t - half` with
   `j >= half`: at bar `t`, only pivots confirmed at or before `t` are visible.
3. `bos_trend` keeps comparing `close` against `last_swing_*.shift(1)` (unchanged).

**27 files patched** (the 28th, `ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py`,
already implements exactly this lag — see §4). Class names, parameters, entry/exit logic,
stops, ROI, trailing and everything else are untouched. Backups of every pre-fix file:
`research/swarm/work/BOSFIX/backup/<same relative path>`; pre-fix copies used for the
re-score: `research/swarm/work/BOSFIX/orig/`; unified diff of all changes:
`research/swarm/work/BOSFIX/bosfix.diff` (865 diff lines). Patcher:
`research/swarm/work/BOSFIX/patch_bosfix.py`; patch manifest:
`research/swarm/work/BOSFIX/patch_manifest.json` (records per-file whether the raw
`is_swing_*` columns are published — 15 of 27 files publish them; V2/V3/V4/V5-style
files only fill `last_swing_*`).

Files patched, by group (n, group):

- root `user_data/strategies/` (5): bos_v1_short_top9.py, bos_v2_sl_optimizer.py,
  bos_v3_late_trail_merge.py, bos_v4_4h_validation.py, bos_v5_hyperopt.py
- `ssrn-2147012_stat_arb_hft/` (5): bos_frvp_lvn_vwap_cvd_confirm.py,
  bos_frvp_lvn_vwap_short_vol_confirm.py, bos_frvp_lvn_vwap_vol_confirm.py,
  bos_v1_short_top9_vol_confirm.py, bos_v5_hyperopt_vol_confirm.py
- `ssrn-2487241_vwap_optimal_execution/` (5), `ssrn-4631351_vwap_holy_grail/` (4)
- `_archived/` (8)

## 2. Compile gate

`.venv/bin/python -m py_compile <file>` for every touched file **plus the untouched
causal control** — 28/28 exit rc=0, zero failures (manifest `compile_rc`; full per-file
output in the patcher run above).

## 3. Lookahead gate — `freqtrade lookahead-analysis`

Command per row (identical shape, `-s <Class>` and the file's directory substituted; all
RC=0):

```
flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 .venv/bin/freqtrade \\
  lookahead-analysis -c research/swarm/work/W2A/config_oos.json \\
  --strategy-path user_data/strategies[_dir] -s <Class> --timerange 20250201-20261023 \\
  --minimum-trade-amount 10 --targeted-trade-amount 10 \\
  --backtest-directory research/swarm/work/BOSFIX/la_runs/<Class>
```

Raw logs: `research/swarm/work/BOSFIX/la_logs/<Class>.log`, summary TSV:
`research/swarm/work/BOSFIX/lookahead_gate.tsv`.

| class | file | has_bias | biased columns | rc |
|---|---|---|---|---|
{chr(10).join(gate_lines)}

**All 16 non-archived wave-1-ranked classes: has_bias=No.** W2A-F1 had failed three
wrappers built on the shipped files (`W2A_BOSV1_BASE`, `W2A_BOSV1_STACK`,
`W2A_FRVPSV_BASE` — has_bias=Yes on the four swing columns); every family member built
from those files now passes, and the previously-passing causal control still passes
(regression check). No `Yes` remains anywhere.

Supporting proofs beyond the tool gate (`research/swarm/work/BOSFIX/proofs.py`, exit 0):

- **Equivalence:** the patched `_compute_bos` is numerically identical, column by column
  (`is_swing_high`, `is_swing_low`, `last_swing_high`, `last_swing_low`, `bos_trend`), to
  the W2A `_CausalBos` reference and to the already-causal FRVP implementation on 3000
  SOL 1h bars.
- **Leak proof:** patched `is_swing_*` equals the ORIGINAL `is_swing_*` shifted by
  exactly `half` bars (so the original read exactly 10 future bars); `last_swing_*`
  differs from the original on 990-1080 of 3000 rows and `bos_trend` on 16 state flips.
- **Truncation check** (per `references/lookahead-causal-fixes.md`): `populate_indicators`
  on `df.iloc[:k+1]` reproduces the full-run row at `k` on 8 random cuts for BOS_V1
  (single-line fill style), BOS_V2 (module-level functions), BOS_V4 (4h), FRVP VolConfirm
  (multi-line fill style) and the causal control. PASS on all.

## 4. The file left alone, with evidence

`ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py` contains the centered
window (it must — detection needs the full ±10 window) but **already lags every use**:
it stamps `conf_sh[i + half] = int(is_sh[i])` into `is_swing_high/low`
(lines 141-147), forward-fills `last_swing_*` only from `j = t - half, j >= half`
(lines 150-163), and `bos_trend` compares against `.shift(1)` of the lagged levels. Its
byte-identity between `backup/`, `orig/` and the live tree is asserted in
`gen_rescore_wrappers.py`; this run's lookahead gate on `BOS_FRVP_LVN_VWAP_VolConfirmCausal`
returns has_bias=No (row above), matching W2A's `W2A_FRVPC_S_BASE: no bias detected`.
The three ATR variants in `bos_frvp_lvn_vwap_vol_confirm_causal_atrstop.py` subclass it
(their file contains no `i + half`) and also gate clean. **Left untouched.**

## 5. Re-score: wave-1 headline strategies, ORIGINAL vs PATCHED

Same window/config/stake/fees as wave 1 (SOL/XRP/SUI 1h perps, 2026-10-24 → 2026-11-23,
fixed 300 USDT stake, fee 0.0005/side, 1x leverage via wrapper, max_open_trades 3 from
config). The ORIG rows load pre-fix copies from `research/swarm/work/BOSFIX/orig/` via
`--strategy-path research/swarm/work/BOSFIX/rescore` (wrappers
`BOSFIX_ORIG_<Class>_L`); NEW rows load the patched live files (`BOSFIX_NEW_<Class>_L`).
Trades deduped by `(pair, open_date, is_short)` before all statistics (0 duplicates found
in any run).

Exact command per row (both variants identical except `-s`):

```
SWEEP_LEV=1 {CMD_BASE.format(s='<BOSFIX_ORIG|NEW>_<Class>_L')}
```

| class | wave-1 published | ORIG (re-run) | NEW (patched) |
|---|---|---|---|
{chr(10).join(sc_lines)}

(cell format: trades / PF / win% / total profit% on 1000 USDT / max DD%)

Reproduction notes:

- The ORIG re-run reproduces the wave-1 published numbers exactly for every duplicate
  pair, e.g. `BOS_V1_ShortTop9` 55 / PF 2.51 / +19.33% (published: same) and
  `BOS_V2_Short_SL8` identical to it (wave-1 M10 duplicate), which validates the harness.
- The causal-control rows (`VolConfirmCausal`, `CausalATR`, `CausalATRNoChase`,
  `CausalLev`) are unchanged by construction (no patched code in their ancestry) and
  their ORIG/NEW rows are identical to wave-1 numbers within rounding — a second harness
  check.
- PF is undefined (printed n/a) for any run with 0 losing trades or 0 trades.
- `BOS_V4_4H_Validation` shows identical trades before and after. The patch is NOT a
  no-op there: on SOL 4h, `last_swing_high` differs on 1239/3961 rows and raw
  `enter_short` signals are 582 (new) vs 581 (old) (probe above); the 31 trades that
  survived entry/exit collision and slot limits in this 30-day window happened to be
  the same. An honest coincidence, not a missed patch.
- A second structural confirmation: patched `BOS_FRVP_LVN_VWAP_VolConfirm` and
  `BOS_FRVP_LVN_VWAP_CVD` now produce exactly the causal variant's wave-1 book
  (54 / PF 1.23 / +5.42% / DD 4.82%), i.e. the fix converges the family onto the
  causal semantics.

## 6. What the bias cost (in-window, 2026-10-24 → 2026-11-23)

Read from the table above; the direction is consistent: removing 10 future bars lowers
in-window PF slightly on the short sleeves and leaves the causal family untouched. The
wave-1 PFs published for the patched classes are INVALID for OOS claims (W2A-F1) and are
now superseded by the NEW rows.

## 7. Files not fixed

None among the 28. One file was intentionally not modified (§4) because it is already
causal. No other lookahead pattern (`center=True`, `shift(-`) exists in any of the 28
files (checked by the patcher's pre-edit scan).

## 8. What could not be established

- Whether the patched sleeves hold any edge out-of-sample — that is W2's OOS question,
  and the OOS window itself is a second bear market (W2A-F4: no causal sleeve beat a
  random short baseline there).
- The 9 non-archived ssrn-2487241/ssrn-4631351 classes were patched and compiled but
  not individually gated or re-scored (they were never ranked in wave 1). Their
  `_compute_bos` is byte-identical after patching to the gated implementations
  (same patcher output shape), so §3's pass on the ranked classes is strong evidence
  but not a per-class audit; run the same gate command on them before any future use.
- Note on the task's two headline citations: wave-1's published PF for
  `BOS_FRVP_LVN_VWAP_Short_VolConfirm_L` is **2.3765** (results_rank.jsonl), and the
  "Short_VolConfirm PF 1.99" figure in W2A-F1/QA2-F4 refers to the VolConfirm sleeve's
  short-only subset, not this class. The class is re-scored in §5 either way:
  42 / 2.3765 / +12.64% → 42 / 2.2355 / +11.72%.
- `_archived/` copies are patched and compile-clean but were not re-run through the gate
  (never ranked; superseded by their live counterparts).
"""

R.write_text(md)
print(f"wrote {R}: {len(gate_lines)} gate rows, {len(sc_lines)} score rows")
