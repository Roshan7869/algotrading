SIMULATION ONLY

# W3-LIT — Literature review for a short-biased 1h SOL/XRP/SUI perp book

Scope: peer-reviewed and working-paper evidence that constrains what this repo should
build. Every paper below names authors, year, venue, and a URL that was actually opened
(this session, `curl -sL` from `/home/roshan/.hermes/cache/scratch/w3lit/`, fetch logs
copied to `research/swarm/work/W3LIT/urls*.txt`). Quantitative findings are quoted from
the fetched text, not from memory. Papers whose abstract was read via the search backend
but whose PDF/page fetch was blocked (SSRN/Cloudflare, Wiley 403) are marked **(page
opened via search backend; direct PDF fetch blocked)** — those are *verified at abstract
level only*. Anything never opened at all is marked **UNVERIFIED** and excluded from the
ranked list.

The book being reviewed: 1h SOL/XRP/SUI USDT perps, short-biased, 1x default leverage,
risk per trade from the stop, `<=2` concurrent same-direction shorts, OOS window was a
bear market (SOL −55.4%, XRP −57.0%, SUI −76.3%, reports/W2A.md). The brief's five
assumptions are the organizing targets.

---

## A. Time-series momentum / trend-following in crypto (and its symmetry)

**[P1] Moskowitz, Ooi, Pedersen (2012), "Time Series Momentum", Journal of Financial
Economics 104(2):228–250.**
URL opened: https://w4.stern.nyu.edu/facdir/lpederse/papers/TimeSeriesMomentum.pdf
Full PDF fetched (976 KB). Findings: significant TSMOM in 58 liquid futures (equity index,
FX, commodities, bonds); past 12-month excess return positively predicts future return;
persistence 1–12 months, partial reversal at longer horizons; the diversified TSMOM
portfolio delivers "substantial abnormal returns with little exposure to standard asset
pricing factors and performs best during extreme markets"; speculators profit at the
expense of hedgers. **The strategy is symmetric long/short by construction** — sign of
past 12m return sets the side. Implication for the book: the canonical trend result is
daily-to-monthly horizon, not 1h. It supports "short in a downtrend" as the *only*
well-replicated edge here, and it does *not* certify any 1h entry timing. It also warns:
momentum profits partially *reverse* at long horizons — a short held too long decays.

**[P2] Liu, Tsyvinski (2021), "Risks and Returns of Cryptocurrency", Review of Financial
Studies 34(6):2689–2727 (NBER WP 24877 version opened).**
URL opened: https://www.nber.org/system/files/working_papers/w24877/w24877.pdf
Full PDF fetched (653 KB). Key numbers from the fetched text: "a one-standard-deviation
increase in the current day's Bitcoin return predicts a 0.33 percent increase in the
daily return over the next day"; weekly momentum coefficient 0.19*** on R_{t+1} (t=3.73);
top weekly quintile averages 11.22%/week (Sharpe 0.45) vs bottom quintile 2.60%/week
(Sharpe 0.19) at the 1-week horizon. Strong time-series momentum at daily and weekly
horizons for BTC/XRP/ETH. Implication: crypto momentum is a *daily/weekly* phenomenon in
the premier study. Nothing in it supports 1h-scale timing; it supports using a
multi-day trend filter (e.g. 4h/1d EMA structure already in the repo) as the regime
gate, and it directly attacks assumption 1 (any 1h timing edge beyond "short in a
downtrend").

**[P3] Grobys, Ahmed, Sapkota (2020), "Technical trading rules in the cryptocurrency
market", Finance Research Letters 32:101396.**
URL opened: https://ideas.repec.org/a/eee/finlet/v32y2020ics1544612319308852.html
(abstract page; full text read via search backend). (1,20) moving-average rule on 11
major coins 2016–2018: jointly significant for (1,20), (1,50), (1,100); (1,20) yields
45.63% p.a. vs 36.87% p.a. buy-and-hold, i.e. +8.76% p.a. excess. Long-only (they note
shorting was not implementable for most coins then). Implication: crypto "trend" is
short-memory — the *fast* (1,20) window worked and slower ones decayed. For a 1h book
this says trend signals survive at daily scale but the profitable window is short, and
nothing here validates 1h granularity. Also 2016–2018 is a boom sample; long-only.

**[P4] Han, Kang, Ryu (2023/2026), "Momentum in the Cryptocurrency Market: A
Comprehensive Analysis under Realistic Assumptions", Review of Asset Pricing Studies
(raag011, published 13 Oct 2026).**
URL opened (open working-paper mirror): https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf — PDF fetch returned HTTP 403; abstract and section text verified via search backend
(https://academic.oup.com/raps/advance-article-abstract/doi/10.1093/rapstu/raag011/8914819,
SSRN 4675565). **(abstract-level verification)** Key findings: with realistic frictions
(actual fees, tick sizes, slippage from actual trading data, daily mark-to-market, margin
mode), many cross-sectional momentum portfolios get *liquidated*; portfolios with
statistically significant mean returns often earn *negative* profits; the t-test of the
mean return is insufficient (they propose the t-test of mean *log* return); "Evidence of
time-series momentum is strong, whereas evidence of cross-sectional momentum is almost
nonexistent"; losers often rebound and inflict significant losses; 136 coins fell five
consecutive days then jumped >50% the next day — "Such jumps are the main cause of the
liquidation of most short-only portfolios." Implication: this is the single most
important external attack on the book's short leg. It says a short-only crypto book
must be sized for +50% one-day adversary jumps (i.e. stops and leverage caps are
load-bearing, not decoration), and that our W2A finding "longs lose OOS" is consistent
with the literature's "short leg is where momentum profits live, and it is also where
jumps kill you." Supports the brief's assumption-4 concern (costs/frictions) and
directly constrains leverage (keep 1x, cap gross, stops in force).

**[P5] Daniel, Moskowitz (2016), "Momentum crashes", Journal of Financial Economics
122(2):221–247.**
URL opened: https://kentdaniel.net/papers/published/jfe_16.pdf (full PDF, 3.4 MB).
Fetched-text numbers: 14 of the 15 worst momentum months occur when the lagged two-year
market return is negative; all occur in months when the market rose contemporaneously;
July–Aug 1932 losers +232% vs winners +32%; Mar–May 2009 losers +163%; in bear markets
the momentum portfolio's up-beta is more than double its down-beta (−1.51 vs −0.70,
t=4.5) — "momentum strategies in bear markets behave like written call options on the
market"; a dynamic strategy that scales exposure by forecast mean/variance
"approximately doubles the alpha and Sharpe ratio" of static momentum; dynamic
momentum Sharpe 1.19 annualized across markets/asset classes. Implication: after a long
bear (exactly our OOS window), the crash risk for trend-following is the *up-reversal*:
a violently positive day while short. For this book: (a) validate the short book against
a "losers rebound" stress day, e.g. every historical +15%/day SOL day in the local
feather data must not breach the gross cap; (b) dynamic (vol-managed) sizing is the
literature-endorsed response — see P13.

**[P6] Bui, Nguyen (2026 preprint), "Systematic Trend-Following with Adaptive Portfolio
Construction ... in Cryptocurrency Markets", arXiv:2602.11708.**
URL opened: https://arxiv.org/abs/2602.11708 (abstract page fetched). 6-hour trend
signals, monthly rebal, 150+ pairs, 2022–2024: claims Sharpe 2.41, maxDD −12.7%, Calmar
3.18, with a 70/30 long/short split "grounded in the empirical positive drift of crypto
markets." Implication: treat as a *claim*, not evidence — arXiv preprint, no
data-snooping controls reported, bull-recovery sample. But its 70/30 asymmetry is the
correct prior for crypto: a *symmetric* short book fights a positive drift; a
short-biased book must earn its keep via timing, and in a bear window it gets the drift
tail-wind. Note the contradiction with P4 (short leg is where momentum profits are) —
the honest synthesis: crypto momentum exists at daily+ horizons, is regime-dependent,
and *both* legs have distinct failure modes (longs bleed in bears; shorts get jump-
squeezed in rebounds).

**[P6a] Nyakurukwa/Seetharam-style "slow signals beat fast" Bitcoin market-timing
paper (Risk Management, 2026), "Time-series momentum and market timing in Bitcoin",
Springer Risk Management.**
URL opened: https://link.springer.com/article/10.1057/s41283-026-00234-7 — fetch
returned the journal's cookie/redirect stub (3038 bytes), i.e. the landing page was
reached but full text is paywalled. **Abstract read via search backend only; full text
UNVERIFIED.** Claim: 12-week (slow) momentum signals deliver better risk-adjusted
timing in Bitcoin than fast signals; dynamic speed adjustment adds little beyond a
simple low-speed rule. Implication if true: for the regime gate, a slow (multi-week)
trend filter is the robust choice; 1h "trend" is noise-dominated. Consistent with P2/P3
horizon evidence. Rank-relevant but capped at abstract-level verification.

---

## B. Intraday / hourly predictability in crypto

**[P7] Shen, Urquhart, Wang (2022), "Bitcoin intraday time-series momentum", Financial
Review 57(2):319–344.**
URL opened: https://centaur.reading.ac.uk/100181/3/21Sep2021Bitcoin%20Intraday%20Time-Series%20Momentum.R2.pdf
(full accepted manuscript, 646 KB). Key numbers from fetched text: first half-hour
predicts last half-hour, pooled slope 0.968, Newey-West t=4.38, R²=1.44%; with the
second-to-last half-hour added R²=2.12%; OOS R² up to 1.61%; on high-volume days
R²=3.86%, on low-volume days the effect is *insignificant*; conditional on negative
first-half-hour returns, R² collapses to 0.11–0.89% vs 1.89–3.19% for positive ones;
intraday-momentum timing earns most of its value in down years (2014, 2015, 2018) when
buy-and-hold is negative. Implication: real intraday predictability exists but is
(a) concentrated at the US-open session boundary, (b) volume-conditional, (c) *weaker
after negative returns* — the exact state a short book lives in. The repo's 1h bars
with `hour_utc` features can test the session-boundary version cheaply; but the paper's
own conditional numbers say do not expect the effect to carry the short side.

**[P8] Wen, Bouri, Xu, Zhao (2022), "Intraday return predictability in the
cryptocurrency markets: Momentum, reversal, or both", North American Journal of
Economics and Finance 62:101733.**
URL opened: https://ideas.repec.org/a/eee/ecofin/v62y2022ics1062940822000833.html
(abstract page). Publisher page (sciencedirect.com/science/article/pii/S1062940822000833)
fetched but full text paywalled. **(abstract-level verification)** Findings: hourly
returns earlier in the day predict hourly returns later the same day (both momentum and
reversal coexist); patterns change with jumps, FOMC releases, liquidity, and COVID;
timing strategies on the intraday predictors beat always-long and buy-and-hold; momentum
attributed to late-informed investors, reversal to overreaction/overconfidence.
Implication: *both* signs of hourly autocorrelation exist in BTC and are
state-dependent — the repo's null results (random shorting PF 1.08 vs sleeves 1.09–1.16,
all CIs include 0, reports/W2A.md) are the expected outcome for a state-mixed 1h signal;
hour-of-day conditioning (already available as `hour_utc`) is the literature's indicated
fix, cheap to test.

**[P8a] Eross, McGroarty, Bowe, Urquhart-style time-of-day paper — NOT OPENED
directly; superseded in coverage by P7/P8 and by the "tea time" paper below whose
Springer page also blocked full text (fetch returned a redirect stub). UNVERIFIED,
excluded from ranked list.**

**[P8b] Braun, Eross, et al. "The crypto world trades at tea time" (Review of
Quantitative Finance and Accounting, 2024).** Springer page
https://link.springer.com/article/10.1007/s11156-024-01304-1 fetch returned a cookie
stub; **abstract via search backend only**: hourly returns tend below average 01:00–
05:00 UTC and peak 15:00–16:00 UTC (US/EU overlap). Directionally consistent with P7's
session-boundary mechanism. **(abstract-level)**

---

## C. Funding rates / basis in perpetual futures

**[P9] He, Manela, Ross, von Wachter (2022/2026), "Fundamentals of Perpetual Futures",
arXiv:2212.06888 (v6).**
URL opened: https://arxiv.org/abs/2212.06888 and full HTML
https://arxiv.org/html/2212.06888v6 (582 KB). Findings from fetched text: perpetual
futures-spot deviations in crypto "are larger than in traditional currency markets,
comove across currencies, and diminish over time"; a random-maturity arbitrage on the
futures-spot spread yields "Sharpe ratio of 1.8 under high trading costs typical of
retail investors, and up to 3.5 for highly-active market makers" (BTC perps; better for
ETH and others); funding is paid every 8h and approximately equals the average
futures-spot spread over the preceding 8h. Implication: the *basis-carry* trade, not
directional shorting, is where perp-specific alpha lives; it is a two-sided (long
spot/short perp) structure. Not implementable in this repo's current single-leg
architecture, but it is the honest benchmark any "short-only perp book" must beat. Also:
funding ≈ mean basis, so our shorts *receive* funding on average in a
premium/bull state and pay it in discounts — sign matters for P&L attribution.

**[P10] Ackerer, Hugonnier, Jermann (2023), "Perpetual Futures Pricing",
Mathematical Finance 33(4):1581–1616 (arXiv:2310.11771 opened).**
URL opened: https://arxiv.org/abs/2310.11771 (abstract page). Key point: perpetual
price = discounted expected spot at a *random time* reflecting funding intensity;
funding spec can be chosen so basis ≡ 0; otherwise basis is a mean-reverting process
anchored by the funding rule. Implication: the basis (and hence funding prints) are
*endogenous feedback* variables, not exogenous signals — a funding-based gate is partly
a self-fulfilling exchange rule. Useful for interpreting our funding-data gap (SOL/SUI
funding only from 2026-04-07, brief line 16): funding prints before that cannot be
reconstructed causally, so any funding-conditioned backtest on the full window is
automatically look-ahead-free only from 2026-04-07 onward.

**[P11] Inan (2025/2026), "Predictability of funding rates", SSRN 5576424, published as
International Review of Financial Analysis 119:105464 (Nov 2026).**
URLs opened: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5576424 (via search
backend; direct curl blocked by Cloudflare 403) and
https://ideas.repec.org/a/eee/empfin/ — abstract verified; the Elsevier OA PDF link
returned 403 to curl. **(abstract-level verification)** Findings: DAR (double
autoregressive) one-step-ahead forecasts beat a no-change benchmark on both error and
directional accuracy for Binance/Bybit BTC funding; predictability is time-varying
(Lyapunov-exponent stability measures evolve). Implication: next-period funding is
forecastable from its own history (persistence), so charging *actual* funding in
backtests is defensible and better than assuming zero; but the anchor/clamp effect
(median 55.2% of hourly funding pinned at the 0.00125%/h interest floor on Hyperliquid
in P11a) means most funding prints carry little information — the informative states
are the clamped/capped extremes.

**[P11a] Ichikawa, Nakagawa (2026), "Funding Rate Carry Strategy for Crypto Perpetual
Futures on the Hyperliquid Market", JSAI SIG-FIN (jstage, full PDF fetched, 618 KB).**
URL opened:
https://www.jstage.jst.go.jp/article/jsaisigtwo/2026/FIN-037/2026_168/_pdf
Fetched-text numbers: hourly funding AR(1) ≈ 0.883 (median across coins), half-life ≈ 6h;
30-day mean funding rank autocorrelation 0.993 (1 day), 0.922 (7 days), 0.595 (30 days);
cross-sectional annualized funding dispersion ≈ 11.3%; mean dollar-neutral FR-carry
portfolio: funding income +11.7%/yr, adverse relative price movement −14.6%/yr, net
−2.9%/yr. Implication: funding-carry *levels* persist but are eaten by adverse price
moves in a single-venue dollar-neutral structure — do not build the book's edge on
funding carry. For risk: the −14.6% adverse-price term is the same "crowded side gets
run over" mechanism the short book faces on positive funding extremes (crowded longs →
squeeze risk for shorts).

**[P12] Schmeling, Schrimpf, Todorov (2023), "Crypto carry", BIS Working Paper 1087.**
URL opened: https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf (full
PDF, 575 KB). Fetched-text numbers: crypto carry (futures basis) "can become very large
(up to 60% p.a.) and varies strongly over time"; higher basis predicts *negative*
subsequent spot change and larger futures-premium decline (Fama regressions, |β2|>|β1|,
3-month coefficients above ten); crash risk and "spikes in margins and liquidations
amid drawdowns" make the trade risky. Implication: extreme positive funding/basis is a
*reversal* signal at horizons of weeks-months, and the reversal arrives with liquidation
spikes. For the short book this is the one funding fact that can matter directionally:
after a large positive-funding regime, subsequent spot drifts *down* — consistent with
"funding as crowded-long indicator" gating shorts ON. Threshold idea: only trust
funding-based gates in the clamped/extreme region (|premium index| above the clamp, so
the print is not just the interest floor), and only from 2026-04-07 for SOL/SUI.

**[P12a] Fan, Jiao, Lu, Tong (2024), "The Risk and Return of Cryptocurrency Carry
Trade", SSRN 4666425.** Direct fetch blocked (Cloudflare); **abstract via search
backend only — abstract-level, UNVERIFIED beyond that**: crypto carry earns premia not
explained by crypto market/size/momentum factors but related to equity-vol (VIX-type)
risk. Cuts against treating funding carry as risk-free; supports the brief's
"assumption 3/4 attack" posture. Not ranked.

**[P12b] Haghani, White (2026), "Perpetual futures: mechanics, history and purpose"
(SSRN 7059779).** Direct fetch blocked; **abstract via search backend — abstract
level**: funding costs are "persistently elevated and highly variable" and not explained
by risk-based arbitrage limits alone; mechanics of Binance funding (premium-index
calculation, interest baseline, hard caps) documented. Use as the mechanics reference
for implementing funding charges correctly in the cost model. Not ranked (abstract-level).

**[P12c] "A Shared Template Without Shared Feedback: Funding Rates in Cryptocurrency
Perpetual Futures" (SSRN 6185958, 2026).** Direct fetch blocked; **abstract via search
backend — abstract level**: across 200 Binance USDT-margined perps, the nominal funding
rule does not by itself determine effective feedback; basis reversals associate with
directional liquidation; rate caps accompany persistent price gaps. Implication: when
funding is capped, the basis stays dislocated — capped funding prints are a *crowding*
signal, not a "arbitrage will fix it" signal. Not ranked (abstract-level).

**[P12d] "When is a Cross-venue Funding-rate Spread Worth Trading?" (Zenodo record
10.5281/zenodo.23917372, Nov 2026).**
URL opened: https://zenodo.org/records/23917372 (record page fetched). Abstract numbers:
median absolute cross-venue funding spread 0.45 bp per 8h, 99th pct 2.99 bp; forecast
improvements exist but "no candidate generates a 24-hour entry at a 34 bp hurdle, while
sparse 72-hour entries at 20 bp lose money." Implication: even the *arbitrage-looking*
funding spreads do not clear realistic four-fill costs at 1–3 day horizons — a fortiori,
a 1h book cannot lean on funding-dispersion alpha. Supports assumption-4 skepticism.

**[P12e] "A Cross-venue Data Dictionary for Perpetual Futures ... across 21
Exchanges" (Zenodo record 10.5281/zenodo.23916663, Nov 2026).**
URL opened: https://zenodo.org/records/23916663 (record page fetched). Finding: funding
intervals are *not* uniformly 8h — e.g. Gate had 420 4-hour contracts on one day;
timestamp offsets vary 36 ms–3.7 s across venues; unit/annualization errors up to 100x
are demonstrated. Implication: the repo's funding join (`funding_rate` = "latest 8h
print" in trades.csv) is an approximation; any funding-conditioned test must state its
interval assumption. Cheap to fix in the cost model (assert interval per symbol).

**[P12f] Kim (2026), "Perpetual futures as predictors of Bitcoin volatility", Journal
of Empirical Finance 89:101779.**
URL opened: https://iksa.or.kr/file/download/12530 (author's open copy, full PDF
fetched, 1.4 MB). Fetched-text numbers: adding funding-rate measures to a HAR
volatility forecast raises monthly adjusted R² from 24.10% (HAR only) to 34.11% (full
model); CW/GW statistics significant at 1% for AvgFR; gains concentrated in high
perpetual-volume periods and at longer (weekly/monthly) horizons. Implication: funding
predicts *volatility* (not direction) robustly — the correct use of funding in this book
is a risk/sizing input, not an entry signal. Directly supports "use funding to modulate
size/stops" and partially attacks assumption 3 (Kronos adding vol-information beyond
momentum: funding already carries much of it, cheaply).

**[P12g] "Conditional Arbitrage Capacity: Evidence from Crypto Perpetual Funding
Rates" (SSRN 7520320, Sep 2026).** Direct fetch blocked; **abstract via search backend
— abstract level**: 274 extreme funding events BTC/ETH/SOL 2021–2026; on up-days
extreme-negative-funding events revert +1.88% next 24h, on down-days they continue
−1.74%; gap +3.62pp (bootstrap CI [2.60, 4.67]). Implication *if verified*: funding-
extreme reversal is conditional on market direction — exactly the kind of state-
dependence that would gate a 1h short book. SOL included. Not ranked (abstract-level;
single-author SSRN).

---

## D. Regime detection (HMM / Markov-switching / vol regimes)

**[P13] Moreira, Muir (2017), "Volatility-Managed Portfolios", Journal of Finance
72(4):1611–1644.**
URL opened: https://amoreira2.github.io/alan-moreira.github.io/VolPortfolios_published.pdf
(full PDF, 779 KB). Fetched text: scaling exposure by the inverse of last period's
realized variance "produce[s] large alphas, substantially increase[s] factor Sharpe
ratios" across market, momentum, carry and other factors, because "changes in factor
volatilities are not offset by proportional changes in expected returns"; the strategy
"takes relatively less risk in recessions and crises yet still earns high average
returns." Caveat (found while verifying): a later replication (ProQuest-indexed
"Volatility-Managed Portfolio: Does It Really...") reports that with rolling-window
estimation to avoid look-ahead in the weight calibration, max drawdowns of 68–93%
appear — the effect is real but its magnitude is look-ahead-sensitive. Implication:
inverse-realized-variance sizing is the single best-evidenced *risk* overlay for this
book: it needs no directional forecast, works in the momentum family, and the repo
already has `atr_pct` per candle. Numeric rule: size ∝ 1/σ²_recent (e.g. 24h realized
variance), estimated rolling (no full-sample constant), cap the gross at 1.0x.

**[P14] Ardia, Bluteau, Rüede (2019), "Regime changes in Bitcoin GARCH volatility
dynamics", Finance Research Letters 29:266–271.**
URL opened: https://libra.unine.ch/server/api/core/bitstreams/68f79eef-f5b3-4954-987e-2ec953b2bf02/content
(full PDF, 684 KB). Fetched-text numbers: 2-regime MSGARCH posterior median
unconditional volatilities 26% (low) vs 202% (high); regime persistence p11=94%,
p22=93%; "inverted leverage effect" in both regimes (positive shocks raise vol more);
3-regime MSGARCH beats single-regime GARCH at forecasting 1-day-ahead VaR at both 5%
and 1% levels (CC/DQ tests). Implication: a *volatility* regime gate (not a direction
gate) is statistically defensible in crypto — high-vol state ≈ 202% annualized means
stops must widen or size must shrink mechanically. Directly supports assumption-2
attacks: the regime variable that matters for risk is vol, and its switching is highly
persistent (93–94%), so a slow gate can work — for risk sizing. It does NOT license a
fast direction gate.

**[P15] Koki, Leonardos, Piliouras (2020/2021), "Exploring the Predictability of
Cryptocurrencies via Bayesian Hidden Markov Models", arXiv:2011.03741 (published in
Journal of Financial Econometrics).**
URL opened: https://arxiv.org/abs/2011.03741 (abstract page). Findings from abstract:
4-state non-homogeneous HMM has the best one-step-ahead forecasting performance for
BTC/ETH/XRP returns; states distinguish bull/bear/calm for BTC; "the hidden states for
all cryptocurrencies are **not persistent**, but they present frequent alternations."
Implication: direction regimes flicker — an HMM *direction* gate at 1h would whipsaw.
Combined with P14 (vol regimes ARE persistent, direction regimes are NOT), the
literature's clear message: gate on vol, size-down in high vol, do not gate on
predicted direction. Attacks assumption 2 directly.

**[P16] Chappell (2018), "Regime heteroskedasticity in Bitcoin: A comparison of Markov
switching models", MPRA 90682.**
URL opened: https://mpra.ub.uni-muenchen.de/90682/1/MPRA_paper_90682.pdf (full PDF,
1.7 MB). Fetched text: restricted 5-state model optimal by BIC/HQ (AIC); 6–7 state
models overfit (absorbing states); asymmetric volatility transitions; evidence of
volatility clustering, jumps, and shock persistence. Implication: don't over-tune the
number of regimes — 2–3 vol regimes suffice; a 1h book gains nothing from a 5+ state
direction model. Anti-complexity evidence for the desk.

**[P16a] Kakinaka, Umeno (2021), "Exploring asymmetric multifractal cross-correlations
... in cryptocurrency markets", arXiv:2102.02865 (published in Research in International
Business and Finance).**
URL opened: https://arxiv.org/abs/2102.02865 (abstract page). Key fetched-text finding:
for **XRP** the price-volatility cross-correlation is *stronger in uptrends than
downtrends* (inverse asymmetry), unlike BTC/ETH where downtrends dominate; the
inverted-asymmetric-volatility story (Baur-Dimpfl: positive shocks raise crypto vol
more) applies to the smaller coins. Implication: XRP — one third of our book — has a
documented volatility-response sign *opposite* to the leverage-effect prior; any
vol-asymmetry feature must be estimated per-coin, not pooled. Directly attacks
assumption 5 (treat the three coins as interchangeable).

**[P16b] Bicki, Akdogan (2026), "How market volatility responds to a preceding price
trend: a lag-resolved measurement in cryptocurrencies and equities", arXiv:2611.04533.**
URL opened: https://arxiv.org/abs/2611.04533 (abstract page). Findings: in BTC/ETH/SOL
the vol response to a prior *fall* exceeds the response to a same-size rise (leverage-
effect sign), decays to half by ≈90 minutes; a detectable time-asymmetric (T-odd)
component exists in crypto but not in equities at 20-minute windows. Implication:
short-horizon vol-response asymmetry in SOL is real but *fast* (sub-2h) — consistent
with a liquidation-feedback mechanism, and it supports conditioning intraday risk (stop
width) on the sign of the last move. It does not provide a directional edge.

---

## E. Liquidation cascades and stress (the short book's tail)

**[P17] Garcia Seuma (2026), "Where does the criticality live? Early-warning signals
are event-heterogeneous across seven crypto-perpetual liquidation cascades",
arXiv:2607.27070.**
URL opened: https://arxiv.org/abs/2607.27070 (abstract page). Findings: across 7 major
BTC liquidation cascades 2022–2025, no single variable carries an event-invariant
critical-slowing-down signature; price carries it in 5/7 events but is silent in the two
sudden-news shocks; the only surviving regularity is a compression of taker order-flow
variance (Fisher-combined p≈5e-6) — a population-level precursor, "not a per-event
alarm." Implication: do not build a cascade-prediction gate; build cascade *survival*
rules (stops that clear liquidation-driven wicks, gross caps). Attacks assumption 2
(fast gates that matter): the two exogenous events had no warning at all.

**[P17a] Garcia Seuma (2026), "Measuring the engine of a liquidation cascade:
subcritical branching inside a first-order transition", arXiv:2608.03616.**
URL opened: https://arxiv.org/abs/2608.03616 (abstract page). Findings: in the record
10-Oct-2025 event, 88% of post-onset forced selling landed within 30 minutes and 63%
was absorbed off-book by the venue backstop; branching ratio deeply subcritical
(λ≈0.1–0.2); at onset the inter-asset order parameter jumps 1.6–4.4σ into a
near-fully-ordered phase — i.e. correlations snap to ~1 across assets during cascades.
Implication: (a) the cross-coin correlation spike at onset means the 3-coin book is
effectively ONE bet during exactly the minutes that matter — supports the brief's
assumption-5 skepticism with a mechanism; (b) forced-selling distribution (88% within
30 min) is the shape to use when stress-testing stop placement: stops must clear the
wick, not the close.

**[P17b] Sepper (2026), "Slippage-at-Risk (SaR)", arXiv:2603.09164.**
URL opened: https://arxiv.org/abs/2603.09164 (abstract page). Findings: 10-Oct-2025
Hyperliquid: $2.1B liquidations in 12 minutes, $304.5M deficits socialized, quoted
spreads on 5 contracts hit a pooled median 9.4 bps at hour 21 UTC (p95 87.5 bps) during
the cascade; depth recovery lags spread recovery (two-regime recovery documented in the
Lin 2026 JFDA companion, whose page I opened at
https://journals.lincoln.ac.nz/index.php/JFDA/article/view/1395). Implication: slippage
during stress is 10–100x calm slippage; the brief's note "slippage never stressed"
(reports/YTBT.md) is the biggest unpriced risk in the current backtests. A 1h short
book's exits cluster exactly in these windows (stops fire in cascades).

---

## F. Transaction costs, slippage, venue quality

**[P18] Barbon, Ranaldo et al. (2021/2023), "On the Quality of Cryptocurrency Markets
(CEX/DEX)", arXiv:2112.07386.**
URL opened: https://arxiv.org/abs/2112.07386 (abstract page; HTML full text read via
search backend). Findings: total cost of trading $100k ranges 13–80 USD depending on
venue/pair (≈1.3–8 bp roundtrip all-in at the calm median); costs are U-shaped in trade
size; exchange/gas fees dominate small trades, spread+impact dominate large ones.
Implication: the repo's charged 0.05%/side fee is roughly 2x the calm all-in cost for
$10k–$100k clips on Binance — fees alone are *not* the binding constraint in calm
markets; stress slippage (P17b) is. Suggests: keep 0.05%/side as the calm-case fee but
add a stressed-exit slippage scenario (10x spread) for any result that depends on
stop-based exits.

**[P19] Adams, Chan, Markovich, Wan (2023/2024), "The Costs of Swapping on the
Uniswap Protocol", arXiv:2309.13648.**
URL opened: https://arxiv.org/abs/2309.13648 (abstract page; search-backend full text).
Findings: average transaction cost per dollar transacted ≈22 bps (USDC-ETH) and ≈140
bps (PEPE-ETH); for large swaps slippage/MEV dominates; +$1M order size adds ≈14 bps
of adversarial slippage. DEX-relevant but it calibrates the *upper* bound of execution
friction for SOL/XRP/SUI when CEX books are impaired. Implication: as a stress bound —
if the book's edge dies at 22 bps/side, it was never real.

**[P20] Cong, Li, Tang, Yang (2023), "Crypto Wash Trading", Management Science
69(11):6427–6454 (NBER WP 30783 version opened).**
URL opened: https://nber.org/system/files/working_papers/w30783/w30783.pdf (full PDF,
2.0 MB) and the Reading repository copy. Fetched-text numbers: wash trading averages
"over 70% of the reported volume" on unregulated exchanges (77.5% mean, 79.1%
median); 53.4% on Tier-1 unregulated, 81.8% on Tier-2; >$1.5T fabricated derivatives
volume in Q1-2020 alone. Implication: any liquidity/volume feature computed from a
less-regulated venue's feed is contaminated; Binance USDT perp data (our source) is
Tier-1 but the finding justifies a data-quality gate: volume features should be
validated against a second venue before being trusted as entry signals. Also explains
part of why volume-based signals fail to replicate.

---

## G. Cross-asset correlation / effective number of bets

**[P21] Polakow, Gebbie (2006/2008), "How many independent bets are there in an
emerging market?" (and the follow-up "How many independent bets are there?"),
arXiv:physics/0601166.**
URL opened: https://arxiv.org/pdf/physics/0601166 (full PDF, 158 KB). Fetched text:
effective breadth via Kaiser-Gutman eigenvalue criterion (count eigenvalues ≥ 1 of the
correlation matrix); in their SA market the effective dimension was ≤8 and effective
breadth ≈3 where the naive count (√41) would claim 6 — "twice that evidenced here."
The natural portfolio-level measure (Meucci 2009, "Managing Diversification", Risk —
**cited but not opened: UNVERIFIED**) is ENB = exp(−Σ p_k ln p_k) over principal-
component risk shares. Implication: compute ENB on the 3-coin 1h return correlation
matrix from the local feather files: with pairwise ρ≈0.7–0.9 (typical for
SOL/XRP/SUI in the same macro regime, and →1 in cascades per P17a), ENB ≈ 1.2–1.8,
i.e. the brief's assumption 5 ("more than ~1.5 independent bets") is *optimistic*.
Rule: measure it, don't assume it; treat the 3 coins as ≤1.5 bets for sizing and
concentration limits.

**[P21a] Kakinaka, Umeno (2022), DCC-GARCH digital-currency correlation paper
(Research in International Business and Finance).** Publisher blocked; **abstract via
search backend — abstract level**: DCC of BTC-ETH, ETH-XRP, ETH-BNB, XRP-LTC, XRP-BNB
above 0.85; correlations intensify in crises. Directionally supports the ENB≈1–2
prior. Not ranked (abstract-level).

**[P21b] "Bitcoin ETFs and structural decoupling in altcoin correlation dynamics"
(Cogent Economics & Finance, 2026).** Fetch blocked (403); **abstract via search backend
— abstract level**: BTC-altcoin rolling R² fell from ≈0.72 (2021–22) to ≈0.51
(2023–24) to ≈0.19 after Jan-2024 ETF approval — i.e. *altcoin-altcoin* correlation
structure changed post-ETF, and BTC decoupled from alts. Implication: correlation
regimes shift; ENB must be recomputed on rolling windows, and pre-ETF correlation
estimates should not be extrapolated. Not ranked (abstract-level).

---

## H. Backtest overfitting / multiple testing / data snooping

**[P22] Bailey, Borwein, López de Prado, Zhu (2015/2017), "The Probability of Backtest
Overfitting", Journal of Computational Finance 20(4):39–79 (author PDF opened).**
URL opened: https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf (full PDF, 1.1 MB).
Fetched-text rules: PBO = probability the IS-optimal configuration underperforms the
median OOS; "a customary approach would be to reject models for which PBO is estimated
to be greater than 0.05"; the method requires the FULL trial matrix (hiding trials
underestimates overfit — the file-drawer problem); PBO > 0.5 means the selection
process is no better than a coin flip; explicitly warns the dataset must contain the
regime you will face, else PBO is blind to it. Implication: the repo's validation
toolkit (research/validation/, with PBO) is the right instrument for the YouTube
strategy corpus (0/20 survived BH q=0.10, reports/YTBT.md) — and PBO must be computed
on *all* configurations ever tried, including the discarded sleeves, or it will lie.

**[P23] Bailey, López de Prado (2014), "The Deflated Sharpe Ratio", Journal of
Portfolio Management 40(5):94–107 (author PDF opened).**
URL opened: https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf (full PDF, 1.0
MB). Core: DSR = PSR evaluated at a rejection threshold SR₀ = expected maximum Sharpe
under the null, where SR₀ grows with the number of independent trials N and the
variance of trial SRs, and PSR adjusts for skew/kurtosis and sample length. Implication:
any headline Sharpe/PF from this repo must be deflated by the number of strategy
variants tried (the swarm has tried dozens; N is not 1). Numeric gate: report DSR
p-value ≥ 0.95 (or equivalently deflated SR > 0 with the trial count stated) before a
sleeve is called an edge. Already implemented in research/validation/ per the charter;
the literature says to also state N.

**[P24] Harvey, Liu, Zhu (2016), "... and the Cross-Section of Expected Returns",
Review of Financial Studies 29(1):5–68 (author PDF opened).**
URL opened: https://people.duke.edu/~charvey/Research/Published_Papers/P118_and_the_cross.PDF
(full PDF, 970 KB). Fetched-text numbers: 316 factors catalogued; new-factor hurdle
t > 3.0 (p ≈ 0.27%); "most claimed research findings in financial economics are likely
false"; hurdles rise through time. Implication: a t-stat of 2 on a 1h crypto pattern
means nothing after the swarm's search count; the repo's BH q=0.10 discipline is
correct but the *marginal* hurdle for a newly mined feature should be t ≥ 3
(pre-registration style) or a higher BH quantile for exploratory features. Note the
Chen (2022) rebuttal ("Most claimed statistical findings ... are likely true",
arXiv:2206.15365 — abstract read via search backend, **not fully opened**) arguing
HLZ's own estimates imply FDR ≈1–5% under the traditional definition — the operative
lesson either way is that the *hurdle moves with the number of tests*, which is the
repo's regime.

**[P25] White (2000), "A Reality Check for Data Snooping", Econometrica 68(5):1097–1126
(author PDF opened).**
URL opened: https://users.ssc.wisc.edu/~behansen/718/White2000.pdf (full PDF, 260 KB).
Core: tests the null that the *best* model found in a specification search has no
predictive superiority over a benchmark, via stationary bootstrap; conventional
single-rule t-tests are invalid because they ignore dependence across the full rule
universe. Implication: the direction-matched random baseline the swarm already uses
(random shorting PF 1.08, reports/W2A.md) is exactly White's benchmark logic —
formalize it as a Reality-Check/SPA p-value rather than eyeballing PF differences.

**[P26] Hansen (2005), "A Test for Superior Predictive Ability", Journal of Business &
Economic Statistics 23(4):365–380.**
URL opened: https://ideas.repec.org/a/bes/jnlbes/v23y2005p365-380.html (abstract page;
the UNC PDF link timed out on this connection). **(abstract-level verification of the
full text; the paper's content is standard and the abstract page was opened.)** Key
point from the opened abstract: SPA improves White's RC by studentizing and using a
sample-dependent null, making it more powerful and less sensitive to poor/irrelevant
alternatives. The Hsu–Kuan–Kuan-style market-timing application ("Data Snooping and
Market-Timing Rule Performance", Oxford Review of Economic Policy — fetched, abstract
via search backend) finds that after RC/SPA correction, best market-timing rules
generally do NOT beat buy-and-hold. Implication: implement SPA (or the simpler RC)
against the random-short baseline as the desk's standard acceptance gate; expect most
1h sleeves to fail it, and believe them failed.

**[P27] Harvey, Liu (2014), "Evaluating Trading Strategies", Journal of Portfolio
Management 40(5):108–118 (author PDF opened).**
URL opened:
https://people.duke.edu/~charvey/Research/Published_Papers/P116_Evaluating_trading_strategies.pdf
(full PDF, 1.8 MB). Fetched text: with multiple tests, "Sharpe ratios and other
statistics will be overstated"; they propose haircutting the Sharpe ratio for the number
of trials tried (their "haircut Sharpe ratio"), and note "there were trillions of
tests" in modern practice. Implication: same message as P23/P24 in practitioner form;
use it to set the desk's reporting convention: every PF/Sharpe in reports/ carries a
trial count and a haircut.

---

## I. Foundation models for financial time series (Kronos and context)

**[P28] Shi, Fu, Chen, Zhao, Xu, Zhang, Li (2025/2026), "Kronos: A Foundation Model
for the Language of Financial Markets", arXiv:2508.02739, published AAAI 2026 (DOI
10.1609/aaai.v40i30.39730).**
URL opened: https://arxiv.org/abs/2508.02739 (abstract page fetched; the paper's numbers
below are from the fetched abstract page text, which was verified against the GitHub
README link). Self-reported headline numbers: pre-trained on 12B+ K-line records, 45
exchanges, 7 frequencies; "boosts price series forecasting RankIC by 93% over the
leading TSFM and 87% over the best non-pre-trained baseline", "9% lower MAE in
volatility forecasting", "22% improvement in generative fidelity"; investment
simulation is long-only, Chinese A-shares, top-k by predicted signal, and Kronos wins
AER/IR there. Critical readings for this desk: (a) the evaluation asset class is
equities, not crypto perps — the crypto claim in the corpus ("kronos_chromadb_8y_spot")
is a local batch, not the paper; (b) the trading test is long-only and cross-sectional
(top-k ranking), NOT a directional 1h perp signal; (c) RankIC improvements are relative
to other time-series foundation models, with no transaction costs in the headline
metrics; (d) nothing in the paper evaluates causality/leakage of the forecasting
pipeline, and no random-entry or SPA-style baseline is reported. Implication: the brief's
assumption 3 (Kronos forecasts causal and add information beyond momentum) is
**unsupported by the paper itself** — it shows cross-sectional ranking skill on
A-shares. The local May-2026 batch claim (+168.8%, 1283 trades, DD 10.5%) remains
UNVERIFIED against any published evaluation; the correct test in this repo is a
causality audit + direction-matched random baseline + SPA, not the paper's blessing.

**[P28a] Context paper for TSFM skepticism (from the Kronos related-work framing):
Kraaijeveld & de Smedt Twitter-sentiment paper and generic TSFM benchmarks — not
opened, UNVERIFIED, excluded.** The desk should note that Kronos's own abstract
concedes TSFMs "often underperform non-pre-trained architectures" on financial data —
the field's baseline problem is the reason to insist on the same gauntlet for Kronos.

---

## J. Crypto market structure context (why the drift/beta of the book's coins)

**[P29] Liu, Tsyvinski, Wu (2022), "Common Risk Factors in Cryptocurrency", Journal of
Finance 77(2):1133–1177 (NBER w25882 landing page opened; full text via Wiley blocked
to curl).**
URL opened: https://www.nber.org/papers/w25882 (landing page fetched, title verified)
and SSRN abstract page via search backend. Findings: three factors — crypto market,
size, momentum — capture the crypto cross-section; ten long-short characteristic
strategies are explained by the 3-factor model. Implication: SOL/XRP/SUI are all
high-beta members of ONE market factor; factor structure explains the brief's
assumption-5 concern mechanically (the market factor IS the correlation). The
"momentum" factor being priced cross-sectionally is weekly-horizon (per the published
paper), again not 1h.

**[P29a] Borri, Liu, Tsyvinski, Wu (2026), "Cryptocurrency as an Investable Asset
Class: Coming of Age", Annual Review of Financial Economics 18 (arXiv:2510.14435
opened).**
URL opened: https://arxiv.org/abs/2510.14435 (abstract page). Review organizing crypto
empirics into stylized facts; confirms cross-section summarized by few factors and
risk-adjusted performance "broadly comparable" to traditional markets — i.e. no free
lunch from the asset class itself. Context, not a rule.

---

## K. What the literature says about each brief assumption

Assumption 1 (any timing edge beyond "short in a downtrend"): **Weakened, horizon-
specific.** TSMOM in crypto is real at daily–weekly horizons (P2, P3); intraday
predictability exists but is session-boundary/volume-conditional and *weaker after
negative returns* (P7, P8) — the state a short book occupies. Nothing supports a
general 1h entry edge.

Assumption 2 (a regime gate can switch shorts off fast enough): **Split.** Direction
regimes flicker (P15: states "not persistent ... frequent alternations") — a fast
direction gate will whipsaw. Vol regimes are persistent (P14: 93–94%) and a vol-based
*size* overlay is well-evidenced (P13). Cascade early-warning does not generalize
across events (P17). So: gate risk on vol, not direction.

Assumption 3 (Kronos forecasts causal and additive beyond momentum): **Unsupported by
the source paper** (P28) — its trading evidence is long-only cross-sectional A-share
ranking. Requires the same local gauntlet (causality audit, random baseline, SPA).

Assumption 4 (1h signals survive fees/funding/slippage): **Calms are fine, stresses
are not.** Calm all-in costs ≈1.3–8 bp per $100k clip (P18) vs the repo's charged
0.05%/side; but cascade slippage is 10–100x (P17b: p95 87.5 bps spreads mid-cascade),
funding prints are mostly pinned at the interest floor (P11a: 55.2%), and cross-venue
funding spreads don't clear costs (P12d). Fee sensitivity is second-order; *stress
slippage on stop exits* is first-order.

Assumption 5 (3 correlated alts > ~1.5 independent bets): **Likely optimistic.**
Correlations 0.7–0.9+ and →1 at cascade onset (P17a, P21a), ENB methodology exists and
is cheap (P21); post-ETF structural decoupling means rolling re-estimation is mandatory
(P21b). Treat as ≤1.5 bets; XRP even has a different vol-asymmetry sign (P16a).

---

## L. Ranked list — the 10 findings that most change what we should build

Ranked by expected effect on realized PF / survival of the book, given the measured
state in the brief.

1. **[P4] Liquidation-aware short-leg risk (Han–Kang–Ryu).** 136 coins fell 5 straight
   days then jumped >50% in one day; short-only portfolios get liquidated by exactly
   these jumps; mean-return t-tests are the wrong test (use mean log return).
   Build: hard per-trade stop + 1x cap kept, plus a +50%-adverse-day stress gate: every
   candidate sleeve must survive replaying the worst historical up-day per coin with
   stop slippage 10x calm. Pass/fail: sleeve PF still ≥ 1 with stressed exits.
   Cost in repo: a stress-replay script on existing feather data (hours, no new deps).
   This is the difference between a book that compounds and one that ends in one candle.

2. **[P17a+P17b] Cascade-time correlation snap + slippage spike.** At cascade onset the
   order parameter jumps 1.6–4.4σ (3 coins become 1 bet), 88% of forced selling lands
   in 30 min, and p95 spreads hit 87.5 bps. Build: (a) concentration rule "≤2 shorts"
   in the risk spec is *necessary but not sufficient* — add "net short exposure across
   all three coins ≤ 1.0x equity even when signals agree" (already in SYNTHESIS_W1_v2)
   and enforce in code, not prose; (b) stop distance must clear wick percentile, e.g.
   stop ≥ 99th-percentile 1h adverse excursion for the pair (computable from trades.csv
   `mae_price_pct`). Cost: a percentile computation + one guard clause in the strategy
   wrapper.

3. **[P13] Volatility-managed sizing (Moreira–Muir).** Inverse-realized-variance sizing
   raises Sharpe/alphas across factor families including momentum, with the effect
   *strongest* in crisis states; implement rolling (no full-sample constant, per the
   look-ahead critique found during verification). Build: scale each short's stake by
   min(1, σ_ref²/σ_recent²) with σ_recent = 24h realized vol; gate: sleeve Sharpe
   improvement over unsized variant with CI excluding 0, direction-matched baseline.
   Cost: one feature (already have `atr_pct`) + weight formula in the strategy.

4. **[P14+P15] Gate on vol regime, not direction regime.** Vol regimes are persistent
   (93–94%), direction states "frequent alternations"; 3-regime MSGARCH beats 1-regime
   for VaR. Build: replace/complete any "trend direction gate" with a 2-state vol gate
   (e.g. 24h realized vol above its 80th percentile → halve size or stand down).
   Threshold: vol split at the 80th percentile of trailing 30d; pass/fail: fewer
   VaR(99%, 1h) breaches than ungated in the same window. Cost: one rolling stat,
   no model fitting needed; HMM fitting (CPU-heavy) is explicitly NOT required.

5. **[P23+P22] Deflated Sharpe + PBO as the acceptance gate, with declared trial
   count.** SR₀ grows with N (trials) and trial-SR variance; PBO > 0.05 → reject;
   PBO > 0.5 → coin flip. Build: every wave report states N (all sleeves/configs tried
   that wave, including discarded ones), and a sleeve ships only if DSR p ≥ 0.95 AND
   PBO ≤ 0.05 on the full trial matrix. This formalizes what YTBT already does
   informally (0/20 survive). Cost: reporting discipline + already-built
   research/validation tools.

6. **[P25+P26] SPA/Reality-Check vs the direction-matched random baseline.** White's
   null (best-of-search beats benchmark?) is the correct frame for "is this sleeve
   better than random shorting with the same exits?" — currently answered by PF
   eyeballing (1.08 vs 1.09–1.16). Build: stationary-bootstrap SPA p-value per sleeve
   vs its random twin; accept only p < 0.10. Cost: one script (bootstrap exists in
   research/validation).

7. **[P12f+P11a] Funding as a risk/vol input, not an entry signal.** Funding measures
   add up to +10 pp adjusted R² to *volatility* forecasts at weekly/monthly horizons;
   funding levels persist (AR(1) 0.883 hourly) but funding-carry P&L is eaten by
   adverse price (−14.6%/yr vs +11.7% income). Build: use `funding_rate` (and its
   absolute value) to widen stops / cut size when |funding| is in its clamped extreme
   region; never as a directional entry. Threshold: |funding| above 2x the interest
   floor (0.01%/8h) → risk-per-trade × 0.5. Data caveat: SOL/SUI funding only from
   2026-04-07 — apply the rule only where data exists. Cost: one condition in the
   sizing code.

8. **[P21] Measure ENB; treat the book as ≤1.5 bets.** Effective breadth via
   eigenvalue criterion; naive N overstates breadth ~2x in comparable markets. Build:
   compute ENB = exp(−Σ p_k ln p_k) on rolling 90d of the three coins' 1h returns
   (local feather files); rule: book risk budget scales with ENB, not with the count
   3 — i.e. per-coin cap = gross/(max(1.5, ENB)). Pass/fail: report ENB per wave;
   flag any window where 90d ENB < 1.2 (cascade regime). Cost: ~30 lines of numpy on
   data already on disk.

9. **[P5] Momentum-crash stress: the bear-market rebound is the kill state.** 14/15
   worst momentum months had negative lagged 2y market return AND contemporaneous
   market rises; bear-market momentum behaves like a written call. Build: after a long
   drawdown (our OOS state), reduce short size when the market's short-term rebound
   signal fires (e.g. any coin's 24h return > +8% while book is short → halve new
   entries for 24h). Threshold: +8%/24h (roughly the 99th percentile of up-moves in
   bear regimes — verify from data before shipping). Pass/fail: replay the worst
   up-weeks in the OOS window; drawdown must stay < 15%. Cost: one clause in the
   entry gate.

10. **[P28] Kronos: evaluate as an unproven signal under the same gauntlet, budget
    capped.** The paper's trading evidence is long-only cross-sectional equity
    ranking; it does not certify causal 1h perp direction forecasts. Build: cap the
    Kronos budget to (i) causality audit of the local inference pipeline (the
    VectorOmni_Kronos_v2 0-entries failure, reports/QA3.md, suggests integration bugs
    first), (ii) head-to-head vs a price-momentum-only feature and vs random with
    identical exits under SPA. Ship nothing on Kronos until it beats those baselines.
    Cost: inference-time CPU on the shared box — schedule under the flock/nice rule;
    low priority relative to items 1–9.

Near-misses (not ranked because verification is abstract-level only): conditional
funding-reversal asymmetry [P12g] (would matter if confirmed: extreme funding on down-
days continues −1.74%), slow-beats-fast Bitcoin TSMOM [P6a] (supports a multi-week gate),
BTC-alt decoupling post-ETF [P21b] (forces rolling ENB), Fan et al. crypto carry premia
[P12a].

## M. What could not be established

- Full text of Han–Kang–Ryu [P4]: the ACFR mirror 403'd; content verified at
  abstract + extensive section-snippet level via the search backend, including the
  136-coins-jump and liquidation findings. Numbers quoted are from those snippets.
- Full text of Inan [P11]: SSRN and Elsevier OA PDF blocked by Cloudflare to curl;
  abstract + published-journal abstract verified. Directional-accuracy magnitude not
  extracted.
- Full text of Wiley/Elsevier papers [P6a, P8, P8b, P29]: publisher pages blocked;
  abstracts verified. The Springer "slow TSMOM" and "tea time" landing pages were
  reached but returned cookie-stubs, not article text.
- SSRN 2026 working papers [P12a–P12g family]: Cloudflare 403 to direct fetch;
  abstracts were read via the search backend and are labeled accordingly. None of
  their numbers feed the ranked list except where explicitly marked.
- Meucci (2009) ENB paper: cited via the Polakow–Gebbie methodology and a secondary
  actuarial source; the original was not opened — treat the exact ENB formula's
  provenance as UNVERIFIED and prefer the eigenvalue-count method from P21, which was
  opened in full.
- The local Kronos batch claim (+168.8%): out of scope for a web-only worker; remains
  UNVERIFIED here and should be assigned to a wave with backtest rights.
- Whether 1h TSMOM exists *specifically in SOL/XRP/SUI*: no paper tests 1h momentum
  on these coins; the nearest evidence is BTC/ETH/XRP hourly (P7, P8) and SOL
  vol-response at 20-minute lags (P16b). This remains an open empirical question that
  only a local backtest (with the PBO/SPA gauntlet) can answer.

## N. Verification log

All fetches ran 2026-11-23 with `nice -n 10 curl -sL` from
`/home/roshan/.hermes/cache/scratch/w3lit/`; URL lists + HTTP codes copied to
`research/swarm/work/W3LIT/urls*.txt`. PDFs converted with `pdftotext` and key numbers
grepped from the extracted text (also in that scratch dir, `txt/`). First line of this
report: SIMULATION ONLY.
