"""Extract a backtest result zip into a plain trade export JSON + a run metadata JSON.

usage: extract_result.py <backtest-dir> <tag> <leverage> <strategy> <atr_k> <timerange>
Writes <backtest-dir>/trades.json  (the "source" file cited by invariance.csv)
       <backtest-dir>/run_meta.json
"""
import glob
import json
import os
import sys
import zipfile

bt_dir, tag, lev, cls, atr_k, trange = sys.argv[1:7]

zips = sorted(glob.glob(os.path.join(bt_dir, "backtest-result-*.zip")))
if not zips:
    print(f"EXTRACT_FAIL: no zip in {bt_dir}")
    sys.exit(1)
zpath = zips[-1]
with zipfile.ZipFile(zpath) as z:
    names = [n for n in z.namelist() if n.endswith(".json")]
    # the stats json is the one that is not a config
    stats = [n for n in names if "config" not in n]
    if not stats:
        print(f"EXTRACT_FAIL: no stats json in {zpath}")
        sys.exit(1)
    payload = json.loads(z.read(stats[0]))

trades = []
metrics = {}
for strat, st in payload["strategy"].items():
    metrics = {k: v for k, v in st.items() if k != "trades"}
    metrics["strategy_name"] = strat
    trades = st.get("trades", [])
    break

out = {
    "tag": tag,
    "strategy": cls,
    "atr_k": atr_k,
    "sweep_lev": lev,
    "timerange": trange,
    "zip": os.path.abspath(zpath),
    "metrics": metrics,
    "trades": trades,
}
dst = os.path.join(bt_dir, "trades.json")
with open(dst, "w") as f:
    json.dump(out, f)

meta = {
    "tag": tag,
    "strategy": cls,
    "atr_k": float(atr_k),
    "sweep_lev": float(lev),
    "timerange": trange,
    "backtest_start": metrics.get("backtest_start"),
    "backtest_end": metrics.get("backtest_end"),
    "total_trades": metrics.get("total_trades"),
    "trades_json": os.path.abspath(dst),
}
with open(os.path.join(bt_dir, "run_meta.json"), "w") as f:
    json.dump(meta, f, indent=1)

print(f"EXTRACTED {dst} trades={len(trades)} start={meta['backtest_start']} end={meta['backtest_end']}")
