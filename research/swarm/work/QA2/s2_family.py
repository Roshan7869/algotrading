import pandas as pd, numpy as np
pd.set_option("display.width",250); pd.set_option("display.max_columns",120)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
a=pd.read_csv(base+"data/trades.csv"); b=pd.read_csv(base+"data/trades_lev1.csv")
r=a[a.phase=="rank"].copy()
bl=b[(b.phase=="rank")]
# sanity: identical for shared runs?
key=["run","pair","open_date","is_short"]
m=bl.merge(r[key+["profit_ratio"]],on=key,suffixes=("","_a"))
print("shared rows",len(m),"max abs diff profit",(m.profit_ratio-m.profit_ratio_a).abs().max())
extra=bl[~bl.set_index(key).index.isin(r.set_index(key).index)]
print("extra runs in trades_lev1 rank:",extra.run.unique(),len(extra))
r=pd.concat([r,extra],ignore_index=True)
print("rank pool now",len(r),"runs",r.run.nunique())

fam=r[r.strategy.str.startswith("BOS_FRVP_LVN_VWAP")].copy()
# dedupe identical sets
sig=fam.groupby("strategy").apply(lambda d: tuple(sorted(zip(d.pair,d.open_date,d.is_short))))
groups={}
for s,t in sig.items(): groups.setdefault(t,[]).append(s)
print("\nunique trade sets:",len(groups))
for t,v in groups.items(): print(v, len(t))
print()
def stats(d):
    p=d.profit_ratio; gp=p[p>0].sum(); gl=-p[p<0].sum()
    return pd.Series(dict(n=len(d),wr=100*d.win.mean(),mean_bp=1e4*p.mean(),
        pf=gp/gl if gl>0 else np.inf, sum_pct=100*p.sum(),
        longs=int((~d.is_short).sum()), shorts=int(d.is_short.sum()),
        dur_h=d.trade_duration.mean()/60,
        mfe=1e4*d.mfe_price_pct.mean(), mae=1e4*d.mae_price_pct.mean()))
print(fam.groupby("strategy").apply(stats,include_groups=False).round(2).sort_values("pf",ascending=False).to_string())
print("\nexit reasons:")
print(pd.crosstab(fam.strategy,fam.exit_reason).to_string())
print("\nper pair:")
print(pd.crosstab(fam.strategy,fam.pair).to_string())
print("\nenter tags:")
print(fam.groupby(["strategy","enter_tag"]).size().to_string())
fam.to_csv(base+"work/QA2/fam_rank.csv",index=False)
