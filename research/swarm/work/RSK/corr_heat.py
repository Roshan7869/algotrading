import pandas as pd, numpy as np
pd.set_option('display.width',220)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
for c in ('open_date','close_date'): m[c]=pd.to_datetime(m[c],utc=True)

# ---- 1) co-open overlap (fraction of trade-time in each pair that has another pair open)
print("=== co-open time share, per strategy (1x) ===")
for s,g in m[m.leverage==1.0].groupby('strategy'):
    grid=pd.date_range(g.open_date.min().floor('15min'), g.close_date.max().ceil('15min'), freq='15min', tz='UTC')
    open_by_pair={}
    for p,gg in g.groupby('pair'):
        mask=np.zeros(len(grid),bool)
        for _,r in gg.iterrows():
            mask |= (grid>=r.open_date)&(grid<r.close_date)
        open_by_pair[p]=mask
    M=np.column_stack(list(open_by_pair.values())).astype(int)
    ncon=M.sum(1)
    print(f"\n{s}  pairs={list(open_by_pair)}")
    print(f"  %time with >=1 pos {100*(ncon>=1).mean():.1f}%  >=2 {100*(ncon>=2).mean():.1f}%  >=3 {100*(ncon>=3).mean():.1f}%  mean concurrent {ncon.mean():.2f} max {ncon.max()}")
    keys=list(open_by_pair)
    for i in range(len(keys)):
        for j in range(i+1,len(keys)):
            a,b=open_by_pair[keys[i]],open_by_pair[keys[j]]
            u=(a|b).sum()
            print(f"   {keys[i]}-{keys[j]}: jaccard {100*((a&b).sum()/u if u else 0):.1f}%")

# ---- 2) hourly pnl correlation across pairs (time-sliced trade PnL, 1x)
print("\n=== hourly pnl correlation across pairs (time-sliced, 1x, pooled all 5 strategies) ===")
def hourly_series(g):
    rows=[]
    for _,r in g.iterrows():
        t0,t1=r.open_date,r.close_date
        hrs=max(1,int(np.ceil((t1-t0).total_seconds()/3600)))
        idx=pd.date_range(t0.floor('1h'),periods=hrs,freq='1h',tz='UTC')
        for t in idx: rows.append((t,r.pair,r.profit_ratio/hrs))
    d=pd.DataFrame(rows,columns=['t','pair','pnl'])
    return d.pivot_table(index='t',columns='pair',values='pnl',aggfunc='sum').fillna(0.0)
h1=hourly_series(m[m.leverage==1.0])
print(h1.corr().round(3))
print("\nsame, but 18x (does leverage change co-movement? should not):")
print(hourly_series(m[m.leverage==18.0]).corr().round(3))

# ---- 3) correlation across strategies
print("\n=== hourly pnl correlation across strategies (1x) ===")
def hourly_strat(g):
    rows=[]
    for _,r in g.iterrows():
        hrs=max(1,int(np.ceil((r.close_date-r.open_date).total_seconds()/3600)))
        for t in pd.date_range(r.open_date.floor('1h'),periods=hrs,freq='1h',tz='UTC'):
            rows.append((t,r.strategy,r.profit_ratio/hrs))
    d=pd.DataFrame(rows,columns=['t','s','pnl'])
    return d.pivot_table(index='t',columns='s',values='pnl',aggfunc='sum').fillna(0.0)
hs=hourly_strat(m[m.leverage==1.0]).dropna(axis=1,how='all')
c=hs.corr().round(3); c.index=[i[:26] for i in c.index]; c.columns=[i[:26] for i in c.columns]
print(c)

# ---- 4) aggregate portfolio heat at 1x: how many concurrent across all 5 strat
g=m[m.leverage==1.0]
grid=pd.date_range(g.open_date.min().floor('15min'),g.close_date.max().ceil('15min'),freq='15min',tz='UTC')
mask=np.zeros(len(grid),int)
for _,r in g.iterrows(): mask += ((grid>=r.open_date)&(grid<r.close_date)).astype(int)
print(f"\n=== all-5-strategy concurrency @1x: mean {mask.mean():.2f}, p50 {np.percentile(mask,50):.0f}, p95 {np.percentile(mask,95):.0f}, max {mask.max()} open trades")
# directional
print("shorts share:", round(m.is_short.mean(),4), " by pair:", m.groupby('pair').is_short.mean().round(3).to_dict())
