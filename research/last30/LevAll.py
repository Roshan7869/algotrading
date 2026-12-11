"""Simulation-only wrappers: every repo strategy with leverage forced from env SWEEP_LEV.
Original strategy files are imported, never modified. Class name = <Original>_L."""
import importlib.util, inspect, os, sys, glob, traceback
from freqtrade.strategy import IStrategy

R = "/home/roshan/Downloads/Algotrading/user_data/strategies"
DIRS = [R, R + "/ssrn-2147012_stat_arb_hft"]
for p in DIRS:
    if p not in sys.path:
        sys.path.insert(0, p)


def _lev(self, pair, current_time, current_rate, proposed_leverage, max_leverage, entry_tag, side, **kw):
    return float(min(float(os.environ.get("SWEEP_LEV", "1")), max_leverage))


LOAD_ERRORS = {}
WRAPPED = []
_seen = set()
for d in DIRS:
    for f in sorted(glob.glob(d + "/*.py")):
        name = os.path.splitext(os.path.basename(f))[0]
        if name.startswith("_") or name in ("leverage_config",):
            continue
        try:
            spec = importlib.util.spec_from_file_location("lvsrc_" + name, f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception as e:  # noqa
            LOAD_ERRORS[name] = repr(e)[:200]
            continue
        for cname, obj in inspect.getmembers(mod, inspect.isclass):
            if obj.__module__ != mod.__name__ or not issubclass(obj, IStrategy) or obj is IStrategy:
                continue
            if cname in _seen or "Mixin" in cname:
                continue
            _seen.add(cname)
            new = type(cname + "_L", (obj,), {"leverage": _lev, "__module__": __name__})
            globals()[new.__name__] = new
            WRAPPED.append((new.__name__, os.path.relpath(f, R), getattr(obj, "timeframe", "?"), bool(getattr(obj, "can_short", False))))

if __name__ == "__main__":
    for w in WRAPPED:
        print("\t".join(map(str, w)))
    for k, v in LOAD_ERRORS.items():
        print("LOADERR", k, v)
