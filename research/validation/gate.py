"""B7 — pre-registered acceptance gate (design v2, section 4).

evaluate(gate_inputs) scores the seven criteria of the pre-registered
acceptance gate exactly as written in docs/designs/robust-research-v2.md
s.4. Each criterion returns {"value", "threshold", "status", "detail"};
status is "PASS", "FAIL" or "NOT_EVALUATED".

No criterion is ever silently skipped: a missing, non-numeric or non-finite
input makes that criterion NOT_EVALUATED, and with any NOT_EVALUATED the
overall verdict cannot be "PASS". Overall verdict:
    FAIL          if any criterion FAILed (regardless of missing inputs);
    NOT_EVALUATED otherwise, if any criterion is NOT_EVALUATED;
    PASS          only if all seven criteria PASS.

gate_inputs keys (numbers are finite; leverage keys accept 3 or "3"):

  1_net_pf      : pf_pooled (net PF after fees+funding, +5 bps slippage,
                  pooled), pf_ci95_lower (95% stationary-bootstrap lower
                  bound on PF; block length = mean trade duration in trades,
                  floor 5 — caller computes it, e.g. bootstrap_ci).
                  PASS iff pf_pooled >= 1.25 and pf_ci95_lower > 1.0.
  2_leverage    : pf_by_leverage {3,6,12}, trade_counts_by_leverage {3,6,12}.
                  PASS iff max_L |PF_L - median PF| / median PF <= 0.10 and
                  count spread (max-min)/median(counts) <= 0.10.
  3_beats_null  : strategy_expectancy, null_expectancy_p95 (95th percentile
                  of 1,000 matched-random runs). PASS iff
                  strategy_expectancy > null_expectancy_p95.
  4_pbo_dsr     : pbo (CSCV, S=16 on VALIDATION), dsr (deflated Sharpe ratio
                  at the reported trial count). PASS iff pbo < 0.30 and
                  dsr > 0.95.
  5_drawdown    : max_drawdown (account fraction; measured on isolated
                  margin, wallet 1000, max_open_trades 3). PASS iff <= 0.20.
  6_sample_pairs: n_trades_pooled, n_losing_trades, pair_pfs {pair: PF}.
                  PASS iff n_trades_pooled >= 100, n_losing_trades >= 20 and
                  no pair PF < 0.9. A pair whose PF is None (no losing
                  trade on that pair) is not below 0.9 but is flagged in the
                  detail; a NaN pair PF is NOT_EVALUATED.
  7_win_count   : wins_per_30d, v0_wins_per_30d_3x, expectancy,
                  v0_expectancy_3x. PASS iff wins_per_30d >= v0's and
                  expectancy >= v0's (win count secondary; PF primary).

Extra keys are ignored. The evaluation is pure: no I/O, no randomness.
"""

from __future__ import annotations

import math

_MISSING = object()
_LEV_KEYS = (3, 6, 12)


def _num(gate_inputs, key):
    """Finite float from gate_inputs[key], else _MISSING (bool rejected)."""
    if key not in gate_inputs:
        return _MISSING
    v = gate_inputs[key]
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return _MISSING
    v = float(v)
    if not math.isfinite(v):
        return _MISSING
    return v


def _lev(gate_inputs, key):
    """{3,6,12} -> {float} or _MISSING if any leverage value is absent."""
    if key not in gate_inputs or not isinstance(gate_inputs[key], dict):
        return _MISSING
    d = gate_inputs[key]
    out = {}
    for lk in _LEV_KEYS:
        v = d.get(lk, d.get(str(lk), _MISSING))
        if v is _MISSING or isinstance(v, bool) or not isinstance(v, (int, float)):
            return _MISSING
        v = float(v)
        if not math.isfinite(v):
            return _MISSING
        out[lk] = v
    return out


def _result(name, value, threshold, status, detail):
    return {
        "criterion": name,
        "value": value,
        "threshold": threshold,
        "status": status,
        "detail": detail,
    }


def _criterion_1_net_pf(g):
    pf = _num(g, "pf_pooled")
    lo = _num(g, "pf_ci95_lower")
    if pf is _MISSING or lo is _MISSING:
        return _result(
            "1_net_pf", None, None, "NOT_EVALUATED",
            "missing input: "
            + ", ".join(
                k for k, v in (("pf_pooled", pf), ("pf_ci95_lower", lo)) if v is _MISSING
            ),
        )
    ok = pf >= 1.25 and lo > 1.0
    return _result(
        "1_net_pf", {"pf_pooled": pf, "pf_ci95_lower": lo},
        {"pf_pooled_min": 1.25, "pf_ci95_lower_min_exclusive": 1.0},
        "PASS" if ok else "FAIL",
        f"net PF {pf:.4f} >= 1.25: {pf >= 1.25}; "
        f"95% bootstrap lower bound {lo:.4f} > 1.0: {lo > 1.0} "
        "(block length = mean trade duration in trades, floor 5; "
        "computed by the caller, e.g. research.validation.bootstrap_ci)",
    )


def _criterion_2_leverage(g):
    pfs = _lev(g, "pf_by_leverage")
    cnts = _lev(g, "trade_counts_by_leverage")
    if pfs is _MISSING or cnts is _MISSING:
        return _result(
            "2_leverage", None, None, "NOT_EVALUATED",
            "missing input: "
            + ", ".join(
                k for k, v in (("pf_by_leverage", pfs),
                               ("trade_counts_by_leverage", cnts))
                if v is _MISSING
            )
            + f" (need all of {list(_LEV_KEYS)})",
        )
    vals = [pfs[lk] for lk in _LEV_KEYS]
    med = sorted(vals)[1]
    if med <= 0.0:
        return _result(
            "2_leverage", {"pf_by_leverage": pfs, "median_pf": med},
            {"max_rel_pf_dev": 0.10, "count_spread": 0.10},
            "FAIL",
            f"median PF {med:.4f} is non-positive; invariance test not meaningful",
        )
    pf_dev = max(abs(v - med) / med for v in vals)
    cvals = [cnts[lk] for lk in _LEV_KEYS]
    cmed = sorted(cvals)[1]
    if cmed <= 0:
        return _result(
            "2_leverage", {"trade_counts_by_leverage": cnts},
            {"max_rel_pf_dev": 0.10, "count_spread": 0.10},
            "NOT_EVALUATED",
            "median trade count is non-positive; spread undefined",
        )
    spread = (max(cvals) - min(cvals)) / cmed
    ok = pf_dev <= 0.10 and spread <= 0.10
    return _result(
        "2_leverage",
        {"pf_by_leverage": pfs, "max_rel_pf_dev": pf_dev,
         "trade_counts_by_leverage": cnts, "count_spread": spread},
        {"max_rel_pf_dev": 0.10, "count_spread": 0.10,
         "definition": "|PF_L - median PF|/median PF; (max-min)/median counts"},
        "PASS" if ok else "FAIL",
        f"max |PF_L - median|/median = {pf_dev:.4f} <= 0.10: {pf_dev <= 0.10}; "
        f"count spread (max-min)/median = {spread:.4f} <= 0.10: {spread <= 0.10} "
        "for L in {3,6,12}",
    )


def _criterion_3_beats_null(g):
    e = _num(g, "strategy_expectancy")
    p95 = _num(g, "null_expectancy_p95")
    if e is _MISSING or p95 is _MISSING:
        return _result(
            "3_beats_null", None, None, "NOT_EVALUATED",
            "missing input: "
            + ", ".join(
                k for k, v in (("strategy_expectancy", e),
                               ("null_expectancy_p95", p95))
                if v is _MISSING
            ),
        )
    ok = e > p95
    return _result(
        "3_beats_null", {"strategy_expectancy": e, "null_expectancy_p95": p95},
        {"comparison": "strategy_expectancy > null_expectancy_p95"},
        "PASS" if ok else "FAIL",
        f"expectancy {e:.6f} > matched-random null 95th percentile "
        f"{p95:.6f}: {ok} (design v2 s.4 criterion 3, arm N1; the null p95 "
        "is computed by the caller, e.g. research.validation.null)",
    )


def _criterion_4_pbo_dsr(g):
    pbo = _num(g, "pbo")
    dsr = _num(g, "dsr")
    if pbo is _MISSING or dsr is _MISSING:
        return _result(
            "4_pbo_dsr", None, None, "NOT_EVALUATED",
            "missing input: "
            + ", ".join(
                k for k, v in (("pbo", pbo), ("dsr", dsr)) if v is _MISSING
            ),
        )
    ok = pbo < 0.30 and dsr > 0.95
    return _result(
        "4_pbo_dsr", {"pbo": pbo, "dsr": dsr},
        {"pbo_max_exclusive": 0.30, "dsr_min_exclusive": 0.95},
        "PASS" if ok else "FAIL",
        f"PBO {pbo:.4f} < 0.30 (CSCV, S=16 on VALIDATION): {pbo < 0.30}; "
        f"DSR {dsr:.4f} > 0.95 at the reported trial count: {dsr > 0.95}",
    )


def _criterion_5_drawdown(g):
    dd = _num(g, "max_drawdown")
    if dd is _MISSING:
        return _result(
            "5_drawdown", None, None, "NOT_EVALUATED",
            "missing input: max_drawdown",
        )
    ok = dd <= 0.20
    return _result(
        "5_drawdown", dd, {"max_drawdown_fraction": 0.20},
        "PASS" if ok else "FAIL",
        f"max drawdown {dd:.4f} ({dd * 100:.1f}%) <= 20%: {ok} "
        "(account, isolated margin, wallet 1000, max_open_trades 3)",
    )


def _criterion_6_sample_pairs(g):
    n = _num(g, "n_trades_pooled")
    n_lose = _num(g, "n_losing_trades")
    pair_pfs = g.get("pair_pfs", _MISSING)
    missing = [k for k, v in (("n_trades_pooled", n),
                              ("n_losing_trades", n_lose)) if v is _MISSING]
    if not isinstance(pair_pfs, dict) or len(pair_pfs) == 0:
        missing.append("pair_pfs")
    if missing:
        return _result(
            "6_sample_pairs", None, None, "NOT_EVALUATED",
            f"missing input: {', '.join(missing)}",
        )
    undefined = []
    nan_pairs = []
    below = []
    for pair, pf in pair_pfs.items():
        if pf is None:
            undefined.append(pair)
        elif isinstance(pf, bool) or not isinstance(pf, (int, float)) \
                or not math.isfinite(float(pf)):
            nan_pairs.append(pair)
        elif float(pf) < 0.9:
            below.append(pair)
    if nan_pairs:
        return _result(
            "6_sample_pairs", {"pair_pfs": pair_pfs},
            {"n_trades_min": 100, "n_losing_min": 20, "pair_pf_min": 0.9},
            "NOT_EVALUATED",
            f"non-numeric/NaN PF for pairs {nan_pairs}",
        )
    ok = n >= 100 and n_lose >= 20 and not below
    note = ""
    if undefined:
        note = (f"; pair PF undefined (no losing trade) for {undefined} — "
                "counted as not below 0.9, see module docstring")
    return _result(
        "6_sample_pairs",
        {"n_trades_pooled": n, "n_losing_trades": n_lose,
         "min_pair_pf": (min((float(v) for v in pair_pfs.values()
                              if isinstance(v, (int, float)) and not isinstance(v, bool)
                              and math.isfinite(float(v))), default=None)),
         "pairs_below_0.9": below},
        {"n_trades_min": 100, "n_losing_min": 20, "pair_pf_min": 0.9},
        "PASS" if ok else "FAIL",
        f"trades {int(n)} >= 100: {n >= 100}; losing trades {int(n_lose)} >= 20: "
        f"{n_lose >= 20}; pairs below 0.9: {below or 'none'}{note}",
    )


def _criterion_7_win_count(g):
    w = _num(g, "wins_per_30d")
    w0 = _num(g, "v0_wins_per_30d_3x")
    e = _num(g, "expectancy")
    e0 = _num(g, "v0_expectancy_3x")
    missing = [k for k, v in (("wins_per_30d", w), ("v0_wins_per_30d_3x", w0),
                              ("expectancy", e), ("v0_expectancy_3x", e0))
               if v is _MISSING]
    if missing:
        return _result(
            "7_win_count", None, None, "NOT_EVALUATED",
            f"missing input: {', '.join(missing)}",
        )
    ok = w >= w0 and e >= e0
    return _result(
        "7_win_count",
        {"wins_per_30d": w, "expectancy": e},
        {"v0_wins_per_30d_3x_min": w0, "v0_expectancy_3x_min": e0},
        "PASS" if ok else "FAIL",
        f"wins/30d {w:.4f} >= V0@3x {w0:.4f}: {w >= w0}; "
        f"expectancy {e:.6f} >= V0@3x {e0:.6f}: {e >= e0} "
        "(win count secondary, PF primary)",
    )


_CRITERIA = (
    _criterion_1_net_pf,
    _criterion_2_leverage,
    _criterion_3_beats_null,
    _criterion_4_pbo_dsr,
    _criterion_5_drawdown,
    _criterion_6_sample_pairs,
    _criterion_7_win_count,
)


def evaluate(gate_inputs: dict) -> dict:
    """Score the 7 pre-registered gate criteria (design v2 s.4).

    Returns {"criteria": {name: {...value, threshold, status, detail}},
    "overall": "PASS"|"FAIL"|"NOT_EVALUATED", counts, verdict_detail}.
    Pure function of gate_inputs; see the module docstring for the exact
    key schema and thresholds.
    """
    if not isinstance(gate_inputs, dict):
        raise TypeError("gate_inputs must be a dict")
    criteria = {}
    for fn in _CRITERIA:
        res = fn(gate_inputs)
        assert res["status"] in ("PASS", "FAIL", "NOT_EVALUATED")
        criteria[res["criterion"]] = res
    statuses = [c["status"] for c in criteria.values()]
    n_fail = statuses.count("FAIL")
    n_missing = statuses.count("NOT_EVALUATED")
    n_pass = statuses.count("PASS")
    if n_fail:
        overall = "FAIL"
    elif n_missing:
        overall = "NOT_EVALUATED"
    else:
        overall = "PASS"
    detail = (
        f"{n_pass} PASS, {n_fail} FAIL, {n_missing} NOT_EVALUATED -> {overall}. "
        "Overall is PASS only when all 7 criteria PASS; any missing input "
        "blocks PASS."
    )
    return {
        "criteria": criteria,
        "overall": overall,
        "n_pass": n_pass,
        "n_fail": n_fail,
        "n_not_evaluated": n_missing,
        "verdict_detail": detail,
    }
