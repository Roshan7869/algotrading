"""Causal market-regime classifier (SIMULATION ONLY).

classify(df) -> pd.Series of regime labels.

Every input at bar t is computed from data available at the CLOSE of bar t
(rolling windows / EMAs / percentile ranks all look backwards only), so a
label is safe to use for a decision taken at that bar's close or later.

Regime vocabulary (component -> values):
  trend   : trend_up | trend_down | range
  vol     : low_vol | high_vol        (rv24 vs its trailing 30-day median)
  funding : fund_pos | fund_neg       (last settled 8h funding print, ffilled)

Composite label = "trend|vol|funding"  e.g. "trend_down|high_vol|fund_neg".

Funding data here is SPARSE (one row per 8h settlement, 00/08/16 UTC), so it is
forward-filled onto the 1h grid: a bar uses the most recent print that had
already settled. No future print is ever used.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import talib

# ----------------------------------------------------------------------------- params
EMA_FAST, EMA_SLOW = 50, 200
ADX_N = 14
ADX_TREND = 20.0          # ADX >= 20 required for a directional trend label
RV_WIN = 24               # hours in realised-vol window
RV_RANK_WIN = 24 * 30     # trailing window used for the vol percentile (30d)
MIN_HISTORY = EMA_SLOW + 50


def _as_frame(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    if "date" in d.columns:
        d["date"] = pd.to_datetime(d["date"], utc=True)
        d = d.set_index("date")
    d = d.sort_index()
    for c in ("open", "high", "low", "close", "volume"):
        if c not in d.columns:
            raise KeyError(f"missing column {c}")
    return d


def funding_series(ohlcv_index: pd.DatetimeIndex,
                   funding: pd.DataFrame | pd.Series | None) -> pd.Series:
    """Map sparse 8h funding prints onto the hourly grid, past-only."""
    if funding is None:
        return pd.Series(0.0, index=ohlcv_index, name="funding_rate")
    f = funding.copy()
    if isinstance(f, pd.DataFrame):
        col = "open" if "open" in f.columns else f.columns[-1]
        if "date" in f.columns:
            f["date"] = pd.to_datetime(f["date"], utc=True)
            s = pd.Series(f[col].to_numpy(float), index=f["date"].to_numpy())
        else:
            s = pd.Series(f[col].to_numpy(float), index=pd.to_datetime(f.index, utc=True))
    else:
        s = f.astype(float)
        s.index = pd.to_datetime(s.index, utc=True)
    s = s[~s.index.duplicated(keep="last")].sort_index()
    # reindex onto the union then ffill -> each bar sees only prints at or before it
    out = s.reindex(s.index.union(ohlcv_index)).ffill().reindex(ohlcv_index)
    out.name = "funding_rate"
    return out


def classify_frame(df: pd.DataFrame,
                   funding: pd.DataFrame | pd.Series | None = None,
                   btc: pd.DataFrame | None = None,
                   adx_trend: float = ADX_TREND,
                   rv_rank_win: int = RV_RANK_WIN) -> pd.DataFrame:
    """Return a frame with all regime components plus composite `regime`."""
    d = _as_frame(df)
    close = d["close"].to_numpy(float)
    high = d["high"].to_numpy(float)
    low = d["low"].to_numpy(float)

    ema_f = talib.EMA(close, EMA_FAST)
    ema_s = talib.EMA(close, EMA_SLOW)
    adx = talib.ADX(high, low, close, ADX_N)

    # 24h EMA slope, in % of price
    slope24 = pd.Series(ema_f, index=d.index).pct_change(24) * 100.0

    cs = pd.Series(close, index=d.index)
    logret = np.log(cs).diff()
    rv24 = logret.rolling(RV_WIN).std() * 100.0 * np.sqrt(24)   # daily vol, %
    # causal percentile rank of current rv24 within trailing window (past-only)
    vol_rank = rv24.rolling(rv_rank_win, min_periods=RV_WIN * 5).rank(pct=True)
    vol_rank = vol_rank.fillna(0.5)

    fund = funding_series(d.index, funding)

    # 4h structural trend, built from completed 4h buckets only
    o4 = d.resample("4h").agg({"open": "first", "high": "max", "low": "min",
                               "close": "last", "volume": "sum"}).dropna()
    c4 = o4["close"].to_numpy(float)
    e4f = talib.EMA(c4, 20)
    e4s = talib.EMA(c4, 50)
    trend4 = np.where(np.isnan(e4s), 0,
                      np.where((c4 > e4s) & (e4f > e4s), 1,
                               np.where((c4 < e4s) & (e4f < e4s), -1, 0)))
    # label a 4h bucket only once it has CLOSED -> shift by one bucket
    t4 = pd.Series(trend4, index=o4.index).shift(1)
    trend4h = t4.reindex(t4.index.union(d.index)).ffill().reindex(d.index).fillna(0.0)

    out = pd.DataFrame(index=d.index)
    out["close"] = d["close"]
    out["adx14"] = adx
    out["ema50_gt_200"] = (ema_f > ema_s).astype(float)
    out["rv24"] = rv24
    out["vol_rank"] = vol_rank
    out["funding_rate"] = fund
    out["trend4h"] = trend4h

    up = (close > ema_s) & (ema_f > ema_s) & (adx >= adx_trend) & (slope24.to_numpy() > 0)
    dn = (close < ema_s) & (ema_f < ema_s) & (adx >= adx_trend) & (slope24.to_numpy() < 0)
    trend = np.where(up, "trend_up", np.where(dn, "trend_down", "range"))

    vol = np.where(vol_rank.to_numpy() >= 0.5, "high_vol", "low_vol")
    fnd = np.where(fund.to_numpy() > 0, "fund_pos",
                   np.where(fund.to_numpy() < 0, "fund_neg", "fund_zero"))

    out["trend"] = trend
    out["vol"] = vol
    out["funding"] = fnd
    out["regime"] = out["trend"] + "|" + out["vol"] + "|" + out["funding"]
    # coarser fallbacks for small samples
    out["regime_trend_vol"] = out["trend"] + "|" + out["vol"]
    out["regime_trend"] = out["trend"]

    # BTC context (same-bar close of BTC 1h, strictly informational)
    if btc is not None:
        b = _as_frame(btc)
        bc = b["close"].to_numpy(float)
        bf = talib.EMA(bc, EMA_FAST)
        bs = talib.EMA(bc, EMA_SLOW)
        badx = talib.ADX(b["high"].to_numpy(float), b["low"].to_numpy(float), bc, ADX_N)
        bsl = pd.Series(bf, index=b.index).pct_change(24) * 100.0
        btr = np.where((bc > bs) & (bf > bs) & (badx >= adx_trend) & (bsl.to_numpy() > 0), "up",
                       np.where((bc < bs) & (bf < bs) & (badx >= adx_trend) & (bsl.to_numpy() < 0),
                                "down", "range"))
        out["btc_trend"] = pd.Series(btr, index=b.index).reindex(
            b.index.union(d.index)).ffill().reindex(d.index)
    return out


def classify(df: pd.DataFrame, **kw) -> pd.Series:
    """Public API: composite regime label per bar (past-only inputs)."""
    fr = classify_frame(df, **kw)
    s = fr["regime"].copy()
    s.iloc[:MIN_HISTORY] = np.nan          # not enough history for EMA200/ADX
    s.name = "regime"
    return s


if __name__ == "__main__":
    import sys
    p = sys.argv[1] if len(sys.argv) > 1 else \
        "user_data/data/binance/futures/SOL_USDT_USDT-1h-futures.feather"
    x = pd.read_feather(p)
    r = classify(x)
    print(r.value_counts(dropna=False).head(20).to_string())
