"""BOSFIX patcher — SIMULATION ONLY.

Ports the W2A _CausalBos semantics (research/swarm/work/W2A/strategies/w2a_variants.py,
class _CausalBos, lines 155-214) into every shipped BOS swing-pivot implementation:

  1. A swing detected at bar i (window highs[i-half : i+half+1]) is only *published*
     at bar i+half:  conf_sh[i + half] = int(is_sh[i])   (only in files that publish
     is_swing_high/is_swing_low columns).
  2. The forward-fill of last_swing_high/last_swing_low only reads pivots with
     j = t - half and j >= half, i.e. a pivot at bar p becomes readable at bar p+half.
  3. The BOS state machine keeps comparing close against last_swing .shift(1)
     (already present in every file, unchanged).

Class names, parameters, entry/exit logic and everything else are untouched.
The already-causal file ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py
is NOT modified (verified: it already stamps conf at i+half and fills with j=t-half;
W2A lookahead on its class reported no bias).

Writes research/swarm/work/BOSFIX/bosfix.diff (unified, backup vs patched).
"""
import difflib
import json
import pathlib
import py_compile
import shutil
import subprocess
import sys

A = pathlib.Path("/home/roshan/Downloads/Algotrading")
S = A / "user_data/strategies"
W = A / "research/swarm/work/BOSFIX"
CAUSAL = "ssrn-2147012_stat_arb_hft/bos_frvp_lvn_vwap_vol_confirm_causal.py"
PY = str(A / ".venv/bin/python")

FILL_COMMENT = (
    "{i}# CAUSAL (BOSFIX): a pivot at bar j is only confirmed once bar j+half has closed;\n"
    "{i}# at bar t only pivots with j = t - half (and j >= half) may be read.\n"
)

def fill_old(base, style):
    i = " " * base
    if style == "single":
        return (
            f"{i}for i in range(n):\n"
            f"{i}    if is_sh[i]: sh_val = highs[i]\n"
            f"{i}    if is_sl[i]: sl_val = lows[i]\n"
            f"{i}    last_sh[i] = sh_val\n"
            f"{i}    last_sl[i] = sl_val\n"
        )
    return (
        f"{i}for i in range(n):\n"
        f"{i}    if is_sh[i]:\n"
        f"{i}        sh_val = highs[i]\n"
        f"{i}    if is_sl[i]:\n"
        f"{i}        sl_val = lows[i]\n"
        f"{i}    last_sh[i] = sh_val\n"
        f"{i}    last_sl[i] = sl_val\n"
    )

def fill_new(base, style):
    i = " " * base
    c = FILL_COMMENT.format(i=i)
    if style == "single":
        return c + (
            f"{i}for t in range(n):\n"
            f"{i}    j = t - half\n"
            f"{i}    if j >= half:\n"
            f"{i}        if is_sh[j]: sh_val = highs[j]\n"
            f"{i}        if is_sl[j]: sl_val = lows[j]\n"
            f"{i}    last_sh[t] = sh_val\n"
            f"{i}    last_sl[t] = sl_val\n"
        )
    return c + (
        f"{i}for t in range(n):\n"
        f"{i}    j = t - half\n"
        f"{i}    if j >= half:\n"
        f"{i}        if is_sh[j]:\n"
        f"{i}            sh_val = highs[j]\n"
        f"{i}        if is_sl[j]:\n"
        f"{i}            sl_val = lows[j]\n"
        f"{i}    last_sh[t] = sh_val\n"
        f"{i}    last_sl[t] = sl_val\n"
    )

def pub_old(base):
    i = " " * base
    return (
        f'{i}df["is_swing_high"] = is_sh.astype(int)\n'
        f'{i}df["is_swing_low"] = is_sl.astype(int)\n'
    )

def pub_new(base):
    i = " " * base
    return (
        f"{i}# CAUSAL (BOSFIX): a swing at bar i is only confirmed at bar i+half -> stamp it there\n"
        f"{i}conf_sh = np.zeros(n, dtype=int)\n"
        f"{i}conf_sl = np.zeros(n, dtype=int)\n"
        f"{i}for i in range(half, n - half):\n"
        f"{i}    conf_sh[i + half] = int(is_sh[i])\n"
        f"{i}    conf_sl[i + half] = int(is_sl[i])\n"
        f'{i}df["is_swing_high"] = conf_sh\n'
        f'{i}df["is_swing_low"] = conf_sl\n'
    )

def patch_file(p):
    src = p.read_text()
    rel = str(p.relative_to(S))
    if "CAUSAL (BOSFIX)" in src:
        return None  # already patched (idempotent re-run)
    # locate the fill loop and infer base indent + style
    for base in (8, 4):
        for style in ("single", "multi"):
            old = fill_old(base, style)
            if old in src:
                new = fill_new(base, style)
                if src.count(old) != 1:
                    raise SystemExit(f"{rel}: fill pattern (base={base},{style}) occurs {src.count(old)}x")
                src = src.replace(old, new)
                break
        else:
            continue
        break
    else:
        raise SystemExit(f"{rel}: no known fill-loop pattern found")

    did_pub = False
    if pub_old(8) in src or pub_old(4) in src:
        for base in (8, 4):
            old = pub_old(base)
            if old in src:
                if src.count(old) != 1:
                    raise SystemExit(f"{rel}: pub pattern occurs {src.count(old)}x")
                src = src.replace(old, pub_new(base))
                did_pub = True
                break
        if not did_pub:
            raise SystemExit(f"{rel}: pub pattern indent mismatch")
    p.write_text(src)
    return did_pub, base, style


def main():
    files = sorted(q for q in S.rglob("*.py") if "i + half" in q.read_text())
    causal = S / CAUSAL
    targets = [p for p in files if p != causal]
    assert len(files) == 28 and len(targets) == 27, f"expected 28/27, got {len(files)}/{len(targets)}"
    assert causal not in targets

    # causal file must remain byte-identical to its backup
    assert causal.read_text() == (W / "backup" / CAUSAL).read_text(), "causal backup mismatch"

    manifest = {}
    for p in targets:
        rel = str(p.relative_to(S))
        res = patch_file(p)
        if res is None:
            print(f"{rel}: already patched, skipped")
            continue
        did_pub, base, style = res
        manifest[rel] = {"published_is_swing": did_pub, "fill_indent": base, "fill_style": style}
    print(f"patched {len(manifest)} files")

    # verification: no raw fill loop remains anywhere; every remaining is_sh[i]/is_sl[i]
    # read is inside the scan loop, the conf loop, or nothing (non-pub files).
    import re
    for p in targets:
        src = p.read_text()
        rel = str(p.relative_to(S))
        for base in (8, 4):
            for style in ("single", "multi"):
                assert fill_old(base, style) not in src, f"{rel}: raw fill loop still present"
        assert pub_old(8) not in src and pub_old(4) not in src, f"{rel}: raw is_swing publication remains"
        # is_sh[i] may only appear in scan loop / conf loop
        for mch in re.finditer(r"is_sh\[(\w+)\]", src):
            var = mch.group(1)
            assert var in ("i", "j"), f"{rel}: unexpected is_sh[{var}]"
        for mch in re.finditer(r"is_sl\[(\w+)\]", src):
            var = mch.group(1)
            assert var in ("i", "j"), f"{rel}: unexpected is_sl[{var}]"
    print("structural verification: OK")

    # compile every touched file (+ the untouched causal file) with the venv python
    compile_results = {}
    for p in targets + [causal]:
        rel = str(p.relative_to(S))
        r = subprocess.run([PY, "-m", "py_compile", str(p)], capture_output=True, text=True)
        compile_results[rel] = r.returncode
        print(f"py_compile {rel}: rc={r.returncode}" + (f" err={r.stderr[-200:]}" if r.returncode else ""))

    # unified diff vs backup
    diff_parts = []
    for p in targets:
        rel = str(p.relative_to(S))
        a = (W / "backup" / rel).read_text().splitlines(keepends=True)
        b = p.read_text().splitlines(keepends=True)
        d = difflib.unified_diff(a, b, fromfile=f"a/strategies/{rel}", tofile=f"b/strategies/{rel}")
        diff_parts.append("".join(d))
    (W / "bosfix.diff").write_text("".join(diff_parts))
    ndiff = sum(1 for p in targets for _ in difflib.unified_diff(
        (W / "backup" / str(p.relative_to(S))).read_text().splitlines(),
        p.read_text().splitlines()))
    print(f"bosfix.diff written: {sum(len(x.splitlines()) for x in diff_parts)} diff lines across {len(targets)} files")

    (W / "patch_manifest.json").write_text(json.dumps({
        "patched": manifest,
        "compile_rc": compile_results,
        "left_alone": [CAUSAL],
    }, indent=2))
    bad = {k: v for k, v in compile_results.items() if v != 0}
    print("COMPILE_FAILURES:", bad if bad else "none")
    return 0 if not bad else 1

if __name__ == "__main__":
    sys.exit(main())
