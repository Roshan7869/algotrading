import pandas as pd, numpy as np
from scipy import stats as sps
pd.set_option("display.width",250); pd.set_option("display.max_columns",120)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
fam=pd.read_csv(base+"work/QA2/fam_pool.csv"); fam["pct"]=100*fam.profit_ratio
rng=np.random.default_rng(11)
def pf(p):
    p=np.asarray(p,float); gl=-p[p<0].sum(); return np.inf if gl<=0 else p[p>0].sum()/gl

uniq=fam[fam.strategy.isin(["BOS_FRVP_LVN_VWAP_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausal_L",
   "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"])].copy()

print("=== A. decomposition of Short_VolConfirm vs VolConfirm on identical entries ===")
vc=fam[fam.strategy=="BOS_FRVP_LVN_VWAP_VolConfirm_L"]; sv=fam[fam.strategy=="BOS_FRVP_LVN_VWAP_Short_VolConfirm_L"]
m=sv.merge(vc,on=["pair","open_date"],suffixes=("_sv","_vc"))
print("common entries",len(m))
print("mean pct: sv %.2f  vc %.2f  delta %.2f"%(100*m.profit_ratio_sv.mean(),100*m.profit_ratio_vc.mean(),
      100*(m.profit_ratio_sv-m.profit_ratio_vc).mean()))
print("PF sv %.2f  PF vc %.2f"%(pf(m.profit_ratio_sv),pf(m.profit_ratio_vc)))
print("exit reasons sv:",m.exit_reason_sv.value_counts().to_dict())
print("exit reasons vc:",m.exit_reason_vc.value_counts().to_dict())
print("sv-only entries (n=%d):"%(len(sv)-len(m)))
only=sv.merge(vc[["pair","open_date"]],on=["pair","open_date"],how="left",indicator=True)
extra=only[only._merge=="left_only"]
print("  mean %.2f%% PF %.2f wr %.0f%% exits %s"%(100*extra.profit_ratio.mean(),pf(extra.profit_ratio),
      100*extra.win.mean(),extra.exit_reason.value_counts().to_dict()))
missing=vc.merge(sv[["pair","open_date"]],on=["pair","open_date"],how="left",indicator=True)
miss=missing[missing._merge=="left_only"]
print("vc-only entries (n=%d): mean %.2f%% PF %.2f wr %.0f%% dirs %s"%(len(miss),100*miss.profit_ratio.mean(),
      pf(miss.profit_ratio),100*miss.win.mean(),miss.is_short.value_counts().to_dict()))
print("sv full:",len(sv),"PF",round(pf(sv.profit_ratio),3),"| pair mix",sv.pair.value_counts().to_dict())

print("\n=== B. feature differences at entry: win vs loss (pooled unique, shorts only) ===")
sh=uniq[uniq.is_short].copy()
feats=["rsi14","atr_pct","adx14","dist_ema50_pct","ema50_gt_200","ret_24h_pct","ret_4h_pct","vol_z20",
       "body_frac","upper_wick_frac","lower_wick_frac","bar_dir","funding_rate","hour_utc"]
rows=[]
for f in feats:
    a=sh[sh.win==1][f].dropna(); b=sh[sh.win==0][f].dropna()
    if len(a)<3 or len(b)<3: continue
    t=0.0 if (a.std()==0 and b.std()==0) else sps.ttest_ind(a,b,equal_var=False)
    pv=t.pvalue if hasattr(t,"pvalue") else 1.0
    rows.append(dict(feat=f,n_win=len(a),win=round(a.mean(),3),loss=round(b.mean(),3),p=round(pv,4)))
d=pd.DataFrame(rows).sort_values("p")
# BH
m_=len(d); d["p"]=d.p.astype(float); d=d.sort_values("p").reset_index(drop=True)
d["bh"]=(d.p*m_/np.arange(1,m_+1)).cummin().clip(upper=1)
print(d.to_string(index=False))

print("\n=== C. entry-condition bands vs outcome (shorts, pooled) ===")
def band(col,bins,labels=None):
    sh["_b"]=pd.cut(sh[col],bins)
    t=sh.groupby("_b",observed=True).apply(lambda x: pd.Series(dict(n=len(x),wr=100*x.win.mean(),
        pf=pf(x.profit_ratio),mean_pct=100*x.profit_ratio.mean(),sum_pct=100*x.profit_ratio.sum())),include_groups=False)
    print(f"--- {col}"); print(t.round(2).to_string())
for c,b in [("rsi14",[0,40,50,60,70,100]),("atr_pct",[0,0.8,1.2,1.6,2.2,10]),
            ("adx14",[0,20,25,30,40,100]),("vol_z20",[-5,-0.5,0,0.5,1,10]),
            ("dist_ema50_pct",[-100,-4,-2,0,2,100]),("ret_24h_pct",[-100,-6,-3,0,3,100]),
            ("body_frac",[0,0.2,0.4,0.6,0.8,1.01]),("funding_rate",[-1,-0.0003,-0.0001,0,0.0001,1])]:
    band(c,b)
print("--- bar_dir"); print(sh.groupby("bar_dir").apply(lambda x: pd.Series(dict(n=len(x),wr=100*x.win.mean(),
   pf=pf(x.profit_ratio),mean_pct=100*x.profit_ratio.mean())),include_groups=False).round(2).to_string())
print("--- hour_utc"); print(sh.groupby(sh.hour_utc//3).apply(lambda x: pd.Series(dict(n=len(x),wr=100*x.win.mean(),
   pf=pf(x.profit_ratio),mean_pct=100*x.profit_ratio.mean())),include_groups=False).round(2).to_string())
print("--- weekday"); print(sh.groupby("weekday").apply(lambda x: pd.Series(dict(n=len(x),wr=100*x.win.mean(),
   pf=pf(x.profit_ratio),mean_pct=100*x.profit_ratio.mean())),include_groups=False).round(2).to_string())
