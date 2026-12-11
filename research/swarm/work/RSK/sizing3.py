import pandas as pd, numpy as np
pd.set_option('display.width',200)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
for c in ('open_date','close_date'): m[c]=pd.to_datetime(m[c],utc=True)

def sim(g, f=0.10, mode='fixed', cap=5, W=1000.0):
    g=g.sort_values('open_date').reset_index(drop=True)
    target=g.atr_pct.median()
    def stake_for(r):
        s=f*W
        if mode=='vol' and r.atr_pct>0: s=f*W*np.clip(target/r.atr_pct,0.25,3.0)
        return s
    cash=W; openpos=[]; recs=[]
    for _,r in g.iterrows():
        t=r.open_date; keep=[]
        for c in openpos:
            if c[0]<=t: cash+=c[1]+c[2]
            else: keep.append(c)
        openpos=keep
        if len(openpos)>=cap: continue
        s=min(stake_for(r),cash)
        if s<1: continue
        openpos.append((r.close_date,s,s*r.profit_ratio)); recs.append((r.close_date,s*r.profit_ratio,s))
    for c in openpos: cash+=c[1]+c[2]
    final=cash
    # realized equity/dd ordered by close using allocated stakes
    recs.sort()
    cum=W; peak=W; dd=0
    for t,p,s in recs:
        cum+=p; peak=max(peak,cum); dd=min(dd,cum/peak-1)
    ret=final/W-1
    return dict(ret_pct=round(100*ret,2),maxdd_pct=round(-100*dd,2),
                mar=round(ret/abs(dd),2) if dd<0 else np.nan,
                exposure_pct=round(100*np.mean([s for _,_,s in recs])/W,1))

for levs,label in ((1.0,'1x'),(6.0,'6x')):
    for scope in ('per strategy','book'):
        print(f"\n=== {label} {scope} — fixed stake vs ATR vol-target (no compounding) ===")
        rows=[]
        groups=[(s,g) for s,g in m[m.leverage==levs].groupby('strategy')] if scope=='per strategy' else [('ALL',m[m.leverage==levs])]
        for s,g in groups:
            for mode in ('fixed','vol'):
                for f in ((0.05,0.10) if scope=='per strategy' else (0.03,0.05,0.10)):
                    r=sim(g,f,mode,cap=5)
                    rows.append(dict(who=s[:26],mode=f"{mode}{int(f*100)}",**r))
        print(pd.DataFrame(rows).to_string(index=False))
