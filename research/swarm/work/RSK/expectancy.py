import pandas as pd, numpy as np
pd.set_option('display.width',200)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
print("=== ROE-space economics by leverage (profit_ratio = return on stake/margin) ===")
rows=[]
for (s,l),g in m.groupby(['strategy','leverage']):
    w=g[g.profit_ratio>0]; ls=g[g.profit_ratio<=0]
    rows.append(dict(strategy=s[:24],lev=l,n=len(g),wr=round(g.win.mean(),3),
      avg_win=round(100*w.profit_ratio.mean(),3),avg_loss=round(100*ls.profit_ratio.mean(),3),
      exp=round(100*g.profit_ratio.mean(),3),total=round(100*g.profit_ratio.sum(),1),
      notional_ret=round(100*(g.profit_ratio/g.leverage).mean(),4)))
t=pd.DataFrame(rows); print(t.to_string(index=False))
print("\n=== median across the 5 strategies ===")
print(t.groupby('lev')[['wr','avg_win','avg_loss','exp','total','notional_ret']].median().round(3).to_string())
print("\n=== pooled (dedupe V1/SL4/SL6 family -> keep V1 only) ===")
pool=m[m.strategy.isin(['BOS_V1_ShortTop9_L','BOS_FRVP_LVN_VWAP_Short_VolConfirm_L','BOS_V3_LateTrailMerge_L'])]
p=pool.groupby('leverage').apply(lambda g: pd.Series({'n':len(g),'wr':round(g.win.mean(),3),
  'exp':round(100*g.profit_ratio.mean(),3),'total':round(100*g.profit_ratio.sum(),1),
  'pf':round(g[g.profit_abs>0].profit_abs.sum()/-g[g.profit_abs<0].profit_abs.sum(),3)}),include_groups=False)
print(p.to_string())
