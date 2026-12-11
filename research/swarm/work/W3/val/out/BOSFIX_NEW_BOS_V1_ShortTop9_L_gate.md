SIMULATION ONLY — W3-VAL gate run 2026-11-23T19:07:06.803016+00:00
candidate: BOSFIX_NEW_BOS_V1_ShortTop9_L  class BOSFIX_NEW_BOS_V1_ShortTop9_L
window: 2026-10-24T00:00:00Z -> 2026-11-23T00:00:00Z (export: research/swarm/work/BOSFIX/rescore_runs/BOSFIX_NEW_BOS_V1_ShortTop9_L/*.zip)
trades loaded: 56 (longs 0, shorts 56), freqtrade PF 2.406

THRESHOLDS (pre-registered): {"la_min_trades": 10, "boot_n": 10000, "boot_ci": 95.0, "bh_q": 0.1, "dsr_min": 0.95, "pbo_max": 0.3, "cscv_S": 16, "cpcv_groups": 6, "cpcv_k": 2, "cpcv_embargo_bars": 24, "embargo_days": 7, "regime_min_n": 30, "stress_fee_mult": 2.0, "stress_slip_bp": 10, "funding_q": 0.9, "min_trades": 100, "min_losers": 20, "min_months": 6}

==== GATES ====
-- G1 lookahead
   -> PASS

-- G2 beats-random
  vs rs: n 56/28 diff +0.090% CI[-1.303,+1.441]
  vs rd: n 56/24 diff +5.890% CI[+3.910,+7.747]
   -> FAIL

-- G3 BH-family
  family trials counted m=98 from 6 jsonl files
    results_rank.jsonl: 16 rows
    results_matrix.jsonl: 25 rows
    results_smoke.jsonl: 1 rows
    results_rank_STALE_BTC.jsonl: 11 rows
    results.jsonl: 13 rows
    rescore_results.jsonl: 32 rows
  Welch p=0.9003; best-case(rank-1) q_BH=1 vs q=0.1
   -> FAIL

-- G4 DSR/PSR
  per-trade SR=0.3722 V[SR_n]=0.01993 (n_var=16) N=98 PSR(0)=0.9907 DSR=0.5401
   -> FAIL

-- G5 PBO-CSCV
  CSCV S=16 T=31 blocks x 16 variants -> PBO=0.307 (max 0.3)
   -> FAIL

-- G6 WF/CV-split
  eval_start 2026-10-24 vs tuning_end 2026-10-23 (gap 1d, need >= 7d)
  CPCV: phi=5 paths, embargo 24h, purged trades total 280
   -> FAIL

-- G7 per-regime
  trend_up   n=   1 mean=+2.684% base_n=0 diff_CI=n/a
  trend_down n=  45 mean=+0.928% base_n=22 diff_CI=[-1.135, 1.748]
  range      n=  10 mean=+1.802% base_n=6 diff_CI=[-4.169, 2.546]
   -> NOT_EVALUATED

-- G8 cost-stress
  as_exported (identity check)                 mean=  +1.114% PF=2.406
  fee x2                                       mean=  +1.014% PF=2.241
  fee x2 + slip 5bp                            mean=  +0.914% PF=2.085
  fee x2 + slip 10bp + fund q90 (BASE)         mean=  +0.773% PF=1.873
  fee x2 + slip 20bp + fund q90                mean=  +0.573% PF=1.612
  identity max|recon-pr|=7.38e-05
   -> PASS

-- G9 sample
  trades=56/100 losers=14/20 months=2/6
   -> FAIL

==== GATE TABLE ====
gate               status         detail
G1 lookahead       PASS           has_bias=No rc=0 118.8s 'BOSFIX_NEW_BOS_V1_ShortTop9_L: no bias detected' (min/targeted trades 10)
G2 beats-random    FAIL           {"rs": {"cand_n": 56, "base_n": 28, "cand_subset": "shorts", "base_subset": "shorts", "diff_pct": 0.09, "ci_pct": [-1.303, 1.441]}, "rd": {"cand_n": 56, "base_n": 24, "cand_subset": "all", "base_subset": "all", "diff_pct": 5.89, "ci_pct": [3.91, 7.747]}}
G3 BH-family       FAIL           {"m": 98, "p": 0.90031, "q_bh_rank1": 1.0, "q": 0.1, "note": "rank-1 assumption: PASS here would still need the full family p-vector; FAIL at rank 1 is definitive (q only grows with rank)."}
G4 DSR/PSR         FAIL           {"sr_per_trade": 0.3722, "psr0": 0.9907, "dsr": 0.5401, "n_trials": 98, "var_sr": 0.01993, "n_variants_used": 16, "dsr_min": 0.95}
G5 PBO-CSCV        FAIL           {"pbo": 0.3074, "S": 16, "T_blocks": 31, "n_variants": 16, "n_combinations": 12870, "block_type": "day"}
G6 WF/CV-split     FAIL           {"tuning_window": {"start": "2025-02-01T00:00:00Z", "end": "2026-10-23T00:00:00Z", "note": "wave-1 rank/hyperopt and the BOSFIX patch were selected on windows ending 2026-10-23 (reports/BOSFIX.md); the candidate is scored on the following 30d window. This candidate's own 30d window is ALSO the window its after-fix PF was first reported on -> NOT an independent holdout; recorded as such, gate FAILs it."}, "eval_start": "2026-10-24", "embargo_days": 7, "phi_paths": 5.0, "n_splits": 15, "n_groups": 6, "k_test": 2, "embargo_bars": 24, "dropped_total": 280, "median_train": 34, "median_test": 19}
G7 per-regime      NOT_EVALUATED  {"cells": {"trend_up": {"n": 1, "mean_pct": 2.684, "base_n": 0}, "trend_down": {"n": 45, "mean_pct": 0.928, "base_n": 22, "base_mean_pct": 0.58, "diff_ci_pct": [-1.135, 1.748]}, "range": {"n": 10, "mean_pct": 1.802, "base_n": 6, "base_mean_pct": 2.657, "diff_ci_pct": [-4.169, 2.546]}}, "min_n": 30, "longs_excluded": 0, "note": "shorts scored vs random-short baseline, same regime rule"}
G8 cost-stress     PASS           {"ladder": [{"stress": "as_exported (identity check)", "mean_pct": 1.114, "pf": 2.406, "n_losers": 14}, {"stress": "fee x2", "mean_pct": 1.014, "pf": 2.241, "n_losers": 14}, {"stress": "fee x2 + slip 5bp", "mean_pct": 0.914, "pf": 2.085, "n_losers": 14}, {"stress": "fee x2 + slip 10bp + fund q90 (BASE)", "mean_pct": 0.773, "pf": 1.873, "n_losers": 14}, {"stress": "fee x2 + slip 20bp + fund q90", "mean_pct": 0.573, "pf": 1.612, "n_losers": 16}], "identity_max_err": 7.376993543474486e-05, "funding_q90_by_pair": {"SOL": 0.000112, "SUI": 0.0001, "XRP": 0.0001}}
G9 sample          FAIL           {"trades": 56, "losers": 14, "months": 2}

OVERALL: FAIL  (2 PASS, 6 FAIL, 1 NOT_EVALUATED)
