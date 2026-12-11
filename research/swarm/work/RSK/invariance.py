import pandas as pd, numpy as np
pd.set_option('display.width',220)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
m['key']=m.pair+'|'+m.open_date+'|'+m.is_short.astype(str)
def pfv(g):
    w=g.loc[g.profit_abs>0,'profit_abs'].sum(); l=-g.loc[g.profit_abs<0,'profit_abs'].sum()
    return w/l if l>0 else np.nan
print("A. SAME TRADE SET (1x keys only) — isolates leverage effect on identical entries")
rows=[]
for s,g in m.groupby('strategy'):
    base=set(g[g.leverage==1.0].key)
    for l,gg in g.groupby('leverage'):
        sub=gg[gg.key.isin(base)]
        rows.append(dict(strategy=s[:28],lev=l,n=len(sub),pf=round(pfv(sub),4),
            mean_pr_pct=round(100*sub.profit_ratio.mean(),3),sum_pr=round(sub.profit_ratio.sum(),3),
            fund=round(sub.funding_fees.sum(),3),
            stopshare=round((sub.exit_reason.str.contains('stop')).mean(),3)))
a=pd.DataFrame(rows); print(a.to_string(index=False))
print("\nB. MARGINAL TRADES (present at lev L, absent at 1x)")
rows=[]
for s,g in m.groupby('strategy'):
    base=set(g[g.leverage==1.0].key)
    for l,gg in g.groupby('leverage'):
        extra=gg[~gg.key.isin(base)]
        if len(extra): rows.append(dict(strategy=s[:28],lev=l,n=len(extra),pf=round(pfv(extra),3),
            wr=round(extra.win.mean(),3),mean_pr_pct=round(100*extra.profit_ratio.mean(),3),
            sum_abs=round(extra.profit_abs.sum(),2)))
print(pd.DataFrame(rows).to_string(index=False))
print("\nC. median price move at stop_loss exits x leverage (price stop = stoploss/lev)")
sl=m[m.exit_reason.str.contains('stop_loss')].copy()
sl['dir']=np.where(sl.is_short,-1,1)
sl['pm']=100*(sl.close_rate/sl.open_rate-1)*sl.dir
t=sl.groupby('leverage').pm.agg(['count','median','min','max']).round(3); t['median_x_lev']=(t['median']*t.index.values).round(2)
print(t)
print("\nD. funding cost as % of stake, per trade")
m['fund_pct_stake']=100*m.funding_fees/m.stake_amount
print(m.groupby('leverage').fund_pct_stake.agg(['mean','median','max']).round(4))
