import pandas as pd, numpy as np
pd.set_option("display.width",260); pd.set_option("display.max_columns",60)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
fam=pd.read_csv(base+"work/QA2/fam_pool.csv"); fam["pct"]=100*fam.profit_ratio
def pf(p):
    p=np.asarray(p,float); gl=-p[p<0].sum(); return np.inf if gl<=0 else p[p>0].sum()/gl
u=fam[fam.strategy.isin(["BOS_FRVP_LVN_VWAP_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausal_L",
   "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"])]
du=u.drop_duplicates(["pair","open_date","is_short"])
sh=du[du.is_short].copy()
print("shorts unique n=",len(sh),"PF",round(pf(sh.profit_ratio),2))

print("\n=== exit-reason economics (unique shorts) ===")
print(sh.groupby("exit_reason").apply(lambda d: pd.Series(dict(n=len(d),wr=100*d.win.mean(),
  mean_pct=100*d.profit_ratio.mean(),sum_pct=100*d.profit_ratio.sum(),dur_h=d.trade_duration.mean()/60,
  mfe=d.mfe_price_pct.mean(),mae=d.mae_price_pct.mean())),include_groups=False).round(2).to_string())

print("\n=== holding time vs outcome (unique shorts) ===")
sh["dur_b"]=pd.cut(sh.trade_duration/60,[0,3,6,12,24,48,200])
print(sh.groupby("dur_b",observed=True).apply(lambda d: pd.Series(dict(n=len(d),wr=100*d.win.mean(),
  pf=pf(d.profit_ratio),mean_pct=100*d.profit_ratio.mean(),sum_pct=100*d.profit_ratio.sum())),include_groups=False).round(2).to_string())

print("\n=== fixed stop/target grid, bounds (price %, lev 1x). shorts only ===")
M=sh.mfe_price_pct.values; A=sh.mae_price_pct.values; R=(100*sh.profit_ratio).values
res=[]
for S in [1.0,1.5,2.0,2.5,3.0,4.0]:
    for T in [1.0,1.5,2.0,2.5,3.0,4.0,6.0]:
        hitS=A>=S; hitT=M>=T
        # optimistic: target resolved first when both
        po=np.where(hitT,T,np.where(hitS,-S,R))
        # pessimistic: stop first when both
        pp=np.where(hitS,-S,np.where(hitT,T,R))
        # unresolved (neither): keep realised
        res.append(dict(stop=S,target=T,pf_opt=pf(po),pf_pes=pf(pp),
            wr_opt=100*(po>0).mean(),sum_opt=po.sum(),sum_pes=pp.sum()))
g=pd.DataFrame(res)
print(g.sort_values("pf_pes",ascending=False).head(12).round(2).to_string(index=False))
print("\nbest by optimistic:")
print(g.sort_values("pf_opt",ascending=False).head(6).round(2).to_string(index=False))
print("\ncurrent realised: PF %.2f sum %.1f%%"%(pf(R),R.sum()))

print("\n=== how much MFE is given back, unique shorts ===")
sh["cap"]=100*(100*sh.profit_ratio)/sh.mfe_price_pct.replace(0,np.nan)
print("winners: mean MFE %.2f%% realised %.2f%% -> capture %.0f%% ; median capture %.0f%%"%(
  sh[sh.win==1].mfe_price_pct.mean(),100*sh[sh.win==1].profit_ratio.mean(),
  100*(100*sh[sh.win==1].profit_ratio.mean())/sh[sh.win==1].mfe_price_pct.mean(),
  sh[sh.win==1].cap.median()))
print("trades with MFE>=3%%: n=%d, of which closed <1%% profit: %d"%((sh.mfe_price_pct>=3).sum(),
  ((sh.mfe_price_pct>=3)&(100*sh.profit_ratio<1)).sum()))
print("losers with MFE>=2%% then closed negative: n=%d (mean MFE %.2f%%)"%(
  ((sh.win==0)&(sh.mfe_price_pct>=2)).sum(), sh[(sh.win==0)&(sh.mfe_price_pct>=2)].mfe_price_pct.mean()))
print("\ncounterfactual 'exit at 50%% of MFE once MFE>=2%%' (price %%, shorts):")
cf=np.where(sh.mfe_price_pct>=2,0.5*sh.mfe_price_pct,100*sh.profit_ratio)
print("  PF %.2f sum %.1f%% vs realised PF %.2f sum %.1f%%"%(pf(cf),cf.sum(),pf(R),R.sum()))
cf2=np.where(sh.mfe_price_pct>=2,np.minimum(100*sh.profit_ratio,0.5*sh.mfe_price_pct),100*sh.profit_ratio)
print("  as a floor only (min of realised, 50%%MFE): PF %.2f sum %.1f%%"%(pf(cf2),cf2.sum()))
