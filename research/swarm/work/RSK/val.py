import pandas as pd, numpy as np, sys
sys.path.insert(0,'research')
from validation.bootstrap import bootstrap_ci
from validation.dsr import deflated_sharpe_ratio, psr, expected_max_sharpe
from validation.metrics import profit_factor, expectancy, max_drawdown
pd.set_option('display.width',220)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
r1 = df[df.phase=='rank'].copy()
top=['BOS_V3_LateTrailMerge_L','BOS_V1_ShortTop9_L','BOS_V2_Short_SL6_L',
     'BOS_FRVP_LVN_VWAP_Short_VolConfirm_L','BOS_V2_Short_SL4_L']
# trial sharpes: all 20 strategies at 1x (rank phase)
sh={}
for s,g in r1.groupby('strategy'):
    x=g.profit_ratio.values
    if x.std()>0: sh[s]=x.mean()/x.std()
var_trial=float(np.var(list(sh.values())))
print(f"rank-phase trial sharpes: n={len(sh)} var={var_trial:.6f}  max={max(sh.values()):.3f}")
rows=[]
for s in top:
    g=m[(m.strategy==s)&(m.leverage==1.0)].sort_values('close_date')
    b=bootstrap_ci(g,n_boot=2000,mean_block=5.0)
    x=g.profit_ratio.values
    d=deflated_sharpe_ratio(x,n_trials=len(sh),var_trial_sharpes=var_trial)
    p=psr(x,0.0)
    rows.append(dict(strategy=s[:26],n=len(g),pf=round(profit_factor(g),3),
        pf_lo=round(b['pf_ci'][0],3) if b['pf_ci'][0] else None, pf_hi=round(b['pf_ci'][1],3) if b['pf_ci'][1] else None,
        exp_pct=round(100*expectancy(g),3),
        exp_lo=round(100*b['expectancy_ci'][0],3), exp_hi=round(100*b['expectancy_ci'][1],3),
        sr_trade=round(x.mean()/x.std(),4), psr=round(p,4) if p else None, dsr=round(d,4) if d else None))
print(pd.DataFrame(rows).to_string(index=False))
print("\nbootstrap detail first strategy:", {k:v for k,v in b.items() if k!='idx'})
# also DSR on the deduped portfolio (V1 only, drop SL4/SL6 clones)
print("\n=== deduped portfolio: V1 + FRVP + V3 (1x), pooled trade sequence ===")
pool=m[(m.leverage==1.0)&(m.strategy.isin(['BOS_V1_ShortTop9_L','BOS_FRVP_LVN_VWAP_Short_VolConfirm_L','BOS_V3_LateTrailMerge_L']))].sort_values('close_date')
b=bootstrap_ci(pool,n_boot=2000,mean_block=5.0)
print("n",len(pool),"PF",round(profit_factor(pool),3),"PF CI",tuple(round(v,3) for v in b['pf_ci']),
      "exp%",round(100*expectancy(pool),3),"exp CI",tuple(round(100*v,3) for v in b['expectancy_ci']))
x=pool.profit_ratio.values
print("SR/trade",round(x.mean()/x.std(),4),"PSR",round(psr(x,0),4),"DSR(20 trials)",round(deflated_sharpe_ratio(x,n_trials=len(sh),var_trial_sharpes=var_trial),4))
# null: direction-matched baseline = all shorts, all 20 strategies at 1x
print("\n=== direction-matched baseline: all 20 strategies @1x, all shorts ===")
b2=bootstrap_ci(r1,n_boot=2000,mean_block=5.0)
print("n",len(r1),"PF",round(profit_factor(r1),3),"CI",tuple(round(v,3) for v in b2['pf_ci']),"exp%",round(100*expectancy(r1),3))
