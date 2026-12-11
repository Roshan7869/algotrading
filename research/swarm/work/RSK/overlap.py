import pandas as pd, numpy as np
df = pd.read_csv('research/swarm/data/trades.csv')
m = df[df.phase=='matrix'].copy()
m['key']=m.pair+'|'+m.open_date+'|'+m.is_short.astype(str)
for s,g in m.groupby('strategy'):
    sets={l:set(gg.key) for l,gg in g.groupby('leverage')}
    base=sets[1.0]
    print(f"\n{s}: 1x n={len(base)}")
    for l in sorted(sets):
        if l==1.0: continue
        inter=base & sets[l]
        print(f"  {l}x n={len(sets[l])}  overlap with 1x={len(inter)}  pct_of_1x={len(inter)/len(base):.0%}  new={len(sets[l]-base)}")
