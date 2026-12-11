import pandas as pd, numpy as np
pd.set_option("display.width",260)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
fam=pd.read_csv(base+"work/QA2/fam_pool.csv"); fam["pct"]=100*fam.profit_ratio
fam["fall_atr"]=-fam.ret_24h_pct/fam.atr_pct
fam["chase"]=(fam.fall_atr>1)&(fam.fall_atr<=3)
def pf(p):
    p=np.asarray(p,float); gl=-p[p<0].sum(); return np.inf if gl<=0 else p[p>0].sum()/gl
S=lambda n: fam[fam.strategy==n]
A=S("BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L"); N=S("BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L")
C=S("BOS_FRVP_LVN_VWAP_VolConfirmCausal_L")

print("=== per-row chase flags (fall = -ret24h/atr_pct, ATR units) ===")
for nm,d in [("ATR",A),("NoChase",N)]:
    for sh in [True,False]:
        x=d[d.is_short==sh]; print(f"{nm:<8} {'short' if sh else 'long '} n={len(x):3d} chase={int(x.chase.sum()):3d} "
              f"mean={100*x.profit_ratio.mean():+.2f}%  | chase rows: mean={100*x[x.chase].profit_ratio.mean():+.2f}% "
              f"PF={pf(x[x.chase].profit_ratio):.2f} sum={100*x[x.chase].profit_ratio.sum():+.1f}% "
              f"| non-chase: mean={100*x[~x.chase].profit_ratio.mean():+.2f}% PF={pf(x[~x.chase].profit_ratio):.2f}")
print("\nATR shorts PF %.2f sum %.1f | NoChase shorts PF %.2f sum %.1f (delta from removing %d chase shorts)"%(
   pf(A[A.is_short].profit_ratio),100*A[A.is_short].profit_ratio.sum(),pf(N[N.is_short].profit_ratio),
   100*N[N.is_short].profit_ratio.sum(),A.is_short.sum()-N.is_short.sum()))
dropped=A[A.is_short].merge(N[["pair","open_date","profit_ratio"]][N.is_short],on=["pair","open_date"],
        how="left",indicator=True,suffixes=("","_n"))
dd=dropped[dropped._merge=="left_only"]
print("identified dropped shorts n=%d mean=%.2f%% PF=%.2f sum=%.1f%% (of which chase rows %d)"%(
    len(dd),100*dd.profit_ratio.mean(),pf(dd.profit_ratio),100*dd.profit_ratio.sum(),dd.chase.sum()))

print("\n=== ATR vs Causal: the 36 EXTRA trades ATR enters ===")
ex=A.merge(C[["pair","open_date","is_short"]].assign(inc=1),on=["pair","open_date","is_short"],how="left")
ex=ex[ex.inc.isna()]
print("n=%d wr=%.1f%% PF=%.2f mean=%.2f%% sum=%.1f%% (shorts %d, longs %d)"%(len(ex),100*ex.win.mean(),
    pf(ex.profit_ratio),100*ex.profit_ratio.mean(),100*ex.profit_ratio.sum(),ex.is_short.sum(),(~ex.is_short).sum()))
print("of these, chase rows: %d mean %.2f%%"%((ex.chase).sum(),100*ex[ex.chase].profit_ratio.mean()))

print("\n=== who captures MFE: exit type (all family rows, deduped by trade) ===")
d=fam.drop_duplicates(["pair","open_date","is_short"])
g=d.groupby("exit_reason").apply(lambda x: pd.Series(dict(n=len(x),mfe=x.mfe_price_pct.mean(),
   realised=100*x.profit_ratio.mean(),capture=100*(100*x.profit_ratio.mean())/x.mfe_price_pct.mean(),
   giveback=x.mfe_price_pct.mean()-100*x.profit_ratio.mean())),include_groups=False)
print(g.round(2).to_string())
print("\ntrail exit give-back (2*ATR=%.2f%% behind best close) on %d trail exits: %.2f%% each -> %.2f%% total"%(
   2*d[d.exit_reason=='trailing_stop_loss'].atr_pct.mean(),(d.exit_reason=='trailing_stop_loss').sum(),
   g.loc['trailing_stop_loss','giveback'], g.loc['trailing_stop_loss','giveback']*(d.exit_reason=='trailing_stop_loss').sum()))
base_sum=100*d.profit_ratio.sum()
hyp=base_sum+g.loc['trailing_stop_loss','giveback']*0.5*(d.exit_reason=='trailing_stop_loss').sum()
print("if half that give-back were recovered: family total %.1f%% -> %.1f%% (PF %.2f -> %.2f)"%(
   base_sum,hyp,pf(d.profit_ratio),pf(d.profit_ratio+np.where(d.exit_reason=='trailing_stop_loss',
   0.5*g.loc['trailing_stop_loss','giveback']/100,0))))
