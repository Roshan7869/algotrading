#!/usr/bin/env python3
"""W3-KRONOS: seconds per Kronos-small forecast on this CPU box (i5-5300U, 4 threads).

Single forecasts at the exact shapes the gate needs, printed as measured (flush).
SIMULATION ONLY — offline inference on local feather candles.
"""
import sys, time
import pandas as pd
import torch

sys.path.insert(0, "/home/roshan/kronos/Kronos")
from model import Kronos, KronosTokenizer, KronosPredictor  # noqa: E402

torch.set_num_threads(4)

FUT = ("/home/roshan/Downloads/Algotrading/user_data/data/binance/futures/"
       "SOL_USDT_USDT-1h-futures.feather")


def load():
    df = pd.read_feather(FUT).tail(600).copy()
    df = df.rename(columns={"date": "timestamps"})
    df["timestamps"] = pd.to_datetime(df["timestamps"]).dt.tz_localize(None)
    x = df[["open", "high", "low", "close", "volume"]].copy()
    x["amount"] = x["volume"] * x["close"]
    return x.reset_index(drop=True), df["timestamps"].reset_index(drop=True)


def main():
    tok = KronosTokenizer.from_pretrained("/home/roshan/kronos/weights/Kronos-Tokenizer-base")
    mdl = Kronos.from_pretrained("/home/roshan/kronos/weights/Kronos-small")
    pred = KronosPredictor(mdl, tok, device="cpu", max_context=512)
    x, ts = load()

    # (ctx, pred_len, sample_count) — cheap first, heavy last
    for ctx, pred_len, sc in [(256, 4, 1), (256, 4, 4), (256, 24, 1), (256, 24, 4)]:
        xw = x.iloc[-ctx:].reset_index(drop=True)
        xtw = ts.iloc[-ctx:].reset_index(drop=True)
        # future timestamps for pred_len bars at hourly cadence
        last_ts = ts.iloc[-1]
        ytw = pd.Series([last_ts + pd.Timedelta(hours=i + 1) for i in range(pred_len)])
        t0 = time.time()
        out = pred.predict(xw, xtw, ytw, pred_len=pred_len,
                            T=1.0, top_p=0.9, sample_count=sc, verbose=False)
        dt = time.time() - t0
        last_close = x["close"].iloc[-1]
        pred_ret = out["close"].iloc[-1] / last_close - 1
        print(f"single ctx={ctx} pred_len={pred_len:2d} sc={sc} sec={dt:7.2f} "
              f"pred_ret={pred_ret:+.4f}", flush=True)

    # batched: B=32 series, pred_len=4, sc=1
    B = 32
    x_list, xt_list, yt_list = [], [], []
    ytw = pd.Series([ts.iloc[-1] + pd.Timedelta(hours=i + 1) for i in range(4)])
    for k in range(B):
        off = 600 - 256 - k  # staggered origins
        x_list.append(x.iloc[off:off + 256].reset_index(drop=True))
        xt_list.append(ts.iloc[off:off + 256].reset_index(drop=True))
        yt_list.append(ytw)
    t0 = time.time()
    outs = pred.predict_batch(x_list, xt_list, yt_list, pred_len=4,
                              T=1.0, top_p=0.9, sample_count=1, verbose=False)
    dt = time.time() - t0
    print(f"batch B={B} pred_len=4 sc=1 sec={dt:7.2f} "
          f"sec_per_series={dt / B:6.2f}", flush=True)


if __name__ == "__main__":
    main()
