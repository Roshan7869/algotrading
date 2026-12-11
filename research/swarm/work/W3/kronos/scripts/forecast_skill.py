#!/usr/bin/env python3
"""W3-KRONOS: causal forecast-skill test — Kronos-small vs naive momentum.

At each origin t (bar i = last CLOSED 1h candle), one forecast is made using
ONLY bars <= i. From the pred_len=24 output we read both horizons:
  4h:  pred = out.close[3]   vs realized close[i+4]/close[i]
  24h: pred = out.close[23]  vs realized close[i+24]/close[i]
Momentum baseline uses only past returns (close[i]/close[i-4] and /close[i-24]).

Appends one JSON line per origin to the given out file.
SIMULATION ONLY — offline inference on local feather candles.
"""
import sys, json, time
import pandas as pd
import torch

sys.path.insert(0, "/home/roshan/kronos/Kronos")
from model import Kronos, KronosTokenizer, KronosPredictor  # noqa: E402

torch.set_num_threads(4)

FUTDIR = "/home/roshan/Downloads/Algotrading/user_data/data/binance/futures"
CTX = 256
PRED_LEN = 24


def load(pair):
    sym = pair.split(":")[0].replace("/", "_")
    df = pd.read_feather(f"{FUTDIR}/{sym}_USDT-1h-futures.feather")
    df = df.rename(columns={"date": "timestamps"})
    df["timestamps"] = pd.to_datetime(df["timestamps"]).dt.tz_localize(None)
    df = df[["timestamps", "open", "high", "low", "close", "volume"]].reset_index(drop=True)
    df["amount"] = df["volume"] * df["close"]
    return df


def main():
    pair = sys.argv[1]            # e.g. "SUI/USDT:USDT"
    start = pd.Timestamp(sys.argv[2])   # first origin (bar date, naive UTC)
    end = pd.Timestamp(sys.argv[3])     # last origin (inclusive)
    step_h = int(sys.argv[4])           # hours between origins
    out_path = sys.argv[5]

    df = load(pair)
    tok = KronosTokenizer.from_pretrained("/home/roshan/kronos/weights/Kronos-Tokenizer-base")
    mdl = Kronos.from_pretrained("/home/roshan/kronos/weights/Kronos-small")
    pred = KronosPredictor(mdl, tok, device="cpu", max_context=512)

    origins = pd.date_range(start, end, freq=f"{step_h}h")
    n_done = 0
    for o in origins:
        # last context bar = the bar dated exactly `o` (covers [o, o+1h))
        idx = df.index[df["timestamps"] == o]
        if len(idx) == 0:
            continue
        i = idx[0]
        if i < CTX or i + PRED_LEN >= len(df):
            continue
        xw = df.iloc[i - CTX + 1: i + 1][["open", "high", "low", "close", "volume", "amount"]]
        xw = xw.reset_index(drop=True)
        xtw = df["timestamps"].iloc[i - CTX + 1: i + 1].reset_index(drop=True)
        ytw = pd.Series([o + pd.Timedelta(hours=k + 1) for k in range(PRED_LEN)])
        t0 = time.time()
        out = pred.predict(xw, xtw, ytw, pred_len=PRED_LEN, T=1.0, top_p=0.9,
                           sample_count=1, verbose=False)
        dt = time.time() - t0
        c = df["close"]
        rec = {
            "pair": pair,
            "origin": str(o),
            "last_close": float(c.iloc[i]),
            "pred4": float(out["close"].iloc[3] / c.iloc[i] - 1),
            "pred24": float(out["close"].iloc[PRED_LEN - 1] / c.iloc[i] - 1),
            "real4": float(c.iloc[i + 4] / c.iloc[i] - 1),
            "real24": float(c.iloc[i + PRED_LEN] / c.iloc[i] - 1),
            "mom4": float(c.iloc[i] / c.iloc[i - 4] - 1),
            "mom24": float(c.iloc[i] / c.iloc[i - 24] - 1),
            "sec": round(dt, 2),
        }
        with open(out_path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        n_done += 1
        print(f"{pair} {o}  pred24={rec['pred24']:+.4f} real24={rec['real24']:+.4f} "
              f"({dt:.1f}s, {n_done}/{len(origins)})", flush=True)


if __name__ == "__main__":
    main()
