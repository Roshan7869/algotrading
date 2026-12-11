import inspect

from freqtrade.strategy import stoploss_from_absolute

print(inspect.signature(stoploss_from_absolute))
print(inspect.getsource(stoploss_from_absolute))

import freqtrade.optimize.backtesting as bt

src = inspect.getsource(bt)
pos = src.find("custom_stoploss")
print("=== backtesting custom_stoploss context ===")
print(src[max(0, pos - 3000):pos + 1500])
