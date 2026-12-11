"""W3-RISK measurement 2: pairwise correlation (levels, selloffs, vol spikes), effective
number of independent bets, funding distribution, premium distribution, liquidation distance.
SIMULATION ONLY.
"""
import pandas as pd, numpy as np

OUT = "/home/roshan/Downloads/Algotrading/research/swarm/work/W3/out"
PAIRS = ["SOL", "XRP", "SUI"]

m = {p: pd.read_feather(f"{OUT}/{p}_1h_merged.feather").set_index("date") for p in PAIRS}
rets = pd.DataFrame({p: m[p].ret for p in PAIRS}).dropna()
rets24 = rets.rolling(24).sum().dropna()

def q(s, qs=(0.05, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 1.0)):
    return {f"q{int(round(q_*100)) if q_<1 else 'max'}": round(float(s.quantile(q_)), 4) for q_ in qs}

print("=" * 100)
print("A. HOURLY RETURN CORRELATIONS (full window 2025-02-01..2026-11-23, n=%d)" % len(rets))
print(rets.corr().round(3).to_string())
print("\n24h rolling-return correlations (n=%d):" % len(rets24))
print("median:", rets24.corr().round(3).to_string())
rollc = {f"{a}/{b}": rets[a].rolling(24).corr(rets[b]).dropna()
         for (a, b) in [("SOL", "XRP"), ("SOL", "SUI"), ("XRP", "SUI")]}
print("24h-window hourly-return correlation distribution per pair:")
for k, s in rollc.items():
    print(f"  {k}: {q(s)}")

print("\n" + "=" * 100)
print("B. CORRELATION IN SELLOFFS / VOL SPIKES (conditional)")
idx = rets.mean(axis=1)
dn_day = idx.rolling(24).sum() < -0.10          # index down >10% in 24h
print(f"hours flagged 24h-index<-10%: {dn_day.sum()} ({dn_day.mean()*100:.1f}%)")
print("corr in those hours:")
print(rets[dn_day].corr().round(3).to_string())
up_day = idx.rolling(24).sum() > 0.10
print(f"hours flagged 24h-index>+10% (squeeze vs shorts): {up_day.sum()} ({up_day.mean()*100:.1f}%)")
print("corr in those hours:")
print(rets[up_day].corr().round(3).to_string())
vols = pd.DataFrame({p: m[p].ewma_vol for p in PAIRS}).dropna()
vsp = vols > vols.quantile(0.90)
vsp = vsp.loc[vsp.index.isin(rets.index)]
mask = vsp.all(axis=1).reindex(rets.index, fill_value=False)
print(f"hours all-3-vol-spike: {mask.sum()} ({mask.mean()*100:.1f}%)")
print("corr in all-3-vol-spike hours:")
print(rets[mask].corr().round(3).to_string())

print("\n" + "=" * 100)
print("C. EFFECTIVE NUMBER OF INDEPENDENT BETS (participation ratio (Σλ)²/Σλ² on corr eigenvalues)")
C = rets.corr().values
ev = np.linalg.eigvalsh(C)
neff = ev.sum() ** 2 / (ev ** 2).sum()
print("eigenvalues:", np.round(ev, 3), " effective bets = %.2f of 3" % neff)
for label, maskk in [("selloff hours", dn_day), ("squeeze hours", up_day), ("vol-spike hours", mask)]:
    maskk = maskk.reindex(rets.index, fill_value=False)
    Cc = rets[maskk].corr().values
    evc = np.linalg.eigvalsh(Cc)
    neffc = evc.sum() ** 2 / (evc ** 2).sum()
    print(f"{label}: eigenvalues {np.round(evc,3)} effective bets = %.2f" % neffc)
print("(book-level PnL streams are far less correlated than prices because positions are")
print("(staggered: RSK-F4 measured hourly PnL corr 0.245-0.406, effective N 2.43 across pairs.)")

print("\n" + "=" * 100)
print("D. FUNDING DISTRIBUTION (per-print value; 8h prints pre-2026-04, 1h prints after)")
for p in PAIRS:
    f = m[p].funding
    prints = f[f.diff() != 0].dropna()          # actual funding prints (value changes)
    # better: use raw files to get exact prints
    print(f"{p}: hourly-funding series quantiles: {q(f.dropna())}")
    print(f"     mean={f.mean()*100:.4f}%/h  annualized={f.mean()*8*365*100:.2f}%/yr (8h-basis)")
    for thr in (0.0001, 0.0003, 0.0005, 0.001):
        print(f"     |funding| >= {thr}: {(f.abs() >= thr).mean()*100:.2f}% of hours; funding>=thr {(f>=thr).mean()*100:.2f}%; funding<=-{thr} {(f<=-thr).mean()*100:.2f}%")

print("\nrolling-72h funding cost for a SHORT (pays when funding>0):")
for p in PAIRS:
    f = m[p].funding
    r72 = f.rolling(72).sum() * 100
    print(f"{p}: 72h cumulative funding paid by short: {q(r72.dropna())}")

print("\n" + "=" * 100)
print("E. PERPETUAL PREMIUM (close vs mark), %")
for p in PAIRS:
    pr = m[p].prem_pct.dropna()
    print(f"{p}: {q(pr)}   |prem|>=1%: {(pr.abs()>=1).mean()*100:.2f}%  >=3%: {(pr.abs()>=3).mean()*100:.3f}%")

print("\n" + "=" * 100)
print("F. LIQUIDATION DISTANCE (isolated, mmr 0.5% and 1.0%), price move that wipes margin")
for mmr in (0.005, 0.010):
    print(f"\nMMR={mmr*100:.1f}%:")
    print(f"{'L':>4} {'liq_dist%':>9} {'x worst-1h-upgap SOL 15.9':>26} {'XRP 21.6':>9} {'SUI 13.7':>9}")
    w = {"SOL": 15.858, "XRP": 21.605, "SUI": 13.695}
    for L in (1, 2, 3, 4, 6, 12, 18):
        d = (1.0 / L - mmr) * 100
        print(f"{L:>4} {d:>8.2f}%   " + "  ".join(f"{w[p]/d:>8.1f}x" if d > 0 else "     n/a" for p in PAIRS))
print("\n(stop at 4%/L is hit BEFORE liquidation at every L — the risk is gap-through-stop,)")
print("(measured: worst 1h up-gap >= 7.33% occurs SOL 1.7/yr, XRP 4.4/yr, SUI 7.7/yr)")
