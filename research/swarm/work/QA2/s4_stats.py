import pandas as pd, numpy as np, itertools, json, sys
from scipy import stats as sps
pd.set_option("display.width",250); pd.set_option("display.max_columns",120)
base="/home/roshan/Downloads/Algotrading/research/swarm/"
fam=pd.read_csv(base+"work/QA2/fam_pool.csv")
fam["pct"]=100*fam.profit_ratio          # at lev 1, profit_ratio ~ price move
rng=np.random.default_rng(7)

def pf(p):
    p=np.asarray(p,float); gl=-p[p<0].sum()
    return np.inf if gl<=0 else p[p>0].sum()/gl
def boot_ci(p,fn=pf,n=4000):
    p=np.asarray(p,float); s=[fn(rng.choice(p,len(p),True)) for _ in range(n)]
    s=[x for x in s if np.isfinite(x)]
    return np.percentile(s,[2.5,50,97.5]) if s else (np.nan,)*3
def wilson(k,n):
    if n==0: return (np.nan,np.nan)
    z=1.96; ph=k/n; d=1+z*z/n
    c=(ph+z*z/(2*n))/d; hw=z*np.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/d
    return (100*(c-hw),100*(c+hw))
def rep(d,name):
    p=d.profit_ratio; lo,md,hi=boot_ci(p)
    wl,wh=wilson(int(d.win.sum()),len(d))
    print(f"{name:<52} n={len(d):<4} WR={100*d.win.mean():5.1f}% [{wl:.0f},{wh:.0f}] "
          f"PF={pf(p):5.2f} [{lo:.2f},{hi:.2f}] mean={100*p.mean():+6.2f}% sum={100*p.sum():+7.1f}%")

S=lambda n: fam[fam.strategy.str.startswith(n)]
print("=== 1. families, deduped (dup names dropped) ===")
for n in ["BOS_FRVP_LVN_VWAP_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausal_L",
          "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L",
          "BOS_FRVP_LVN_VWAP_Short_VolConfirm_L"]:
    rep(fam[fam.strategy==n],n.replace("BOS_FRVP_LVN_VWAP_",""))

print("\n=== 2. direction, per unique trade set ===")
for n in ["BOS_FRVP_LVN_VWAP_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausal_L",
          "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"]:
    d=fam[fam.strategy==n]
    for sh,lbl in [(False,"long "),(True,"short")]:
        rep(d[d.is_short==sh],f"{n.replace('BOS_FRVP_LVN_VWAP_','')[:38]:<38} {lbl}")

print("\n=== 3. pooled unique entries (4 sets, 274 trades) dir split ===")
uniq=fam[fam.strategy.isin(["BOS_FRVP_LVN_VWAP_VolConfirm_L","BOS_FRVP_LVN_VWAP_VolConfirmCausal_L",
   "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR_L","BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase_L"])]
for sh,lbl in [(False,"LONG"),(True,"SHORT")]: rep(uniq[uniq.is_short==sh],f"pooled {lbl}")
print("  long share of trades %.0f%%, of gross loss %.0f%%"%(100*(~uniq.is_short).mean(),
      100*(-uniq.loc[~uniq.is_short,"profit_ratio"].clip(upper=0).sum())/-uniq.profit_ratio.clip(upper=0).sum()))

print("\n=== 4. exit reasons (unique sets) ===")
t=uniq.groupby(["exit_reason"]).apply(lambda d: pd.Series(dict(n=len(d),wr=100*d.win.mean(),
   mean_pct=100*d.profit_ratio.mean(),sum_pct=100*d.profit_ratio.sum(),pf=pf(d.profit_ratio),
   dur_h=d.trade_duration.mean()/60)),include_groups=False)
print(t.round(2).to_string())

print("\n=== 5. MFE / MAE give-back, by outcome ===")
for lab,d in [("winner",uniq[uniq.win==1]),("loser",uniq[uniq.win==0])]:
    print(f"{lab}: n={len(d)} mfe%={d.mfe_price_pct.mean():.2f} mae%={d.mae_price_pct.mean():.2f} "
          f"captured%={d.profit_ratio.mean()*100:.2f} capture_ratio={100*d.profit_ratio.mean()/d.mfe_price_pct.mean():.0f}%")
uniq=uniq.assign(giveback=uniq.mfe_price_pct-100*uniq.profit_ratio)
print("give-back (mfe%% - realised%%): winners median %.2f p90 %.2f ; losers median %.2f"%(
  uniq[uniq.win==1].giveback.median(),uniq[uniq.win==1].giveback.quantile(.9),uniq[uniq.win==0].giveback.median()))
print("\nby exit reason: mean mfe, realised, capture%")
g=uniq.groupby("exit_reason").apply(lambda d: pd.Series(dict(n=len(d),
   mfe=d.mfe_price_pct.mean(),real=100*d.profit_ratio.mean(),
   cap=100*(100*d.profit_ratio.mean())/d.mfe_price_pct.mean())),include_groups=False)
print(g.round(1).to_string())

print("\n=== 6. per pair ===")
print(uniq.groupby(["pair"]).apply(lambda d: pd.Series(dict(n=len(d),wr=100*d.win.mean(),
   pf=pf(d.profit_ratio),sum_pct=100*d.profit_ratio.sum())),include_groups=False).round(2).to_string())
print()
print(uniq.groupby(["pair","is_short"]).apply(lambda d: pd.Series(dict(n=len(d),wr=100*d.win.mean(),
   pf=pf(d.profit_ratio),sum_pct=100*d.profit_ratio.sum())),include_groups=False).round(2).to_string())
