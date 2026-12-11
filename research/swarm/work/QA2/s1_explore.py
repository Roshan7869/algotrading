import pandas as pd, numpy as np
pd.set_option("display.width",200); pd.set_option("display.max_columns",100)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
df=pd.read_csv(base+"data/trades.csv")
r=df[df.phase=="rank"].copy()
print("rank rows",len(r), "runs", r.run.nunique())
print(r.groupby("run").size().sort_values(ascending=False).to_string())
print()
fam=r[r.strategy.str.startswith("BOS_FRVP_LVN_VWAP")]
print("family rows",len(fam))
print(fam.strategy.value_counts().to_string())
print()
print(fam.groupby("strategy").agg(n=("profit_ratio","size"),
      win=("win","mean"),
      mean=("profit_ratio","mean"),
      med=("profit_ratio","median"),
      sum=("profit_ratio","sum"),
      gp=("profit_ratio",lambda s: s[s>0].sum()),
      gl=("profit_ratio",lambda s: -s[s<0].sum()),
      ).assign(PF=lambda d: d.gp/d.gl).round(3).to_string())
