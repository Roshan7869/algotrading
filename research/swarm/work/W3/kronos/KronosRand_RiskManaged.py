"""W3-KRONOS: random-entry twin of Kronos_RiskManaged.

Identical exits (minimal_roi, ATR custom_stoploss, bb_pctb custom_exit,
populate_exit_trend), identical config/pairs/timerange. Only the entry is
replaced by a seeded pseudo-random pick of ~0.25% of bars (density chosen to
match the real strategy's ~1283 trades on the same 9-pair 8y spot run).
SIMULATION ONLY — research/swarm local strategy, never used live.
"""
import numpy as np
from pandas import DataFrame

from freqtrade.strategy import IStrategy


class KronosRand_RiskManaged(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "1h"
    can_short: bool = False

    stoploss = -0.06
    trailing_stop = False
    use_custom_stoploss = True

    minimal_roi = {"0": 0.15, "60": 0.08, "240": 0.05, "720": 0.03, "1440": 0.01}

    process_only_new_candles = True
    startup_candle_count: int = 200
    order_types = {"entry": "limit", "exit": "market", "stoploss": "market",
                   "stoploss_on_exchange": False}
    order_time_in_force = {"entry": "GTC", "exit": "GTC"}

    ENTRY_P = 0.0317  # matched to Kronos_RiskManaged raw density (19934/629896 bars)

    def leverage(self, pair, current_time, current_rate, proposed_leverage,
                 max_leverage, entry_tag, side, **kwargs) -> float:
        return min(3, max_leverage)

    def informative_pairs(self):
        return []

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # identical indicator set to the parent (exits depend on bb_pctb/atr)
        import talib.abstract as ta
        import freqtrade.vendor.qtpylib.indicators as qtpylib
        bollinger = qtpylib.bollinger_bands(qtpylib.typical_price(dataframe), window=20, stds=2)
        dataframe["bb_lowerband"] = bollinger["lower"]
        dataframe["bb_middleband"] = bollinger["mid"]
        dataframe["bb_upperband"] = bollinger["upper"]
        dataframe["bb_pctb"] = ((dataframe["close"] - dataframe["bb_lowerband"])
                                / (dataframe["bb_upperband"] - dataframe["bb_lowerband"])
                                ).replace([np.inf, -np.inf], 0.5).fillna(0.5)
        dataframe["bb_width"] = ((dataframe["bb_upperband"] - dataframe["bb_lowerband"])
                                 / dataframe["bb_middleband"]
                                 ).replace([np.inf, -np.inf], 0).fillna(0)
        dataframe["ema_fast"] = ta.EMA(dataframe, timeperiod=9)
        dataframe["rsi"] = ta.RSI(dataframe, timeperiod=14)
        dataframe["volume_mean"] = ta.SMA(dataframe["volume"], timeperiod=20)
        dataframe["volume_ratio"] = (dataframe["volume"] / dataframe["volume_mean"]
                                     ).replace([np.inf, -np.inf], 1).fillna(1)
        dataframe["atr"] = ta.ATR(dataframe, timeperiod=14)
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # seeded pseudo-random entry, independent of any feature
        rng = np.random.default_rng(20260517)
        pick = rng.random(len(dataframe)) < self.ENTRY_P
        dataframe.loc[pick & (dataframe["volume"] > 0), ["enter_long", "enter_tag"]] = \
            (1, "rand_long")
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # identical to Kronos_RiskManaged
        dataframe.loc[
            (
                (dataframe["bb_pctb"] > 0.60) |
                ((dataframe["rsi"] > 60) & (dataframe["close"] < dataframe["ema_fast"])) |
                (dataframe["bb_width"] > dataframe["bb_width"].rolling(10).mean() * 2.5)
            ) & (dataframe["volume"] > 0),
            ["exit_long", "exit_tag"]
        ] = (1, "kronos_exit")
        return dataframe

    def custom_stoploss(self, pair, trade, current_time, current_rate,
                        current_profit, after_fill, **kwargs):
        # identical to Kronos_RiskManaged (ATR stop + ATR trail after +3%)
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if dataframe is None or len(dataframe) < 2:
            return self.stoploss
        last = dataframe.iloc[-1]
        atr = last.get("atr", 0)
        close = last.get("close", current_rate)
        if atr <= 0 or close <= 0:
            return self.stoploss
        atr_stop = max(min(atr * 2.5 / close, 0.12), 0.02)
        if current_profit > 0.03:
            trail = max(min(atr * 1.5 / close, 0.06), 0.01)
            return max(atr_stop, trail)
        return atr_stop

    def custom_exit(self, pair, trade, current_time, current_rate,
                    current_profit, **kwargs):
        # identical to Kronos_RiskManaged (bb_pctb beacon target)
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if len(dataframe) < 1:
            return None
        last_candle = dataframe.iloc[-1]
        bb_pctb = last_candle.get("bb_pctb", 0.5)
        if trade.is_short:
            if bb_pctb < 0.15:
                return "beacon_target_short"
        else:
            if bb_pctb > 0.85:
                return "beacon_target_long"
        return None
