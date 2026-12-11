"""REG part 5: build the regime -> strategy allocation table (SIMULATION ONLY)."""
import numpy as np, pandas as pd
ROOT="/home/roshan/Downloads/Algotrading"; OUT=f"{ROOT}/research/swarm/work/REG"
m=pd.read_csv(f"{OUT}/trades_regime.csv",parse_dates=["open_date"])
reg=pd.read_feather(f"{OUT}/regimes.feather")
end=reg.date.max(); w30=reg[reg.date>=end-pd.Timedelta(days=30)]; w90=reg

def pf(a):
    a=np.asarray(a,float); neg=-a[a<0].sum(); return (a[a>0].sum()/neg) if neg>0 else np.inf

order=["trend_up|low_vol|fund_pos","trend_up|high_vol|fund_pos","trend_up|low_vol|fund_neg",
       "trend_up|high_vol|fund_neg","range|low_vol|fund_pos","range|high_vol|fund_pos",
       "range|low_vol|fund_neg","range|high_vol|fund_neg","trend_down|low_vol|fund_pos",
       "trend_down|high_vol|fund_pos","trend_down|low_vol|fund_neg","trend_down|high_vol|fund_neg"]
rows=[]
for rg in order:
    g=m[m.regime==rg]; sh=g[g.is_short]; lo=g[~g.is_short]
    named=[]
    for st,gg in g.groupby("strategy"):
        if len(gg)>=5 and pf(gg.profit_ratio)>1.5 and gg.profit_ratio.sum()>0:
            named.append(f"{st.replace('_L','')}({len(gg)},{pf(gg.profit_ratio):.1f})")
    rows.append(dict(
        regime=rg,
        h30=int((w30.regime==rg).sum()), h90=int((w90.regime==rg).sum()),
        n=len(g), n_sh=len(sh), pf_sh=pf(sh.profit_ratio) if len(sh) else np.nan,
        n_lo=len(lo), pf_lo=pf(lo.profit_ratio) if len(lo) else np.nan,
        verdict=("UNTESTED (n<15)" if len(g)<15 else
                 ("SHORT ON / LONG OFF" if len(sh)>=10 and pf(sh.profit_ratio)>1.2 else
                  "SHORTS SUSPEND / LONG OFF")),
        strategies=", ".join(sorted(named)[:6]) if named else "none with n>=5 & PF>1.5"))
T=pd.DataFrame(rows)
print(T.to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
T.to_csv(f"{OUT}/allocation_table.csv", index=False)

print("\n=== coverage summary ===")
print(f"30d hours total {len(w30)} | hours in regimes with n>=15 trades: "
      f"{int(w30.regime.isin(T[T.n>=15].regime).sum())}")
print(f"90d hours total {len(w90)} | trend_up hours {int((w90.trend=='trend_up').sum())}"
      f" ({100*(w90.trend=='trend_up').mean():.1f}%)")
print(f"30d trend_up hours {int((w30.trend=='trend_up').sum())} "
      f"({100*(w30.trend=='trend_up').mean():.1f}%)")
print("regimes in 90d with ZERO trades in the 30d book:",
      sorted(set(w90.regime.unique())-set(w30.regime.unique())))
print("\ntrend_up|* hours in 90d:", int(w90.regime.str.startswith("trend_up").sum()))
print("trades booked in trend_up (any vol/funding):", int((m.trend=="trend_up").sum()),
      "->", m[m.trend=="trend_up"].profit_ratio.sum().round(3), "PR")
