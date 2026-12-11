#!/usr/bin/env bash
# Stage 3: rerun V1/V2 after the sliding-window cache fix (V0 rows are unaffected and kept).
set -u
cd /home/roshan/Downloads/Algotrading || exit 1
ATRP=user_data/strategies/ssrn-2147012_stat_arb_hft

cat > research/trackA/scripts/runlist3.txt <<EOF
V1_atr_lev3 BOS_FRVP_LVN_VWAP_VolConfirmCausalATR $ATRP 3 2.0
V1_atr_lev6 BOS_FRVP_LVN_VWAP_VolConfirmCausalATR $ATRP 6 2.0
V1_atr_lev12 BOS_FRVP_LVN_VWAP_VolConfirmCausalATR $ATRP 12 2.0
V1_atr_lev24 BOS_FRVP_LVN_VWAP_VolConfirmCausalATR $ATRP 24 2.0
V2_nochase_lev3 BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase $ATRP 3 2.0
V2_nochase_lev6 BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase $ATRP 6 2.0
V2_nochase_lev12 BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase $ATRP 12 2.0
V2_nochase_lev24 BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase $ATRP 24 2.0
EOF

xargs -P 3 -L 1 bash research/trackA/scripts/run_one.sh < research/trackA/scripts/runlist3.txt
echo "stage3 done"
