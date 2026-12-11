"""Judge recompute: PF from per-trade profit_ratio (stake-independent) vs reported $ PF."""
import glob, json, zipfile, os
import pandas as pd

root = "/home/roshan/Downloads/Algotrading/research/trackA/results/runs"
rows = []
for d in sorted(glob.glob(f"{root}/*")):
    zs = sorted(glob.glob(f"{d}/*.zip"))
    if not zs:
        continue
    with zipfile.ZipFile(zs[-1]) as zf:
        n = [x for x in zf.namelist() if x.endswith(".json") and "_config" not in x and "meta" not in x][0]
        data = json.loads(zf.read(n))
    t = pd.DataFrame(list(data["strategy"].values())[0]["trades"])
    r = t.profit_ratio
    pf_r = r[r > 0].sum() / -r[r < 0].sum()
    pf_d = t.profit_abs[t.profit_abs > 0].sum() / -t.profit_abs[t.profit_abs < 0].sum()
    stake_cv = t.stake_amount.std() / t.stake_amount.mean()
    xrp = t[t.pair.str.startswith("XRP")].profit_ratio
    rows.append(dict(run=os.path.basename(d), n=len(t), pf_ratio=round(pf_r, 4), pf_usd=round(pf_d, 4),
                     stake_cv=round(stake_cv, 3), sum_ratio=round(r.sum(), 3),
                     xrp_pf_ratio=round(xrp[xrp > 0].sum() / -xrp[xrp < 0].sum(), 3),
                     trades_per_month=round(len(t) / 6.4, 1), wins_per_month=round((r > 0).sum() / 6.4, 1)))
print(pd.DataFrame(rows).to_string(index=False))
