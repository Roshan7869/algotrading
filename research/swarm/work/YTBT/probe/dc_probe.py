"""Probe: why does the DC trail never fire? Instrument custom_stoploss on the
real backtest window for YTBT_DC_1H, logging stop prices vs lows/highs.
"""
import json
import os

from pandas import DataFrame

from freqtrade.strategy import IStrategy, stoploss_from_absolute

LOG = os.environ.get("YTBT_DC_LOG", "/tmp/ytbt_dc_probe.jsonl")


def _log(rec):
    with open(LOG, "a") as fh:
        fh.write(json.dumps(rec) + "\n")


class YTBT_DCProbe(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "1h"
    can_short = True
    startup_candle_count = 200
    stoploss = -0.99
    minimal_roi = {"0": 100.0}
    use_exit_signal = False
    use_custom_stoploss = True
    informative_pairs = [(p, "4h") for p in
                         ("SOL/USDT:USDT", "XRP/USDT:USDT", "SUI/USDT:USDT")]

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        import talib
        import pandas as pd
        df = dataframe.copy()
        hh20 = df["high"].rolling(20).max().shift(1)
        ll20 = df["low"].rolling(20).min().shift(1)
        adx = talib.ADX(df["high"].astype(float).to_numpy(), df["low"].astype(float).to_numpy(),
                        df["close"].astype(float).to_numpy(), timeperiod=14)
        import numpy as np
        tr = np.maximum.reduce([
            (df["high"] - df["low"]).to_numpy(),
            (df["high"] - df["close"].shift(1)).abs().to_numpy(),
            (df["low"] - df["close"].shift(1)).abs().to_numpy(),
        ])
        atr = talib.ATR(df["high"].astype(float).to_numpy(), df["low"].astype(float).to_numpy(),
                        df["close"].astype(float).to_numpy(), timeperiod=14)
        chop_den = (df["high"].rolling(14).max() - df["low"].rolling(14).min()).replace(0.0, np.nan)
        tr_rolling = df["close"].astype(float) * 0
        tr_s = pd.Series(tr, index=df.index).rolling(14).sum()
        chop = 100 * np.log10(tr_s / chop_den) / np.log10(14)
        ema50 = talib.EMA(df["close"].astype(float).to_numpy(), timeperiod=50)
        df["hh20"], df["ll20"] = hh20, ll20
        df["adx"] = adx
        df["atr"] = atr
        df["chop"] = chop
        df["ema50"] = ema50
        c = df["close"].astype(float)
        df["enter_long"] = ((c > hh20) & (adx > 20) & (chop < 40) & (c > ema50)).astype(int)
        df["enter_short"] = ((c < ll20) & (adx > 20) & (chop < 40) & (c < ema50)).astype(int)
        return df

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[dataframe["enter_long"] == 1, ["enter_long", "enter_tag"]] = (1, "dc_long")
        dataframe.loc[dataframe["enter_short"] == 1, ["enter_short", "enter_tag"]] = (1, "dc_short")
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        return dataframe

    def custom_stoploss(self, pair, trade, current_time, current_rate, current_profit,
                        after_fill, **kwargs):
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if df is None or len(df) < 1:
            return None
        closed = df.iloc[-1]
        cc = float(closed["close"])
        atr_now = closed.get("atr")
        if after_fill:
            _log({"t": str(current_time), "pair": pair, "short": trade.is_short,
                  "open_rate": trade.open_rate, "open_date": str(trade.open_date_utc),
                  "closed_date": str(closed["date"]), "closed_close": cc,
                  "atr": None if atr_now is None or atr_now != atr_now else float(atr_now),
                  "n_rows": int(len(df))})
            if not getattr(trade, "_ext", False):
                setattr(trade, "_ext", cc)
                setattr(trade, "_ext_set", True)
            return None
        if not getattr(trade, "_ext_set", False):
            return None
        atr_val = float(atr_now) if atr_now is not None and atr_now == atr_now else None
        if atr_val is None:
            return None
        if trade.is_short:
            ext = min(getattr(trade, "_ext", cc), cc)
            slp = ext + 3.0 * atr_val
        else:
            ext = max(getattr(trade, "_ext", cc), cc)
            slp = ext - 3.0 * atr_val
        setattr(trade, "_ext", ext)
        val = stoploss_from_absolute(slp, current_rate, trade.is_short, trade.leverage)
        if val <= 0:
            val = None
        if trade.open_date_utc.year >= 2026 and int(current_time.hour) == 0:
            _log({"live": 1, "t": str(current_time), "pair": pair, "short": trade.is_short,
                  "ext": ext, "slp": slp, "cur_rate": current_rate, "val": val})
        return val
