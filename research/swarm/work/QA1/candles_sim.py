"""QA1: bar-by-bar exit simulator on real 1h candles (SIMULATION ONLY).

Reimplements the family's own 1h indicators (RSI ewm-14, swing BOS lookback 20)
and replays alternative exit rules from each recorded entry, path-aware.
"""
import pandas as pd, numpy as np, os

ROOT = os.path.expanduser("~/Downloads/Algotrading")
ded = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_unique.csv")
FEE = float(ded.fee_drag.mean())

def load(pair):
    d = pd.read_feather(f"{ROOT}/user_data/data/binance/futures/{pair}_USDT_USDT-1h-futures.feather")
    d = d.sort_values("date").reset_index(drop=True)
    c = d.close
    delta = c.diff(); gain = delta.clip(lower=0); loss = -delta.clip(upper=0)
    ag = gain.ewm(alpha=1/14, min_periods=14).mean(); al = loss.ewm(alpha=1/14, min_periods=14).mean()
    d["rsi"] = 100 - 100 / (1 + ag / al.replace(0, np.nan))
    d["ema50"] = c.ewm(span=50, adjust=False).mean()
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
IDX = {p: {t: i for i, t in enumerate(C[p].date)} for p in C}

def simulate(row, rule, horizon=240):
    p = row.sym
    d = C[p]
    i0 = IDX[p].get(pd.Timestamp(row.open_date))
    if i0 is None: return None
    o = row.open_rate
    stop = o * 1.08
    tp = o * (1 - rule["tp"] / 100) if rule.get("tp") else None
    arm = rule.get("arm"); trail = rule.get("trail")
    run_min = o; armed = False
    end = min(i0 + horizon, len(d) - 1)
    for i in range(i0, end + 1):
        hi, lo, cl = d.high.iat[i], d.low.iat[i], d.close.iat[i]
        if rule["mode"] == "signal":
            if i > i0:
                hit = False
                if rule.get("rsi") is not None and d.rsi.iat[i] < rule["rsi"]: hit = True
                if rule.get("bos") and d.bos.iat[i] == 1: hit = True
                if hit: return (o - cl) / o - FEE, i - i0
        # stop / tp / trail intrabar (stop assumed first)
        if hi >= stop: return (o - stop) / o - FEE, i - i0
        if tp is not None and lo <= tp: return (o - tp) / o - FEE, i - i0
        if arm is not None:
            if not armed and lo <= o * (1 - arm / 100): armed = True; run_min = lo
            if armed:
                run_min = min(run_min, lo)
                tstop = run_min * (1 + trail / 100)
                if hi >= tstop: return (o - tstop) / o - FEE, i - i0
    cl = d.close.iat[end]
    return (o - cl) / o - FEE, end - i0

def pf(s):
    s = np.asarray(s); return s[s > 0].sum() / abs(s[s <= 0].sum()) if (s <= 0).any() else np.inf

RULES = {
    "actual(rsi<30|bos)": dict(mode="signal", rsi=30, bos=True),
    "rsi<25|bos": dict(mode="signal", rsi=25, bos=True),
    "rsi<35|bos": dict(mode="signal", rsi=35, bos=True),
    "bos only": dict(mode="signal", bos=True),
    "rsi<30 only": dict(mode="signal", rsi=30),
    "hold 7d (no signal)": dict(mode="none"),
    "tp5+stop": dict(mode="bar", tp=5),
    "tp6+stop": dict(mode="bar", tp=6),
    "tp7+stop": dict(mode="bar", tp=7),
    "trail 1.5@arm3": dict(mode="bar", arm=3, trail=1.5),
    "trail 2@arm3": dict(mode="bar", arm=3, trail=2),
    "trail 2@arm4": dict(mode="bar", arm=4, trail=2),
    "trail 2.5@arm5": dict(mode="bar", arm=5, trail=2.5),
}

out = []
for name, rule in RULES.items():
    rec = []
    for _, r in ded.iterrows():
        z = simulate(r, rule)
        if z: rec.append((z[0], z[1]))
    pr = np.array([x[0] for x in rec]); dur = np.array([x[1] for x in rec])
    out.append(dict(rule=name, n=len(pr), nwin=int((pr > 0).sum()), wr=round((pr > 0).mean(), 3),
                    pf=round(pf(pr), 2), avg=round(pr.mean(), 4), tot=round(pr.sum(), 3),
                    med_h=float(np.median(dur))))
res = pd.DataFrame(out)
print(res.to_string(index=False))

# validation against recorded outcomes
z = []
for _, r in ded.iterrows():
    s = simulate(r, RULES["actual(rsi<30|bos)"])
    z.append(s[0] if s else np.nan)
ded["sim_actual"] = z
err = ded.sim_actual - ded.profit_ratio
print("\nvalidation of 'actual' replay vs recorded: n=%d mean_err=%+.4f median_abs_err=%.4f corr=%.3f"
      % (err.notna().sum(), err.mean(), err.abs().median(), ded[["sim_actual", "profit_ratio"]].corr().iloc[0, 1]))
print("within 0.5pp:", round((err.abs() < 0.005).mean(), 3), "within 1pp:", round((err.abs() < 0.01).mean(), 3))
res.to_csv(f"{ROOT}/research/swarm/work/QA1/exit_rules.csv", index=False)
