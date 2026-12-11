import numpy as np, pandas as pd
ROOT="/home/roshan/Downloads/Algotrading"; OUT=f"{ROOT}/research/swarm/work/REG"
m=pd.read_csv(f"{OUT}/trades_regime.csv",parse_dates=["open_date"])
def pf(a):
    a=np.asarray(a,float); neg=-a[a<0].sum(); return (a[a>0].sum()/neg) if neg>0 else np.inf
sh=m[m.is_short]
for v,g in sh.groupby("vol"):
    print(f"shorts {v:9s} n={len(g):3d} wr={(g.profit_ratio>0).mean():.3f} pf={pf(g.profit_ratio):5.2f} tot={g.profit_ratio.sum():+.3f}")
m["hb"]=(m.hour_utc//6)*6
print("\nfunding mix by 6h bucket (all trades):")
print(pd.crosstab(m.hb, m.funding, normalize="index").round(3).to_string())
print("\nshorts funding mix by bucket:")
print(pd.crosstab(sh.hb, sh.funding, normalize="index").round(3).to_string())
print("\nshorts pf by bucket x funding:")
for (h,f),g in sh.groupby(["hb","funding"]):
    print(f"  {h:02d}-{h+6:02d} {f:9s} n={len(g):3d} pf={pf(g.profit_ratio):6.2f} wr={(g.profit_ratio>0).mean():.2f}")
