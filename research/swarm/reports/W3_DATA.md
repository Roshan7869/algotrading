SIMULATION ONLY
# W3-DATA: bull/range OOS data, cost model, causal sleeves in non-bear regimes

Worker: W3-DATA (this file: `research/swarm/reports/W3_DATA.md`; scripts in
`research/swarm/work/W3/`). Charter: `research/swarm/CHARTER.md`. Never ran
`freqtrade trade`, never touched keys; every freqtrade call ran as
`flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 ...`.

## What was done (commands)

Data download (public endpoints, no keys), full available history:

```
flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 \
  .venv/bin/freqtrade download-data --config research/swarm/work/W3/data/config_oos.json \
  --datadir /home/roshan/Downloads/Algotrading/research/swarm/work/DATA/binance \
  --trading-mode futures -t 1h 4h \
  -p SOL/USDT:USDT XRP/USDT:USDT SUI/USDT:USDT BTC/USDT:USDT --timerange 20200101-
```

On disk after download (`ls work/DATA/binance/futures/`), 16 feathers:

| file | rows | first | last |
|---|---|---|---|
| SOL 1h futures / mark / funding | 54274 / 54294 / 6862 | 2020-09-14 / 2020-09-13 / 2020-09-13 | 2026-11-23 16:00 |
| XRP 1h futures / mark / funding | 60321 / 60326 / 7541 | 2020-01-06 | 2026-11-23 16:00 |
| SUI 1h futures / mark / funding | 31201 / 31205 / 3901 | 2023-05-03 | 2026-11-23 16:00 |
| BTC 1h futures / mark / funding | 60449 / 60449 / 7557 | 2020-01-01 | 2026-11-23 16:00 |
| 4h futures, all four pairs | 7800–15112 rows | same starts | 2026-11-23 12:00 |

Funding coverage is now FULL from listing (SOL 2020-09, SUI 2023-05, XRP
2020-01), closing W2A's gap (SOL/SUI funding previously started 2026-04-07;
`research/swarm/work/W2A/runs/W2A_BOSV1_BASE.log:185-186`). Mark candles (the
price funding is settled on) present for all pairs.

Backtest config: copy of `work/W2A/config_oos.json` at
`work/W3/data/config_oos.json`, `pair_whitelist` SOL/XRP/SUI USDT perps,
`trading_mode futures`, `futures_funding_rate: 0` (fallback ONLY for leading
gaps — with full data it never fires), fees NOT in config — the engine
charges its exchange-default worst case, confirmed in every run log:
`Using fee 0.0500% - worst case fee from exchange (lowest tier).`
(`runs/UP_BOS_V1_ShortTop9_L.log:181`). `-d work/DATA/binance` was passed on
every backtest CLI (the `datadir` key in a config file is ignored by this
build — `freqtrade/configuration/directory_operations.py:20`).

Regime labeling (rule fixed before any W3 backtest ran; script
`work/W3/w3_regimes.py`, output `work/W3/w3_regimes.json`):

> Per pair, resample 1h futures closes to 1d UTC. At each daily close t
> (label applies to day t+1): `r30 = close(t)/close(t-30)-1`,
> `sma200 = mean(close(t-199..t))`, `slope = sma200(t)/sma200(t-10)-1`.
> UP if r30 >= +20% and slope > 0; DOWN if r30 <= -20% and slope < 0;
> RANGE otherwise; first 209 days = warmup. Price-only, no strategy output
> used.

Every backtest:

```
flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 \
  .venv/bin/freqtrade backtesting -c work/W3/data/config_oos.json \
  -d work/DATA/binance --strategy-path work/W3/data/strategies -s <Strat> \
  --timerange <window> --export trades --backtest-directory work/W3/runs/<id>_<Strat> \
  --cache none
```

Strategies (all in `work/W3/data/strategies/`):

- `BOS_V1_ShortTop9_L`, `BOS_FRVP_LVN_VWAP_Short_VolConfirm_L` —
  thin `_L` wrappers (`w3_wrappers.py`, BOSFIX/rescore convention) importing
  the BOSFIX-patched classes read-only from `user_data/strategies`
  (patch verified live: causal swing confirmation present in both files,
  `grep 'CAUSAL (BOSFIX)' user_data/strategies/bos_v1_short_top9.py`),
  leverage pinned to 1x. No param file exists for either class
  (`user_data/strategies/*.json` absent), so params are class defaults.
- `YTBT_VD_4H` — verbatim copy of `work/YTBT/strategies/ytbt_variants.py`.
- `W3_RandomShort` — W2A_RandomShort logic verbatim (hash of `pair|bar`
  time, p=0.025, exits SL -8% / ROI +6% / trail 2.5% after 12%), the same
  random baseline family W2A/YTBT used; analyzer bootstrap RNG seed 42.

Windows (defined before any backtest; see regime section for the amendment):

- UP: `20231001-20240401` (a-priori candidate from the task brief)
- RANGE: `20240403-20240929` (rule-picked, see below)
- DOWN: `20250201-20261023` (W2A's OOS bear window, re-run for funding)

## W3D-F1: The book loses MORE than random shorting in the bull window. CONFIRMED

UP window 2023-10-01 → 2024-04-01. B&H: SOL +849.4%, SUI +307.8%,
XRP +22.4%, BTC +164.8% (`w3_regimes.json` `candidate_bh.UP_cand`). SOL was
labeled UP on 71.7% of days; XRP never trended hard enough for the label
(RANGE 87.5% of days — XRP itself did not trend; that is a fact about XRP,
not a labeling error), SUI 48.0% UP / 52.0% RANGE.

| run (UP window) | trades | win% | mean %/trade [bootstrap 95%] | PF [CI] | fixed-stake ret% | maxDD% |
|---|---|---|---|---|---|---|
| BOS_V1_ShortTop9_L | 189 | 46.0 | **-1.182 [-1.864,-0.482]** | 0.56 [0.39,0.78] | -44.66 (wallet -36.53) | 46.50 |
| BOS_FRVP_LVN_VWAP_Short_VolConfirm_L | 162 | 59.9 | -0.247 [-0.852,+0.362] | 0.85 [0.57,1.27] | -8.01 (wallet -8.22) | 19.15 |
| YTBT_VD_4H | 15 | 13.3 | -3.581 [-7.175,+0.909] | 0.37 [0.00,1.27] | -10.74 (wallet -10.33) | 11.25 |
| W3_RandomShort | 141 | 56.0 | -0.203 [-1.366,+0.921] | 0.94 [0.67,1.32] | -5.73 (wallet -7.12) | 22.92 |

Evidence: `work/W3/w3data_results.jsonl` (runid UP), full stats
`work/W3/w3data_analysis_out.txt` "PER-RUN OVERALL", CIs from
`work/W3/w3_analyze.py` (10k bootstrap, seed 42).

Strategy minus random (mean %/trade, bootstrap CI, `w3_analyze.py`):

| UP window | diff | 95% CI | verdict |
|---|---|---|---|
| BOS_V1_ShortTop9_L | **-0.979** | [-2.310,+0.371] | spans 0 (point estimate: WORSE than random) |
| BOS_FRVP_LVN_VWAP_Short_VolConfirm_L | -0.044 | [-1.331,+1.258] | spans 0 |
| YTBT_VD_4H | -3.378 | [-7.157,+1.206] | spans 0 |

By daily label inside the UP window (entries on UP-labeled days):
BOS_V1 n=71 mean -1.765% PF 0.48; FRVP n=59 mean -0.158% PF 0.91; the
random baseline n=60 mean **+0.111%** PF 1.03. The causal sleeves are not
just losing in a bull market — they are losing to direction-matched random
shorting, i.e. the entries carry negative selection in an uptrend. The
random baseline's positive mean is funding + stop asymmetry (ROI +6% /
SL -8%), not edge.

Rule implied: this is the W3 brief's central question answered. A short-only
book has no shown edge to defend in an uptrend; it needs a regime gate that
switches shorts OFF, or a long side. Test gate: any regime filter must cut
UP-window mean %/trade loss to ≤ random (-0.203%) with CI excluding the
ungated sleeve's -1.18%.

## W3D-F2: In the range window the sleeves are indistinguishable from random (except one small-n lead) . CONFIRMED for BOS; HYPOTHESIS for VD_4H

RANGE window 2024-04-03 → 2024-09-29 (rule: longest ≥60d stretch after the
UP candidate ends, SOL/XRP/SUI RANGE ≥60% of labeled days, |B&H| ≤15% each;
picked `2024-04-03..2024-09-29`, 180d. Composition: SOL RANGE 84.4%,
XRP 92.8%, SUI 97.2% of days; B&H SOL -12.8%, XRP +9.5%, SUI +1.3%,
BTC +0.1%.)

| run (RANGE window) | trades | win% | mean %/trade [CI] | PF [CI] | ret% | DD% |
|---|---|---|---|---|---|---|
| BOS_V1_ShortTop9_L | 216 | 59.3 | +0.035 [-0.575,+0.673] | 1.02 [0.74,1.41] | +1.52 | 14.96 |
| BOS_FRVP_LVN_VWAP_Short_VolConfirm_L | 185 | 64.3 | +0.014 [-0.513,+0.521] | 1.01 [0.71,1.46] | +0.51 | 13.32 |
| YTBT_VD_4H | 20 | 50.0 | **+7.770 [+0.403,+15.286]** | 2.97 [1.10,8.46] | +31.08 | 7.63 |
| W3_RandomShort | 126 | 54.0 | -0.478 [-1.704,+0.713] | 0.87 [0.61,1.24] | -12.04 | 33.00 |

Strategy minus random:

| RANGE window | diff | 95% CI | verdict |
|---|---|---|---|
| BOS_V1_ShortTop9_L | +0.513 | [-0.860,+1.887] | spans 0 |
| BOS_FRVP_LVN_VWAP_Short_VolConfirm_L | +0.492 | [-0.831,+1.834] | spans 0 |
| YTBT_VD_4H | **+8.248** | **[+0.809,+15.778]** | **DIFF>0** |

VD_4H in the range window is long+short (10 longs / 8 shorts on RANGE-labeled
days; long cell +3.46%/tr, short cell +13.58%/tr, both CIs span 0 at n≤10) —
its RANGE profit is not a short-book result, and n=20 over 6 months is a
HYPOTHESIS, not a deployment fact. BOS_V1 and FRVP (pure short books) are
statistically indistinguishable from random shorting in a range. This kills
the remaining "timing edge in ranges" assumption from the brief.

Rule implied: none for the short sleeves (no demonstrated range edge). VD_4H
lead requires a second independent range window before any weight.

## W3D-F3: The regime label itself is too slow to protect the book — the 2023 turn cost ~32% of SOL before "UP" appeared. CONFIRMED

The stated causal rule (30d return + 200d-SMA slope, evaluated on closed
days) turned UP for SOL on **2023-10-02**, 21 days after SOL's 2023-09-11
low of $17.71; SOL had already risen **+31.9%** off the low by the time the
label switched (command: `work/W3/w3_analyze.py daily_labels('SOL')`,
reproduced in the transcript of this session). Any gate built on this label
shorts the first ~4 weeks of a new bull leg by construction. Faster labels
(1h/4h momentum) exist but are noisier — the W2A `trend4h` label already
failed to separate sleeves from random (reports/W2A.md).

Rule implied: if a regime gate is shipped, its max measured turn-lag cost
must be stated (for this label, ~32% on SOL 2023) and monitored live. Gate
speed vs. whipsaw is a measurable trade-off, not an assumption.

## W3D-F4: Funding is a REGIME-DEPENDENT subsidy for shorts in UP/RANGE and a small tax in DOWN — and W2A's numbers barely moved. CONFIRMED

Funding distribution per pair per regime label (all labeled history pooled,
`work/W3/w3_analyze.py funding_by_regime()`, output
`work/W3/w3data_analysis_out.txt`; engine sign verified to 1e-6 against a
real trade: engine `funding_fees` equals `sum(rate*mark*amount)`
[transcript check, DOWN_W3_RandomShort trade 2025-02-02]; a POSITIVE rate
CREDITS the short — `freqtrade/exchange/exchange.py:3971`):

| pair | label | prints | mean print | median | p10 | p90 | %negative | short earns (annualized) |
|---|---|---|---|---|---|---|---|---|
| SOL | UP | 1224 | +0.00019 | +0.00010 | +0.00001 | +0.00053 | 8.3% | **+21.0%/yr** |
| SOL | RANGE | 4311 | +0.00002 | +0.00006 | -0.00009 | +0.00010 | 28.9% | +2.6%/yr |
| SOL | DOWN | 696 | -0.00060 | -0.00007 | -0.00095 | +0.00007 | 72.1% | **-65.2%/yr** |
| XRP | UP | 1116 | +0.00036 | +0.00010 | +0.00003 | +0.00115 | 6.1% | **+39.9%/yr** |
| XRP | RANGE | 5343 | +0.00008 | +0.00010 | -0.00006 | +0.00012 | 22.7% | +8.8%/yr |
| XRP | DOWN | 453 | -0.00003 | -0.00000 | -0.00016 | +0.00010 | 50.6% | -2.9%/yr |
| SUI | UP | 597 | +0.00009 | +0.00010 | -0.00006 | +0.00027 | 15.9% | +10.0%/yr |
| SUI | RANGE | 2292 | +0.00006 | +0.00006 | -0.00008 | +0.00010 | 27.9% | +6.1%/yr |
| SUI | DOWN | 384 | +0.00002 | +0.00002 | -0.00006 | +0.00010 | 37.5% | +1.8%/yr |

Window-scoped funding (what a short actually faced inside each test window,
`work/W3/w3_funding_windows.json`): UP window: SOL-UP-days +23.6%/yr,
SUI-UP +18.6%/yr, XRP-UP +31.9%/yr. RANGE window: SOL +6.1%/yr, XRP +7.7%/yr,
SUI +1.7%/yr. DOWN window (what W2A under-modeled): funding on DOWN-labeled
days is NEGATIVE (shorts PAY): SOL -5.8%/yr, XRP -6.6%/yr, SUI +2.0%/yr —
but the DOWN window is dominated by RANGE-labeled days (+0.3 to +3.1%/yr).

Funding actually paid, full coverage vs W2A's gap — A/B run
(`work/W3/w3_nofund.py`, datadir without funding feathers →
`futures_funding_rate: 0` fallback, same candles):

| DOWN window | with funding | without funding (rate 0) | funding effect |
|---|---|---|---|
| BOS_V1_ShortTop9_L | +26.27% wallet (n=740) | +25.75% (n=740) | -0.52% |
| W3_RandomShort | +11.98% (n=391) | +14.22% (n=391) | **-2.24%** |
| YTBT_VD_4H | +1.21% (n=76) | +1.34% (n=76) | -0.13% |

(`work/W3/w3_nofund_results.jsonl`, `work/W3/w3data_results.jsonl` DOWN rows.)
Per-trade aligned diff confirms the sign: funding_credits/stake correlates
+1.0 with the profit_ratio delta for BOS_V1 and +0.66 for RandomShort;
engine funding_fees sum +3.26U (BOS_V1) / +12.77U (RandomShort) over the
window. Interpretation: funding was a small net CREDIT to shorts in the
bear window (they hold through positive-rate RANGE days) and a large
per-diem credit in UP/RANGE — but the sleeve exits in ~10-40h
(`w3data_analysis_out.txt` dur column), so per-trade funding is ~1-5 bps,
never a decisive cost either way. W2A's funding gap did not hide an edge.

Annualized numbers are holding-cost context for position sizing, not
per-trade costs: a 1x short book holding SOL through an UP regime collects
~+21%/yr of notional while losing far more to price.

## W3D-F5: Realistic per-trade costs — the short sleeves' whole edge fits in ~20bps. CONFIRMED

Engine fees: 0.05%/side taker (`runs/*.log: Using fee 0.0500%`) — the
config's `futures_fee_open/close` keys are ignored by this build. Round trip
= 10 bps engine fees. Slippage proxy (stated, 1h candles only — no tick or
orderbook data on disk; `work/W3/w3_analyze.py slippage_proxy()`,
`work/W3/w3data_analysis_out.txt`):

- Median absolute close→next-open gap (signal-close vs fill): 0.000-0.006%
  across pairs/regimes; p90 gap 0.009-0.026%. This is the candle-observable
  execution friction for next-open market orders.
- Median 1h USD volume: SOL $50-83M, XRP $18-59M, SUI $9-28M per hour — a
  200 USDT stake is ~0.0002% of hourly volume; depth is not binding at book
  size.
- Stated stress: 5 bps slippage per side over the engine's fees (10 bps
  round-trip slippage + 10 bps fees = 20 bps round trip) as the realistic
  retail cost case.

Break-even against the 20 bps round-trip stress:

| run | mean %/trade | minus 20bps | verdict |
|---|---|---|---|
| UP BOS_V1 | -1.182 | -1.382 | deep negative |
| UP FRVP | -0.247 | -0.447 | negative |
| UP VD_4H | -3.581 | -3.781 | negative |
| UP random | -0.203 | -0.403 | negative |
| RANGE BOS_V1 | +0.035 | -0.165 | edge erased |
| RANGE FRVP | +0.014 | -0.186 | edge erased |
| RANGE VD_4H | +7.770 | +7.570 | survives (n=20) |
| RANGE random | -0.478 | -0.678 | negative |
| DOWN BOS_V1 | +0.196 | -0.004 | edge erased |
| DOWN FRVP | +0.049 | -0.151 | edge erased |
| DOWN VD_4H | +0.270 | +0.070 | survives (n=76, CI spans 0) |
| DOWN random | +0.244 | +0.044 | the "edge" is the baseline's |

The BOS sleeves' entire DOWN-window edge (+0.196%/trade) is 9.8 bps/trade
of net expectancy — smaller than the stated 20 bps realistic round-trip cost.
Under realistic costs the causal short sleeves do not beat random shorting
in ANY regime; in UP they are strictly worse.

Rule implied: any claimed sleeve edge must be reported net of 20 bps
round-trip. As measured, none of the short sleeves clears it. VD_4H is the
only strategy whose mean clears it (RANGE +7.57%, DOWN +0.07% post-stress)
— but with n=20/76 and CIs spanning 0 in DOWN, it is not deployable on this
evidence.

## W3D-F6: Reproductions and discrepancies vs prior waves (integrity) . CONFIRMED

- BOSFIX reference reproduced: SMOKE run `20261024-20261123` BOS_V1 56
  trades PF 2.41 — matches `reports/BOSFIX.md` "BOS_V1 2.41 (56 tr)"
  (`runs/SMOKE_BOS_V1_ShortTop9_L.log`, `w3data_results.jsonl` SMOKE row).
- DOWN window re-run (full funding, full-history candles): BOS_V1 740 trades
  PF 1.12 +26.3% wallet vs W2A 720 trades PF 1.10 +19.9%. All 54 W2A
  YTBT_VD_4H trades reproduce exactly inside my 76-trade VD_4H run; the 22
  extra trades come from indicator warm-up (W2A's datadir started candles
  exactly at the window edge, mine has full history; extra trades cluster
  in Feb-Mar 2025 and in SUI). W2A's VD_4H PF 1.76 (54 tr) vs 1.06 (76 tr)
  here is a warm-up artifact, not funding (+1.34% no-fund vs +1.21% fund).
- W2A's reported window B&H matches mine: SOL -55.3%, XRP -56.9%,
  SUI -76.2% (`w3_regimes.json` DOWN_cand) vs reports/W2A.md's
  -55.4/-57.0/-76.3.
- `force_exit_long` exit tag on FRVP trades is the strategy's own exit_tag
  for its SHORT exit signal (`populate_exit_trend` sets exit_long tag
  "force_exit_long" on all bars; engine matches exit_long rows to open
  shorts as their exit signal) — all 145 such UP trades are shorts, verified
  in the transcript. Not an engine bug.
- Funding sign convention verified to 1e-6 (W3D-F4).
- Regime window amendment (disclosed): my first RANGE-window rule allowed
  overlap with the UP candidate and picked 2024-01-20→07-17, a stretch SOL
  rose ~+70% inside; I amended the rule (no-overlap, RANGE≥60%,
  |B&H|≤15%) BEFORE running any backtest on it, and no strategy result
  existed at amendment time. The final RANGE window contains no material
  trend (SOL -12.8%, XRP +9.5%, SUI +1.3%, BTC +0.1% B&H).

## Findings ranked by impact on PF / trade counts

1. **W3D-F1** — bull window: both causal BOS sleeves and VD_4H lose, and
   BOS_V1 loses strictly worse than random shorting (mean -1.18% vs -0.20%,
   PF 0.56 vs 0.94). The book has no demonstrated defense against an
   uptrend. Label: CONFIRMED.
2. **W3D-F5** — the sleeves' entire measured edge (best case +0.196%/trade)
   is below a realistic 20 bps round-trip cost; net of it, no short sleeve
   beats random in any regime. Label: CONFIRMED.
3. **W3D-F2** — range window: BOS sleeves indistinguishable from random
   (diffs +0.49/+0.51, CIs span 0); VD_4H is the only >random signal
   (+8.25%/tr, CI [+0.81,+15.78]) but at n=20, mixed-direction. Label:
   CONFIRMED (BOS), HYPOTHESIS (VD_4H).
4. **W3D-F4** — funding: +10-40%/yr subsidy for shorts in UP/RANGE labels,
   ~0 to -6%/yr tax in DOWN labels; W2A's funding gap changed DOWN results
   by only -0.5 to -2.2% of wallet. Not the hidden variable. Label:
   CONFIRMED.
5. **W3D-F3** — the 30d/200d regime label lags bull turns by ~3-4 weeks
   (+32% on SOL in 2023) — a gate built on it eats the first leg of every
   reversal. Label: CONFIRMED.

## What could not be established

- Whether ANY causal short sleeve can beat random shorting in an uptrend —
  no variant tested here does; the question stays open only via regime
  gating (untested in this wave, see below).
- A second independent range window for VD_4H (SUI's short history and the
  label mix limit candidates; the 2022 ranges predate SUI). Without it the
  +8.25%/tr lead stays a HYPOTHESIS.
- Real slippage: no tick/orderbook/trades data on disk. The 5 bps/side
  stress is a stated proxy scaled by candle gaps (median 0-6 millis%) and
  1h volumes ($9-83M). At 200 USDT stakes depth is not binding; at larger
  book sizes it must be re-measured from trades data (Binance aggTrades,
  ~GB-scale, not downloaded in this wave).
- Whether the W2A random baseline's exit family (SL -8%/ROI +6%) is the
  right null for VD_4H's ATR-scaled exits; direction-matched nulls with
  matched exits would be the cleaner comparison (not run in this wave).
- Funding-fee sign convention was verified against the engine and one
  trade; live Binance settlement differs in corner cases (settlement at
  00/08/16 UTC on mark price, cap/floor) that the backtester approximates.

## Concrete rules implied (each: WHEN / WHAT / threshold / test / cost)

- R1 (from F1+F2+F5): Do not deploy any of the three tested sleeves as a
  short-only book. WHEN: always, until a regime-gated variant beats random
  in an UP window. WHAT: entry permissions. Threshold: gated sleeve mean
  %/trade ≥ random's in the UP window with bootstrap CI excluding the
  ungated -1.18%. Test: re-run this wave's UP pipeline with the gate as a
  variant (one w3_run.py invocation per gate). Cost: 1 strategy wrapper +
  ~8 backtests (~45 min lock time on this box).
- R2 (from F3): Any shipped regime gate must publish its measured turn-lag
  (this label: 21 days / +32% on SOL 2023-10) and a live monitor that
  halts shorts when the gate is within its own lag window of a label flip.
  Test: replay the 2023-09→10 and 2025-02 turns; pass = no shorts opened in
  the first 14 days after a low that precedes an UP flip. Cost: small
  pandas monitor + one replay, <1 h.
- R3 (from F4): Keep full-history funding in the datadir (now present at
  work/DATA/binance). Funding is a monitoring line-item (±1-5 bps/trade at
  these holding times), not a decision variable. Cost: none, data already
  downloaded.
- R4 (from F5): Report every sleeve metric net of 20 bps round-trip
  (10 bps engine fees + 10 bps stated slippage). Any future "edge" whose
  gross mean < 20 bps is noise for deployment purposes. Cost: one
  subtraction in the analyzer, already implemented in this report's table.

## Reproduction index

- `work/W3/w3_regimes.py` → labels + windows (`w3_regimes.json`,
  `regimes_out.txt`)
- `work/W3/w3_run.py` → all backtests (`w3data_results.jsonl`,
  `runs/<id>_<Strat>/`)
- `work/W3/w3_analyze.py` → stats/CIs/diffs/costs (`w3data_analysis_out.txt`,
  `w3data_analysis.json`)
- `work/W3/w3_nofund.py` → funding A/B (`w3_nofund_results.jsonl`)
- `work/W3/w3_funding_windows.json`, `work/W3/w3_slippage.json`,
  `work/W3/w3_funding.json` — cost tables
- wrappers: `work/W3/data/strategies/w3_wrappers.py` (+ verbatim
  `ytbt_variants.py` copy); config: `work/W3/data/config_oos.json`
