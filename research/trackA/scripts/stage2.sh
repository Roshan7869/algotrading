#!/usr/bin/env bash
# Stage 2: remaining runs of the leverage-invariance sweep (VALIDATION window only).
set -u
cd /home/roshan/Downloads/Algotrading || exit 1
ATRP=user_data/strategies/ssrn-2147012_stat_arb_hft
WRAP=research/trackA/wrap

cat > research/trackA/scripts/runlist.txt <<EOF
V1_atr_lev3 BOS_FRVP_LVN_VWAP_VolConfirmCausalATR $ATRP 3 2.0
V1_atr_lev6 BOS_FRVP_LVN_VWAP_VolConfirmCausalATR $ATRP 6 2.0
V1_atr_lev12 BOS_FRVP_LVN_VWAP_VolConfirmCausalATR $ATRP 12 2.0
V1_atr_lev24 BOS_FRVP_LVN_VWAP_VolConfirmCausalATR $ATRP 24 2.0
V2_nochase_lev3 BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase $ATRP 3 2.0
V2_nochase_lev6 BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase $ATRP 6 2.0
V2_nochase_lev12 BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase $ATRP 12 2.0
V2_nochase_lev24 BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase $ATRP 24 2.0
V0_bos_lev6 BosCausalLev $WRAP 6 2.0
V0_bos_lev24 BosCausalLev $WRAP 24 2.0
EOF

xargs -P 3 -L 1 bash research/trackA/scripts/run_one.sh < research/trackA/scripts/runlist.txt
echo "stage2 done"
