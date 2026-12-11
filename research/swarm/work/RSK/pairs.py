import pandas as pd, numpy as np
pd.set_option('display.width',220)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
for c in ('open_date','close_date'): m[c]=pd.to_datetime(m[c],utc=True)
print("=== per pair x leverage (matrix phase, all 5 strategies) ===")
rows=[]
for (p,l),g in m.groupby(['pair','leverage']):
    w=g[g.profit_abs>0].profit_abs.sum(); ls=-g[g.profit_abs<0].profit_abs.sum()
    rows.append(dict(pair=p.split('/')[0],lev=l,n=len(g),wr=round(g.win.mean(),3),
        pf=round(w/ls,3),mae_max=round(g.mae_price_pct.max(),2),mae_p90=round(g.mae_price_pct.quantile(.9),2),
        pnl=round(g.profit_abs.sum(),1),fund=round(g.funding_fees.sum(),2)))
print(pd.DataFrame(rows).sort_values(['pair','lev']).to_string(index=False))

print("\n=== effective number of independent bets (1x) ===")
g=m[m.leverage==1.0]
rows2=[]
for _,r in g.iterrows():
    hrs=max(1,int(np.ceil((r.close_date-r.open_date).total_seconds()/3600)))
    for t in pd.date_range(r.open_date.floor('1h'),periods=hrs,freq='1h',tz='UTC'):
        rows2.append((t,r.strategy,r.pair,r.profit_ratio/hrs))
d=pd.DataFrame(rows2,columns=['t','s','p','pnl'])
for key,label in (('s','strategy'),('p','pair')):
    piv=d.pivot_table(index='t',columns=key,values='pnl',aggfunc='sum').fillna(0)
    C=piv.corr().values; lam=np.linalg.eigvalsh(C); lam=lam[lam>0]
    N=C.shape[0]; en=(lam.sum()**2)/np.sum(lam**2)
    print(f" {label}: n={N} effective_bets={en:.2f}  eig={np.round(lam[::-1],2)}")
# combined 15 buckets (5 strat x 3 pair)
piv=d.assign(k=d.s+'|'+d.p).pivot_table(index='t',columns='k',values='pnl',aggfunc='sum').fillna(0)
C=piv.corr().values; lam=np.linalg.eigvalsh(C); lam=lam[lam>0]
print(f" strategy x pair buckets: n={C.shape[0]} effective_bets={(lam.sum()**2)/np.sum(lam**2):.2f}")

print("\n=== concurrency at 1x (all 5) ===")
grid=pd.date_range(g.open_date.min().floor('15min'),g.close_date.max().ceil('15min'),freq='15min',tz='UTC')
cnt=np.zeros(len(grid),int)
for _,r in g.iterrows(): cnt+=((grid>=r.open_date)&(grid<r.close_date)).astype(int)
print(f" mean {cnt.mean():.2f}  p50 {np.percentile(cnt,50):.0f}  p90 {np.percentile(cnt,90):.0f}  p95 {np.percentile(cnt,95):.0f}  max {cnt.max()}")
print(" gross notional at stake=20% equity, 1x:", round(0.2*cnt.max(),2),"x equity max;", round(0.2*np.percentile(cnt,95),2),"x at p95")
for L in (3,6,12):
    print(f" same slots at {L}x -> {0.2*cnt.max()*L:.1f}x equity gross (max), {0.2*np.percentile(cnt,95)*L:.1f}x at p95")
