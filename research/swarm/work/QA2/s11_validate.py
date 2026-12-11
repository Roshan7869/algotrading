import pandas as pd, numpy as np
pd.set_option("display.width",260)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
a=pd.read_csv(base+"data/trades.csv"); b=pd.read_csv(base+"data/trades_lev1.csv")
pool=pd.concat([a[a.phase=="rank"], b[(b.phase=="matrix")&(b.leverage==1)]],ignore_index=True)
def pf(p):
    p=np.asarray(p,float); gl=-p[p<0].sum(); return np.inf if gl<=0 else p[p>0].sum()/gl
print("duplicate check V5_Hyperopt_VolConfirm vs V1_ShortTop9_VolConfirm:")
x=pool[pool.strategy=="BOS_V5_Hyperopt_VolConfirm_L"]; y=pool[pool.strategy=="BOS_V1_ShortTop9_VolConfirm_L"]
print("V5 n",len(x),"V1 n",len(y),"V5 subset of V1:",set(zip(x.pair,x.open_date))<=set(zip(y.pair,y.open_date)))
print("V5 pairs",x.pair.value_counts().to_dict(),"V1 pairs",y.pair.value_counts().to_dict())

fam=pool[pool.strategy.str.startswith("BOS_FRVP_LVN_VWAP")]
u=fam[fam.strategy.isin(["BOS_FRVP_LVN_VWAP_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausal_L",
   "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"])]
du=u.drop_duplicates(["pair","open_date","is_short"]).copy()
du["od"]=pd.to_datetime(du.open_date,utc=True)
du["fall_atr"]=-du.ret_24h_pct/du.atr_pct
mid=du.od.min()+(du.od.max()-du.od.min())/2
rng=np.random.default_rng(21)
rules={
 "shorts only":du.is_short,
 "shorts & rsi14<=45":du.is_short&(du.rsi14<=45),
 "shorts & vol_z20>0":du.is_short&(du.vol_z20>0),
 "shorts & ret24>-3%":du.is_short&(du.ret_24h_pct>-3),
 "shorts & atr<=1.6%":du.is_short&(du.atr_pct<=1.6),
 "shorts & chase 1-3ATR (INVERT NoChase)":du.is_short&du.fall_atr.between(1,3,inclusive="right"),
 "STACK shorts&rsi<=45&volz>0&atr<=1.6":du.is_short&(du.rsi14<=45)&(du.vol_z20>0)&(du.atr_pct<=1.6),
}
print("\nrule-by-rule (unique entries, baseline n=102 PF=%.2f):" % pf(du.profit_ratio))
print(f"{'rule':<40}{'n':>4}{'wr':>6}{'PF':>7}{'95%CI':>16}{'sum%':>8}{'wins':>6}{'1H PF':>8}{'2H PF':>8}")
for nm,m in rules.items():
    s=du[m.values]; p=s.profit_ratio.values
    bs=np.array([pf(rng.choice(p,len(p),True)) for _ in range(3000)]); bs=bs[np.isfinite(bs)]
    h1=p[(s.od<mid).values]; h2=p[(s.od>=mid).values]
    print(f"{nm:<40}{len(s):>4}{100*s.win.mean():>5.0f}%{pf(p):>7.2f}{'[%.2f,%.2f]'%tuple(np.percentile(bs,[2.5,97.5])):>16}"
          f"{100*p.sum():>+8.1f}{int(s.win.sum()):>6}{pf(h1):>8.2f}{pf(h2):>8.2f}")
print("\nnote: 'shorts only' wins=%d vs stack wins=%d (PF up, absolute wins down)"%(
   du[du.is_short].win.sum(),du[(du.is_short)&(du.rsi14<=45)&(du.vol_z20>0)&(du.atr_pct<=1.6)].win.sum()))
