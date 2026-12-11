SIMULATION ONLY

# W3-KRONOS — Kronos audit and gate specification

Authorship: written by the parent (Elephant) from the W3-KRONOS child's returned findings
(deleg_f9fa26f2 task-3). The child halted before writing this file after one of its
commands was denied. The parent re-checked the headline numbers against the raw logs in
`work/W3/kronos/logs/` before writing: 1283 trades, +168.80%, -50.03%, -49.605% and every
line of `skill_analysis.txt` match. The paper author list was not retrieved (left open).
Child transcript: ~/.hermes/cache/delegation/live/deleg_f9fa26f2/task-3.log

## Verdicts

| Claim | Verdict | Reason |
|---|---|---|
| Kronos_RiskManaged +168.8% / 1283 trades / DD 10.5% (May 2026) | INVALID | No Kronos model inside; centered-pivot lookahead; the causal fix gives -50.0%, about the same as random |
| Kronos_Filtered / Full / CandlePattern | INVALID | Same lookahead family, plus a full-sample `atr_rank` percentile and `regime_*` |
| VectorOmni_Kronos_v2 has 0 entries (QA3) | VALID, dead | Entries fire on the same bar as exits, so freqtrade drops them; no model inside. Retire it. |
| The Kronos forecast adds information beyond momentum | Refuted in the tested window, otherwise UNVERIFIED | Tested on SUI, n=75 (F6) |
| The paper's benchmark claims (RankIC etc.) | UNVERIFIED | Not re-run here |

## Findings

**W3K-F1 — The "Kronos_*" strategies never use the Kronos model. [CONFIRMED]**
- The files are `user_data/strategies/kronos_chromadb/Kronos_{RiskManaged,Filtered,Full,CandlePattern}.py`.
- They import nothing from `~/kronos`. A grep for `KronosPredictor|NeoQuasar|from model import` returns 0 hits.
- They are plain Bollinger/EMA/RSI/ATR technical-analysis strategies:
  - "Kronos" in them means TA-Lib candle patterns.
  - "ChromaDB" means hardcoded UTC hour masks plus a full-sample ATR percentile rank (`kronos_indicators.py:78-128`).
- Nothing in the repo uses the real model (`~/kronos/Kronos/model/kronos.py`, Kronos-small plus Tokenizer-base).

**W3K-F2 — The May headline reproduces exactly, and it uses future data. [CONFIRMED]**
- Re-running the May-17 command (config_spot.json, 20180101-20260517, 9 spot pairs) gives 1283 trades, +168.80%, 70.6% win rate and 10.51% drawdown. This matches `kronos_results_20260517_074800.json`.
- The strategy code embedded in the May-17 results has the same md5 as today's files, apart from import paths.
- `freqtrade lookahead-analysis` over 20240101-20260517 flags all four strategies as biased:
  - `pivot_high/pivot_low` use `rolling(5, center=True)`, which reads 2 future bars.
  - Entries use `dist_to_support/resistance`, which are derived from those pivots.
- Logs: `logs/rerun_riskmanaged.log`, `logs/lookahead_riskmanaged.log`, `logs/lookahead_rest.log`.

**W3K-F3 — With the lookahead removed, +168.8% becomes -50.0%, about the same as random. [CONFIRMED]**
- `Kronos_RiskManaged_Causal` changes only two things: `rolling(5)` without `center=True`, and no `bfill` on vwap.
  - Result: 158 trades, -50.03%, 48.7% win rate.
  - Lookahead-analysis: no bias (`logs/causal_run.log`, `logs/lookahead_causal.log`).
- `KronosRand_RiskManaged` is a random-entry twin with the same exits and the same entry frequency (3.17% of bars).
  - Result: 119 trades, -49.6%, 46.2% win rate (`logs/rand_twin.log`).
- The whole headline came from the lookahead. It is also a long-only spot strategy, so it does not apply to the short book.

**W3K-F4 — VectorOmni_Kronos_v2 really does produce 0 trades. [CONFIRMED]**
- Replayed on SOL/XRP/SUI 1h, 2026-10-23 to 11-23: `enter_long` fires 0/0/2 times.
- Both entries fire on the same bar as `exit_long`, so freqtrade drops them.

**W3K-F5 — The real model only uses past data, and its training ends June 2024. [CONFIRMED]**
- `kronos.py:544-556` normalises using the input window only.
- `auto_regressive_inference` (lines 389-469) uses past bars plus future calendar features only.
- The paper (arXiv:2508.02739) says pre-training data runs to June 2024 and includes the Binance spot pairs.
- Our test windows start in Feb 2025 or later, so they do not overlap the training data.

**W3K-F6 — On unseen SUI data, the forecast is no better than momentum. [CONFIRMED, n=75]**
- Setup: a forecast every 12h from 2025-04-01 to 2025-05-08, using 256 past bars to predict 24 bars ahead, with past data only. Source: `logs/skill_analysis.txt`.

  | Horizon | Kronos direction correct | Kronos Spearman | Momentum (mom24) |
  |---|---|---|---|
  | 24h | 49.3% CI[38.7, 61.3] | +0.077 CI[-0.178, +0.322] | 50.7% correct, Spearman -0.053 |
  | 4h | 46.7% CI[36.0, 57.3] | -0.035 CI[-0.267, +0.192] | — |

- Every confidence interval includes zero correlation or a 50% hit rate.
- When mom24 > 0 (n=43), Kronos was right 41.9% of the time, against 58.1% for momentum.
- Tested as a gate on a rising window where 59% of hours went up:
  - It blocked 31% of hours.
  - It blocked the wrong ones: the blocked hours went on to rise +1.07% on average, the unblocked hours +1.91%.
- Speed: 25.7 s per forecast on average (p50 18.4 s, p95 53.0 s) under contention; 20.65 s when the machine is idle.
- Note: W3_ALGO measured 219 s per 24-bar forecast. The two used different setups (context length, sampling, load) and have not been reconciled. Treat 20-220 s as the range.

**W3K-F7 — Gate design (written down, fails today). Do not implement.**
- Design:
  - Input: the last 256 closed 1h bars per pair.
  - Horizon: 24h.
  - Rule: block new shorts when the 24h forecast is above +2%.
  - Refresh: every 4h, costing about 62 CPU-s per hour.
- Test it must pass before use:
  - On the Apr-2025 SOL/SUI and Jul-2025 XRP rallies, block at least 60% of hours whose next 24h rose more than +3%.
  - The difference between gated and ungated PF must exclude 0 against a random baseline with matched direction.
- Measured today it fails (31%, and the wrong hours). The free mom24 > 0 alternative also fails.

## Open
- Paper author list not retrieved.
- Only one window was tested (SUI, Apr-May 2025). A second window is optional, and should only be run if another overlay shows a reason to revisit Kronos.
