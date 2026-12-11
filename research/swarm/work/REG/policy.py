import numpy as np, pandas as pd
ROOT="/home/roshan/Downloads/Algotrading"; OUT=f"{ROOT}/research/swarm/work/REG"
m=pd.read_csv(f"{OUT}/trades_regime.csv",parse_dates=["open_date"])
def pf(a):
    a=np.asarray(a,float); neg=-a[a<0].sum(); return (a[a>0].sum()/neg) if neg>0 else np.inf
pol=m[m.is_short & (m.funding=="fund_pos")]
out=[]
for st in sorted(m.strategy.unique()):
    g=m[m.strategy==st]; p=pol[pol.strategy==st]
    out.append(dict(strategy=st, n_all=len(g), pf_all=round(pf(g.profit_ratio),2),
                    pr_all=round(g.profit_ratio.sum(),3),
                    n_policy=len(p), pf_policy=round(pf(p.profit_ratio),2) if len(p) else np.nan,
                    pr_policy=round(p.profit_ratio.sum(),3),
                    wr_policy=round((p.profit_ratio>0).mean(),3) if len(p) else np.nan))
O=pd.DataFrame(out).sort_values("pr_policy",ascending=False)
print("=== each strategy: current book vs policy (shorts & funding>=0) ===")
print(O.to_string(index=False))
O.to_csv(f"{OUT}/strategy_policy.csv",index=False)
print("\npolicy totals: n=%d pf=%.2f pr=%+.3f wr=%.3f"%(
    len(pol), pf(pol.profit_ratio), pol.profit_ratio.sum(), (pol.profit_ratio>0).mean()))
print("book totals  : n=%d pf=%.2f pr=%+.3f wr=%.3f"%(
    len(m), pf(m.profit_ratio), m.profit_ratio.sum(), (m.profit_ratio>0).mean()))
# per-strategy trend|vol table, compact, n>=10 only
S=pd.read_csv(f"{OUT}/strategy_by_regime_full.csv")
S=S[(S.n>=10)&(S.n_short>=8)]
print("\n=== cells with n>=10 and >=8 shorts (short-side evidence) ===")
print(S[["strategy","regime","n","n_short","winrate","pf","pf_lo","pf_hi","mean_pr","flag"]]
      .sort_values(["regime","pf"],ascending=[True,False])
      .to_string(index=False,float_format=lambda v:f"{v:,.2f}"))
