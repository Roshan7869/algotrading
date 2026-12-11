"""Debug wrapper: logs custom_stoploss inputs/outputs and any exception (not part of the deliverable)."""
import os
import sys
import traceback

SDIR = "/home/roshan/Downloads/Algotrading/user_data/strategies/ssrn-2147012_stat_arb_hft"
sys.path.insert(0, SDIR)
from bos_frvp_lvn_vwap_vol_confirm_causal_atrstop import (  # noqa: E402
    BOS_FRVP_LVN_VWAP_VolConfirmCausalATR as ATR,
)

LOG = os.environ.get("DBG_LOG", "/tmp/dbg_stop.log")


class DbgATR(ATR):
    def custom_stoploss(self, pair, trade, current_time, current_rate, current_profit,
                        after_fill=False, **kwargs):
        try:
            atr = self._atr_at_entry(pair, trade)
            best = self._best_close(pair, trade, current_time)
            ret = super().custom_stoploss(pair, trade, current_time, current_rate, current_profit,
                                          after_fill=after_fill, **kwargs)
            msg = (f"{pair} t={current_time} open={trade.open_date_utc} open_rate={trade.open_rate} "
                   f"cur={current_rate} atr={atr!r} best={best!r} prev_stop={trade.stop_loss} "
                   f"lev={trade.leverage} ret={ret!r}")
        except Exception as e:
            msg = f"{pair} t={current_time} EXCEPTION {type(e).__name__}: {e} | {traceback.format_exc().splitlines()[-3:]}"
            ret = None
        try:
            with open(LOG, "a") as f:
                f.write(msg + "\n")
        except Exception:
            pass
        return ret
