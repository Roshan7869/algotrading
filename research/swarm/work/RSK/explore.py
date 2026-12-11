import pandas as pd, numpy as np, json
df = pd.read_csv('research/swarm/data/trades.csv')
print(df.phase.value_counts())
m = df[df.phase=='matrix'].copy()
print("\nMATRIX rows", len(m), "strategies", m.strategy.nunique(), "levs", sorted(m.leverage.unique()))
print("\nrows per strategy x lev:")
print(m.groupby(['strategy','leverage']).size().unstack())
print("\n--- per combo metrics ---")
def pf(g):
    w=g.profit_abs[g.profit_abs>0].sum(); l=-g.profit_abs[g.profit_abs<0].sum()
    return w/l if l>0 else np.nan
rows=[]
for (s,l),g in m.groupby(['strategy','leverage']):
    rows.append(dict(strategy=s,lev=l,n=len(g),wins=int(g.win.sum()),pf=round(pf(g),4),
        mean_pr=round(g.profit_ratio.mean(),6), sum_pr=round(g.profit_ratio.sum(),4),
        sum_abs=round(g.profit_abs.sum(),2), fund=round(g.funding_fees.sum(),4),
        mae_max=round(g.mae_price_pct.max(),3), mfe_max=round(g.mfe_price_pct.max(),3),
        exits=dict(g.exit_reason.value_counts())))
r=pd.DataFrame(rows)
print(r.to_string(max_colwidth=70))
