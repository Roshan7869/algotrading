SIMULATION ONLY — Wave 3 brief: what it takes to make the SOL/XRP/SUI perp book market-ready

Owner question (verbatim intent): "Launch EGM swarms for market research papers, journal our constraints, limits — when and in which situation — and what quant analysis or algorithms we need to implement to make it market ready, using Kronos and our financial ecosystem."

CHARTER (binding, full text in research/swarm/CHARTER.md): SIMULATION ONLY. Never run `freqtrade trade`, never start a bot, never place/modify/cancel an order, never touch exchange keys or config*.json credentials (grep out key/token/secret when printing). Backtests, lookahead-analysis, pandas analysis, public web pages and public market-data downloads are allowed. Write only under research/swarm/. Public data downloads go to research/swarm/work/DATA/ (use --datadir), never user_data/. Every freqtrade or Kronos-inference call must be wrapped as `flock /home/roshan/.hermes/cache/scratch/freqtrade.lock nice -n 10 ...` (shared 2-core/4-thread box, i5-5300U, CPU only, no GPU).

MEASURED STATE (cite these files, re-check before relying on them)
- Universe: SOL/XRP/SUI USDT perps, 1h (4h informative). Freqtrade at /home/roshan/Downloads/Algotrading/.venv/bin/freqtrade.
- Local data: SOL and SUI 1h futures 2025-02-01 -> 2026-11-23 only; XRP 2020-01-06 -> 2026-11-23 (user_data/data/binance/futures/). No bull-regime window exists locally for SOL/SUI.
- OOS window 2025-02-01 -> 2026-10-23 was a bear market: SOL -55.4%, XRP -57.0%, SUI -76.3% (reports/W2A.md).
- No causal sleeve beats random shorting with identical exits: random PF 1.08 vs sleeves 1.09-1.16, all CIs include 0 (reports/W2A.md, reports/YTBT.md).
- Longs lose OOS: 456 longs, PF 0.76, 7/8 quarters negative (W2A). The book is short-only in practice.
- BOS lookahead fixed in 27 files; after-fix wave-1-window PFs: BOS_V1 2.41 (56 tr), Short_VolConfirm 2.24 (42 tr) on ONE month (reports/BOSFIX.md).
- YouTube strategies (5x2): 0/20 survive BH q=0.10 vs random (reports/YTBT.md). Only lead: VWAP+DMI 4h, 54 trades, PF 1.76, CI spans 0.
- Corrected synthesis and current risk rules (1x default, <=2 different-pair shorts, gross <=1.0x equity, risk per trade from the stop in force): reports/SYNTHESIS_W1_v2.md. Rules are written, not enforced in code.
- Cost model gaps: SOL/SUI funding data only from 2026-04-07; fees charged were 0.05%/side; slippage never stressed (YTBT.md).
- Kronos: model at /home/roshan/kronos (Kronos/ repo, weights Kronos-small + Kronos-Tokenizer-base). A May-2026 batch (/home/roshan/Downloads/Algotrading/run_kronos_batch.py, kronos_results_20260517_074800.json, kronos_batch.log) claims Kronos_RiskManaged +168.8% / 1283 trades / DD 10.5% on "kronos_chromadb_8y_spot". Never lookahead-audited, never compared to random, never OOS. Swarm's VectorOmni_Kronos_v2 produced 0 entries (reports/QA3.md).
- Never run in real time, not even dry-run.

ASSUMPTIONS EVERY WORKER SHOULD ATTACK
1. That any timing edge exists beyond "short in a downtrend".
2. That a regime gate (trend / vol / Kronos forecast) can switch shorts off in an uptrend fast enough to matter.
3. That Kronos forecasts are causal and add information beyond price momentum.
4. That 1h crypto-perp signals survive realistic fees, funding and slippage.
5. That three highly correlated alt perps give more than ~1.5 independent bets.

OUTPUT RULES
- Report first line exactly "SIMULATION ONLY". Plain English, critique first, no flattering adjectives.
- Every number cites a file or a command you ran; every paper cites authors, year, venue and a URL you actually opened (arXiv/SSRN/DOI). Never invent a citation; mark anything not opened as UNVERIFIED.
- Every recommendation states: WHEN it applies (regime/situation), WHAT it constrains, a numeric threshold, how it is tested (pass/fail gate), and implementation cost in this repo.
- Return the full findings list in your final answer (only your summary comes back to the parent).
