import numpy as np, pandas as pd
ROOT="/home/roshan/Downloads/Algotrading"; OUT=f"{ROOT}/research/swarm/work/REG"
m=pd.read_csv(f"{OUT}/trades_regime.csv",parse_dates=["open_date"])
def pf(a):
    a=np.asarray(a,float); neg=-a[a<0].sum(); return (a[a>0].sum()/neg) if neg>0 else np.inf
sh=m[m.is_short]
print("shorts x sym x funding:")
print(pd.crosstab(sh.sym, sh.funding).to_string())
print("\nshorts PF by sym x funding:")
for (s,f),g in sh.groupby(["sym","funding"]):
    print(f"  {s} {f:9s} n={len(g):3d} wr={(g.profit_ratio>0).mean():.3f} pf={pf(g.profit_ratio):6.2f} tot={g.profit_ratio.sum():+.3f}")
print("\nshorts x trend x funding (n, pf):")
for (t,f),g in sh.groupby(["trend","funding"]):
    print(f"  {t:11s} {f:9s} n={len(g):3d} pf={pf(g.profit_ratio):6.2f}")
print("\nfund_neg shorts by 10-day block:")
sh2=sh.copy(); sh2["blk"]=pd.cut(sh2.open_date,bins=3,labels=False)
print(pd.crosstab(sh2.blk, sh2.funding).to_string())
print("\ncombined rule: drop longs, keep shorts with funding>=0")
g=m[(m.is_short) & (m.funding=="fund_pos")]
print(f"  n={len(g)} ({100*len(g)/len(m):.0f}% of book) wr={(g.profit_ratio>0).mean():.3f} pf={pf(g.profit_ratio):.2f} tot={g.profit_ratio.sum():+.3f}")
print("\nper-symbol effect of that rule:")
for s,gg in g.groupby("sym"):
    print(f"  {s} n={len(gg):3d} pf={pf(gg.profit_ratio):6.2f} tot={gg.profit_ratio.sum():+.3f}")
print("\nbaseline per-symbol shorts:")
for s,gg in sh.groupby("sym"):
    print(f"  {s} n={len(gg):3d} pf={pf(gg.profit_ratio):6.2f} tot={gg.profit_ratio.sum():+.3f}")
