import pandas as pd, numpy as np
pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
m['dir']=np.where(m.is_short,-1,1)
m['price_move_pct']=100*(m.close_rate/m.open_rate-1)*m.dir
m['implied_move_pct']=100*m.profit_ratio/m.leverage
m['min_move_pct']=100*(m.min_rate/m.open_rate-1)*m.dir
m['max_move_pct']=100*(m.max_rate/m.open_rate-1)*m.dir
x=m[(m.leverage==18)&(m.exit_reason=='stop_loss')].head(8)
print(x[['strategy','pair','open_rate','close_rate','min_rate','max_rate','profit_ratio','leverage','price_move_pct','implied_move_pct','min_move_pct','mae_price_pct','trade_duration']].to_string())
print("\ncorr implied vs price_move:",m.implied_move_pct.corr(m.price_move_pct).round(4))
print("mean abs diff:",(m.implied_move_pct-m.price_move_pct).abs().mean().round(4))
print("\nratio implied/price by lev:")
print((m.implied_move_pct/m.price_move_pct.replace(0,np.nan)).groupby(m.leverage).median().round(5))
print("\nmae vs -min_move by lev (median):")
print(pd.DataFrame({'mae':m.mae_price_pct,'negmin':-m.min_move_pct,'lev':m.leverage}).groupby('lev').median().round(3))
