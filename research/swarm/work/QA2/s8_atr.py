import pandas as pd, numpy as np
pd.set_option("display.width",260); pd.set_option("display.max_columns",60)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
fam=pd.read_csv(base+"work/QA2/fam_pool.csv"); fam["pct"]=100*fam.profit_ratio
def pf(p):
    p=np.asarray(p,float); gl=-p[p<0].sum(); return np.inf if gl<=0 else p[p>0].sum()/gl
g=lambda n: fam[fam.strategy==n].copy()
C=g("BOS_FRVP_LVN_VWAP_VolConfirmCausal_L"); A=g("BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L"); N=g("BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L")

print("=== ATR vs Causal on the 54 IDENTICAL entries ===")
m=A.merge(C,on=["pair","open_date","is_short"],suffixes=("_atr","_cau"))
print("matched",len(m))
print("mean pct: ATR %.2f  Causal %.2f  delta %.2f"%(100*m.profit_ratio_atr.mean(),100*m.profit_ratio_cau.mean(),
      100*(m.profit_ratio_atr-m.profit_ratio_cau).mean()))
print("PF: ATR %.2f Causal %.2f | WR: ATR %.0f%% Causal %.0f%%"%(pf(m.profit_ratio_atr),pf(m.profit_ratio_cau),
      100*m.win_atr.mean(),100*m.win_cau.mean()))
print("dur h: ATR %.1f Causal %.1f triangle"%(m.trade_duration_atr.mean()/60,m.trade_duration_cau.mean()/60))
print(pd.crosstab(m.exit_reason_cau,m.exit_reason_atr,margins=True).to_string())
print("\nmatched-shorts only: ATR PF %.2f vs Causal PF %.2f"%(pf(m[m.is_short].profit_ratio_atr),pf(m[m.is_short].profit_ratio_cau)))
w=m[m.is_short]
print("  of %d matched shorts, ATR worse than Causal on %d, better on %d"%(len(w),(w.profit_ratio_atr<w.profit_ratio_cau).sum(),(w.profit_ratio_atr>w.profit_ratio_cau).sum()))

print("\n=== ATR stop width in price terms (2*ATR14 at entry) ===")
A["stop_pct"]=2*A.atr_pct
print(A.groupby("is_short").stop_pct.describe(percentiles=[.1,.5,.9]).round(2).to_string())
print("Causal had fixed 8%% + custom -1%%/-2%% after +5%%/+3%% profit, trailing 2.5%% after 12%% (leveraged)")
print("ATR trail: arms at 1.5*ATR=%.2f%% move, then trails 2*ATR=%.2f%% behind best close"%(
  (1.5*A.atr_pct).mean(),(2*A.atr_pct).mean()))
print("=> once armed, stop is %.2f%% BEHIND best close, i.e. %.2f%% BELOW/above entry => guaranteed small loss if the move stalls"%(
  (2*A.atr_pct).mean(),(2*A.atr_pct).mean()-(1.5*A.atr_pct).mean()))

print("\n=== trailing_stop_loss exits: where do they come from & what is given back ===")
t=fam[fam.exit_reason=="trailing_stop_loss"]
print(t.strategy.value_counts().to_string())
print("n=%d wr=%.0f%% mean_pct=%.2f mfe_mean=%.2f -> capture %.0f%%"%(len(t),100*t.win.mean(),
      100*t.profit_ratio.mean(),t.mfe_price_pct.mean(),100*(100*t.profit_ratio.mean())/t.mfe_price_pct.mean()))
print("by direction:"); print(t.groupby("is_short").apply(lambda d: pd.Series(dict(n=len(d),wr=100*d.win.mean(),
  mean_pct=100*d.profit_ratio.mean(),mfe=d.mfe_price_pct.mean())),include_groups=False).round(2).to_string())
# counterfactual for ATR shorts trailing exits
tt=t[(t.is_short)&(t.mfe_price_pct>0)]
for f in [0.5,0.6,0.7,0.8]:
    cf=100*t.profit_ratio.values.copy()
    idx=t.index.get_indexer(tt.index)
    cf[idx]=f*tt.mfe_price_pct.values
    print("  if trail captured %.0f%% of MFE on those %d trades: PF %.2f (realised %.2f)"%(100*f,len(tt),pf(cf),pf(100*t.profit_ratio)))

print("\n=== NoChase: which trades it deleted (ATR set, chase band) ===")
A2=A.copy(); A2["fall_atr"]=-A2.ret_24h_pct/A2.atr_pct
A2["chase"]=(A2.fall_atr>1)&(A2.fall_atr<=3)
N2=N[["pair","open_date","is_short"]].assign(dropped=1)
mm=A2.merge(N2,on=["pair","open_date","is_short"],how="left")
print("dropped n=%d mean_pct=%.2f wr=%.0f%% PF=%.2f"%(mm.dropped.notna().sum(),100*mm[mm.dropped.notna()].profit_ratio.mean(),
   100*mm[mm.dropped.notna()].win.mean(),pf(mm[mm.dropped.notna()].profit_ratio)))
print("kept    n=%d mean_pct=%.2f wr=%.0f%% PF=%.2f"%(mm.dropped.isna().sum(),100*mm[mm.dropped.isna()].profit_ratio.mean(),
   100*mm[mm.dropped.isna()].win.mean(),pf(mm[mm.dropped.isna()].profit_ratio)))
print("dropped share of shorts: %d/%d, of longs %d/%d"%(
  mm[mm.dropped.notna()&mm.is_short].shape[0],mm[mm.is_short].shape[0],
  mm[mm.dropped.notna()&~mm.is_short].shape[0],mm[~mm.is_short].shape[0]))

print("\n=== filtered ATR variant (what the stack would have done to the 90-trade set) ===")
for lbl,mask in [("all",A.is_short|~A.is_short),("shorts",A.is_short),
                 ("shorts&rsi<=45",A.is_short&(A.rsi14<=45)),
                 ("shorts&rsi<=45&volz>0",A.is_short&(A.rsi14<=45)&(A.vol_z20>0)),
                 ("shorts&rsi<=45&volz>0&atr<=1.6",A.is_short&(A.rsi14<=45)&(A.vol_z20>0)&(A.atr_pct<=1.6))]:
    s=A[mask]; print("  %-34s n=%3d wr=%4.0f%% PF=%.2f sum=%+6.1f%%"%(lbl,len(s),100*s.win.mean(),pf(s.profit_ratio),100*s.profit_ratio.sum()))
for lbl,mask in [("shorts",N.is_short),("shorts&rsi<=45&volz>0",N.is_short&(N.rsi14<=45)&(N.vol_z20>0))]:
    s=N[mask]; print("  NoChase %-26s n=%3d wr=%4.0f%% PF=%.2f sum=%+6.1f%%"%(lbl,len(s),100*s.win.mean(),pf(s.profit_ratio),100*s.profit_ratio.sum()))
print("\n=== Short_VolConfirm (42) through the same filters ===")
S=g("BOS_FRVP_LVN_VWAP_Short_VolConfirm_L")
for lbl,mask in [("all",np.ones(len(S),bool)),("rsi<=45",S.rsi14<=45),("volz>0",S.vol_z20>0),
                 ("rsi<=45&volz>0",(S.rsi14<=45)&(S.vol_z20>0)),("not SUI",~S.pair.str.startswith("SUI"))]:
    s=S[mask]; print("  %-16s n=%2d wr=%4.0f%% PF=%.2f sum=%+6.1f%%"%(lbl,len(s),100*s.win.mean(),pf(s.profit_ratio),100*s.profit_ratio.sum()))
print("SV exits:",S.exit_reason.value_counts().to_dict(),"dur_h %.1f"%(S.trade_duration.mean()/60))
print("SV mfe %.2f mae %.2f capture %.0f%%"%(S.mfe_price_pct.mean(),S.mae_price_pct.mean(),100*(100*S.profit_ratio.mean())/S.mfe_price_pct.mean()))
