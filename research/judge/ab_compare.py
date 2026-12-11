"""Trade-by-trade equality check of judge A/B probe zips."""
import glob, json, zipfile
import pandas as pd

def trades(d):
    z = sorted(glob.glob(f"{d}/*.zip"))[-1]
    with zipfile.ZipFile(z) as zf:
        name = [n for n in zf.namelist() if n.endswith(".json") and "_config" not in n and "meta" not in n][0]
        data = json.loads(zf.read(name))
    strat = list(data["strategy"].values())[0]
    df = pd.DataFrame(strat["trades"])
    return df[["pair", "is_short", "open_date", "close_date", "open_rate", "close_rate", "profit_ratio", "exit_reason"]]

a = trades("/home/roshan/Downloads/Algotrading/research/judge/ab/a")
b = trades("/home/roshan/Downloads/Algotrading/research/judge/ab/b")
print("rows", len(a), len(b))
print("identical:", a.reset_index(drop=True).equals(b.reset_index(drop=True)))
print(a.exit_reason.value_counts().to_dict())
