import json, pandas as pd
pd.set_option('display.width', 250)
rows = [json.loads(l) for l in open('/home/roshan/Downloads/Algotrading/research/last30/results_rank.jsonl')]
d = pd.DataFrame([{k: v for k, v in r.items() if k not in ('exit_reasons', 'per_pair', 'trade_leverages')} for r in rows])
print(d[['strategy', 'trades', 'wins', 'winrate', 'pf_trade', 'pnl_pct', 'max_dd_pct', 'longs', 'shorts']]
      .sort_values('pf_trade').to_string())
print('\n--- exit reasons ---')
for r in sorted(rows, key=lambda x: x['pf_trade']):
    print(f"{r['strategy']:<45} pf={r['pf_trade']:.3f} n={r['trades']:>3} L/S={r['longs']}/{r['shorts']} exits={r['exit_reasons']}")
