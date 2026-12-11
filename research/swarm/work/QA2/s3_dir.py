import pandas as pd, numpy as np
pd.set_option("display.width",250); pd.set_option("display.max_columns",120)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
a=pd.read_csv(base+"data/trades.csv"); b=pd.read_csv(base+"data/trades_lev1.csv")
pool=pd.concat([a[a.phase=="rank"], b[b.run=="BOS_FRVP_LVN_VWAP_Short_VolConfirm_L_lev1"]],ignore_index=True)
fam=pool[pool.strategy.str.startswith("BOS_FRVP_LVN_VWAP")].copy()
fam.to_csv(base+"work/QA2/fam_pool.csv",index=False)

def st(d):
    p=d.profit_ratio; gp=p[p>0].sum(); gl=-p[p<0].sum()
    return pd.Series(dict(n=len(d),wr=100*d.win.mean(),mean_bp=1e4*p.mean(),pf=gp/gl if gl>0 else np.nan,
        sum_pct=100*p.sum()))
print("== direction split, all family names ==")
print(fam.groupby(["strategy","is_short"]).apply(st,include_groups=False).round(2).to_string())

print("\n== is Short_VolConfirm's short set a SUBSET of VolConfirm's shorts? ==")
vc=fam[(fam.strategy=="BOS_FRVP_LVN_VWAP_VolConfirm_L")&(fam.is_short)]
sv=fam[(fam.strategy=="BOS_FRVP_LVN_VWAP_Short_VolConfirm_L")]
k=lambda d: set(zip(d.pair,d.open_date))
print("vc shorts",len(k(vc)),"sv",len(k(sv)),"sv subset of vc shorts:",k(sv)<=k(vc),"vc subset of sv:",k(vc)<=k(sv))
both=k(sv)&k(vc); print("overlap",len(both))
print("sv extra entries (not in vc):",sorted(k(sv)-k(vc))[:10])
m=sv.merge(vc[["pair","open_date","profit_ratio","exit_reason","trade_duration"]],on=["pair","open_date"],suffixes=("_sv","_vc"))
print("profit diff on overlap: max abs",(m.profit_ratio_sv-m.profit_ratio_vc).abs().max(),"n",len(m))
print("same exit_reason frac",(m.exit_reason_sv==m.exit_reason_vc).mean())

print("\n== pooled longs vs shorts (dedupe: VolConfirm+Causal+ATR, drop dup names) ==")
uniq=fam[fam.strategy.isin(["BOS_FRVP_LVN_VWAP_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausal_L",
   "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"])]
print(uniq.groupby("is_short").apply(st,include_groups=False).round(2).to_string())

print("\n== ATR / NoChase mechanism: same entries? ==")
for s in ["BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"]:
    d=fam[fam.strategy==s]; print(s,"dur_h",round(d.trade_duration.mean()/60,2),
       "days",round(d.trade_duration.sum()/60/24,1), "exits",d.exit_reason.value_counts().to_dict())
c=fam[fam.strategy=="BOS_FRVP_LVN_VWAP_VolConfirmCausal_L"]
atr=fam[fam.strategy=="BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L"]
print("Causal entries",len(c),"ATR entries",len(atr),"ATR superset of Causal:",k(atr)>=k(c))
print("Causal-only entries",len(k(c)-k(atr)))
