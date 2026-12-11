"""Exit-reason breakdown per run -> research/trackA/exit_reasons.csv"""
import glob
import json
import os

import pandas as pd

R = "/home/roshan/Downloads/Algotrading/research/trackA/results/runs"
OUT = "/home/roshan/Downloads/Algotrading/research/trackA/exit_reasons.csv"

rows = []
for mp in sorted(glob.glob(os.path.join(R, "*", "run_meta.json"))):
    meta = json.load(open(mp))
    d = json.load(open(meta["trades_json"]))
    counts = pd.Series([t["exit_reason"] for t in d["trades"]]).value_counts().to_dict()
    for reason, n in counts.items():
        rows.append({"tag": meta["tag"], "strategy": meta["strategy"], "lev": meta["sweep_lev"],
                     "exit_reason": reason, "n": n,
                     "source": os.path.relpath(meta["trades_json"], "/home/roshan/Downloads/Algotrading")})

df = pd.DataFrame(rows).sort_values(["tag", "n"], ascending=[True, False])
df.to_csv(OUT, index=False)
print(df.pivot_table(index="tag", columns="exit_reason", values="n", fill_value=0).to_string())
print("wrote", OUT)
