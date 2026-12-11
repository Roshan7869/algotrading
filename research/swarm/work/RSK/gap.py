import pandas as pd, numpy as np
base='user_data/data/binance/futures/'
out={}
for p in ('SOL','XRP','SUI'):
    for tf in ('5m','1h'):
        f=f'{base}{p}_USDT_USDT-{tf}-futures.feather'
        c=pd.read_feather(f)
        c['date']=pd.to_datetime(c['date'],utc=True)
        c=c[c.date>='2026-10-24']
        rng=100*(c.high-c.low)/c.open          # intrabar range on entry price
        gapdn=100*(c.open-c.low)/c.open        # worst adverse move from bar open (short)
        body=100*(c.close-c.open)/c.open
        out[(p,tf)]=dict(bars=len(c),max_range=round(rng.max(),3),p999=round(rng.quantile(.999),3),
            max_gapdn=round(gapdn.max(),3),max_body_up=round(body.max(),3),
            max_1bar_up=round((100*(c.high-c.open)/c.open).max(),3))
print(pd.DataFrame(out).T.to_string())
