"""SIMULATION ONLY. Build one trade-level dataset from the last30 backtest zips.

Every row = one closed trade. Features are computed only from candles that had
CLOSED before entry (the entry candle's open is the decision point, so we use the
previous fully closed 1h bar and earlier) -> no lookahead.
"""
import glob, json, os, zipfile
import numpy as np, pandas as pd, talib

ROOT = os.path.expanduser("~/Downloads/Algotrading")
L30 = f"{ROOT}/research/last30"
OUT = f"{ROOT}/research/swarm/data"
os.makedirs(OUT, exist_ok=True)
DATA = f"{ROOT}/user_data/data/binance/futures"
PAIRS = ["SOL", "XRP", "SUI"]

CDL = ["CDLENGULFING", "CDLHAMMER", "CDLSHOOTINGSTAR", "CDLDOJI", "CDLHARAMI",
       "CDLMORNINGSTAR", "CDLEVENINGSTAR", "CDL3BLACKCROWS", "CDL3WHITESOLDIERS",
       "CDLINVERTEDHAMMER", "CDLHANGINGMAN", "CDLMARUBOZU", "CDLSPINNINGTOP",
       "CDLDARKCLOUDCOVER", "CDLPIERCING", "CDLBELTHOLD", "CDLLONGLINE", "CDLSHORTLINE"]


def candles(pair):
    d = pd.read_feather(f"{DATA}/{pair}_USDT_USDT-1h-futures.feather")
    d = d.sort_values("date").reset_index(drop=True)
    o, h, l, c, v = (d[k].values.astype(float) for k in ["open", "high", "low", "close", "volume"])
    for f in CDL:
        d[f.lower()] = getattr(talib, f)(o, h, l, c)
    d["rsi14"] = talib.RSI(c, 14)
    d["atr_pct"] = talib.ATR(h, l, c, 14) / c * 100
    d["adx14"] = talib.ADX(h, l, c, 14)
    ema50, ema200 = talib.EMA(c, 50), talib.EMA(c, 200)
    d["dist_ema50_pct"] = (c / ema50 - 1) * 100
    d["ema50_gt_200"] = (ema50 > ema200).astype(int)
    d["ret_24h_pct"] = pd.Series(c).pct_change(24).values * 100
    d["ret_4h_pct"] = pd.Series(c).pct_change(4).values * 100
    d["vol_z20"] = ((pd.Series(v) - pd.Series(v).rolling(20).mean()) / pd.Series(v).rolling(20).std()).values
    rng = (h - l)
    d["body_frac"] = np.where(rng > 0, np.abs(c - o) / rng, 0)
    d["upper_wick_frac"] = np.where(rng > 0, (h - np.maximum(o, c)) / rng, 0)
    d["lower_wick_frac"] = np.where(rng > 0, (np.minimum(o, c) - l) / rng, 0)
    d["bar_dir"] = np.sign(c - o)
    # shift by 1: value at row i = last CLOSED bar before bar i opens
    feat = [x for x in d.columns if x not in ("date",)]
    d[feat] = d[feat].shift(1)
    return d.rename(columns={"open": "prev_open", "high": "prev_high", "low": "prev_low",
                             "close": "prev_close", "volume": "prev_volume"})


def funding(pair):
    p = f"{DATA}/{pair}_USDT_USDT-8h-funding_rate.feather"
    if not os.path.exists(p):
        return None
    f = pd.read_feather(p).sort_values("date")[["date", "open"]].rename(columns={"open": "funding_rate"})
    return f


def load_trades():
    rows = []
    for z in glob.glob(f"{L30}/runs/*/*/backtest-result-*.zip"):
        phase = z.split("/runs/")[1].split("/")[0]
        run = z.split("/")[-2]
        with zipfile.ZipFile(z) as zf:
            name = [n for n in zf.namelist() if n.endswith(".json") and not n.endswith("_config.json")][0]
            js = json.loads(zf.read(name))
        for strat, res in js.get("strategy", {}).items():
            for t in res.get("trades", []):
                t = dict(t)
                t.update(phase=phase, run=run, strategy=strat, zip=os.path.basename(z))
                rows.append(t)
    df = pd.DataFrame(rows)
    # keep the newest zip per run (rank dirs hold a stale pre-refresh run too)
    newest = df.groupby("run")["zip"].transform("max")
    return df[df.zip == newest].copy()


def main():
    tr = load_trades()
    keep = ["phase", "run", "strategy", "pair", "is_short", "leverage", "open_date", "close_date",
            "open_rate", "close_rate", "profit_ratio", "profit_abs", "trade_duration",
            "exit_reason", "enter_tag", "min_rate", "max_rate", "stake_amount", "funding_fees"]
    tr = tr[[k for k in keep if k in tr.columns]].copy()
    tr["open_date"] = pd.to_datetime(tr["open_date"], utc=True)
    tr["close_date"] = pd.to_datetime(tr["close_date"], utc=True)
    tr["sym"] = tr["pair"].str.split("/").str[0]
    sgn = np.where(tr["is_short"], -1, 1)
    # MFE / MAE in price % (direction-aware), then x leverage = % of margin
    tr["mfe_price_pct"] = np.where(tr["is_short"], (tr.open_rate - tr.min_rate) / tr.open_rate,
                                   (tr.max_rate - tr.open_rate) / tr.open_rate) * 100
    tr["mae_price_pct"] = np.where(tr["is_short"], (tr.max_rate - tr.open_rate) / tr.open_rate,
                                   (tr.open_rate - tr.min_rate) / tr.open_rate) * 100
    tr["win"] = (tr.profit_abs > 0).astype(int)
    tr["hour_utc"] = tr.open_date.dt.hour
    tr["weekday"] = tr.open_date.dt.dayofweek
    out = []
    for p in PAIRS:
        c = candles(p)
        sub = tr[tr.sym == p].sort_values("open_date")
        m = pd.merge_asof(sub, c, left_on="open_date", right_on="date", direction="backward",
                          tolerance=pd.Timedelta("1h"))
        f = funding(p)
        if f is not None:
            m = pd.merge_asof(m.sort_values("open_date"), f, left_on="open_date", right_on="date",
                              direction="backward", suffixes=("", "_f"))
        out.append(m)
    full = pd.concat(out, ignore_index=True)
    full = full.drop(columns=[c for c in full.columns if c.startswith("date")], errors="ignore")
    for f in CDL:  # pattern sign relative to trade direction: +100 = pattern agrees with trade
        col = f.lower()
        full[col + "_aligned"] = np.sign(full[col]) * np.where(full.is_short, -1, 1)
    full.to_csv(f"{OUT}/trades.csv", index=False)
    lev1 = full[full.leverage.round() == 1]
    lev1.to_csv(f"{OUT}/trades_lev1.csv", index=False)
    cols = pd.DataFrame({"column": full.columns, "dtype": [str(x) for x in full.dtypes],
                         "nonnull": full.notna().sum().values})
    cols.to_csv(f"{OUT}/columns.csv", index=False)
    print("trades", len(full), "lev1", len(lev1), "strategies", full.strategy.nunique(),
          "runs", full.run.nunique(), "feature_null_rows", int(full["rsi14"].isna().sum()))
    print(full.groupby(["phase"]).size().to_dict())


if __name__ == "__main__":
    main()
