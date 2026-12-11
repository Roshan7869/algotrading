import pandas as pd, numpy as np
pd.set_option("display.width",260)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
a=pd.read_csv(base+"data/trades.csv"); b=pd.read_csv(base+"data/trades_lev1.csv")
# rank-equivalent pool: phase rank + the 5 strategies mis-filed as matrix at lev 1
pool=pd.concat([a[a.phase=="rank"], b[(b.phase=="matrix")&(b.leverage==1)]],ignore_index=True)
fam=pool[pool.strategy.str.startswith("BOS_FRVP_LVN_VWAP")]
def pf(p):
    p=np.asarray(p,float); gl=-p[p<0].sum(); return np.inf if gl<=0 else p[p>0].sum()/gl
def gg(d): 
    p=d.profit_ratio; return p[p>0].sum(),-p[p<0].sum()
print("rank-equivalent pool rows",len(pool),"families",pool[pool.strategy.str.startswith('BOS_FRVP_LVN_VWAP')].strategy.nunique())

print("\n=== gross profit / gross loss decomposition ===")
for nm,d in [("VolConfirm (all)",fam[fam.strategy=="BOS_FRVP_LVN_VWAP_VolConfirm_L"]),
             ("VolConfirm shorts only",fam[(fam.strategy=="BOS_FRVP_LVN_VWAP_VolConfirm_L")&fam.is_short]),
             ("Short_VolConfirm",fam[fam.strategy=="BOS_FRVP_LVN_VWAP_Short_VolConfirm_L"])]:
    gp,gl=gg(d); print(f"{nm:<24} n={len(d):3d} GP={100*gp:6.1f}% GL={100*gl:6.1f}% PF={gp/gl:.2f} net={100*(gp-gl):+6.1f}%")

print("\n=== the filter stack applied OUT OF FAMILY (shorts only) ===")
def stack(d):
    return d.is_short & (d.rsi14<=45) & (d.vol_z20>0) & (d.atr_pct<=1.6)
for s in ["BOS_V1_ShortTop9_VolConfirm_L","BOS_V5_Hyperopt_VolConfirm_L","BOS_V5_Hyperopt_L",
          "BOS_FRVP_LVN_VWAP_Short_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"]:
    d=pool[pool.strategy==s]; k=d[stack(d)]
    print(f"{s:<50} all n={len(d):3d} wr={100*d.win.mean():4.0f}% PF={pf(d.profit_ratio):5.2f} sum={100*d.profit_ratio.sum():+6.1f}% | "
          f"stacked n={len(k):3d} wr={100*k.win.mean() if len(k) else 0:4.0f}% PF={pf(k.profit_ratio) if len(k) else 0:5.2f} sum={100*k.profit_ratio.sum():+6.1f}%")

print("\n=== stability: filter stack, unique shorts, first vs second half of window ===")
u=fam[fam.strategy.isin(["BOS_FRVP_LVN_VWAP_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausal_L",
   "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"])]
du=u.drop_duplicates(["pair","open_date","is_short"])
du["od"]=pd.to_datetime(du.open_date,utc=True)
mid=du.od.min()+(du.od.max()-du.od.min())/2
for lbl,m in [("first half",du.od<mid),("second half",du.od>=mid)]:
    for nm,k in [("all",pd.Series(True,index=du.index)),("stack",stack(du))]:
        x=du[m&k.values if hasattr(k,'values') else m&k]
        if len(x): print(f"  {lbl:<12}{nm:<7} n={len(x):3d} wr={100*x.win.mean():4.0f}% PF={pf(x.profit_ratio):5.2f} sum={100*x.profit_ratio.sum():+6.1f}%")
rng=np.random.default_rng(5)
k=du[stack(du)]
print("\nfinal stack on unique shorts: n=%d PF=%.2f"%(len(k),pf(k.profit_ratio)))
bs=[pf(rng.choice(k.profit_ratio.values,len(k),True)) for _ in range(4000)]
bs=np.array([x for x in bs if np.isfinite(x)])
print("  95%% CI PF [%.2f, %.2f], P(PF>1)=%.3f"%(np.percentile(bs,2.5),np.percentile(bs,97.5),(bs>1).mean()))
print("  win count: %d -> %d (trades kept %d of %d)"%(int(du.win.sum()),int(k.win.sum()),len(k),len(du)))
print("  per-pair:",k.groupby("pair").apply(lambda d: f"n={len(d)} PF={pf(d.profit_ratio):.2f}",include_groups=False).to_dict())
