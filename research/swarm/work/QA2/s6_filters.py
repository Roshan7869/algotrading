import pandas as pd, numpy as np
from scipy import stats as sps
pd.set_option("display.width",250); pd.set_option("display.max_columns",120)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
fam=pd.read_csv(base+"work/QA2/fam_pool.csv"); fam["pct"]=100*fam.profit_ratio
rng=np.random.default_rng(3)
def pf(p):
    p=np.asarray(p,float); gl=-p[p<0].sum(); return np.inf if gl<=0 else p[p>0].sum()/gl
def bci(p,n=4000):
    p=np.asarray(p,float); s=[pf(rng.choice(p,len(p),True)) for _ in range(n)]
    s=np.array([x for x in s if np.isfinite(x)]); return np.percentile(s,[2.5,97.5])

u=fam[fam.strategy.isin(["BOS_FRVP_LVN_VWAP_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausal_L",
   "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"])].copy()
u["fall_atr"]=-u.ret_24h_pct/u.atr_pct
du=u.drop_duplicates(["pair","open_date","is_short"]).sort_values(["pair","open_date"])
print("pooled rows",len(u),"unique entries",len(du))
print("unique-entry baseline: n=%d wr=%.0f%% PF=%.2f sum=%.1f%%"%(len(du),100*du.win.mean(),pf(du.profit_ratio),100*du.profit_ratio.sum()))
print("short-only baseline   : n=%d wr=%.0f%% PF=%.2f sum=%.1f%%"%(du.is_short.sum(),
      100*du[du.is_short].win.mean(),pf(du[du.is_short].profit_ratio),100*du[du.is_short].profit_ratio.sum()))

print("\n=== NoChase condition in ATR-identical entries (fall_atr band), shorts ===")
sh=du[du.is_short]
sh=sh.assign(nc=pd.cut(sh.fall_atr,[-99,0,1,2,3,99]))
print(sh.groupby("nc",observed=True).apply(lambda d: pd.Series(dict(n=len(d),wr=100*d.win.mean(),
   pf=pf(d.profit_ratio),mean_pct=100*d.profit_ratio.mean(),sum_pct=100*d.profit_ratio.sum())),include_groups=False).round(2).to_string())
print("chase band (1,3] ATR gives:",round(100*sh[(sh.fall_atr>1)&(sh.fall_atr<=3)].profit_ratio.sum(),1),"% over",
      len(sh[(sh.fall_atr>1)&(sh.fall_atr<=3)]),"trades")

def test(mask,label,rows):
    s=du[mask]; p=s.profit_ratio
    if len(s)<5: return
    lo,hi=bci(p); rows.append(dict(rule=label,kept=len(s),wr=100*s.win.mean(),pf=pf(p),
        lo=lo,hi=hi,sum_pct=100*p.sum(),mean_pct=100*p.mean()))
print("\n=== single filters on 274-row unique set ===")
rows=[]
tests={
 "baseline (all)": np.ones(len(du),bool),
 "shorts only": du.is_short.values,
 "shorts & pair!=SUI": (du.is_short&(du.pair.str.startswith("SUI")==False)).values,
 "shorts & rsi14<=45": (du.is_short&(du.rsi14<=45)).values,
 "shorts & rsi14<=40": (du.is_short&(du.rsi14<=40)).values,
 "shorts & rsi14 30-45": (du.is_short&du.rsi14.between(30,45)).values,
 "shorts & vol_z20>0": (du.is_short&(du.vol_z20>0)).values,
 "shorts & atr_pct<=1.6": (du.is_short&(du.atr_pct<=1.6)).values,
 "shorts & adx14<=40": (du.is_short&(du.adx14<=40)).values,
 "shorts & dist_ema50>=-4": (du.is_short&(du.dist_ema50_pct>=-4)).values,
 "shorts & ret_24h>-3": (du.is_short&(du.ret_24h_pct>-3)).values,
 "shorts & fall_atr<=1": (du.is_short&(du.fall_atr<=1)).values,
 "shorts & body_frac>=0.4": (du.is_short&(du.body_frac>=0.4)).values,
 "shorts & bar_dir<0": (du.is_short&(du.bar_dir<0)).values,
 "shorts & hour!=2": (du.is_short&(du.hour_utc!=2)).values,
}
for k,v in tests.items(): test(v,k,rows)
d=pd.DataFrame(rows); r=d.sort_values("pf",ascending=False).round(2); print(r.to_string(index=False))
# BH over the 13 non-baseline tests, one-sided bootstrap p vs baseline PF
print("\nBH check (bootstrap p that subset PF<=baseline PF, 2000 draws):")
base_p=du.profit_ratio.values
out=[]
for k in list(tests)[1:]:
    s=du[tests[k]].profit_ratio.values
    cnt=sum(pf(rng.choice(base_p,len(base_p),True))>=pf(s) for _ in range(2000))
    out.append((k,round(pf(s),2),cnt/2000))
out=sorted(out,key=lambda x:x[2]); m=len(out)
pv=[o[2] for o in out]; bh=np.minimum.accumulate([p*m/(i+1) for i,p in enumerate(pv)]).clip(max=1)
for (k,f,p),b in zip(out,bh): print(f"  {k:<28} PF={f:5.2f} p={p:.3f} BH={b:.3f}")

print("\n=== combined filter stack (shorts only) ===")
rows=[]
combos={
 "S0 shorts": du.is_short,
 "S1 +rsi14<=45": du.is_short&(du.rsi14<=45),
 "S2 +vol_z20>0": du.is_short&(du.rsi14<=45)&(du.vol_z20>0),
 "S3 +atr<=1.6": du.is_short&(du.rsi14<=45)&(du.vol_z20>0)&(du.atr_pct<=1.6),
 "S4 +ret24>-3": du.is_short&(du.rsi14<=45)&(du.vol_z20>0)&(du.atr_pct<=1.6)&(du.ret_24h_pct>-3),
 "S5 +adx<=40": du.is_short&(du.rsi14<=45)&(du.vol_z20>0)&(du.atr_pct<=1.6)&(du.ret_24h_pct>-3)&(du.adx14<=40),
 "S5 -SUI": du.is_short&(du.rsi14<=45)&(du.vol_z20>0)&(du.atr_pct<=1.6)&(du.ret_24h_pct>-3)&(du.adx14<=40)&(~du.pair.str.startswith("SUI")),
}
for k,v in combos.items(): test(v.values,k,rows)
print(pd.DataFrame(rows).round(2).to_string(index=False))

# per-pair breakdown of S5 to see if SUI exclusion needed
k="S5"
s=du[combos["S5"]]
print("\nS5 per pair:"); print(s.groupby("pair").apply(lambda d: pd.Series(dict(n=len(d),wr=100*d.win.mean(),
   pf=pf(d.profit_ratio),sum_pct=100*d.profit_ratio.sum())),include_groups=False).round(2).to_string())
