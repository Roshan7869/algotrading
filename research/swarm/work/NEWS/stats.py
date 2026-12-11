#!/usr/bin/env python3
"""NEWS supporting statistics — every number quoted in reports/NEWS.md comes from here.
SIMULATION ONLY. Read-only. Writes stats.json next to this file.

Run: .venv/bin/python research/swarm/work/NEWS/stats.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))


def wilson(p: float, n: int) -> tuple[float, float]:
    z = 1.96
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * (c - h), 1), round(100 * (c + h), 1)


def pf(x: pd.DataFrame) -> float:
    g = x.profit_ratio[x.profit_ratio > 0].sum()
    l = -x.profit_ratio[x.profit_ratio < 0].sum()
    return round(g / l, 3) if l else float("inf")


def census(news: pd.DataFrame) -> dict:
    inw = (news.ts >= A.WIN_START) & (news.ts <= A.WIN_END)
    w = news[inw]
    per = {}
    for src, g in news.groupby("source"):
        gw = w[w.source == src]
        per[src] = {"rows_total": int(len(g)), "rows_in_window": int(len(gw)),
                    "exact_in_window": int((gw.ts_precision == "exact").sum())}
    return {"rows_total": int(len(news)), "rows_in_window": int(len(w)),
            "rows_exact_in_window": int((w.ts_precision == "exact").sum()),
            "pct_exact_in_window": round(100 * float((w.ts_precision == "exact").mean()), 1),
            "unique_urls": int(news.url.nunique()), "publishers": int(news.publisher.nunique()),
            "per_source": per,
            "asset_mentions_in_window": {k: int(v) for k, v in
                                         w.assets_mentioned.explode().value_counts().items()}}


def trade_stats(news: pd.DataFrame) -> dict:
    t = pd.read_csv(A.TRADES)
    r = t[t.phase == "rank"].copy()
    r["open_ts"] = pd.to_datetime(r.open_date, utc=True)
    r["n_x"] = [len(A.news_near(news, row.sym, row.open_ts - A.TRADE_PRE, row.open_ts + A.TRADE_POST,
                                exact_only=True)) for row in r.itertuples()]
    r["n_d"] = [len(A.news_near(news, row.sym, row.open_ts - A.DAY, row.open_ts + A.TRADE_POST))
                for row in r.itertuples()]
    r["sent_x"] = [float(s.sentiment_score.mean()) if len(s) > 0 else np.nan
                   for s in (A.news_near(news, row.sym, row.open_ts - A.TRADE_PRE,
                                         row.open_ts + A.TRADE_POST, exact_only=True)
                             for row in r.itertuples())]

    ded = r.drop_duplicates(subset=["pair", "open_ts", "is_short"], keep="first")
    ded_worst = r.sort_values("profit_ratio").drop_duplicates(subset=["pair", "open_ts", "is_short"])

    L = r[r.profit_ratio < 0]
    W = r[r.profit_ratio >= 0]

    def rate(g):
        p = float((g.n_x > 0).mean())
        return {"p": round(p, 3), "ci": wilson(p, len(g)), "n": int(len(g))}

    fisher = st.fisher_exact([[int((L.n_x > 0).sum()), int((L.n_x == 0).sum())],
                              [int((W.n_x > 0).sum()), int((W.n_x == 0).sum())]])
    negL, negW = int((L.sent_x < -0.1).sum()), int((W.sent_x < -0.1).sum())
    fisher_neg = st.fisher_exact([[negL, len(L) - negL], [negW, len(W) - negW]])

    def filter_table(df, tag):
        out = [{"set": tag, "rule": "baseline", "n": int(len(df)), "winrate": round(float(df.win.mean()), 3),
                "PF": pf(df), "mean_profit_pct": round(float(df.profit_ratio.mean()) * 100, 3)}]
        for thr in (1, 2, 3):
            k = df[df.n_x < thr]
            out.append({"set": tag, "rule": f"skip if exact_news_pre>={thr}", "n": int(len(k)),
                        "winrate": round(float(k.win.mean()), 3), "PF": pf(k),
                        "mean_profit_pct": round(float(k.profit_ratio.mean()) * 100, 3)})
        return out

    longs = r[~r.is_short]
    cascade_long = longs[longs.ret_24h_pct <= -8]
    other_long = longs[longs.ret_24h_pct > -8]

    return {
        "n_rank_rows": int(len(r)), "n_unique_events": int(len(ded)),
        "n_dup_rows_removed": int(len(r) - len(ded)),
        "baseline": {"winrate": round(float(r.win.mean()), 3), "PF": pf(r),
                     "mean_profit_pct": round(float(r.profit_ratio.mean()) * 100, 3)},
        "dedup_baseline": {"winrate": round(float(ded.win.mean()), 3), "PF": pf(ded),
                           "mean_profit_pct": round(float(ded.profit_ratio.mean()) * 100, 3)},
        "news_before_entry": {"all": rate(r), "losers": rate(L), "winners": rate(W),
                              "fisher_p": float(f"{fisher.pvalue:.5g}"),
                              "fisher_neg_sent_p": float(f"{fisher_neg.pvalue:.5g}")},
        "per_symbol_loss_rate": {s: {"with_news": round(float(g[g.n_x > 0].profit_ratio.lt(0).mean()), 3),
                                     "n_with": int((g.n_x > 0).sum()),
                                     "without_news": round(float(g[g.n_x == 0].profit_ratio.lt(0).mean()), 3),
                                     "n_without": int((g.n_x == 0).sum())}
                                 for s, g in r.groupby("sym")},
        "filter_with_dupes": filter_table(r, "raw_749"),
        "filter_deduped": filter_table(ded, "dedup_260"),
        "worst10_dedup": ded_worst.head(10)[["strategy", "sym", "is_short", "open_ts", "profit_ratio",
                                             "exit_reason", "ret_24h_pct"]]
        .assign(open_ts=lambda d: d.open_ts.astype(str)).round(5).to_dict("records"),
        "cascade_long_check": {
            "longs_total": int(len(longs)), "longs_mean_profit_pct": round(float(longs.profit_ratio.mean()) * 100, 3),
            "longs_ret24_le_-8pct": int(len(cascade_long)),
            "longs_ret24_le_-8pct_winrate": round(float(cascade_long.win.mean()), 3),
            "longs_ret24_le_-8pct_mean_profit_pct": round(float(cascade_long.profit_ratio.mean()) * 100, 3),
            "longs_ret24_gt_-8pct_winrate": round(float(other_long.win.mean()), 3),
            "longs_ret24_gt_-8pct_mean_profit_pct": round(float(other_long.profit_ratio.mean()) * 100, 3),
        },
    }


def market_stats() -> dict:
    out = {}
    for s in A.SYMS:
        f = pd.read_feather(os.path.join(A.FUT, f"{s}_USDT_USDT-1h-futures.feather")).set_index("date").sort_index()
        w = f.loc[str(A.WIN_START):]
        out[s] = {"close_first": round(float(w.close.iloc[0]), 4), "close_last": round(float(w.close.iloc[-1]), 4),
                  "ret_30d_pct": round(100 * (float(w.close.iloc[-1]) / float(w.close.iloc[0]) - 1), 1),
                  "min": round(float(w.close.min()), 4), "max": round(float(w.close.max()), 4)}
    return out


def main() -> None:
    news = A.load_news()
    res = {"census": census(news), "market_30d": market_stats(),
           "fng": A.fng_table(), "trades": trade_stats(news)}
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1)[:6000])


if __name__ == "__main__":
    main()
