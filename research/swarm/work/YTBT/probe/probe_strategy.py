"""SIMULATION ONLY — probe: what does get_analyzed_dataframe serve inside
custom_exit / custom_stoploss during backtesting? Logs current_time vs the
dates of the last two served rows, plus after_fill calls, to a jsonl file.
Run: freqtrade backtesting -c <config> --strategy-path <this dir> -s YTBT_Probe
     --timerange 20250601-20250603 --cache none
"""
import json
import os

from pandas import DataFrame

from freqtrade.strategy import IStrategy

LOG = os.environ.get("YTBT_PROBE_LOG", "/tmp/ytbt_probe.jsonl")


def _log(rec):
    with open(LOG, "a") as fh:
        fh.write(json.dumps(rec) + "\n")


class YTBT_Probe(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "1h"
    can_short = True
    startup_candle_count = 50
    stoploss = -0.99
    minimal_roi = {"0": 100.0}
    use_exit_signal = True
    use_custom_stoploss = True

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # enter on every bar so a trade is open the whole window and
        # custom_exit/custom_stoploss fire every candle
        dataframe.loc[:, ["enter_short", "enter_tag"]] = (1, "probe")
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        return dataframe

    def custom_stoploss(self, pair, trade, current_time, current_rate, current_profit,
                        after_fill, **kwargs):
        if after_fill:
            df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
            _log({"call": "cs_after_fill", "pair": pair, "current_time": str(current_time),
                  "open_date": str(trade.open_date_utc), "n_rows": int(len(df)),
                  "last1": str(df.iloc[-1]["date"]) if len(df) else None,
                  "last2": str(df.iloc[-2]["date"]) if len(df) > 1 else None})
        return None

    def custom_exit(self, pair, trade, current_time, current_rate, current_profit,
                    **kwargs):
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        _log({"call": "custom_exit", "pair": pair, "current_time": str(current_time),
              "n_rows": int(len(df)),
              "last1": str(df.iloc[-1]["date"]) if len(df) else None,
              "last2": str(df.iloc[-2]["date"]) if len(df) > 1 else None})
        return None
