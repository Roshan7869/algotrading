#!/usr/bin/env bash
# Stage 1 of the verification: V0 at 3x and 12x (leverage-override proof) + V1 at 3x (stop proof).
set -u
cd /home/roshan/Downloads/Algotrading || exit 1
S=research/trackA/scripts/run_one.sh
ATRP=user_data/strategies/ssrn-2147012_stat_arb_hft
WRAP=research/trackA/wrap

bash $S V0_bos_lev3  BosCausalLev $WRAP 3  2.0 &
bash $S V0_bos_lev12 BosCausalLev $WRAP 12 2.0 &
bash $S V1_atr_lev3  BOS_FRVP_LVN_VWAP_VolConfirmCausalATR $ATRP 3 2.0 &
wait
echo "stage1 done"
