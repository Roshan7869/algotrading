import pandas as pd, numpy as np
pd.set_option('display.width',200)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
for c in ('open_date','close_date'): m[c]=pd.to_datetime(m[c],utc=True)

def sim(g, f=0.10, mode='fixed', cap=5, W=1000.0):
    g=g.sort_values('open_date').reset_index(drop=True)
    target=g.atr_pct.median()
    cash=W; openpos=[]; curve=[(g.open_date.min(),W,W)]; expo=[]
    for _,r in g.iterrows():
        t=r.open_date; keep=[]
        for c in openpos:
            if c[0]<=t: cash+=c[1]+c[2]
            else: keep.append(c)
        openpos=keep
        committed=sum(c[1] for c in openpos)
        if len(openpos)>=cap: continue
        stake=f*W
        if mode=='vol' and r.atr_pct>0: stake=f*W*np.clip(target/r.atr_pct,0.25,3.0)
        stake=min(stake,cash)
        if stake<1: continue
        openpos.append((r.close_date,stake,stake*r.profit_ratio)); expo.append(stake)
    for c in openpos: cash+=c[1]+c[2]
    # realized-only equity curve (close events)
    cash=W; ev=[]
    for _,r in g.iterrows(): ev.append((r.close_date,r.profit_ratio))
    ev.sort()
    eq=[]; c=W
    for t,pr in ev:
        pass
    # rebuild properly: realized pnl per close using same stakes -> approximate by total
    final=cash
    # drawdown on realized cumulative pnl ordered by close, using proportional stakes
    pnl=g.sort_values('close_date')
    stakes=[]
    cum=W; peak=W; dd=0
    for _,r in pnl.iterrows():
        s=f*W*(np.clip(target/r.atr_pct,0.25,3.0) if (mode=='vol' and r.atr_pct>0) else 1.0)
        cum+=s*r.profit_ratio; peak=max(peak,cum); dd=min(dd,cum/peak-1)
    ret=final/W-1
    return dict(ret_pct=round(100*ret,2),maxdd_pct=round(-100*dd,2),
                mar=round(ret/abs(dd),2) if dd<0 else np.nan,
                avg_stake=round(np.mean(expo),1), avg_expo_pct=round(100*np.mean(expo)/W,1))

print("=== 1x, NO compounding, 30d window, wallet 1000, cap 5 ===  (vol = ATR-targeted stake, median ATR)")
rows=[]
for s,g in m[m.leverage==1.0].groupby('strategy'):
    for mode,f in (('fixed',.05),('vol',.05),('fixed',.10),('vol',.10)):
        rows.append(dict(strategy=s[:26],mode=f"{mode}{int(f*100)}",**sim(g,f,mode)))
print(pd.DataFrame(rows).to_string(index=False))
print("\n=== 5-strategy book @1x (cap 5 each) ===")
rows=[]
for mode,f in (('fixed',.03),('vol',.03),('fixed',.05),('vol',.05),('fixed',.10),('vol',.10)):
    rows.append(dict(mode=f"{mode}{int(f*100)}",**sim(m[m.leverage==1.0],f,mode)))
print(pd.DataFrame(rows).to_string(index=False))
print("\n=== same, 6x book (cap 5 each) ===")
rows=[]
for mode,f in (('fixed',.02),('vol',.02),('fixed',.035),('vol',.035)):
    rows.append(dict(mode=f"{mode}{int(f*100)}",**sim(m[m.leverage==6.0],f,mode)))
print(pd.DataFrame(rows).to_string(index=False))
