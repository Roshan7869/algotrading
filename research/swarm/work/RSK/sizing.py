import pandas as pd, numpy as np
pd.set_option('display.width',200)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
for c in ('open_date','close_date'): m[c]=pd.to_datetime(m[c],utc=True)

def sim(g, mode='fixed', f=0.2, cap=5, target_atr=None, lev=1.0, use_atr=False):
    """Event-driven wallet. stake committed at open, released+pnl at close."""
    g=g.sort_values('open_date').reset_index(drop=True)
    if use_atr:
        target_atr=g.atr_pct.median()
    cash=1000.0; eq_hist=[(g.open_date.min(),1000.0)]; open_pos=[]  # (close_t, stake, pnl)
    # process in time order of open events, settling closes before each open
    for _,r in g.iterrows():
        t=r.open_date
        # settle
        still=[]
        for c in open_pos:
            if c[0]<=t:
                cash += c[1]+c[2]; eq_hist.append((c[0],cash))
            else: still.append(c)
        open_pos=still
        committed=sum(c[1] for c in open_pos)
        free=cash
        if len(open_pos)>=cap: continue
        equity=cash+committed
        if mode=='fixed': stake=f*equity
        elif mode=='vol':  stake=f*equity*np.clip(target_atr/r.atr_pct,0.25,3.0) if r.atr_pct>0 else f*equity
        elif mode=='risk':  stake=f*equity           # f = fraction of equity risked at the 4% price stop
        stake=min(stake,free)
        if stake<1: continue
        pnl=stake*r.profit_ratio
        open_pos.append((r.close_date,stake,pnl))
    for c in open_pos: cash+=c[1]+c[2]; eq_hist.append((c[0],cash))
    e=pd.Series([v for _,v in sorted(eq_hist)])
    peak=e.cummax(); dd=(e/peak-1).min()
    ret=e.iloc[-1]/1000-1
    return dict(final=round(e.iloc[-1],1),ret_pct=round(100*ret,2),maxdd_pct=round(-100*dd,2),
                mar=round(ret/abs(dd),2) if dd<0 else np.nan)

print("=== 1x sizing A/B per strategy (cap=5 concurrent, wallet 1000) ===")
rows=[]
for s,g in m[m.leverage==1.0].groupby('strategy'):
    for mode,f in (('fixed',0.10),('fixed',0.20),('fixed',0.35),('vol',0.20),('vol',0.35)):
        r=sim(g,mode=mode,f=f,use_atr=(mode=='vol'))
        rows.append(dict(strategy=s[:26],mode=f"{mode}{int(f*100)}",**r))
print(pd.DataFrame(rows).to_string(index=False))

print("\n=== whole 5-strategy book @1x, cap=5 per strategy (15 slots), wallet 1000 ===")
rows=[]
for mode,f in (('fixed',0.05),('fixed',0.10),('fixed',0.20),('vol',0.10),('vol',0.20)):
    r=sim(m[m.leverage==1.0],mode=mode,f=f,cap=5,use_atr=(mode=='vol'))
    rows.append(dict(mode=f"{mode}{int(f*100)}",**r))
print(pd.DataFrame(rows).to_string(index=False))

print("\n=== leverage sweep at CONSTANT risk per trade (market = fixed 200 stake @1x equivalent) ===")
print("freqtrade numbers (from results_matrix.jsonl, stake=wallet/5=200 fixed):")
import json
for l in open('research/last30/results_matrix.jsonl'):
    d=json.loads(l)
    print(f"  {d['strategy'][:26]:26s} {d['lev']:4.0f}x ret={d['pnl_pct']:7.2f}% dd={d['max_dd_pct']:6.2f}% ret/dd={d['pnl_pct']/d['max_dd_pct'] if d['max_dd_pct'] else np.nan:5.2f}")
