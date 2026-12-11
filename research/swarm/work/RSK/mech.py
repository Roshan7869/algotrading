import pandas as pd, numpy as np
pd.set_option('display.width',200)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
m['mae_x_lev']=m.mae_price_pct*m.leverage
m['liq_dist_05']=100*(1/m.leverage-0.005)   # pct price move, mmr 0.5%
m['liq_dist_10']=100*(1/m.leverage-0.010)   # mmr 1.0%
print("=== profit_ratio on stop_loss exits ===")
sl=m[m.exit_reason.str.contains('stop_loss')]
print(sl.groupby('leverage').profit_ratio.describe()[['count','min','25%','50%','max']].round(4))
print("\n=== mae_price_pct * lev, all trades, by leverage ===")
print(m.groupby('leverage').mae_x_lev.describe(percentiles=[.5,.9,.99])[['count','min','50%','90%','99%','max']].round(2))
print("\n=== worst mae vs liquidation distance (price %) ===")
for l,g in m.groupby('leverage'):
    print(f"lev={l:4}: worst mae={g.mae_price_pct.max():6.3f}%  liq_dist(mmr1%)={100*(1/l-0.01):7.3f}%  liq_dist(mmr0.5%)={100*(1/l-0.005):7.3f}%  headroom(mm1%)={100*(1/l-0.01)/g.mae_price_pct.max():5.2f}x")
print("\n=== mae_x_lev exceed 10%? by lev ===")
print(m.groupby('leverage').apply(lambda g: pd.Series({'n':len(g),'n_mae_lev_gt_10pct':int((g.mae_x_lev>10).sum()),'max_mae_lev':round(g.mae_x_lev.max(),2)})))
print("\n=== funding fees vs leverage (per strategy norm) ===")
print(m.groupby(['strategy','leverage']).funding_fees.sum().unstack().round(2))
