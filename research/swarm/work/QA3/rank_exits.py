import json, pandas as pd, numpy as np
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
rows = [json.loads(l) for l in open('/home/roshan/Downloads/Algotrading/research/last30/results_rank.jsonl')]
for r in sorted(rows, key=lambda x: x.get('pf_trade', 9)):
    print(f"{r['strategy']:<46} pf={r.get('pf_trade',float('nan')):.3f} n={r.get('trades',0):>3} L/S={int(r.get('longs',0))}/{int(r.get('shorts',0))} "
          f"pnl={r.get('pnl_pct',0):>7.2f} dd={r.get('max_dd_pct',0):>6.2f} rc={r.get('rc')}")
    print(f"    exits={r.get('exit_reasons')}")
    if r.get('per_pair'):
        print(f"    pairs={ {k: (v.get('trades'), round(v.get('pf',v.get('profit',0)),2) if isinstance(v,dict) else v) for k,v in r['per_pair'].items()} }")
