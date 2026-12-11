from freqtrade.strategy.interface import IStrategy
import talib.abstract as ta


class ProbeBare(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = '1h'
    can_short = False
    startup_candle_count = 200
    minimal_roi = {"0": 0.10, "60": 0.06, "240": 0.04, "720": 0.02, "1440": 0.01}
    stoploss = -0.06
    trailing_stop = True
    trailing_stop_positive = 0.025
    trailing_stop_positive_offset = 0.04
    trailing_only_offset_is_reached = True
    process_only_new_candles = True
    order_types = {"entry": "limit", "exit": "market", "stoploss": "market", "stoploss_on_exchange": False}
    order_time_in_force = {"entry": "GTC", "exit": "GTC"}

    def leverage(self, pair, current_time, current_rate, proposed_leverage, max_leverage, entry_tag, side, **kwargs):
        return 1.0

    def populate_indicators(self, dataframe, metadata):
        dataframe['ema200'] = ta.EMA(dataframe, timeperiod=200)
        return dataframe

    def populate_entry_trend(self, dataframe, metadata):
        dataframe['enter_long'] = 0
        dataframe.loc[dataframe.index[240::60], 'enter_long'] = 1
        dataframe.loc[dataframe.index[240::60], 'enter_tag'] = 'forced'
        return dataframe

    def populate_exit_trend(self, dataframe, metadata):
        return dataframe
