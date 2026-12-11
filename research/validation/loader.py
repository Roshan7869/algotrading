"""Loader for Freqtrade backtest trade exports (Track B input contract).

Reads the result JSON inside a Freqtrade backtest-result zip (via Python's
zipfile module; nothing is extracted to disk) or a plain result `.json`,
and returns a DataFrame with exactly the columns the Track B brief requires:

    pair, is_short, open_date, close_date, open_rate, close_rate,
    profit_ratio, profit_abs, exit_reason, leverage

Source schema: the `trades` array of a Freqtrade backtesting export
(`backtest-result-*.zip` / the JSON from `--export trades`), one record per
closed trade as written by freqtrade's backtesting engine.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pandas as pd

COLUMNS = [
    "pair", "is_short", "open_date", "close_date", "open_rate", "close_rate",
    "profit_ratio", "profit_abs", "exit_reason", "leverage",
]


def _read_result_json(path: Path) -> dict:
    """Parse the backtest-result JSON from a .zip (in-memory) or .json file.

    Inside a zip the result member is the *.json that is not the *_config.json
    sidecar and not .last_result.json; if several remain, the first in sorted
    order is used.
    """
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as zf:
            names = sorted(
                n for n in zf.namelist()
                if n.endswith(".json")
                and not n.endswith("_config.json")
                and n != ".last_result.json"
            )
            if not names:
                raise ValueError(f"no backtest result json inside {path}")
            with zf.open(names[0]) as fh:
                return json.load(fh)
    with open(path, "rb") as fh:
        return json.load(fh)


def load_trades(path, strategy=None) -> pd.DataFrame:
    """Load closed trades from a Freqtrade backtest export.

    Formula / mapping (per trade record of the export):
        pair        <- record['pair'] (str)
        is_short    <- record['is_short'] (bool)
        open_date   <- record['open_date']  parsed to timezone-aware UTC datetime
        close_date  <- record['close_date'] parsed to timezone-aware UTC datetime
        open_rate   <- record['open_rate'] (float, quote currency)
        close_rate  <- record['close_rate'] (float, quote currency)
        profit_ratio<- record['profit_ratio'] (float, return on stake, leverage included)
        profit_abs  <- record['profit_abs'] (float, absolute profit in stake currency)
        exit_reason <- record['exit_reason'] (str)
        leverage    <- record['leverage'] (float)

    Parameters
    ----------
    path : .zip (result zip; the JSON member is read in-memory via zipfile,
        nothing is unzipped to disk) or a .json produced by
        `freqtrade backtesting --export trades`.
    strategy : key inside data['strategy']; default the first strategy
        present in the document.

    Raises
    ------
    ValueError if the export holds a trade without close_date (an open trade):
    this loader is for closed-trade statistics.
    """
    path = Path(path)
    data = _read_result_json(path)
    strategies = data.get("strategy")
    if not strategies:
        raise ValueError(f"no 'strategy' section in {path}")
    if strategy is None:
        strategy = next(iter(strategies))
    if strategy not in strategies:
        raise ValueError(
            f"strategy {strategy!r} not in export {path.name}; "
            f"available: {list(strategies)}"
        )
    trades = strategies[strategy].get("trades", [])
    if not trades:
        return pd.DataFrame(columns=COLUMNS)
    if any(t.get("close_date") is None for t in trades):
        raise ValueError(
            "export contains a trade without close_date (open trade); "
            "this loader handles closed trades only"
        )
    df = pd.DataFrame(trades)
    out = pd.DataFrame({
        "pair": df["pair"].astype(str),
        "is_short": df["is_short"].astype(bool),
        "open_date": pd.to_datetime(df["open_date"], utc=True),
        "close_date": pd.to_datetime(df["close_date"], utc=True),
        "open_rate": df["open_rate"].astype(float),
        "close_rate": df["close_rate"].astype(float),
        "profit_ratio": df["profit_ratio"].astype(float),
        "profit_abs": df["profit_abs"].astype(float),
        "exit_reason": df["exit_reason"].astype(str),
        "leverage": df["leverage"].astype(float),
    })
    return out[COLUMNS]
