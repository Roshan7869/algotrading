import json, glob, os, zipfile
import pandas as pd
rows = []
for z in sorted(glob.glob('/home/roshan/Downloads/Algotrading/research/swarm/work/QA3/variants_out/*.zip')):
    zf = zipfile.ZipFile(z)
    js = json.loads(zf.read([n for n in zf.namelist() if n.endswith('.json') and 'config' not in n][0]))
    k = list(js['strategy'])[0]
    d = js['strategy'][k]
    rows.append(dict(variant=k, n=d['total_trades'], win=round(d['winrate'] * 100, 1),
                     pnl=round(d['profit_total'] * 100, 2), pf=round(d['profit_factor'] or 0, 2),
                     dd=round(d['max_drawdown_account'] * 100, 2), avg=round(d['profit_mean'] * 100, 2),
                     L=d['trade_count_long'], S=d['trade_count_short'],
                     exits={r['key']: r['trades'] for r in d['exit_reason_summary']} if 'exit_reason_summary' in d else {}))
df = pd.DataFrame(rows).sort_values('pnl', ascending=False)
print(df.drop(columns=['exits']).to_string(index=False))
for r in rows:
    print(f"{r['variant']:<28} {r['exits']}")
