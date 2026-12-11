"""QA1: exact TP/stop replay on recorded MFE/MAE + paired variant comparison (SIMULATION ONLY)."""
import pandas as pd, numpy as np, os

ROOT = os.path.expanduser("~/Downloads/Algotrading")
fam = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_rows.csv")
ded = pd.read_csv(f"{ROOT}/research/swarm/work/QA1/family_unique.csv")

def pf(s):
    return s[s > 0].sum() / abs(s[s <= 0].sum()) if (s <= 0).any() else np.inf

print("max MAE any family trade: %.2f  | max MFE: %.2f" % (fam.mae_price_pct.max(), fam.mfe_price_pct.max()))
print("leverage set:", fam.leverage.unique())

# ---------- exact take-profit replay (target-only; path-independent for a limit order) ----------
def replay(g, T=None, S=None, drag=None):
    """Return simulated profit_ratio series. If both T and S given, stop-first (conservative)."""
    o = g.open_rate.values; c = g.close_rate.values
    mfe = g.mfe_price_pct.values; mae = g.mae_price_pct.values
    dg = g.fee_drag.values if drag is None else drag
    exitp = c.copy()
    if T is not None:
        hit = mfe >= T
        exitp[hit] = o[hit] * (1 - T / 100.0)
    if S is not None:
        hit = mae >= S
        exitp[hit] = o[hit] * (1 + S / 100.0)   # stop overrides (conservative if both)
    return (o - exitp) / o - dg

print("\n=== exact TP replay on unique entries (orig hard stop kept at 8%) ===")
for T in [1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 8]:
    pr = replay(ded, T=T)
    print(f"TP={T:>4}%: n={len(pr)} nwin={int((pr>0).sum())} wr={(pr>0).mean():.3f} pf={pf(pr):.2f} "
          f"avg={pr.mean():+.4f} tot={pr.sum():+.3f}")

print("\n=== exact stop-only replay (no TP) ===")
for S in [3, 4, 5, 6, 7, 8, 10, 12]:
    pr = replay(ded, S=S)
    print(f"S={S:>3}%: n={len(pr)} nwin={int((pr>0).sum())} wr={(pr>0).mean():.3f} pf={pf(pr):.2f} "
          f"avg={pr.mean():+.4f} tot={pr.sum():+.3f}")

print("\n=== TP + 8% stop grid (stop-first conservative) ===")
for T in [2, 2.5, 3, 3.5, 4, 5]:
    pr = replay(ded, T=T, S=8)
    print(f"TP={T:>4}% S=8%: nwin={int((pr>0).sum())} wr={(pr>0).mean():.3f} pf={pf(pr):.2f} tot={pr.sum():+.3f}")

print("\n=== 'lock in' rule: if MFE>=X exit at close of first touch X-0.25 ===")
for X in [2, 2.5, 3, 3.5, 4, 5]:
    o = ded.open_rate.values; lock = o * (1 - (X - 0.25) / 100.0)
    hit = ded.mfe_price_pct.values >= X
    exitp = np.where(hit, lock, ded.close_rate.values)
    pr = (o - exitp) / o - ded.fee_drag.values
    print(f"arm={X}% lock={X-0.25}%: nwin={int((pr>0).sum())} wr={(pr>0).mean():.3f} pf={pf(pr):.2f} tot={pr.sum():+.3f} "
          f"(orig win {int(ded.win.sum())}, orig pf {pf(ded.profit_ratio):.2f}, orig tot {ded.profit_ratio.sum():+.3f})")

# ---------- paired variant comparisons on identical entries ----------
print("\n=== paired variant deltas (same entry_key) ===")
piv = fam.pivot_table(index="entry_key", columns="strategy", values="profit_ratio", aggfunc="first")
pairs = [("BOS_V2_Short_SL4_L", "BOS_V2_Short_SL8_L"),
         ("BOS_V2_Short_SL6_L", "BOS_V2_Short_SL8_L"),
         ("BOS_V1_ShortTop9_L", "BOS_V2_Short_SL8_L"),
         ("BOS_V1_ShortTop9_VolConfirm_L", "BOS_V1_ShortTop9_L"),
         ("BOS_V3_LateTrailMerge_L", "BOS_V1_ShortTop9_L")]
for a, b in pairs:
    if a in piv and b in piv:
        s = piv[[a, b]].dropna()
        d = s[a] - s[b]
        print(f"{a} - {b}: common={len(s)} mean_delta={d.mean():+.4f} median={d.median():+.4f} "
              f"wins_a={int((s[a]>0).sum())} wins_b={int((s[b]>0).sum())} tot_a={s[a].sum():+.3f} tot_b={s[b].sum():+.3f}")

print("\n=== SL4 stop-outs: what did SL8 do on the same entries? ===")
sl4 = fam[fam.strategy == "BOS_V2_Short_SL4_L"].set_index("entry_key")
sl8 = fam[fam.strategy == "BOS_V2_Short_SL8_L"].set_index("entry_key")
stops = sl4[sl4.exit_reason == "stop_loss"]
for k, row in stops.iterrows():
    if k in sl8.index:
        r = sl8.loc[k]
        print(f"{row.pair} {row.open_date} SL4={row.profit_ratio:+.4f} (mae {row.mae_price_pct:.2f}, mfe {row.mfe_price_pct:.2f}) "
              f"-> SL8={r.profit_ratio:+.4f} exit={r.exit_reason}")

print("\n=== V3 vs V1 on identical entries: where does the difference come from? ===")
v3 = fam[fam.strategy == "BOS_V3_LateTrailMerge_L"].set_index("entry_key")
v1 = fam[fam.strategy == "BOS_V1_ShortTop9_L"].set_index("entry_key")
common = v3.index.intersection(v1.index)
dd = pd.DataFrame({"v3": v3.loc[common, "profit_ratio"], "v1": v1.loc[common, "profit_ratio"],
                   "v3_dur": v3.loc[common, "trade_duration"], "v1_dur": v1.loc[common, "trade_duration"]})
print("common", len(dd), "mean v3", round(dd.v3.mean(), 4), "mean v1", round(dd.v1.mean(), 4))
print("corr", round(dd.v3.corr(dd.v1), 3), "v3 better on", int((dd.v3 > dd.v1).sum()), "v1 better on", int((dd.v3 < dd.v1).sum()))
print("median dur v3", dd.v3_dur.median(), "v1", dd.v1_dur.median())
print("v3 sum", round(dd.v3.sum(), 3), "v1 sum", round(dd.v1.sum(), 3))
