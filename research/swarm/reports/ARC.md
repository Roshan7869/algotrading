SIMULATION ONLY

# ARC — Organisational patterns for an agentic trading company on Freqtrade

Scope: reference brief only. No bot was started, no order path touched, no config edited. Everything below is a pattern catalogue plus a map of Freqtrade's own extension points. All external facts carry the URL I fetched; all local numbers carry the command I ran.

Host under study: Freqtrade `2026.5-dev-eef3e062e` (`.venv/bin/freqtrade --version`), CPU-only 4-thread box, 31 active strategy files in `user_data/strategies/`.

---

## Part A — How real systematic crypto funds are organised

### ARC-F1 — The pod shop: strategy teams at the edge, risk and capital at the centre
**Claim.** The dominant scaling pattern is not one big model; it is many small strategy teams ("pods") each with a capital slice and a hard risk budget, plus a central risk book that owns netting, leverage and the right to cut any pod at any time.
**Who uses it.** Nickel Digital's Diversified Alpha Fund (multi-manager, multi-strategy crypto, >$200m) describes exactly this: "capital and risk managed centrally but decision-making pushed to the edge"; Nickel "remains in charge of manager selection, risk allocation and portfolio construction, and, when required, can dynamically cut risk, liquidate or terminate pods at any time 24/7/365". Most pods "act as research providers streaming trading signals via API, while Nickel retains the investment management function."
**Source.** https://thehedgefundjournal.com/nickel-digital-multi-manager-strategy-pod-shop (fetched with `curl -sL`, 21 Apr 2026).
**Label.** CONFIRMED (published process description, named executives).
**Rule it implies.** One strategy = one pod with an explicit capital slice, its own stop policy and its own DB; a separate risk office process holds an absolute veto and can de-risk a pod without waiting for that pod to breach a limit.

### ARC-F2 — Promotion is a funnel with a statistical gate, and capital scales in stages
**Claim.** Funds review hundreds of candidates to fund tens, and promotion is gated on out-of-sample statistics, not on a good story.
**Evidence.** Nickel: "allocated test capital to over 190 pods out of more than 2,000 candidate trading teams reviewed since inception"; trial periods "4-6 weeks and up to 6 months"; "trial periods for new strategies seek a standalone Sharpe ratio of 1.5"; ~80 pods on the platform in early 2026. Amphibian Capital (crypto fund of funds): "reviewed over 700 funds", managers "scored on a quantitative ranking ... with minimum performance criteria for drawdowns, Sharpe ratios".
**Source.** https://thehedgefundjournal.com/nickel-digital-multi-manager-strategy-pod-shop ; https://thehedgefundjournal.com/amphibian-quant-crypto-alpha-volatility-inefficiency
**Label.** CONFIRMED.
**Rule.** A strategy earns capital in stages (paper → pilot → scaled), each stage with a pre-registered minimum (Sharpe/PF floor, max DD, minimum trade count, minimum weeks). Failure at a stage returns it to research, not to a bigger allocation.

### ARC-F3 — Allocate on risk units, not on capital or margin
**Claim.** Mature desks size pods by risk consumed, so a low-vol and a high-vol strategy with the same dollar risk are comparable.
**Evidence.** Nickel "shifted to using notional dollar risk to measure and optimise allocation sizes ... Each unit of notional capital is subject to the same stop-loss level ... We then allocate on a dollar risk parity basis"; "The largest pod has approximately 19% of notional portfolio risk as of March 2026."
**Source.** same HFJ Nickel URL.
**Label.** CONFIRMED.
**Rule.** Pod weight = stake × stop distance × leverage (i.e. risk at stop), not stake. Hard-cap any single pod's share of total open risk (~15–20% is the published benchmark above).

### ARC-F4 — The kill switch exists at three independent layers
**Claim.** Credible shops do not rely on strategy code to stop itself: exchange-side, firm-side and pod-side controls are separate.
**Evidence.** Exchange: Coinbase Derivatives' kill switch "blocks order entry and all working orders (DAY and GTC) are cancelled for either a selected subset or all of the firm's SenderComp IDs" (https://help.coinbase.com/en/derivatives/risk-management/kill-switch). Firm: Nickel's "risk committee can dynamically cut risk across any pods, with or without any current breaches of risk limits"; a "24/7 automated risk management alert system ... escalates alerts to portfolio management, operations and developer teams", and "a team member needs to take ownership of a critical risk alert and resolve it". Pod: pods may reduce their own risk, but persistent self-de-risking is flagged as a deteriorating-opportunity signal.
**Label.** CONFIRMED.
**Rule.** Three switches: (1) venue cancel-on-disconnect / kill switch, (2) firm-level "stop new entries + flatten" that needs no strategy cooperation, (3) per-pod entry halt. Every alert has a named owner and an escalation path.

### ARC-F5 — Model risk management is a lifecycle, not a backtest
**Claim.** Banks and regulated asset managers separate model *development* from *validation*, and require ongoing monitoring, owners and documentation.
**Evidence.** Federal Reserve/OCC SR 11-7 is structured as: model development, implementation and use; model validation; governance, policies and controls — with validation independent of development and including outcomes analysis (https://federalreserve.gov/boarddocs/srletters/2011/sr1107a1.pdf, 69,008 chars extracted).
**Label.** CONFIRMED (supervisory guidance; reference standard, not law for a sim).
**Rule.** A strategy file is not "done" when it backtests well. It needs an owner, a version identifier, a validation record produced by someone who did not write it, a review date, and a monitoring metric with a tripwire.

### ARC-F6 — Regulators already specify the pre-trade control set for algorithms
**Claim.** The control list for automated trading is standardised enough to copy directly.
**Evidence.** CFTC Regulation AT (proposed 2015, never finalised — cite as design reference, not binding law): pre-trade risk controls including "maximum order message and execution frequency per unit time, order price and maximum order size parameters", "order cancellation systems", plus "standards for development, testing and monitoring" (https://www.cftc.gov/sites/default/files/idc/groups/public/@newsroom/documents/file/regat_factsheet112415.pdf).
**Label.** CONFIRMED as a published proposal; not current law.
**Rule.** The minimum control set for each pod: max order size, max orders/minute, price collar, cancel-all, and a documented test/monitoring standard before enabling it.

### ARC-F7 — Governance, continuity and periodic review are explicit obligations in the EU
**Claim.** MiCA makes organisational design a legal requirement for crypto service providers, including review by the management body and ICT continuity.
**Evidence.** MiCA Art. 68: management body must "assess and periodically review the effectiveness of the policy arrangements and procedures"; CSPs must ensure "continuity and regularity" with "resilient and secure ICT systems", a business continuity policy with "ICT response and recovery plans", and "effective procedures and arrangements for risk assessment" (https://www.esma.europa.eu/publications-and-data/interactive-single-rulebook/mica/article-68-governance-arrangements).
**Label.** CONFIRMED (in force).
**Rule.** Write the org chart as policy: who approves a new pod, who can halt it, what happens on data/API failure, and a scheduled review that produces a written record.

---

## Part B — How multi-agent LLM trading systems are organised

### ARC-F8 — TradingAgents: five-stage firm, adversarial debate, risk speaks last
**Claim.** The most-copied open-source design encodes the firm as a fixed pipeline with separated proposal and approval.
**Evidence.** Paper §3.1: "I. ANALYSTS TEAM: four analysts concurrently gather ... II. RESEARCH TEAM: the team discusses and evaluates ... III. TRADER ... IV. RISK MANAGEMENT TEAM: risk guardians assess the decision ... V. FUND MANAGER: the fund manager approves and executes the trade." Risk team runs three fixed personas — Risky/Aggressive, Neutral, Safe/Conservative — debating before the fund manager decides. All agents use ReAct; the shared environment state is monitored by every agent. (arXiv:2412.20138v7, PDF extracted 137,706 chars; https://arxiv.org/abs/2412.20138)
Repo: TauricResearch/TradingAgents, Apache-2.0, 123,531 stars, last push 2026-11-17 (`curl https://api.github.com/repos/TauricResearch/TradingAgents`).
**Label.** CONFIRMED.
**Rule.** Proposal, challenge and approval are three different agents with three different prompts; the risk persona must be able to say "no" without arguing alpha; the approver sees the challenge, not just the thesis.

### ARC-F9 — FinMem: memory with half-lives, and risk appetite as a parameter
**Claim.** Agent quality comes less from the prompt than from what it remembers and how fast that memory decays.
**Evidence.** FinMem splits long-term memory into shallow (daily news, updated daily), intermediate (10-Q, quarterly), deep (10-K, yearly), with a working memory that summarises/reflects; retrieval ranks events by "a linear combination of recency, relevancy, and importance"; a profiling module gives a "self-adaptive risk inclination" (conservative/neutral/aggressive). (arXiv:2311.13743v2, 111,792 chars; repo pipiku915/FinMem-LLM-StockTrading, MIT, 974 stars, last push 2024-08-18.)
**Label.** CONFIRMED.
**Rule.** Separate stores by decay rate: ticks/candles (hours), regime/positioning (days), structural facts (months). Risk inclination is set per pod in config, not improvised per prompt.

### ARC-F10 — FinCon: manager–analyst hierarchy, one risk metric inside the episode, verbal post-mortems across episodes
**Claim.** Star-topology communication plus a quantitative risk gate beats peer-to-peer chatter, and lessons must be routed to the specific analyst that was wrong.
**Evidence.** FinCon uses a "manager-analyst hierarchy" with synchronised cross-functional collaboration; dual-level risk control: within an episode "risk is supervised using the Conditional Value at Risk (CVaR)", across episodes "investment beliefs are updated based on reasoning trajectories and PnL trends ... selectively back-propagated from the manager to relevant analyst agents". (arXiv:2407.06567v3, 107,977 chars.)
**Label.** CONFIRMED.
**Rule.** One hard risk number per decision cycle (CVaR or drawdown), and post-mortems that write to the specific pod's memory, not a global "lessons" file nobody reads.

### ARC-F11 — ai-hedge-fund v2: the LLM never touches the order
**Claim.** The cleanest separation found: agents produce views in [-1,+1]; deterministic code sizes, clamps and executes.
**Evidence.** `hedge_fund/README.md`: "The LLM never touches the trade. Agents form *views* and *narrate*; deterministic code sizes and places orders; risk limits are hard gates." Also: "Decide at T, execute at T+1"; "The ledger is append-only. Records are hash-chained; replay verifies the chain and refuses an altered record"; "Any failure inside `advance` halts the fund". Structure is `FUND = capital slices over STRATEGIES; STRATEGY = blend policy over MODELS; MODEL = alpha model → Signal`. `hedge_fund/risk/limits.py` enforces per-name cap, net cap, sector/beta/vol/gross caps, drawdown halving and stop-out — each stage "only shrinks", and exposure removed by a clamp is not redistributed.
Repo: virattt/ai-hedge-fund, MIT, 64,820 stars, last push 2026-11-09.
**Label.** CONFIRMED (code + docs read directly).
**Rule.** Copy the contract exactly: agents emit structured signals with reasoning; sizing/execution is pure arithmetic; risk clamps are monotone (they can only reduce); execution failures halt rather than retry into a broken book.

---

## Part C — Freqtrade extension points a market-aware layer would use

Verified against the local docs tree at `~/Downloads/Algotrading/docs/` (same content as freqtrade.io/en/stable) and the installed binary.

| Layer in the org | Freqtrade mechanism | Where it is documented | Notes for this host |
|---|---|---|---|
| Simulation environment | `dry_run: true`, `dry_run_wallet` (float or per-currency dict), separate `db_url` (`tradesv3.dryrun.sqlite`) | https://www.freqtrade.io/en/stable/configuration/ | Dry-run is a *live* simulation: market orders fill against the live orderbook with max 5% slippage, limit orders fill/timeout per `unfilledtimeout`, `stoploss_on_exchange` prices are assumed filled. This is not the same engine as backtesting. |
| Pod = strategy, own capital | one bot process per strategy, `--strategy-path`, per-file `stake_amount`, `max_open_trades`, `tradable_balance_ratio`, own `db_url` | configuration page | 31 active strategies in `user_data/strategies/`; 27 define `def leverage()`; 26 define `custom_exit()`; 21 define `custom_stoploss()`; 2 define `custom_stake_amount()`; **0 define `confirm_trade_entry()` and 0 define `adjust_trade_position()`** (command: python glob + substring count over `user_data/strategies/*.py`, excluding `_archived`). |
| Central risk book | no native cross-bot netting. Aggregate externally via REST `/status`, `/profit`, `/balance`, `/performance`; enforce via `/stopbuy`, `/locks`, `/forceexit` | https://www.freqtrade.io/en/stable/rest-api/ | `/pause` = no new entries, open trades handled by their own rules; `/stopbuy` = no new entries plus graceful close per trade rules; `/stop` = stop trader; `/forceexit <id\|all>` ignores `minimum_roi`; `/locks` locks a pair until a datetime with optional reason; `/health` exposes last loop. |
| Kill switch | exchange-side cancel-all, plus API `/stopbuy` then `/forceexit all`, plus `protections: MaxDrawdown` | rest-api + https://www.freqtrade.io/en/stable/plugins/ (protections include) | `MaxDrawdown` supports `calculation_mode: "equity"` (peak-to-trough on account equity) vs legacy `"ratios"`; protections only apply in backtests with `--enable-protections`. |
| Pod-level circuit breakers | `protections`: `StoplossGuard`, `MaxDrawdown`, `LowProfitPairs`, `CooldownPeriod`; multiple instances with different lookbacks | plugins page | All end times round up to the next candle; `StoplossGuard` counts `stop_loss`, `stoploss_on_exchange`, `trailing_stop_loss` when profit < 0. |
| Market-aware context without lookahead | `informative_pairs()` returning `(pair, timeframe[, candletype])`, `@informative()` decorator, `dp.get_pair_dataframe()` | https://www.freqtrade.io/en/stable/strategy-customization/ | Informative pairs are downloaded on the whitelist refresh and are **not traded** unless whitelisted; 21 of 31 local strategies already use `informative_pairs`. Keep the list short (exchange rate limits). |
| Final veto at the last second | `confirm_trade_entry(pair, order_type, amount, rate, time_in_force, current_time, entry_tag, side, **kwargs) -> bool`; `confirm_trade_exit(...)`; `custom_stake_amount()`; `adjust_trade_position()`; `custom_exit()`; `custom_stoploss()`; `leverage()` | https://www.freqtrade.io/en/stable/strategy-callbacks/ | Docs warn `confirm_trade_entry` is timing-critical: "avoid doing heavy computations or network requests in this method". So an LLM veto must be precomputed (see below), not called inline. |
| LLM/regime sidecar | producer/consumer message websocket (`external_message_consumer`, `producers[]`, `ws_token`) carrying `analyzed_df` and `whitelist` | https://www.freqtrade.io/en/stable/producer-consumer/ | One producer computes indicators + regime, N consumers trade; avoids recomputation on a 4-thread box. `ws_token` must be random — docs call this out explicitly. |
| Adaptive model per pod | FreqAI: `train_period_days`, `backtest_period_days`, `live_retrain_hours`, `identifier` (model version), `purge_old_models` | https://www.freqtrade.io/en/stable/freqai/ and /freqai-running/ | `identifier` is the closest thing to a model registry key. Backtests call `set_freqai_targets()` once per `backtest_period_days` window (no lookahead on targets) but feature engineering is computed once over the whole range. `user_data/freqaimodels/` exists on this host. |
| RL / learned policy | FreqAI RL: `MyRLEnv.calculate_reward()`, built on stable_baselines3 + gym | https://www.freqtrade.io/en/stable/freqai-reinforcement-learning/ | Docs are explicit that the RL training env is **not** a Freqtrade backtest environment. Treat RL results as hypotheses until replayed through backtesting. |
| Research-to-production gates | `freqtrade backtesting` → `lookahead-analysis` → `recursive-analysis` → `backtesting-analysis` → dry-run → pilot | https://www.freqtrade.io/en/stable/lookahead-analysis/ , /recursive-analysis/ , /advanced-backtesting/ , /backtesting/ | `lookahead-analysis` forces `--cache none`, max-open-trades ≥ pair count, ~infinite wallet, static 10k stake, protections off, market orders — i.e. it isolates signal bias from sizing effects. Backtests assume **no slippage** and fills at candle open, so a backtest PF is an upper bound relative to dry-run. |
| Manual override channel | `force_entry_enable` + `/forceenter`, `/forcelong`, `/forceshort` | rest-api / telegram-usage | Must stay **false** for agent-driven pods; it is a human override, not an agent tool. |
| Operational scheduling | Hermes cron + kanban for gate tickets; strategy-kb for research memory; Obsidian vault for the decision register | local host | Cron is the natural "nightly validation + daily allocator review" runner; kanban gives change control with a named reviewer per gate. |

### Practical constraint found in the docs
Freqtrade assumes it is the only user of a leveraged account: "You can't run 2 bots on the same account with leverage ... all liquidation levels are calculated based on this assumption" (https://www.freqtrade.io/en/stable/leverage/). A pod-per-bot design therefore needs one account (or subaccount) per leveraged pod, or a single bot that multiplexes pods internally. This is the single biggest architectural fork in copying the pod-shop model onto this host.

---

## Part D — What I could not establish

1. **No public, verifiable P&L or risk-limit numbers** for any crypto pod shop beyond the two HFJ profiles. Fund-level Sharpe claims (e.g. ">3 in best years") are marketing statements, not audited data; I did not use them as evidence.
2. **Nickel's actual limit schedule** (per-pod VaR caps, stop distances, drawdown triggers) is not published; only the control *structure* is. Any specific number in Part A is a benchmark, not a copyable parameter.
3. **No primary source for a "compliance desk" inside a crypto fund.** MiCA Art. 68 gives the legal obligations for CASPs, but crypto hedge funds are typically AIFMD/offshore vehicles, so I mapped governance to the regulatory text rather than to a named fund's compliance org.
4. **TradingAgents' live trading claims cannot be verified** — the repo is research-grade, and its own README states performance varies with backbone model and period. Its value here is the role decomposition, not evidence that the decomposition is profitable.
5. **Freqtrade has no firm-wide risk aggregation.** Everything in the "central risk book" row is an external process I would have to build; I did not build or benchmark it.
6. **Local strategy inventory is a static read** (file contents), not a runtime check: whether those `informative_pairs` are actually populated, or those `leverage()` callbacks are sane at 18x, is outside this brief.

---

## Appendix — Sources fetched (all via `curl`, Nov 2026)

- TradingAgents paper: https://arxiv.org/abs/2412.20138 (v7, 3 Jun 2025); repo https://github.com/TauricResearch/TradingAgents (Apache-2.0, 123,531 stars, pushed 2026-11-17)
- FinMem: https://arxiv.org/abs/2311.13743 (v2); repo https://github.com/pipiku915/FinMem-LLM-StockTrading (MIT, 974 stars, pushed 2024-08-18)
- FinCon: https://arxiv.org/abs/2407.06567 (v3); NeurIPS 2024
- AI Hedge Fund: https://github.com/virattt/ai-hedge-fund (MIT, 64,820 stars, pushed 2026-11-09), `hedge_fund/README.md`, `hedge_fund/risk/limits.py`
- Nickel Digital pod shop: https://thehedgefundjournal.com/nickel-digital-multi-manager-strategy-pod-shop
- Amphibian Capital: https://thehedgefundjournal.com/amphibian-quant-crypto-alpha-volatility-inefficiency
- SR 11-7: https://federalreserve.gov/boarddocs/srletters/2011/sr1107a1.pdf
- CFTC Regulation AT fact sheet: https://www.cftc.gov/sites/default/files/idc/groups/public/@newsroom/documents/file/regat_factsheet112415.pdf
- MiCA Art. 68: https://www.esma.europa.eu/publications-and-data/interactive-single-rulebook/mica/article-68-governance-arrangements
- Coinbase Derivatives kill switch: https://help.coinbase.com/en/derivatives/risk-management/kill-switch
- Freqtrade docs: configuration, strategy-customization, strategy-callbacks, rest-api, producer-consumer, freqai, freqai-running, freqai-reinforcement-learning, lookahead-analysis, recursive-analysis, advanced-backtesting, backtesting, plugins (protections), leverage, telegram-usage — all under https://www.freqtrade.io/en/stable/
