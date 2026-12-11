# Track A — exact commands run

All commands were executed from `/home/roshan/Downloads/Algotrading` with the repo venv.
Simulation only: no `freqtrade trade`, no exchange keys, no edits to pre-existing configs, no
git state changes.

## A1 data audit

```
.venv/bin/python research/trackA/scripts/data_audit.py
```

## A4 verification

```
# lookahead gate, both new classes (SWEEP_LEV=12 ATR_K=2.0)
SWEEP_LEV=12 ATR_K=2.0 .venv/bin/freqtrade lookahead-analysis \
  -c research/trackA/config_sim.json \
  --strategy BOS_FRVP_LVN_VWAP_VolConfirmCausalATR \
  --strategy-path user_data/strategies/ssrn-2147012_stat_arb_hft \
  --timerange 20260201-20260517 --minimum-trade-amount 10 --targeted-trade-amount 10 \
  --lookahead-analysis-exportfilename research/trackA/results/la_CausalATR.json --no-color

SWEEP_LEV=12 ATR_K=2.0 .venv/bin/freqtrade lookahead-analysis \
  -c research/trackA/config_sim.json \
  --strategy BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase \
  --strategy-path user_data/strategies/ssrn-2147012_stat_arb_hft \
  --timerange 20260201-20260517 --minimum-trade-amount 10 --targeted-trade-amount 10 \
  --lookahead-analysis-exportfilename research/trackA/results/la_CausalATRNoChase.json --no-color

# independent truncation / causality check
.venv/bin/python research/trackA/scripts/truncation_check.py
```

## A5 leverage-invariance sweep (VALIDATION 20251104-20260517)

One run == one invocation of `research/trackA/scripts/run_one.sh`, which is:

```
SWEEP_LEV=<lev> ATR_K=<k> .venv/bin/freqtrade backtesting \
  -c research/trackA/config_sim.json --strategy <class> --strategy-path <dir> \
  --timerange 20251104-20260517 --cache none \
  --backtest-directory research/trackA/results/runs/<tag>
```

Launch scripts (per-run logs in `research/trackA/logs/<tag>.log`):

```
bash research/trackA/scripts/stage1.sh   # V0 lev3, V0 lev12 (override proof), V1 lev3 (stop proof)
bash research/trackA/scripts/stage2.sh   # remaining 10 runs, xargs -P 3
```

| tag | class | strategy-path | lev | ATR_K |
|---|---|---|---|---|
| V0_bos_lev3  | BosCausalLev | research/trackA/wrap | 3  | 2.0 |
| V0_bos_lev6  | BosCausalLev | research/trackA/wrap | 6  | 2.0 |
| V0_bos_lev12 | BosCausalLev | research/trackA/wrap | 12 | 2.0 |
| V0_bos_lev24 | BosCausalLev | research/trackA/wrap | 24 | 2.0 |
| V1_atr_lev3  | BOS_FRVP_LVN_VWAP_VolConfirmCausalATR | user_data/strategies/ssrn-2147012_stat_arb_hft | 3  | 2.0 |
| V1_atr_lev6  | BOS_FRVP_LVN_VWAP_VolConfirmCausalATR | user_data/strategies/ssrn-2147012_stat_arb_hft | 6  | 2.0 |
| V1_atr_lev12 | BOS_FRVP_LVN_VWAP_VolConfirmCausalATR | user_data/strategies/ssrn-2147012_stat_arb_hft | 12 | 2.0 |
| V1_atr_lev24 | BOS_FRVP_LVN_VWAP_VolConfirmCausalATR | user_data/strategies/ssrn-2147012_stat_arb_hft | 24 | 2.0 |
| V2_nochase_lev3  | BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase | user_data/strategies/ssrn-2147012_stat_arb_hft | 3  | 2.0 |
| V2_nochase_lev6  | BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase | user_data/strategies/ssrn-2147012_stat_arb_hft | 6  | 2.0 |
| V2_nochase_lev12 | BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase | user_data/strategies/ssrn-2147012_stat_arb_hft | 12 | 2.0 |
| V2_nochase_lev24 | BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase | user_data/strategies/ssrn-2147012_stat_arb_hft | 24 | 2.0 |

`BosCausalLev` is imported from `research/trackA/wrap/LevWrap.py` (verbatim copy of
`~/.hermes/cache/scratch/swarm/la/wrap/LevWrap.py`, kept inside the repo so the class name in the
table resolves to a file that ships with the results).

## A5 aggregation

```
.venv/bin/python research/trackA/scripts/analyse.py
```
