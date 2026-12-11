"""QA1: random-entry baseline for exit rules + time-split stability (SIMULATION ONLY)."""
import pandas as pd, numpy as np, os
import importlib.util

ROOT = os.path.expanduser("~/Downloads/Algotrading")
spec = importlib.util.spec_from_file_location("cs", f"{ROOT}/research/swarm/work/QA1/candles_sim.py")
# re-implement minimal pieces instead of re-running that module (it prints)
ded = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_unique.csv")
FEE = float(ded.fee_drag.mean())

def load(pair):
    d = pd.read_feather(f"{ROOT}/user_data/data/binance/futures/{pair}_USDT_USDT-1h-futures.feather")
    d = d.sort_values("date").reset_index(drop=True)
    c = d.close
    delta = c.diff(); gain = delta.clip(lower=0); loss = -delta.clip(upper=0)
    ag = gain.ewm(alpha=1/14, min_periods=14).mean(); al = loss.ewm(alpha=1/14, min_periods=14).mean()
    d["rsi"] = 100 - 100 / (1 + ag / al.replace(0, np.nan))
    h, l = d.high.values, d.low.values
    half = 10; n = len(d)
    is_sh = np.zeros(n, bool); is_sl = np.zeros(n, bool)
    for i in range(half, n - half):
        if h[i] == h[i-half:i+half+1].max(): is_sh[i] = True
        if l[i] == l[i-half:i+half+1].min(): is_sl[i] = True
    lsh = np.full(n, np.nan); lsl = np.full(n, np.nan); a = b = np.nan
    for i in range(n):
        if is_sh[i]: a = h[i]
        if is_sl[i]: b = l[i]
        lsh[i] = a; lsl[i] = b
    bull = (c.values > np.roll(lsh, 1)) & ~np.isnan(np.roll(lsh, 1))
    bear = (c.values < np.roll(lsl, 1)) & ~np.isnan(np.roll(lsl, 1))
    st = np.zeros(n, int); s = 0
    for i in range(n):
        if bull[i]: s = 1
        elif bear[i]: s = -1
        st[i] = s
    d["bos"] = st
    return d

C = {p: load(p) for p in ["SOL", "XRP", "SUI"]}

def sim_at(d, i0, rule, horizon=240):
    o = d.open.iat[i0]; stop = o * 1.08
    tp = o * (1 - rule["tp"] / 100) if rule.get("tp") else None
    arm, trail = rule.get("arm"), rule.get("trail")
    run_min = o; armed = False
    end = min(i0 + horizon, len(d) - 1)
    for i in range(i0, end + 1):
        hi, lo, cl = d.high.iat[i], d.low.iat[i], d.close.iat[i]
        if rule["mode"] == "signal" and i > i0:
            hit = (rule.get("rsi") is not None and d.rsi.iat[i] < rule["rsi"]) or (rule.get("bos") and d.bos.iat[i] == 1)
            if hit: return (o - cl) / o - FEE
        if hi >= stop: return (o - stop) / o - FEE
        if tp is not None and lo <= tp: return (o - tp) / o - FEE
        if arm is not None:
            if not armed and lo <= o * (1 - arm / 100): armed = True; run_min = lo
            if armed:
                run_min = min(run_min, lo)
                if hi >= run_min * (1 + trail / 100): return (o - run_min * (1 + trail / 100)) / o - FEE
    return (o - d.close.iat[end]) / o - FEE

RULES = {
    "actual(rsi<30|bos)": dict(mode="signal", rsi=30, bos=True),
    "rsi<25|bos": dict(mode="signal", rsi=25, bos=True),
    "bos only": dict(mode="signal", bos=True),
    "hold 7d": dict(mode="none"),
    "tp5+stop": dict(mode="bar", tp=5),
    "tp6+stop": dict(mode="bar", tp=6),
    "tp7+stop": dict(mode="bar", tp=7),
    "trail 1.5@arm3": dict(mode="bar", arm=3, trail=1.5),
    "trail 2@arm4": dict(mode="bar", arm=4, trail=2),
}
def pf(s):
    s = np.asarray(s); return s[s > 0].sum() / abs(s[s <= 0].sum()) if (s <= 0).any() else np.inf

# random-entry baseline: every 4th hour in the same window
W0 = pd.Timestamp("2026-10-24 01:00:00+00:00"); W1 = pd.Timestamp("2026-11-22 13:00:00+00:00")
rows = []
for p, d in C.items():
    idx = [i for i, t in enumerate(d.date) if W0 <= t <= W1][::4]
    for name, rule in RULES.items():
        pr = np.array([sim_at(d, i, rule) for i in idx])
        rows.append(dict(pair=p, rule=name, n=len(pr), wr=(pr > 0).mean(), pf=pf(pr), avg=pr.mean()))
rnd = pd.DataFrame(rows)
agg = rnd.groupby("rule").apply(lambda g: pd.Series({
    "n": g.n.sum(), "wr": np.average(g.wr, weights=g.n),
    "avg": np.average(g.avg, weights=g.n), "pf_pooled": pf(np.concatenate([np.full(0, 0)])) if False else np.nan}))
print("=== random-entry baseline (every 4th hour, 10d horizon, 8% stop) ===")
print(rnd.groupby("rule").agg(n=("n", "sum"), wr=("wr", "mean"), avg=("avg", "mean"), pf=("pf", "mean")).round(3).to_string())

print("\n=== family entries, same table for comparison ===")
fam_res = []
for name, rule in RULES.items():
    pr = []
    for _, r in ded.iterrows():
        d = C[r.sym]
        i0 = int(np.where(d.date.values == np.datetime64(pd.Timestamp(r.open_date)))[0][0])
        pr.append(sim_at(d, i0, rule))
    pr = np.array(pr)
    fam_res.append(dict(rule=name, n=len(pr), nwin=int((pr > 0).sum()), wr=round((pr > 0).mean(), 3), pf=round(pf(pr), 2), tot=round(pr.sum(), 3)))
print(pd.DataFrame(fam_res).to_string(index=False))

print("\n=== time-split stability of outcome vs features (family unique) ===")
ded["open_date"] = pd.to_datetime(ded.open_date, utc=True)
mid = ded.open_date.quantile(0.5)
for half, g in [("H1", ded[ded.open_date < mid]), ("H2", ded[ded.open_date >= mid])]:
    print(f"\n{half}: n={len(g)} wr={g.win.mean():.3f} pf={pf(g.profit_ratio):.2f}")
    for f, c in [("rsi14", 45), ("adx14", 22)]:
        lo = g[g[f] <= c] if f == "rsi14" else g[g[f] >= c]
        print(f"  {f}{'<=' if f=='rsi14' else '>='}{c}: n={len(lo)} nwin={int(lo.win.sum())} wr={lo.win.mean():.3f} avg={lo.profit_ratio.mean():+.4f} | other n={len(g)-len(lo)} wr={(1-lo.win.mean() if len(lo)==len(g) else g[~g.index.isin(lo.index)].win.mean()):.3f}")
    k = g[(g.rsi14 <= 45) & (g.adx14 >= 22)]
    print(f"  combo: n={len(k)} nwin={int(k.win.sum())} wr={k.win.mean():.3f} pf={pf(k.profit_ratio):.2f} tot={k.profit_ratio.sum():+.3f}")

print("\n=== Wilson CI helpers ===")
from math import sqrt
def wilson(k, n, z=1.96):
    ph = k / n; d = 1 + z*z/n
    c = (ph + z*z/(2*n)) / d; h = z * sqrt(ph*(1-ph)/n + z*z/(4*n*n)) / d
    return (c-h, c+h)
for label, k, n in [("family", 82, 116), ("rsi<=45&adx>=22", 43, 48), ("ADX>=22", 59, 75),
                    ("rsi<=45", 49, 58), ("SUI dropped", 63, 82)]:
    lo, hi = wilson(k, n)
    print(f"{label:18s} {k}/{n} = {k/n:.3f} CI [{lo:.3f}, {hi:.3f}]")
