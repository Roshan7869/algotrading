#!/usr/bin/env python3
"""NEWS analysis — biggest 4h moves + worst rank-phase trades vs the news feed.
SIMULATION ONLY. Reads only; writes analysis.json under work/NEWS/.

Timing caveat handled here: Google News stamps many items with a bare
08:00:00 UTC placeholder (day resolution). Those rows carry ts_precision="day"
and are excluded from +-6h matching (kept for day-level tests).

Run: .venv/bin/python research/swarm/work/NEWS/analyze.py
"""
from __future__ import annotations

import json
import os
from datetime import timedelta

import numpy as np
import pandas as pd

ROOT = "/home/roshan/Downloads/Algotrading"
NEWS = os.path.join(ROOT, "research/swarm/news/news.jsonl")
FNG = os.path.join(ROOT, "research/swarm/news/fng.jsonl")
CTX = os.path.join(ROOT, "research/swarm/news/market_ctx.jsonl")
TRADES = os.path.join(ROOT, "research/swarm/data/trades.csv")
FUT = os.path.join(ROOT, "user_data/data/binance/futures")
OUT = os.path.join(ROOT, "research/swarm/work/NEWS")

WIN_START = pd.Timestamp("2026-10-24", tz="UTC")
WIN_END = pd.Timestamp("2026-11-23 23:59", tz="UTC")
SYMS = ["SOL", "XRP", "SUI"]
MOVE_PRE, MOVE_POST = timedelta(hours=6), timedelta(hours=6)
TRADE_PRE, TRADE_POST = timedelta(hours=6), timedelta(hours=1)
DAY = timedelta(hours=24)


def load_news() -> pd.DataFrame:
    df = pd.DataFrame([json.loads(l) for l in open(NEWS, encoding="utf-8")])
    df["ts"] = pd.to_datetime(df["ts_utc"], utc=True, format="ISO8601")
    if "ts_precision" not in df.columns:
        df["ts_precision"] = "exact"
    bad = (df.ts.dt.hour == 8) & (df.ts.dt.minute == 0) & (df.ts.dt.second == 0)
    df.loc[bad, "ts_precision"] = "day"
    df = df[(df.ts >= WIN_START - timedelta(days=2)) & (df.ts <= WIN_END + timedelta(days=1))]
    return df.sort_values("ts").reset_index(drop=True)


def load_4h(sym: str) -> pd.DataFrame:
    f = pd.read_feather(os.path.join(FUT, f"{sym}_USDT_USDT-1h-futures.feather"))
    f = f.set_index("date").sort_index()
    o = f.resample("4h", origin="epoch", label="right", closed="right").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
    o = o.dropna()
    o["ret_pct"] = o["close"].pct_change() * 100
    o["vol_z"] = (o["volume"] - o["volume"].rolling(180).mean()) / o["volume"].rolling(180).std()
    o["sym"] = sym
    return o[(o.index >= WIN_START) & (o.index <= WIN_END)]


def news_near(news: pd.DataFrame, sym, t0, t1, exact_only: bool = False,
              asset_only: bool = True) -> pd.DataFrame:
    sel = news[(news.ts >= t0) & (news.ts <= t1)]
    if exact_only:
        sel = sel[sel.ts_precision == "exact"]
    if asset_only and sym:
        sel = sel[sel.assets_mentioned.apply(lambda a: sym in a)]
    return sel


def describe(sub: pd.DataFrame, limit: int = 3) -> dict:
    if sub.empty:
        return {"n": 0, "mean_sent": None, "pos": 0, "neg": 0, "titles": []}
    s = sub.sentiment_score.astype(float)
    top = sub.reindex(sub.sentiment_score.abs().sort_values(ascending=False).index).head(limit)
    return {"n": int(len(sub)), "mean_sent": round(float(s.mean()), 3),
            "pos": int((s > 0.1).sum()), "neg": int((s < -0.1).sum()),
            "titles": [f"{r.ts:%m-%d %H:%M} [{r.sentiment_score:+.2f}] {str(r.title)[:110]}"
                       for r in top.itertuples()]}


def load_ctx() -> pd.DataFrame:
    if not os.path.exists(CTX):
        return pd.DataFrame()
    c = pd.DataFrame([json.loads(l) for l in open(CTX, encoding="utf-8")])
    c["ts"] = pd.to_datetime(c.ts_utc, utc=True, format="ISO8601")
    return c


def ctx_at(ctx: pd.DataFrame, sym: str, ts: pd.Timestamp) -> dict:
    if ctx.empty:
        return {}
    s = f"{sym}USDT"
    out = {}
    fr = ctx[(ctx.kind == "funding") & (ctx.sym == s) & (ctx.ts <= ts)].tail(1)
    if len(fr):
        out["funding_8h_bp"] = round(float(fr.funding_rate.iloc[0]) * 1e4, 3)
    oi = ctx[(ctx.kind == "open_interest") & (ctx.sym == s) & (ctx.ts <= ts)].sort_values("ts")
    if len(oi) >= 2:
        out["oi_4h_chg_pct"] = round(float(oi.oi_usd.iloc[-1] / oi.oi_usd.iloc[-2] - 1) * 100, 2)
    if len(oi) >= 7:
        out["oi_24h_chg_pct"] = round(float(oi.oi_usd.iloc[-1] / oi.oi_usd.iloc[-7] - 1) * 100, 2)
    return out


def part3(news: pd.DataFrame, ctx: pd.DataFrame) -> dict:
    frames = {s: load_4h(s) for s in SYMS}
    rets = pd.DataFrame({s: frames[s].ret_pct for s in SYMS})
    allbar = pd.concat(frames.values()).sort_values("ret_pct", key=np.abs, ascending=False)
    top_global = allbar.head(10)

    rows = []
    for ts, r in top_global.iterrows():
        pre_x = news_near(news, r.sym, ts - MOVE_PRE, ts, exact_only=True)
        post_x = news_near(news, r.sym, ts, ts + MOVE_POST, exact_only=True)
        wide_x = news_near(news, r.sym, ts - MOVE_PRE, ts + MOVE_POST, exact_only=True)
        day_lvl = news_near(news, r.sym, ts - DAY, ts + DAY)
        any_x = news_near(news, None, ts - MOVE_PRE, ts + MOVE_POST, exact_only=True, asset_only=False)
        peers = {s: round(float(rets.loc[ts, s]), 2) for s in SYMS if s != r.sym}
        same_dir = sum(1 for v in peers.values() if v * r.ret_pct > 0 and abs(v) >= 2.5)
        rows.append({"sym": r.sym, "ts_utc": ts.isoformat(), "ret_4h_pct": round(r.ret_pct, 3),
                     "open": round(r.open, 4), "close": round(r.close, 4),
                     "vol_z": round(r.vol_z, 2) if pd.notna(r.vol_z) else None,
                     **ctx_at(ctx, r.sym, ts),
                     "peers_same_dir_ge25pct": same_dir, "peers": peers,
                     "news_exact_pm6h": describe(wide_x),
                     "news_exact_pre_n": int(len(pre_x)), "news_exact_post_n": int(len(post_x)),
                     "news_day_pm24h": describe(day_lvl),
                     "news_any_exact_pm6h_n": int(len(any_x))})

    base = []
    for s, f in frames.items():
        ns = news_near(news, s, WIN_START, WIN_END)
        x = ns.set_index("ts").sentiment_score.resample("4h", origin="epoch", label="right").mean()
        j = pd.concat([f.ret_pct, x.rename("sent")], axis=1).dropna()
        cover_exact = [len(news_near(news, s, ts - MOVE_PRE, ts + MOVE_POST, exact_only=True)) > 0
                       for ts in f.index]
        base.append({"sym": s, "n_bars_4h": int(len(f)),
                     "n_bars_with_exact_news": int(sum(cover_exact)),
                     "pct_bars_with_exact_news": round(100 * float(np.mean(cover_exact)), 1),
                     "n_bars_news_and_ret": int(len(j)),
                     "corr_sent_4h": round(float(j.ret_pct.corr(j.sent)), 4) if len(j) > 5 else None})
    per_sym = {s: frames[s].reindex(frames[s].ret_pct.abs().sort_values(ascending=False).index)
               .head(10)[["open", "close", "ret_pct", "vol_z"]].round(3).reset_index()
               .assign(date=lambda d: d["date"].astype(str)).to_dict("records") for s in SYMS}
    return {"top10_global": rows, "per_symbol": per_sym, "baseline": base}


def part4(news: pd.DataFrame) -> dict:
    t = pd.read_csv(TRADES)
    r = t[t.phase == "rank"].copy()
    r["open_ts"] = pd.to_datetime(r.open_date, utc=True)
    r["close_ts"] = pd.to_datetime(r.close_date, utc=True)

    n_x, n_d, s_x = [], [], []
    for row in r.itertuples():
        a = news_near(news, row.sym, row.open_ts - TRADE_PRE, row.open_ts + TRADE_POST, exact_only=True)
        b = news_near(news, row.sym, row.open_ts - DAY, row.open_ts + TRADE_POST)
        n_x.append(len(a)); n_d.append(len(b))
        s_x.append(float(a.sentiment_score.mean()) if len(a) else np.nan)
    r["n_news_exact"] = n_x
    r["n_news_day"] = n_d
    r["sent_exact"] = s_x

    ded = r.sort_values("profit_ratio").drop_duplicates(subset=["pair", "open_ts", "is_short"])
    worst_ded = ded.head(10)
    raw_worst = r.nsmallest(10, "profit_ratio")

    def row_out(row, rank, tid):
        a = news_near(news, row.sym, row.open_ts - TRADE_PRE, row.open_ts + TRADE_POST, exact_only=True)
        b = news_near(news, row.sym, row.open_ts - DAY, row.open_ts + TRADE_POST)
        return {"rank": rank, "trade_id": int(tid), "strategy": row.strategy, "sym": row.sym,
                "dir": "short" if row.is_short else "long",
                "open_utc": str(row.open_ts), "close_utc": str(row.close_ts),
                "profit_ratio": round(float(row.profit_ratio), 5),
                "exit": row.exit_reason, "dur_min": int(row.trade_duration),
                "mae_pct": round(float(row.mae_price_pct), 2) if pd.notna(row.mae_price_pct) else None,
                "mfe_pct": round(float(row.mfe_price_pct), 2) if pd.notna(row.mfe_price_pct) else None,
                "rsi14_pre": round(float(row.rsi14), 1),
                "ret_4h_pre": round(float(row.ret_4h_pct), 2),
                "ret_24h_pre": round(float(row.ret_24h_pct), 2),
                "news_exact_pre": describe(a), "news_day_pm24h": describe(b)}

    ded_rows = [row_out(row, i + 1, idx) for i, (idx, row) in enumerate(worst_ded.iterrows())]
    raw_rows = [row_out(row, i + 1, idx) for i, (idx, row) in enumerate(raw_worst.iterrows())]

    losers = r[r.profit_ratio < 0]
    summary = {
        "n_rank_trades": int(len(r)), "n_unique_trade_events": int(len(ded)),
        "n_losers": int(len(losers)),
        "p_news_exact_pre_all": round(float((r.n_news_exact > 0).mean()), 3),
        "p_news_exact_pre_losers": round(float((losers.n_news_exact > 0).mean()), 3),
        "p_news_day_pre_all": round(float((r.n_news_day > 0).mean()), 3),
        "p_news_day_pre_losers": round(float((losers.n_news_day > 0).mean()), 3),
        "p_neg_sent_exact_all": round(float((r.sent_exact < -0.1).mean()), 3),
        "p_neg_sent_exact_losers": round(float((losers.sent_exact < -0.1).mean()), 3),
        "mean_sent_exact_all": round(float(r.sent_exact.mean()), 3),
        "mean_sent_exact_losers": round(float(losers.sent_exact.mean()), 3),
        "mean_profit_pct_with_exact_news": round(float(r[r.n_news_exact > 0].profit_ratio.mean()) * 100, 3),
        "mean_profit_pct_no_exact_news": round(float(r[r.n_news_exact == 0].profit_ratio.mean()) * 100, 3),
        "n_raw_worst_dupes": int(len(raw_worst) - len(raw_worst.drop_duplicates(subset=["pair", "open_ts", "is_short"]))),
        "long_share_of_worst10": round(float((ded.head(10).is_short == False).mean()), 2),
    }
    return {"worst10_dedup": ded_rows, "worst10_raw": raw_rows, "summary": summary}


def fng_table() -> dict:
    f = pd.DataFrame([json.loads(l) for l in open(FNG, encoding="utf-8")])
    f["ts"] = pd.to_datetime(f.ts_utc, utc=True, format="ISO8601")
    w = f[(f.ts >= WIN_START) & (f.ts <= WIN_END)].sort_values("ts")
    return {"n": int(len(w)),
            "first": w.iloc[0][["date", "value", "classification"]].to_dict(),
            "last": w.iloc[-1][["date", "value", "classification"]].to_dict(),
            "min": w.loc[w.value.idxmin(), ["date", "value", "classification"]].to_dict(),
            "max": w.loc[w.value.idxmax(), ["date", "value", "classification"]].to_dict(),
            "mean": round(float(w.value.mean()), 1)}


def main() -> None:
    news = load_news()
    ctx = load_ctx()
    inw = (news.ts >= WIN_START) & (news.ts <= WIN_END)
    res = {"window": [str(WIN_START), str(WIN_END)],
           "news_rows_total": int(len(news)),
           "news_rows_in_window": int(inw.sum()),
           "news_rows_exact_in_window": int((inw & (news.ts_precision == "exact")).sum()),
           "fng": fng_table(), "part3": part3(news, ctx), "part4": part4(news)}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "analysis.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)

    print("F&G 30d:", res["fng"])
    print("\n=== PART 3: top 10 |4h moves| SOL/XRP/SUI")
    for r in res["part3"]["top10_global"]:
        d, dd = r["news_exact_pm6h"], r["news_day_pm24h"]
        print(f"{r['ts_utc'][:16]} {r['sym']:<3} {r['ret_4h_pct']:>7.2f}% volz={r['vol_z']} "
              f"fund={r.get('funding_8h_bp')}bp oi4h={r.get('oi_4h_chg_pct')}% peers_same={r['peers_same_dir_ge25pct']} "
              f"| exact n={d['n']} (pre={r['news_exact_pre_n']},post={r['news_exact_post_n']}) sent={d['mean_sent']} "
              f"| day n={dd['n']} sent={dd['mean_sent']}")
        for t in d["titles"][:2]:
            print("      ", t)
    print("\nbaseline:", json.dumps(res["part3"]["baseline"]))
    print("\nper-symbol top10:")
    for s in SYMS:
        print(" ", s, [(r["date"][5:16], r["ret_pct"]) for r in res["part3"]["per_symbol"][s]])

    print("\n=== PART 4: worst 10 unique rank trades (deduped)")
    for r in res["part4"]["worst10_dedup"]:
        n, d = r["news_exact_pre"], r["news_day_pm24h"]
        print(f"{r['rank']:>2}. {r['sym']:<3} {r['dir']:<5} {r['open_utc'][:16]} "
              f"{r['profit_ratio']*100:>7.2f}% exit={str(r['exit'])[:20]:<20} ret4h_pre={r['ret_4h_pre']:>6} "
              f"exact n={n['n']:<2} sent={n['mean_sent']} | day n={d['n']}")
        for t in n["titles"][:2]:
            print("      ", t)
    print("\nsummary:", json.dumps(res["part4"]["summary"], indent=1))


if __name__ == "__main__":
    main()
