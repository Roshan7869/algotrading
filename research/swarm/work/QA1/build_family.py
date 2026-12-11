"""QA1: build deduped BOS short-family trade table (SIMULATION ONLY)."""
import pandas as pd, numpy as np, os

ROOT = os.path.expanduser("~/Downloads/Algotrading")
df = pd.read_csv(f"{ROOT}/research/swarm/data/trades.csv")
rank = df[df.phase == "rank"]
mat1 = df[(df.phase == "matrix") & (df.leverage == 1.0)]

rank_strats = ["BOS_V1_ShortTop9_VolConfirm_L", "BOS_V2_Short_SL8_L"]
mat_strats = ["BOS_V1_ShortTop9_L", "BOS_V2_Short_SL4_L", "BOS_V2_Short_SL6_L", "BOS_V3_LateTrailMerge_L"]
fam = pd.concat([rank[rank.strategy.isin(rank_strats)], mat1[mat1.strategy.isin(mat_strats)]], ignore_index=True)
fam["src"] = np.where(fam.strategy.isin(rank_strats), "rank", "matrix_lev1")

# direction-aware price return, fee drag from data
fam["px_ret"] = np.where(fam.is_short, (fam.open_rate - fam.close_rate) / fam.open_rate,
                         (fam.close_rate - fam.open_rate) / fam.open_rate)
fam["fee_drag"] = fam.px_ret - fam.profit_ratio

# entry-level dedupe: variants share identical entries -> keep one row per unique entry
fam["entry_key"] = fam.pair + "|" + fam.open_date + "|" + fam.is_short.astype(str)
ded = fam.sort_values(["entry_key", "strategy"]).drop_duplicates("entry_key", keep="first").copy()

# how many variants share each entry
vcount = fam.groupby("entry_key").strategy.nunique().rename("n_variants")
ded = ded.merge(vcount, on="entry_key")

fam.to_csv(f"{ROOT}/research/swarm/work/QA1/family_rows.csv", index=False)
ded.to_csv(f"{ROOT}/research/swarm/work/QA1/family_unique.csv", index=False)
print("rows", len(fam), "unique entries", len(ded))
print(fam.groupby("strategy").size().to_dict())
print("variants per entry:", ded.n_variants.value_counts().sort_index().to_dict())
print("unique winrate %.4f pf %.4f" % (ded.win.mean(), ded.loc[ded.profit_ratio > 0,'profit_ratio'].sum()/abs(ded.loc[ded.profit_ratio<=0,'profit_ratio'].sum())))
