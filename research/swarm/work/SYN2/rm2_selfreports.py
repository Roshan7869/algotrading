"""SYN2 re-measurement, part 2: W2G-F1 (QA1 simulator), F5 (permutation+BH), F16 (CIs), F9 (probe), F11 (REG funding).
SIMULATION ONLY. Read-only pandas/numpy over existing result files; no freqtrade backtests.
Run: nice -n 10 .venv/bin/python research/swarm/work/SYN2/rm2_selfreports.py
"""
import pandas as pd, numpy as np, json, zipfile, io, math

ROOT = "/home/roshan/Downloads/Algotrading"
rng = np.random.default_rng(20261123)

def pf(s):
    s = np.asarray(s, float)
    gp = s[s > 0].sum(); gl = -s[s <= 0].sum()
    return gp / gl if gl > 0 else np.inf

# ================= W2G-F1: re-run QA1's own simulator =================
import importlib.util
spec = importlib.util.spec_from_file_location("cs", f"{ROOT}/research/swarm/work/QA1/baseline_exits.py")
src = open(f"{ROOT}/research/swarm/work/QA1/baseline_exits.py").read()
# extract the pieces we need (load + sim_at + RULES) without executing the prints
ns = {}
exec(src[:src.index('rows = []')], ns)          # defines load, sim_at, RULES, C, ded, FEE
C, sim_at, RULES, ded = ns["C"], ns["sim_at"], ns["RULES"], ns["ded"]

W0 = pd.Timestamp("2026-10-24 01:00:00+00:00"); W1 = pd.Timestamp("2026-11-22 13:00:00+00:00")
rule = RULES["actual(rsi<30|bos)"]
per_pair = {}
allrnd = []
for p, d in C.items():
    idx = [i for i, t in enumerate(d.date) if W0 <= t <= W1][::4]
    pr = np.array([sim_at(d, i, rule) for i in idx])
    per_pair[p] = pr
    allrnd.append(pr)
    print(f"F1 random {p}: n={len(pr)} avg={pr.mean():+.4f} pf={pf(pr):.2f}")
mean_of_pair_pfs = np.mean([pf(v) for v in per_pair.values()])
pooled = np.concatenate(list(per_pair.values()))
print(f"F1 random: mean-of-per-pair-PFs={mean_of_pair_pfs:.3f}   pooled PF={pf(pooled):.3f}   n={len(pooled)} avg={pooled.mean():+.4f}")

fam = []
for _, r in ded.iterrows():
    d = C[r.sym]
    i0 = int(np.where(d.date.values == np.datetime64(pd.Timestamp(r.open_date)))[0][0])
    fam.append(sim_at(d, i0, rule))
fam = np.array(fam)
print(f"F1 family (same rule, deduped 116): n={len(fam)} avg={fam.mean():+.4f} pf={pf(fam):.2f}")

# ================= pool / filters (mean-agg book) =================
t = pd.read_csv(f"{ROOT}/research/swarm/data/trades.csv", parse_dates=["open_date", "close_date"])
KEY = ["pair", "open_date", "is_short"]
pool = t[(t.phase == "rank") | ((t.phase == "matrix") & (t.leverage == 1.0))]
sh = pool[pool.is_short].copy()
E = sh.drop_duplicates(subset=KEY, keep="first")          # 178 file-order events
M = sh.groupby(KEY, as_index=False)["profit_ratio"].mean()  # mean-agg book
Mfull = sh.groupby(KEY, as_index=False).agg(
    profit_ratio=("profit_ratio", "mean"),
    win=("win", "max"),
    hour_utc=("hour_utc", "first"), weekday=("weekday", "first"),
    rsi14=("rsi14", "first"), atr_pct=("atr_pct", "first"), adx14=("adx14", "first"),
    ret_24h_pct=("ret_24h_pct", "first"), vol_z20=("vol_z20", "first"),
    pair=("pair", "first"), sym=("sym", "first"), open_date=("open_date", "first"),
    cdlharami=("cdlharami", "first"), enter_tag=("enter_tag", "first"), strategy=("strategy", "first"),
)
Mfull["is_short"] = True

FILTERS = {
    "06-08":  lambda d: ~d.hour_utc.isin([6, 7, 8]),
    "harami": lambda d: d.cdlharami == 0,
    "adx>=22": lambda d: d.adx14 >= 22,
    "noSUI":  lambda d: ~d.pair.str.contains("SUI"),
    "atr<=1.6": lambda d: d.atr_pct <= 1.6,
    "ret24>-3": lambda d: d.ret_24h_pct > -3,
    "rsi<=45": lambda d: d.rsi14 <= 45,
    "volz>0":  lambda d: d.vol_z20 > 0,
}

# permutation test on the file-order keeper (W2G-F5): does the rule's actual PF beat
# random same-size subsets? one-sided p, 4000 draws, and BH over the 8 filters.
def perm_p(values, keep_idx, n_draw=4000):
    """p = P(random subset of same size has PF >= rule PF)."""
    v = values.to_numpy(float)
    rule_pf = pf(v[keep_idx])
    n_k = keep_idx.sum()
    cnt = 0
    for _ in range(n_draw):
        sel = rng.choice(len(v), size=n_k, replace=False)
        if pf(v[sel]) >= rule_pf:
            cnt += 1
    return rule_pf, (cnt + 1) / (n_draw + 1)

print("\n[F5 permutation test on 178 file-order events, one-sided, 4000 draws]")
pvals = {}
for name, f in FILTERS.items():
    m = f(E).to_numpy()
    rpf, p = perm_p(E.profit_ratio, m)
    pvals[name] = p
    print(f"  {name:10s} kept n={m.sum():4d} PF={rpf:5.2f}  p={p:.4f}")

# Benjamini-Hochberg at q=0.10
names = list(pvals)
ps = np.array([pvals[n] for n in names])
order = np.argsort(ps)
m = len(ps)
qvals = {}
prev = 1.0
for rank_i in range(m - 1, -1, -1):
    i = order[rank_i]
    val = min(prev, ps[i] * m / (rank_i + 1))
    qvals[names[i]] = val
    prev = val
print("BH q-values (q=0.10 screen):")
for n_ in names:
    print(f"  {n_:10s} p={pvals[n_]:.4f} q={qvals[n_]:.4f}  {'PASS' if qvals[n_] <= 0.10 else 'FAIL'}")

# ================= W2G-F16: bootstrap CIs on the headline PF =================
print("\n[F16 bootstrap CIs, 178 file-order events]")
v = E.profit_ratio.to_numpy(float)
n = len(v)
def boot_ci(cluster_labels=None, B=4000):
    out = np.empty(B)
    for b in range(B):
        if cluster_labels is None:
            s = v[rng.integers(0, n, n)]
        else:
            lab = np.unique(cluster_labels)
            pick = rng.integers(0, len(lab), len(lab))
            groups = {l: v[cluster_labels == l] for l in lab}
            s = np.concatenate([groups[lab[p]] for p in pick])
        out[b] = pf(s)
    return np.percentile(out, [2.5, 97.5])
print(f"  iid            [{boot_ci()[0]:.2f}, {boot_ci()[1]:.2f}]")
et = E.enter_tag.fillna("none").to_numpy()
lo, hi = boot_ci(et); print(f"  cluster enter_tag [{lo:.2f}, {hi:.2f}]")
lo, hi = boot_ci(E.pair.to_numpy()); print(f"  cluster pair     [{lo:.2f}, {hi:.2f}]")

# ================= W2G-F9: QA3 probe artefact =================
print("\n[F9 probe artefact ProbeNoExit2]")
z = zipfile.ZipFile(f"{ROOT}/research/swarm/work/QA3/bt/backtest-result-2026-11-23_13-16-21.zip")
j = json.loads(z.read("backtest-result-2026-11-23_13-16-21.json"))
res = j["strategy"]["ProbeNoExit2"]
tr = pd.DataFrame(res["trades"])
tr["is_short"] = tr["is_short"].astype(bool)
print(f"  trades={res['total_trades']} wins={res['wins']} profit_abs={res['profit_total_abs']:.2f} "
      f"profit_ratio_sum={tr['profit_ratio'].sum():.4f}")
print(f"  PF(trade-level)={pf(tr.profit_ratio):.3f}")
same_bar = ((tr.open_date == tr.close_date)).sum()
print(f"  open==close on same bar: {same_bar}/{len(tr)} at PR mode {tr.profit_ratio.mode().tolist()}")
print("  exit reasons:", tr.exit_reason.value_counts().to_dict())

# ================= W2G-F11: REG funding split on trades_regime.csv =================
print("\n[F11 REG trades_regime.csv funding split]")
rg = pd.read_csv(f"{ROOT}/research/swarm/work/REG/trades_regime.csv", parse_dates=["open_date"])
rgs = rg[(rg.phase == "rank") & (rg.is_short)]
ded_rgs = rgs.drop_duplicates(subset=KEY, keep="first")
print(f"  rank short rows={len(rgs)} deduped={len(ded_rgs)}")
for lab, g in [("fund>=0", ded_rgs[ded_rgs.funding_rate_rg >= 0]), ("fund<0", ded_rgs[ded_rgs.funding_rate_rg < 0])]:
    print(f"  {lab:9s} n={len(g):4d} wins={int(g.win.sum()):4d} wr={g.win.mean():.3f} PF={pf(g.profit_ratio):.2f}")
h1 = ded_rgs[ded_rgs.open_date < ded_rgs.open_date.quantile(0.5)]
h2 = ded_rgs[ded_rgs.open_date >= ded_rgs.open_date.quantile(0.5)]
for lab, g in [("H1 fund_neg", h1[h1.funding_rate_rg < 0]), ("H1 fund_pos", h1[h1.funding_rate_rg >= 0]),
               ("H2 fund_neg", h2[h2.funding_rate_rg < 0]), ("H2 fund_pos", h2[h2.funding_rate_rg >= 0])]:
    print(f"  {lab:12s} n={len(g):4d} PF={pf(g.profit_ratio):.2f} sum={g.profit_ratio.sum():+.3f}")

# ================= sanity: mean-agg vs file-order per-filter row check =================
print("\n[F2 mean-aggregated book, filter rows]")
for name, f in FILTERS.items():
    k = Mfull[f(Mfull)]
    r_ = Mfull[~f(Mfull)]
    print(f"  {name:10s} kept n={len(k):4d} PF={pf(k.profit_ratio):5.2f} | removed n={len(r_):4d} PF={pf(r_.profit_ratio):5.2f}")
