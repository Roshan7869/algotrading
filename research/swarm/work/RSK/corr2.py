import pandas as pd, numpy as np
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
m['open_date']=pd.to_datetime(m.open_date,utc=True); m['close_date']=pd.to_datetime(m.close_date,utc=True)
g=m[m.leverage==1.0]
rows=[]
for _,r in g.iterrows():
    hrs=max(1,int(np.ceil((r.close_date-r.open_date).total_seconds()/3600)))
    for t in pd.date_range(r.open_date.floor('1h'),periods=hrs,freq='1h',tz='UTC'):
        rows.append((t,r.strategy.split('_L')[0][:22],r.profit_ratio/hrs))
d=pd.DataFrame(rows,columns=['t','s','pnl'])
p=d.pivot_table(index='t',columns='s',values='pnl',aggfunc='sum').fillna(0.0)
print("=== cross-strategy hourly pnl corr @1x (n hours=%d) ==="%len(p))
print(p.corr().round(3).to_string())
print("\n=== dedupe check: identical-trade overlap between strategy pairs @1x ===")
g2=g.copy(); g2['k']=g2.pair+'|'+g2.open_date.astype(str)
S={s:set(x.k) for s,x in g2.groupby('strategy')}
ks=list(S)
for i in range(len(ks)):
    for j in range(i+1,len(ks)):
        a,b=S[ks[i]],S[ks[j]]
        print(f"  {ks[i][:26]:26s} vs {ks[j][:26]:26s} shared={len(a&b):3d} / min={min(len(a),len(b)):3d} = {100*len(a&b)/min(len(a),len(b)):.0f}%")
