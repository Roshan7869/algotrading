"""Debug wrapper v2: log the analyzed dataframe shape/date range seen by the strategy."""
import os
import sys

SDIR = "/home/roshan/Downloads/Algotrading/user_data/strategies/ssrn-2147012_stat_arb_hft"
sys.path.insert(0, SDIR)
from bos_frvp_lvn_vwap_vol_confirm_causal_atrstop import (  # noqa: E402
    BOS_FRVP_LVN_VWAP_VolConfirmCausalATR as ATR,
)

LOG = os.environ.get("DBG_LOG", "/tmp/dbg_stop.log")


class DbgATR2(ATR):
    def _pair_arrays(self, pair):
        seen = self._cache("_dbg_seen")
        out = super()._pair_arrays(pair)
        if pair not in seen:
            df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
            seen[pair] = True
            with open(LOG, "a") as f:
                f.write(
                    f"PAIR={pair} rows={len(df)} first={df['date'].iloc[0]} last={df['date'].iloc[-1]} "
                    f"atr_first_valid={df['atr'].dropna().iloc[0]!r} "
                    f"atr_at_100={df['atr'].iloc[100]!r} close_100={df['close'].iloc[100]!r} "
                    f"date_100={df['date'].iloc[100]} cached_len={out[0].shape[0] if out else None}\n"
                )
        return out
