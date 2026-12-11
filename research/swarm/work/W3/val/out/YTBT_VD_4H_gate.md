SIMULATION ONLY — W3-VAL gate run 2026-11-23T20:21:09.979398+00:00
candidate: YTBT_VD_4H  class YTBT_VD_4H
window: 2025-02-01T00:00:00Z -> 2026-10-23T00:00:00Z (export: research/swarm/work/YTBT/runs/YTBT_VD_4H/*.zip)
trades loaded: 54 (longs 31, shorts 23), freqtrade PF 1.709

THRESHOLDS (pre-registered): {"la_min_trades": 10, "boot_n": 10000, "boot_ci": 95.0, "bh_q": 0.1, "dsr_min": 0.95, "pbo_max": 0.3, "cscv_S": 16, "cpcv_groups": 6, "cpcv_k": 2, "cpcv_embargo_bars": 24, "embargo_days": 7, "regime_min_n": 30, "stress_fee_mult": 2.0, "stress_slip_bp": 10, "funding_q": 0.9, "min_trades": 100, "min_losers": 20, "min_months": 6}

==== GATES ====
-- G1 lookahead
   -> PASS

-- G2 beats-random
  vs rs: n 23/58 diff +6.081% CI[-1.958,+15.304]
  vs rd: n 54/83 diff +3.669% CI[-1.340,+9.155]
   -> FAIL

-- G3 BH-family
  family trials counted m=10 from 1 jsonl files
    results.jsonl: 10 rows
  Welch p=0.1791; best-case(rank-1) q_BH=1 vs q=0.1
   -> FAIL

-- G4 DSR/PSR
  per-trade SR=0.1844 V[SR_n]=0.00604 (n_var=10) N=10 PSR(0)=0.9562 DSR=0.7171
   -> FAIL

-- G5 PBO-CSCV
  CSCV S=16 T=21 blocks x 10 variants -> PBO=0.352 (max 0.3)
   -> FAIL

-- G6 WF/CV-split
  no tuning window declared -> FAIL (cannot certify OOS)
  CPCV: phi=5 paths, embargo 24h, purged trades total 270
   -> FAIL

-- G7 per-regime
  trend_up   n=   0 mean=+nan% base_n=27 diff_CI=n/a
  trend_down n=  12 mean=+2.725% base_n=11 diff_CI=[-20.365, 12.737]
  range      n=  11 mean=+10.754% base_n=20 diff_CI=[-6.048, 23.773]
   -> NOT_EVALUATED

-- G8 cost-stress
  as_exported (identity check)                 mean=  +2.748% PF=1.756
  fee x2                                       mean=  +2.648% PF=1.715
  fee x2 + slip 5bp                            mean=  +2.548% PF=1.675
  fee x2 + slip 10bp + fund q90 (BASE)         mean=  +1.929% PF=1.486
  fee x2 + slip 20bp + fund q90                mean=  +1.729% PF=1.421
  identity max|recon-pr|=7.47e-04
   -> PASS

-- G9 sample
  trades=54/100 losers=38/20 months=17/6
   -> FAIL

==== GATE TABLE ====
gate               status         detail
G1 lookahead       PASS           has_bias=No rc=0 209.9s 'YTBT_VD_4H: no bias detected' (min/targeted trades 10)
G2 beats-random    FAIL           {"rs": {"cand_n": 23, "base_n": 58, "cand_subset": "shorts", "base_subset": "shorts", "diff_pct": 6.081, "ci_pct": [-1.958, 15.304]}, "rd": {"cand_n": 54, "base_n": 83, "cand_subset": "all", "base_subset": "all", "diff_pct": 3.669, "ci_pct": [-1.34, 9.155]}}
G3 BH-family       FAIL           {"m": 10, "p": 0.17907, "q_bh_rank1": 1.0, "q": 0.1, "note": "rank-1 assumption: PASS here would still need the full family p-vector; FAIL at rank 1 is definitive (q only grows with rank)."}
G4 DSR/PSR         FAIL           {"sr_per_trade": 0.1844, "psr0": 0.9562, "dsr": 0.7171, "n_trials": 10, "var_sr": 0.006043, "n_variants_used": 10, "dsr_min": 0.95}
G5 PBO-CSCV        FAIL           {"pbo": 0.352, "S": 16, "T_blocks": 21, "n_variants": 10, "n_combinations": 12870, "block_type": "month"}
G6 WF/CV-split     FAIL           {"tuning_window": null, "eval_start": "2025-02-01", "embargo_days": 7, "phi_paths": 5.0, "n_splits": 15, "n_groups": 6, "k_test": 2, "embargo_bars": 24, "dropped_total": 270, "median_train": 33, "median_test": 19}
G7 per-regime      NOT_EVALUATED  {"cells": {"trend_up": {"n": 0, "base_n": 27, "base_mean_pct": -3.578}, "trend_down": {"n": 12, "mean_pct": 2.725, "base_n": 11, "base_mean_pct": 4.99, "diff_ci_pct": [-20.365, 12.737]}, "range": {"n": 11, "mean_pct": 10.754, "base_n": 20, "base_mean_pct": 3.488, "diff_ci_pct": [-6.048, 23.773]}}, "min_n": 30, "longs_excluded": 31, "note": "shorts scored vs random-short baseline, same regime rule"}
G8 cost-stress     PASS           {"ladder": [{"stress": "as_exported (identity check)", "mean_pct": 2.748, "pf": 1.756, "n_losers": 38}, {"stress": "fee x2", "mean_pct": 2.648, "pf": 1.715, "n_losers": 38}, {"stress": "fee x2 + slip 5bp", "mean_pct": 2.548, "pf": 1.675, "n_losers": 38}, {"stress": "fee x2 + slip 10bp + fund q90 (BASE)", "mean_pct": 1.929, "pf": 1.486, "n_losers": 38}, {"stress": "fee x2 + slip 20bp + fund q90", "mean_pct": 1.729, "pf": 1.421, "n_losers": 38}], "identity_max_err": 0.000747390565820294, "funding_q90_by_pair": {"SOL": 0.000112, "SUI": 0.0001, "XRP": 0.0001}}
G9 sample          FAIL           {"trades": 54, "losers": 38, "months": 17}

OVERALL: FAIL  (2 PASS, 6 FAIL, 1 NOT_EVALUATED)
