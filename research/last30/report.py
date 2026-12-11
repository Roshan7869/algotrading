"""Rank + matrix report. SIMULATION ONLY."""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))


def load(phase):
    rs = {}
    p = f"{HERE}/results_{phase}.jsonl"
    if os.path.exists(p):
        for l in open(p):
            r = json.loads(l); rs[(r["strategy"], r["lev"])] = r
    return rs


def score_key(r):
    pf = r["pf_trade"] if r["pf_trade"] != float("inf") else 99
    return (r["trades"] >= 15, pf if r["trades"] >= 15 else -1, r["pnl_usdt"])


mode = sys.argv[1]
if mode == "rank":
    rs = [r for r in load("rank").values() if r["rc"] == 0]
    bad = [r for r in load("rank").values() if r["rc"] != 0]
    rs.sort(key=score_key, reverse=True)
    print(f"{'#':>2} {'strategy':42} {'n':>4} {'W':>3} {'WR%':>5} {'PFtr':>6} {'PnL%':>7} {'DD%':>6} {'L/S':>7}  per-pair PF(n)")
    for i, r in enumerate(rs, 1):
        pp = " ".join(f"{k}:{v['pf']}({v['n']})" for k, v in r["per_pair"].items())
        print(f"{i:>2} {r['strategy'][:-2]:42} {r['trades']:>4} {r['wins']:>3} {100*r['winrate']:>5.1f} {r['pf_trade']:>6.3f} {r['pnl_pct']:>7.2f} {r['max_dd_pct']:>6.2f} {r['longs']:>3}/{r['shorts']:<3}  {pp}")
    for r in bad:
        print("FAILED", r["strategy"], (r.get("err") or "")[-120:].replace("\n", " "))
    top = [r["strategy"] for r in rs if r["trades"] >= 15][:5]
    print("TOP5=" + ",".join(top))
else:
    rs = load("matrix")
    strats = []
    for (s, l) in rs:
        if s not in strats: strats.append(s)
    for s in strats:
        print(f"\n==== {s[:-2]}")
        print(f"{'lev':>4} {'n':>4} {'W':>3} {'WR%':>5} {'PFtr':>6} {'PFusd':>6} {'PnL%':>8} {'DD%':>6} {'worst%m':>8} {'>30%m':>6} {'liq':>4}  per-pair PnL USDT")
        for l in (1, 3, 6, 12, 18):
            r = rs.get((s, float(l)))
            if not r: print(f"{l:>4} missing"); continue
            if r["rc"]: print(f"{l:>4} ERR {r.get('err','')[-80:]}"); continue
            pp = " ".join(f"{k}:{v['pnl_usdt']:+.0f}({v['pf']})" for k, v in r["per_pair"].items())
            print(f"{l:>4} {r['trades']:>4} {r['wins']:>3} {100*r['winrate']:>5.1f} {r['pf_trade']:>6.3f} {r['pf_usd']:>6.3f} {r['pnl_pct']:>8.2f} {r['max_dd_pct']:>6.2f} {r['worst_trade_margin_pct']:>8.1f} {r['n_loss_gt30pct_margin']:>6} {r['liquidations']:>4}  {pp}  lev={r.get('trade_leverages')}")
