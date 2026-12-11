import pandas as pd, numpy as np
pd.set_option('display.width',220)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
base=m[m.leverage==1.0]
q=base.mae_price_pct.quantile([.5,.75,.9,.95,.99]).round(3)
print("1x MAE (uncensored by tight stops) percentiles, price %:", q.to_dict(), "worst", round(base.mae_price_pct.max(),3))

print("\n=== leverage table: stop distance, liquidation distance, stop-rate predicted vs observed ===")
print(f"{'L':>3} {'priceStop%':>10} {'mmr1%_liq%':>10} {'mmr0.5%_liq%':>12} {'pred_stoprate':>13} {'obs_stoprate':>12} {'obs_worst_mae%':>14} {'worstMAE/liq':>12} {'edgeRetained':>12}")
rows=[]
for L in (1,3,6,12,18):
    g=m[m.leverage==L]
    stop=4.0/L
    liq1=100*(1/L-0.01); liq05=100*(1/L-0.005)
    pred=(base.mae_price_pct> stop).mean()
    obs=g.exit_reason.str.contains('stop').mean()
    wm=g.mae_price_pct.max()
    nret=(100*(g.profit_ratio/g.leverage).mean())
    edge=nret/1.0049
    print(f"{L:3d} {stop:10.3f} {liq1:10.2f} {liq05:12.2f} {pred:13.3f} {obs:12.3f} {wm:14.3f} {wm/liq1:12.2f} {edge:12.3f}")
    rows.append(dict(L=L,stop=stop,liq1=liq1,pred=pred,obs=obs,wm=wm,edge=edge))
t=pd.DataFrame(rows)

print("\n=== uncensored stress: 1x MAE scaled by L vs liquidation distance (no stop) ===")
for L in (1,3,6,12,18):
    ex=base.mae_price_pct*L
    liq=100*(1/L-0.01)
    print(f" L={L:2d}: frac of trades whose 1x-excursion x L would exceed liq(mm1%) = {(ex>liq).mean():.3f}   max excursion={ex.max():.1f}% of margin (=price {base.mae_price_pct.max():.2f}% x {L})")
print("\n=== worst single 5m bar intrabar range (30d window) vs liq distance ===")
bars={'SOL':3.813,'XRP':3.475,'SUI':4.214}; bars1h={'SOL':5.958,'XRP':5.856,'SUI':7.844}
for L in (1,3,6,12,18):
    liq=100*(1/L-0.01)
    print(f" L={L:2d}: liq={liq:6.2f}%  worst 5m bar={max(bars.values()):.2f}% -> {max(bars.values())/liq:.2f}x  worst 1h bar={max(bars1h.values()):.2f}% -> {max(bars1h.values())/liq:.2f}x")
