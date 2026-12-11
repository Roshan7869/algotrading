"""Build research/trackA/invariance.csv from extracted trade exports.

Every row is computed from <run dir>/trades.json (path recorded in the `source` column).
PF is written as "n/a" when there are zero losing trades (undefined).
"""
import glob
import json
import os

import numpy as np
import pandas as pd

REPO = "/home/roshan/Downloads/Algotrading"
RUNDIR = os.path.join(REPO, "research/trackA/results/runs")
OUT = os.path.join(REPO, "research/trackA/invariance.csv")
OUT_PAIR = os.path.join(REPO, "research/trackA/per_pair.csv")
STOP_OUT = os.path.join(REPO, "research/trackA/stop_proof.txt")
FEE = 0.0005
DATA = os.path.join(REPO, "user_data/data/binance/futures")

VAR_ORDER = {"V0": 0, "V1": 1, "V2": 2}
CLS = {
    "BosCausalLev": "V0",
    "BOS_FRVP_LVN_VWAP_VolConfirmCausalATR": "V1",
    "BOS_FRVP_LVN_VWAP_VolConfirmCausalATRNoChase": "V2",
}
STOP_REASONS = {"stop_loss", "trailing_stop_loss"}

_atr_cache = {}


def atr_series(pair: str) -> pd.DataFrame:
    if pair in _atr_cache:
        return _atr_cache[pair]
    base = pair.split("/")[0]
    f = os.path.join(DATA, f"{base}_USDT_USDT-1h-futures.feather")
    df = pd.read_feather(f)
    df["date"] = pd.to_datetime(df["date"], utc=True)
    df = df.sort_values("date").reset_index(drop=True)
    h, l, c = df["high"], df["low"], df["close"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    df["atr"] = tr.rolling(14).mean()
    _atr_cache[pair] = df
    return df


def atr_at(df: pd.DataFrame, ts) -> float:
    """ATR of the last candle that had closed before `ts` (matches the strategy's strict rule)."""
    idx = df["date"].searchsorted(pd.Timestamp(ts).tz_convert("UTC"), side="left") - 1
    if idx < 0:
        return float("nan")
    return float(df["atr"].iloc[idx])


def best_close(df: pd.DataFrame, t0, t1, is_short: bool) -> float:
    """Best close in [t0, t1) — the candles the strategy had seen when the exit candle opened."""
    sub = df[(df["date"] >= pd.Timestamp(t0)) & (df["date"] < pd.Timestamp(t1))]["close"]
    if len(sub) == 0:
        return float("nan")
    return float(sub.min() if is_short else sub.max())


def load_runs():
    runs = []
    for meta_path in sorted(glob.glob(os.path.join(RUNDIR, "*", "run_meta.json"))):
        with open(meta_path) as f:
            meta = json.load(f)
        with open(meta["trades_json"]) as f:
            payload = json.load(f)
        runs.append((meta, payload))
    return runs


def trade_fee(t) -> float:
    amount = t["amount"]
    return amount * t["open_rate"] * t["fee_open"] + amount * t["close_rate"] * t["fee_close"]


def main():
    rows, pair_rows, stop_lines = [], [], []
    stop_examples = []

    for meta, payload in load_runs():
        trades = payload["trades"]
        m = payload["metrics"]
        var = CLS[meta["strategy"]]
        lev = meta["sweep_lev"]
        tag = meta["tag"]

        n = len(trades)
        wins = sum(1 for t in trades if t["profit_abs"] > 0)
        losses = sum(1 for t in trades if t["profit_abs"] < 0)
        draws = n - wins - losses
        gp = sum(t["profit_abs"] for t in trades if t["profit_abs"] > 0)
        gl = sum(t["profit_abs"] for t in trades if t["profit_abs"] < 0)
        pf = (gp / abs(gl)) if gl < 0 else "n/a"
        exp_pct = 100.0 * float(np.mean([t["profit_ratio"] for t in trades])) if n else "n/a"
        fees = sum(trade_fee(t) for t in trades)
        funding = sum(t.get("funding_fees", 0.0) or 0.0 for t in trades)
        nstop = sum(1 for t in trades if t["exit_reason"] in STOP_REASONS)
        hold = float(np.mean([t["trade_duration"] for t in trades])) / 60.0 if n else "n/a"
        lev_seen = sorted({float(t["leverage"]) for t in trades})
        n_liq = sum(1 for t in trades if t["exit_reason"] == "liquidation")
        # Stop-loss exits that landed closer to the -0.30 floor price than to the designed k*ATR
        # stop, i.e. trades where the floor, not the ATR stop, was the binding stop.
        k_here = float(meta["atr_k"])
        n_floor = 0
        for t in trades:
            if t["exit_reason"] != "stop_loss":
                continue
            lv = float(t["leverage"]) or 1.0
            A = atr_at(atr_series(t["pair"]), t["open_date"])
            if not np.isfinite(A) or A <= 0:
                continue
            sgn = 1.0 if t["is_short"] else -1.0
            floor_px = t["open_rate"] * (1 - sgn * (0.30 / lv))
            atr_stop_px = t["open_rate"] + sgn * k_here * A
            if abs(t["close_rate"] - floor_px) < abs(t["close_rate"] - atr_stop_px):
                n_floor += 1

        # planned stop width vs the -0.30 leveraged floor (only meaningful where an ATR stop exists)
        exceed = 0
        if var in ("V1", "V2"):
            for t in trades:
                A = atr_at(atr_series(t["pair"]), t["open_date"])
                if np.isfinite(A):
                    if (float(meta["atr_k"]) * A / t["open_rate"]) * float(t["leverage"]) > 0.30:
                        exceed += 1
        else:
            exceed = ""

        rows.append({
            "variant": var,
            "lev": lev,
            "pairs": len({t["pair"] for t in trades}),
            "start": m.get("backtest_start"),
            "end": m.get("backtest_end"),
            "trades": n,
            "wins": wins,
            "losses": losses,
            "draws": draws,
            "win_rate": round(100.0 * wins / n, 2) if n else "n/a",
            "pf": round(pf, 4) if isinstance(pf, float) else pf,
            "expectancy_pct": round(exp_pct, 4) if isinstance(exp_pct, float) else exp_pct,
            "max_dd_account": round(100.0 * m.get("max_drawdown_account", float("nan")), 2),
            "fees_paid": round(fees, 2),
            "funding_paid": round(funding, 2),
            "n_stop_exits": nstop,
            "mean_hold_h": round(hold, 2) if isinstance(hold, float) else hold,
            "leverage_seen": ",".join(f"{x:g}" for x in lev_seen),
            "n_liquidation_exits": n_liq,
            "n_exits_at_30pct_floor": n_floor if var in ("V1", "V2") else "",
            "n_planned_stop_gt_30pct": exceed,
            "profit_total_abs": round(sum(t["profit_abs"] for t in trades), 2),
            "final_balance": m.get("final_balance"),
            "source": os.path.relpath(meta["trades_json"], REPO),
        })

        # per-pair rows
        for pair in sorted({t["pair"] for t in trades}):
            pt = [t for t in trades if t["pair"] == pair]
            pw = sum(1 for t in pt if t["profit_abs"] > 0)
            pgp = sum(t["profit_abs"] for t in pt if t["profit_abs"] > 0)
            pgl = sum(t["profit_abs"] for t in pt if t["profit_abs"] < 0)
            pair_rows.append({
                "variant": var, "lev": lev, "pair": pair, "trades": len(pt),
                "wins": pw, "losses": len(pt) - pw,
                "win_rate": round(100.0 * pw / len(pt), 2) if pt else "n/a",
                "pf": round(pgp / abs(pgl), 4) if pgl < 0 else "n/a",
                "profit_abs": round(sum(t["profit_abs"] for t in pt), 2),
                "first_trade": min(t["open_date"] for t in pt) if pt else "",
                "last_trade": max(t["close_date"] for t in pt) if pt else "",
                "source": os.path.relpath(meta["trades_json"], REPO),
            })

        # stop-distance proof (V1/V2, k=2.0): the realised stop distance must be k*ATR, measured
        # from the same anchor the strategy used (entry until the trail arms, best close after).
        if var in ("V1", "V2") and float(meta["atr_k"]) == 2.0:
            k = float(meta["atr_k"])
            ratios = []
            for t in trades:
                if t["exit_reason"] not in STOP_REASONS:
                    continue
                df = atr_series(t["pair"])
                A = atr_at(df, t["open_date"])
                if not np.isfinite(A) or A <= 0:
                    continue
                bc = best_close(df, t["open_date"], t["close_date"], t["is_short"])
                if not np.isfinite(bc):
                    continue
                armed = (((t["open_rate"] - bc) if t["is_short"] else (bc - t["open_rate"]))
                         >= 1.5 * A)
                anchor_rate = bc if armed else t["open_rate"]
                anchor = "best_close" if armed else "entry"
                d = (anchor_rate - t["close_rate"]) if not t["is_short"] else (t["close_rate"] - anchor_rate)
                ratios.append((abs(d) / A, anchor, t))
            if ratios:
                vals = [r[0] for r in ratios]
                stop_lines.append(
                    f"{tag} (k={k}, lev={lev:g}): stop exits={len(ratios)} "
                    f"distance/ATR median={np.median(vals):.3f} mean={np.mean(vals):.3f} "
                    f"p10={np.percentile(vals,10):.3f} p90={np.percentile(vals,90):.3f} "
                    f"within_k+-10%={sum(1 for v in vals if abs(v-k)<=0.1*k)/len(vals)*100:.1f}% "
                    f"within_k+-20%={sum(1 for v in vals if abs(v-k)<=0.2*k)/len(vals)*100:.1f}%"
                )
                if var == "V1" and lev == 3:
                    for v, anchor, t in ratios[:5]:
                        stop_lines.append(
                            f"  example pair={t['pair']} side={'short' if t['is_short'] else 'long'} "
                            f"entry={t['open_rate']} exit={t['close_rate']} "
                            f"atr_entry={atr_at(atr_series(t['pair']), t['open_date']):.4f} "
                            f"anchor={anchor} distance/ATR={v:.3f} exit_reason={t['exit_reason']} "
                            f"lev={t['leverage']:g} profit_ratio={t['profit_ratio']:.4f} "
                            f"hold_h={t['trade_duration']/60:.2f}"
                        )
                    stop_examples = ratios[:5]

    df = pd.DataFrame(rows)
    df["_v"] = df["variant"].map(VAR_ORDER)
    df = df.sort_values(["_v", "lev"]).drop(columns=["_v"]).reset_index(drop=True)
    df.to_csv(OUT, index=False)

    pp = pd.DataFrame(pair_rows)
    pp["_v"] = pp["variant"].map(VAR_ORDER)
    pp = pp.sort_values(["_v", "lev", "pair"]).drop(columns=["_v"]).reset_index(drop=True)
    pp.to_csv(OUT_PAIR, index=False)

    with open(STOP_OUT, "w") as f:
        f.write("\n".join(stop_lines) + "\n")

    print(df.to_string(index=False))
    print(f"\nwrote {OUT}\nwrote {OUT_PAIR}\nwrote {STOP_OUT}")
    print("\n".join(stop_lines))


if __name__ == "__main__":
    main()
