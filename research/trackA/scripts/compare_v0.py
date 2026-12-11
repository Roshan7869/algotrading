"""Compare the in-repo V0 leverage wrapper against scratch LevWrap.BosCausalLev on the same window."""
import json

A = json.load(open("/home/roshan/Downloads/Algotrading/research/trackA/results/runs/V0_bos_lev3/trades.json"))
B = json.load(open("/home/roshan/Downloads/Algotrading/research/trackA/results/crosscheck/V0_inrepo_lev3/trades.json"))


def key(d):
    return [(t["pair"], t["open_date"]) for t in d["trades"]]


ka, kb = key(A), key(B)
print("LevWrap.BosCausalLev   trades:", len(ka), "pf:", round(A["metrics"]["profit_factor"], 4),
      "final:", round(A["metrics"]["final_balance"], 4))
print("in-repo ...CausalLev   trades:", len(kb), "pf:", round(B["metrics"]["profit_factor"], 4),
      "final:", round(B["metrics"]["final_balance"], 4))
print("identical trade list (pair, open_date):", ka == kb)
if ka != kb:
    sa, sb = set(ka), set(kb)
    print("  only in LevWrap:", len(sa - sb), "only in in-repo:", len(sb - sa))
print("identical profit_total_abs:", round(A["metrics"]["profit_total_abs"], 6) == round(B["metrics"]["profit_total_abs"], 6))
