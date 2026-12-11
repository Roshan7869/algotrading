import numpy as np, pandas as pd
from scipy import stats
ROOT="/home/roshan/Downloads/Algotrading"; OUT=f"{ROOT}/research/swarm/work/REG"
m=pd.read_csv(f"{OUT}/trades_regime.csv",parse_dates=["open_date"])
reg=pd.read_feather(f"{OUT}/regimes.feather")
m["half"]=np.where(m.open_date<m.open_date.quantile(0.5),"h1","h2")
def pf(a):
    a=np.asarray(a,float); neg=-a[a<0].sum(); return (a[a>0].sum()/neg) if neg>0 else np.inf
def wil(k,n,z=1.959964):
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n)); return (c-h)/d,(c+h)/d
sh=m[m.is_short]
for lab,g in [("shorts fund_pos",sh[sh.funding=="fund_pos"]),("shorts fund_neg",sh[sh.funding=="fund_neg"])]:
    a=g.profit_ratio.to_numpy(float); lo,hi=wil(int((a>0).sum()),len(a))
    print(f"{lab:18s} n={len(a):3d} wr={(a>0).mean():.3f} [{lo:.3f},{hi:.3f}] pf={pf(a):6.2f} tot={a.sum():+.3f} mean={a.mean():+.4f}")
    for h in ("h1","h2"):
        b=g[g.half==h].profit_ratio.to_numpy(float)
        print(f"    {h} n={len(b):3d} wr={(b>0).mean():.3f} pf={pf(b):6.2f}")
k1=int((sh[sh.funding=="fund_pos"].profit_ratio>0).sum()); n1=int((sh.funding=="fund_pos").sum())
k0=int((sh[sh.funding=="fund_neg"].profit_ratio>0).sum()); n0=int((sh.funding=="fund_neg").sum())
print("Fisher fund_pos vs fund_neg shorts:", stats.fisher_exact([[k1,n1-k1],[k0,n0-k0]]))
w90=reg; w30=reg[reg.date>=reg.date.max()-pd.Timedelta(days=30)]
print("\ntrend_up hours 90d by sym:"); print(w90[w90.trend=="trend_up"].groupby("sym").size().to_string())
tu_neg = w90[(w90.trend=="trend_up")].funding.value_counts()
print("trend_up funding split 90d:"); print(tu_neg.to_string())
print("composite regimes in 90d:", sorted(w90.regime.unique()))
print("composite regimes in 30d:", sorted(w30.regime.unique()))
print("\ntrades by regime:"); 
print(m.groupby("regime").agg(n=("profit_ratio","size"), shorts=("is_short","sum"), pf=("profit_ratio",lambda s: round(pf(s),2))).to_string())
h30=w30.groupby("regime").size(); cnt=m.groupby("regime").size()
cov=pd.DataFrame({"hours":h30,"trades":cnt}).fillna(0); cov["tested"]=cov.trades>=15
print("\nshare of 30d hours in regimes with >=15 trades: %.1f%%"%(100*cov[cov.tested].hours.sum()/cov.hours.sum()))
print(cov.sort_values("trades",ascending=False).to_string())
