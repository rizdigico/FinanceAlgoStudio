# RizAlgoStudio: Build Plan and Report

Version 1.0, 10 November 2026. Status: **built the same day.** This document is the design
rationale and is kept as written. Where the build differs, these are authoritative:
`docs/VALIDATION_STANDARD.md` (the standard), `docs/CALIBRATION_REPORT.md` (its measured error
rates), `docs/data/QA_REPORT.md` and `data/README.md` (data sources, which changed: London
Strategic Edge for FX, metals and energy; HistData for index CFDs; Binance for crypto;
Dukascopy only for US30), `docs/propsim/FIRMS.md` (firm rules and verification status).

---

## 0. Summary

**What this is.** A plan for a CPU-only quant research lab whose product is validated, multi-strategy portfolios sized to pass prop-firm evaluations and collect payouts. It has four parts:

1. A workspace that rebuilds itself from this repo.
2. A backtest engine with pessimistic, per-instrument execution.
3. A fixed validation standard (RVS-1, section 6) that every strategy, model and portfolio must pass.
4. A prop-firm simulator (PropSim, section 7) that turns a validated edge into pass probability, time to pass, and payout value net of fees.

**The three design decisions that matter most.**

- **Validation outputs an edge estimate, not a yes/no.** Hard gates exist only for what statistics cannot detect (leakage, cost fantasy, holdout reuse). Everything else produces a shrunk "planning Sharpe". Weak-but-real edges are kept at small weight instead of being killed; lucky backtests shrink toward zero instead of being trusted.
- **The standard is calibrated, not asserted.** The first mission runs it on strategies whose truth we know (random entries, data-mined flukes, planted edges, planted leaks) and measures its false-positive rate and its power. Thresholds are tuned once on that synthetic set and then frozen.
- **The deploy decision is economic.** A portfolio is deployed when PropSim shows positive expected value even if the live edge is half the estimate.

**What I need from you** (details in section 12):

| # | Decision | My default |
|---|---|---|
| 1 | Approve a dedicated cloud environment (network allowlist + setup script) | Yes; you get an approval card when the build starts |
| 2 | Durable storage for data and models | Private Hugging Face dataset repo (free, 100 GB), token entered in a secure form |
| 3 | CME futures history | Start on Dukascopy CFD proxies; add Databento ($125 free credit) when you have a key |
| 4 | First prop programs to model | FTMO 2-Step, FundingPips 2-Step, Tradeify, Topstep 50K, HyroTrader |
| 5 | RVS-1 thresholds | Accept as provisional; frozen after the calibration mission |

**Three facts that change the picture you described.**

- **This is not a persistent server.** The container is rebuilt from the repo each session and reclaimed when idle. Code, configs, ledgers and results live in git; data and models live in external storage; a setup script rebuilds the toolchain.
- **Live bots cannot run here.** Execution needs an always-on machine (section 10). Today's build stops at paper-trading interfaces.
- **The network is locked down.** Every market-data host I tested is blocked, as are Hugging Face and the PyTorch CPU wheel index. The environment in decision 1 fixes this.

**Verification status of the research.** The three research threads could not open web pages (same network block), so prop-firm rules, prices and paper findings come from search-result extracts. I checked the barrier-probability formulas and the power arithmetic myself. Every firm rule is re-verified from the firm's own page during the build, and you should confirm any rule before paying for an evaluation.

---

## 1. Machine and constraints (measured)

| Item | Finding | Consequence |
|---|---|---|
| CPU | 4 cores, Xeon with AVX-512 and AMX | Numba kernels and CPU PyTorch run well; no GPU work |
| RAM | 15 GiB, no swap | Chunked data processing; one heavy job at a time |
| Disk | 31 GB free | Budget: 6 GB toolchain, 12 GB data cache, 4 GB models and results |
| OS / Python | Ubuntu 24.04; Python 3.11, 3.12, 3.13; `uv` 0.11 | Python 3.12 venv, locked with `uv.lock` |
| Toolchain | gcc 13, Rust 1.97, Node 22, Docker, git-lfs | Can compile native extensions if a mission needs one |
| Packages | Full candidate stack resolves: 353 pinned packages on 3.12 and 3.13 | Section 4 |
| Network | Package registries only; all data hosts return a proxy refusal | Needs the allowlist in section 11, phase 0 |
| PyTorch | PyPI wheel drags in 15 NVIDIA packages (several GB, useless here) | Install the CPU wheel from `download.pytorch.org` once allowed |
| Repo | Empty, branch `claude/youthful-carson-kuy2o6` | Clean start |

---

## 2. Where a retail algo trader's advantage is

The lab's choices follow from an honest list of where retail can and cannot compete.

**Not available to us:** latency, queue priority, colocation, paid alternative data, cheap leverage, market-making rebates.

**Available to us:**

- **Tiny size.** No market impact, so edges with capacity of a few million dollars (too small for a fund) are fully usable.
- **No mandate.** Any market, any timeframe, flat whenever we like, no benchmark and no career risk.
- **Prop-firm payoff asymmetry.** An evaluation is a capped-downside bet: the loss is the fee, the upside is a profit split on a larger account. With a real edge, sizing and program choice can be optimised mathematically (section 7). This is the lab's most concrete structural advantage, and firms' consistency rules, payout gates and automation bans are exactly the countermeasures to it.
- **Research throughput.** AI makes hypothesis generation nearly free. That is an advantage only if selection is honest, because mass generation inflates false discoveries just as fast. RVS-1 exists for this reason.

**Base rates to beat** (search extracts, not page-verified):

- Topstep's own 2025 figures: 16.8% of Combines passed, and 33.3% of funded traders received a payout.
- An industry dataset of 300,000 accounts across 10 firms: 14% passed and about 7% of all traders were ever paid, with an average payout near 4% of account size.

So the target metric is **expected payout per dollar of fees**, not pass rate.

**On building our own languages, engines and operating systems.** Our own engine, statistics, simulators and models: yes, that is this plan. A small declarative strategy language may be worth it later, because a declared strategy can be validated automatically. An operating system or general-purpose language would consume the lab's time without touching edge, so I would not start one.

---

## 3. Architecture

### 3.1 Flow

```
 idea ──> mission card ──> data ──> features/model ──> strategy ──> engine ──> RVS-1 ──> portfolio ──> PropSim ──> incubation ──> live
            (G0)          (QA)                                    (costs)   (G1-G6)     (G7)         (G7)        (G8)
                 every engine run is written to the trial ledger automatically
```

### 3.2 Repository layout

```
RizAlgoStudio/
├── pyproject.toml, uv.lock          locked toolchain
├── CLAUDE.md                        lab rules every AI session must follow
├── configs/
│   ├── instruments.yaml             tick size, tick value, sessions, margin, roll rules
│   ├── costs.yaml                   spread, commission, slippage, financing per instrument and venue
│   ├── validation.yaml              RVS-1 thresholds (versioned, frozen after calibration)
│   └── propfirms/*.yaml             one file per program: rules, fees, source URL, verified-on date
├── src/rizalgo/
│   ├── core/         types, clock, calendars, config loading
│   ├── data/         vendor adapters, QA, Parquet store, continuous futures, lockbox enforcement
│   ├── features/     causal feature library, labelling
│   ├── engine/       event-driven simulator (Numba kernel), fill models, cost application
│   ├── strategies/   strategy interface and baseline library
│   ├── models/       gradient boosting, PyTorch, forecasting wrappers; purged cross-validation
│   ├── validation/   RVS-1: statistics, trial ledger, gates, verdicts, report
│   ├── portfolio/    combination, allocation, risk
│   ├── propsim/      rule engine, Monte Carlo, sizing optimiser
│   ├── live/         broker interface, paper broker, reconciliation, monitors
│   └── cli.py        `riz data|backtest|validate|propsim|mission ...`
├── missions/         one folder per project: card, config, results, verdict
├── registry/         trial ledger, strategy cards, verdicts (committed, append-only)
├── data/             local cache (gitignored); `manifest.yaml` is committed
├── docs/             this plan, VALIDATION_STANDARD.md, research notes
├── tests/            unit, property and reference-value tests
└── .claude/          skills and a red-team reviewer agent
```

### 3.3 Engine

One custom engine, because none of the open-source engines model prop-firm rules, and adopting one means inheriting its fill assumptions. A 2026 preprint found five engines agreeing at zero cost but diverging by up to 3.7% on high-turnover strategies.

- **Event-driven kernel in Numba** over 1-minute bars or ticks, fast enough that no separate "vectorised" mode is needed.
- **Fill rules are pessimistic by default** (section 6, gate G2), with an optimistic mode run alongside to show the gap.
- **Per-instrument reality** from config: sessions, rollover, tick size, contract value, margin, financing, spread by time of day.
- **Account layer** tracks balance and equity tick by tick, so intraday trailing drawdowns are simulated on unrealised equity.
- **Cross-check.** NautilusTrader is installed as an optional second engine; a strategy headed for live is replayed in it and differences are explained before deployment. It is mid-migration to v2, so I pin 1.231 and keep it out of the critical path.

---

## 4. Software stack

Versions are what the resolver actually returned today for Python 3.12.

| Group | Packages | Role |
|---|---|---|
| Core | numpy 2.2.6, pandas 3.1.1, polars 2.1.0, pyarrow 26.0.1, duckdb 2.0.0, numba 0.61.2, scipy 1.18.1 | Data and compute |
| Statistics | statsmodels 0.15.0, arch 8.0.0, scikit-learn 1.9.1 | Bootstraps, SPA and model confidence set, econometrics |
| ML | lightgbm 4.7.0, xgboost 3.4.1, catboost 1.2.10, torch 2.15.0 (CPU), optuna 5.0.0, shap 0.54.1 | Default modelling stack |
| Forecasting | statsforecast 2.0.1, mlforecast 1.0.2, neuralforecast 3.3.0, sktime 1.3.0, chronos-forecasting 2.3.2 | Baselines and small foundation models |
| Regimes | hmmlearn 0.3.3, ruptures 1.1.10 | Regime and change-point detection |
| Portfolio | skfolio 1.12.8, cvxpy 1.9.3, riskfolio-lib 7.4.1 | Allocation, risk-constrained Kelly |
| RL | gymnasium 1.4.0, stable-baselines3 2.9.2 | Sizing and execution experiments |
| Engines (optional) | nautilus-trader 1.231.0, vectorbt 0.28.2, hftbacktest 2.4.4 | Cross-checks, order-book work |
| Data access | ccxt 4.5.92, databento 0.90.0, yfinance 1.7.0, exchange-calendars 4.13.2 | Vendors and calendars |
| Dev | pytest, hypothesis, ruff, mypy, typer, pydantic, rich | Quality and CLI |
| On demand | pymc, jax, darts, tsfresh, river, jupyterlab, mlflow | Installed when a mission needs them |

**Deliberate exclusions and own implementations.**

- `mlfinlab` is proprietary; not used.
- TabPFN's newer weights and TimesFM 3.0 are non-commercial; excluded by default. Apache/MIT models only (Chronos, Kronos, Toto small).
- Deflated Sharpe, probabilistic Sharpe, minimum track record length, PBO and combinatorial purged cross-validation are written in-house (a few hundred lines) and tested against the published reference values, because the maintained libraries do not cover them reliably.
- The trial ledger is our own (DuckDB + JSONL in git). MLflow would duplicate it.

**Modelling stance from the evidence.**

- Gradient boosting on engineered features is the default.
- Time-series foundation models have weak-to-negative independent evidence for return prediction and some promise for volatility. They enter as feature generators and must beat the baseline through RVS-1.
- RL has no credible evidence of beating supervised signals plus rule-based sizing for directional retail trading; it is defensible for sizing and execution, which is where PropSim's sizing problem lives.
- Everything novel we invent is welcome and goes through the same gates.

---

## 5. Data plan

### 5.1 Sources

| Asset class | Day-one source (free) | Granularity | Notes |
|---|---|---|---|
| FX, metals | Dukascopy | Tick, bid and ask | Real historical spreads feed the cost model. Throttled to about 2 threads, so deep history fills in over days |
| Index and commodity CFDs | Dukascopy | Tick, bid and ask | Price shape matches futures; volume and session structure do not |
| Crypto spot and perps | Binance Vision bulk files; Kraken for long spot history | 1m, trades, funding | Fast bulk download |
| Macro | FRED/ALFRED (free key) | Daily, with vintages | Point-in-time only |
| Positioning | CFTC Commitments of Traders | Weekly | Lagged to release time |
| Economic calendar | Free historical calendar files | Event timestamps | Needed for news-window rules; historical times are approximate |
| CME futures | Databento pay-as-you-go ($125 signup credit) | 1m, later tick | Needs your key. Alternative: FirstRate bundle, about $300 one-off, 1m from 2007 |
| US stocks | Alpaca (1m from 2016, free key); yfinance for daily only | 1m / daily | yfinance is rate-limited from datacentre addresses |

Day-one universe (about 35 instruments):

- **FX:** seven majors and three crosses.
- **Metals and energy:** gold, silver, WTI, Brent.
- **Index CFDs:** US500, USTEC, US30, DE40, UK100, JP225.
- **Crypto:** the 12 most liquid Binance perpetuals with funding history.

History starts at 2015 on day one and extends backward in the background.

### 5.2 Storage and integrity

- **Format.** Partitioned Parquet (zstd) queried through DuckDB and Polars. Raw vendor files are kept; derived bars are reproducible from them.
- **Manifest.** Every file has a hash in `data/manifest.yaml`, and every backtest records the data hash it ran on.
- **QA on ingest.** Gaps, duplicate and out-of-order timestamps, zero or negative prices, outlier ticks, known Dukascopy scale errors, timezone and daylight-saving alignment, session boundaries, and cross-vendor agreement where two sources exist.
- **Continuous futures.** Built in-house from individual contracts with explicit roll rules; back-adjusted series for signals, actual contracts for fills.
- **Lockbox.** The sealed holdout (gate G6) is enforced in the loader, not by convention.
- **Durability.** The cache syncs to the private Hugging Face repo; a new session pulls it instead of re-downloading from throttled vendors. Vendor data stays private (no redistribution).

---

## 6. RVS-1: the validation standard

### 6.1 Principles

1. **One gate per failure mode.** A backtest can mislead in eight ways; each gate targets exactly one. Nothing is tested twice, and no failure mode is left uncovered.
2. **Hard gates only where statistics are blind.** A planted look-ahead "oracle" with Sharpe 35 passed trial-count deflation in a 2026 study. Leakage, cost realism and holdout reuse are therefore blocked by construction and are pass/fail.
3. **Shrink, do not hurdle.** The evidence supports estimating a haircut better than it supports a fixed significance bar. Measured backtest-to-live haircuts range from about 12% to 75%, rising with search intensity and complexity. So the standard's main output is a shrunk **planning Sharpe**, which sets portfolio weight and feeds PropSim.
4. **Count every trial automatically.** In the Quantopian study, the number of backtests run predicted the size of the live shortfall, while backtest Sharpe itself explained under 2.5% of live performance. The engine writes every run to the ledger; nobody has to remember.
5. **Sample size is set by statistical power.** There is no fixed "100 trades" rule; the requirement depends on the per-trade edge (table in 6.5).
6. **Only tests with evidence can fail a strategy.** Parameter-plateau and noise-injection tests have no empirical validation against live results. They run as diagnostics and fail a candidate only on a clear cliff.

### 6.2 The gates

| Gate | Failure mode it covers | What runs | Type | Provisional criterion |
|---|---|---|---|---|
| **G0 Registration** | Untracked search, after-the-fact stories | Mission card (hypothesis, mechanism, who loses, universe, parameter space, primary metric). Every engine run auto-logged with config hash, data hash, code commit, return series | Bookkeeping | Card exists before the first run |
| **G1 Integrity** | Look-ahead, leakage, data and engine errors | Causality test (signal at time *t* unchanged when all later data is deleted); label-shuffle placebo for ML (must show no edge); determinism check; data QA clean; automatic leak audit if Sharpe > 4 or win rate looks implausible | **Hard** | All pass |
| **G2 Costed economics** | Edge smaller than real costs; fill fantasy | Pessimistic fills (below); full costs: spread, commission, slippage, financing | **Hard** | Net expectancy > 0, and still > 0 at 1.5x costs. Verdict must not flip between pessimistic and optimistic intrabar ordering; if it does, rerun on finer data |
| **G3 Evidence strength** | Luck and selection among many trials | Sharpe with standard error adjusted for skew, kurtosis and autocorrelation; effective number of trials from clustering the ledger; deflated Sharpe; minimum track record length; outlier trim (drop best 1% of trades) | Graded | Grade A: deflated Sharpe ≥ 0.95. B: ≥ 0.80. C: ≥ 0.50. Below 0.50, or negative after trim: fail |
| **G4 Generalisation** | Fitted to one sample | Only when anything was fitted or selected: combinatorial purged cross-validation with embargo, giving a distribution of out-of-sample Sharpe and the probability of backtest overfitting (PBO) | Graded | PBO ≤ 0.30 good; ≤ 0.50 marginal; above 0.50 fail. Median out-of-sample Sharpe > 0 |
| **G5 Stress** | Regime dependence; fragile execution assumptions | By year and volatility regime; execution stress (one-bar delay, 2x slippage, 10% missed trades, wider spreads at news and rollover); parameter neighbourhood and noise injection as diagnostics; cross-market transfer as information | Graded | No single year above 50% of total profit; still positive under each execution stress; no sign flip under a ±10% parameter change |
| **G6 Lockbox** | Slow overfitting to everything above | Sealed holdout, opened once per frozen config | **Hard**, single use | Net Sharpe > 0 and inside the 90% interval predicted from development out-of-sample results |
| **G7 Portfolio and prop fit** | Good alone, useless or dangerous in the book or under firm rules | Marginal contribution with stressed correlations; PropSim on the whole portfolio | Economic | Adding it improves the portfolio objective; PropSim expected value > 0 at half the planning Sharpe |
| **G8 Incubation** | Live differs from backtest | Paper or demo, then minimum size; live fills reconciled against a backtest replay of the same days; CUSUM and drawdown-envelope monitors | Live proof | At least 30 trades and 4 weeks; trade match ≥ 90%; realised slippage within the modelled figure |

**Fill rules for G2.**

- Market orders fill at the next bar's open (or next tick) plus slippage, never at the signal bar's close.
- Stops fill at the stop price minus slippage, or at the gap price if the market opens through them.
- Limit orders fill only when price trades through the level, not on a touch.
- When a stop and a target fall inside the same bar, the stop is assumed to fill first.

**What walk-forward is used for.** In the one controlled comparison available, walk-forward was the weakest scheme at preventing false discoveries, so it is not an overfitting test here. It runs once on the final configuration as a deployment rehearsal, producing the as-traded return series (with periodic refits) that feeds G7.

**The lockbox.**

- It holds the most recent 20% of each instrument's history (minimum 12 months), plus all data after mid-2026.
- The second part matters because any AI-proposed idea may carry knowledge of market history up to its training cutoff; data after that date is the only period no model in the loop has seen, and it grows every day.
- A failed lockbox test parks the candidate. Retrying the same idea counts as further trials against that period.

### 6.3 Planning Sharpe

```
planning Sharpe = (median out-of-sample Sharpe − expected best-of-N noise Sharpe) × (1 − implementation haircut)
```

- The middle term is the selection-bias correction, driven by the effective trial count.
- The implementation haircut starts at 30% as a prior.
- The lab then measures its own haircut: every incubated strategy adds a backtest-versus-live data point, and the prior is replaced by our record as it accumulates.

### 6.4 Verdicts

| Verdict | Condition | What happens |
|---|---|---|
| **Reject** | Fails G1 or G2, or fails G3 | Archived with the reason; the idea's trials stay in the ledger |
| **Park** | Passes hard gates but evidence is too thin (short history, few trades), or lockbox failed | Kept; revisited automatically when more data exists |
| **Component** | Grade B or C, passes G6 | Eligible for portfolios at reduced weight via its planning Sharpe |
| **Core** | Grade A, passes G6 | Full weight |

This is what stops the standard from killing useful candidates: a modest, uncorrelated edge becomes a small Component instead of a rejection, and the portfolio as a whole is what must be strong. Portfolio construction choices are themselves trials, so the assembled portfolio goes through G3 to G7 as well.

### 6.5 Sample size (my arithmetic, one-sided 5% test, 80% power, independent returns)

| True annual Sharpe | Years of history needed |
|---|---|
| 0.5 | about 25 |
| 1.0 | about 6.2 |
| 1.5 | about 2.7 |
| 2.0 | about 1.5 |

| Per-trade mean ÷ standard deviation | Trades needed |
|---|---|
| 0.10 | about 620 |
| 0.20 | about 155 |
| 0.30 | about 70 |

Fat tails and positive autocorrelation lengthen these. Two consequences:

- A few months of live profit proves nothing about edge. Incubation therefore tests implementation (a paired comparison that needs few trades), not edge.
- Higher-frequency strategies reach statistical confidence faster but are more cost-fragile; G2 and G3 pull in opposite directions on purpose.

### 6.6 Calibration mission (M0)

Before any real strategy is judged, the standard is run on cases where the truth is known:

| Test set | Truth | Target |
|---|---|---|
| 1,000 random-entry strategies on real data with real costs | No edge | ≥ 95% rejected or parked; none reach Core |
| Best of 500 random parameter sets, repeated 200 times | Data-mined fluke | ≥ 90% rejected or parked |
| Planted edges of Sharpe 0.5, 1.0, 1.5, 2.0 over 2, 5 and 10 years | Real edge | Sharpe ≥ 1.5 with ≥ 5 years reaches Component or better ≥ 70% of the time |
| Planted look-ahead leaks of several kinds | Leak | 100% caught by G1 |

If targets are missed, thresholds are adjusted once on this synthetic set and frozen as RVS-1.0 in `configs/validation.yaml`. Later changes are versioned with a written reason. The calibration report is committed, so the standard's error rates are known numbers.

### 6.7 Live monitoring

- **CUSUM on returns** against the planning Sharpe. In published work it detects a lost edge in roughly a quarter of the time a t-test needs.
- **Drawdown envelope** from a block bootstrap, which preserves losing streaks (shuffling individual trades understates drawdown). A breach of the 95% band halves size; a breach of the 99% band stops the strategy for review.
- **Retirement and re-validation.** A material change to logic, parameters or market is a new candidate.

---

## 7. PropSim: the prop-firm engine

### 7.1 What it models

A generic rule engine driven by one YAML file per program:

- **Targets and limits.** Profit target per phase; daily loss limit (balance-based or equity-based); maximum drawdown as static, intraday trailing, end-of-day trailing, or trailing until it locks.
- **Conduct rules.** Minimum days; consistency caps (best day as a share of profit); minimum hold time; news windows; weekend and overnight rules; contract and position limits; scaling plans.
- **Money.** Evaluation, activation and reset fees; payout timing, split, caps, buffers and winning-day requirements.

Each file carries the source URL and a verified-on date, and PropSim warns when a file is older than 30 days.

### 7.2 How it simulates

- Resamples the portfolio's as-traded returns with a stationary block bootstrap, at intraday resolution where a rule depends on unrealised equity.
- Runs three edge scenarios every time: planning Sharpe, half of it, and zero.
- Applies stressed correlations between components (section 8).
- Reports, per program:
  - probability of passing, and the distribution of days to pass;
  - probability of breach, by rule;
  - expected payouts over 6 and 12 months;
  - expected value per dollar of fees.

### 7.3 Sizing optimiser and the three pass profiles

For a static 10% target and 10% drawdown with no other rules, pass probability has a closed form that depends only on live Sharpe divided by account volatility (I verified the formula and these values):

| Live Sharpe | Account volatility 10% | 20% | 40% |
|---|---|---|---|
| 0 | 50% | 50% | 50% |
| 0.5 | 73% | 62% | 56% |
| 1.0 | 88% | 73% | 62% |
| 1.5 | 95% | 82% | 68% |
| 2.0 | 98% | 88% | 73% |

With a trailing drawdown instead of a static one, the zero-edge figure falls from 50% to 37%. Time to target scales roughly with target ÷ (Sharpe × volatility): at Sharpe 1.0, about 12, 6 and 3 months across the three columns.

What this shows:

- **With no edge, sizing cannot help.** Pass probability is fixed, and fees plus payout gates make the expected value negative. Aggressive "all-in" passing is a losing game, and consistency rules exist to block it.
- **With an edge, smaller size raises pass probability and larger size raises speed.** That trade-off defines the three profiles, which PropSim optimises under the real rules (daily limits, consistency caps, monthly fees) instead of this idealised formula:

| Profile | Objective | Typical shape |
|---|---|---|
| Fast pass | Maximise probability of passing within N days | Higher risk in evaluation where the downside is the fee; daily stop to respect consistency caps |
| Consistent | Maximise expected payout per month net of fees | Moderate risk; size falls near the drawdown barrier and near the target |
| Safe / funded | Minimise breach probability subject to meeting payout gates | Low risk; built around buffers and winning-day rules |

Sizing is state-dependent (distance to target, distance to drawdown, days used). This is where RL or dynamic programming is legitimately useful, and a natural early research mission.

### 7.4 Which firms are usable with automation (search extracts; re-verify)

| Firm | Market | Automation | Practical route | Main constraints |
|---|---|---|---|---|
| FTMO | FX/CFD | EAs allowed | MT5 or cTrader | 2,000 server requests/day; per-strategy allocation cap; news and weekend limits on standard accounts |
| FundingPips | FX/CFD | Own EA with proof of source ownership | MT5, cTrader | Consistency rule on on-demand payouts |
| The5ers (CFD programs) | FX/CFD | Own-source EAs | MT5 | News window on High Stakes |
| Tradeify | Futures | Personal bots allowed; same bot may not run at other firms | Tradovate or Rithmic (API access on prop accounts unconfirmed) | Half of profit must come from trades held over 10 seconds; consistency 35–40% on some plans |
| Topstep | Futures | Bots via first-party API | ProjectX API, $29/month | Orders may not be routed from a VPS or server, so it must run on your own device; best day under 55% in evaluation |
| HyroTrader | Crypto | Bots and API allowed, own strategy | Bybit or BloFin demo API | Single day capped at 40% of target |
| FundedNext Futures, Lucid | Futures | Bots reported allowed | Same API uncertainty as Tradeify | Micro-scalping tests |

**Not usable for bots:** Apex, Take Profit Trader, Alpha Futures, Kraken Prop/Breakout, The5ers futures, FundedNext CFD on accounts of $50K and above.

**Rules that most often kill automated strategies**, all encoded as checks:

- minimum hold times;
- single-day consistency caps (20–55%), which penalise fat-tailed profit;
- intraday trailing drawdown on unrealised equity;
- news windows;
- server-request caps;
- identical-strategy allocation caps;
- cross-account hedging bans.

**Counterparty risk.** Several firms closed in 2025–26 (Seacrest/MyFundedFX, FundingTicks, others). The plan assumes diversification across firms and early withdrawal; PropSim can apply a firm-failure probability to expected value.

---

## 8. Portfolio construction

- **Unit of deployment is the portfolio.** Components mix styles (trend, mean reversion, breakout, carry, seasonality, ML overlays), markets and holding periods.
- **Default allocation is equal risk with volatility targeting.** Out-of-sample evidence favours simple weighting: sample mean-variance needs thousands of months of data to beat equal weight, and a 2025 study found equal weight beat hierarchical risk parity on risk-adjusted return. Any optimiser must beat equal risk in purged cross-validation before it is used.
- **Weights scale with planning Sharpe**, so weaker evidence means smaller weight.
- **Stressed correlations.** Correlations rise in the left tail, including between market-neutral styles. Drawdown simulations therefore run on both observed correlations and a stressed matrix (pairwise correlation floored at 0.5 during losing regimes).
- **Cluster caps.** Strategies are clustered by return correlation, and risk is capped per cluster so twenty variants of one idea count as one bet.
- **Objective is firm-specific.** The same components are re-weighted per program: a book for a static 10% drawdown differs from one for an intraday trailing drawdown with a 40% consistency cap.

---

## 9. How the lab operates

### 9.1 Missions

Every project is a mission folder with a card, a config, results and a verdict. Two tracks:

- **Lab track.** Free exploration: new mathematics, new models, odd ideas. No gates, but every run is still counted.
- **Promotion track.** Anything proposed for a portfolio goes through RVS-1 with a frozen config.

Proposed opening sequence:

| Mission | Purpose |
|---|---|
| M0 | Calibrate RVS-1 (section 6.6) |
| M1 | Baseline zoo through the gates: time-series trend, opening-range breakout, short-term mean reversion, carry, time-of-day and day-of-week effects, crypto funding and basis, cross-sectional momentum. These become benchmarks and first portfolio components |
| M2 | PropSim sizing policies per program: fast, consistent and safe profiles on the M1 portfolio |
| M3 | ML overlays: meta-labelling and trade filtering on M1 signals; volatility forecasting for sizing |
| M4 | Regime detection as an allocation switch |
| M5 | Original research track: our own models and theories, judged by the same standard |

### 9.2 AI research controls

The 2025–26 literature on AI-driven alpha research is consistently negative when selection is not controlled: agents lose their edge after the model's knowledge cutoff, and in one audit only 1 of 13 alpha-mining systems applied any multiple-testing correction. Controls built in:

- Automatic trial ledger; deflation indexed to it.
- Post-cutoff data sealed in the lockbox.
- Leakage blocked structurally (causality test), not by review.
- A red-team reviewer agent whose only job is to break a candidate before the lockbox is opened.
- Reports state failures as plainly as successes; a mission that finds no edge is a valid result.

### 9.3 Workspace for AI sessions

- `CLAUDE.md`: the lab's rules (never read the lockbox without an unlock, never bypass the ledger, never change thresholds without a version bump).
- Skills: `new-mission`, `run-gauntlet`, `propsim`, `data-sync`, `red-team`.
- The registry and mission folders serve as long-term memory across sessions.

---

## 10. Live path

| Stage | Where it runs | In today's build? |
|---|---|---|
| Broker interface, paper broker, reconciliation, monitors | This repo | Yes |
| Demo and paper incubation | Always-on host | No; needs the host |
| MT5 firms (FTMO, FundingPips, The5ers) | Windows VPS running MT5 with our own bridge (the official Python package is Windows-only; Wine bridges on Linux are fragile) | No |
| cTrader, TradeLocker, crypto exchange APIs | Linux VPS | No |
| Topstep | Your own computer (their rules bar server-routed orders) | No |

All strategy code is our own source, which satisfies the "prove you own the EA" rules at The5ers and FundingPips. The same portfolio must not be mirrored across firms that forbid it (Tradeify) or allowed to exceed per-strategy allocation caps (FTMO).

---

## 11. Build sequence

Each phase ends with an acceptance check; I do not move on with a failing check, and I report any check I could not run.

| Phase | Work | Acceptance check |
|---|---|---|
| 0 | Dedicated cloud environment: allowlist, setup script, `uv` project, CPU PyTorch | Fresh `uv sync` succeeds; data hosts reachable; `torch` imports with no NVIDIA packages |
| 1 | Core, configs, data adapters (Dukascopy, Binance Vision, Kraken, FRED, COT), QA, Parquet store, lockbox loader | Day-one universe downloaded for 2015 onward (deeper history continues in background); QA report clean; lockbox read without unlock raises an error |
| 2 | Engine, fill models, cost models, account layer, metrics | Hand-computed trade examples match to the cent; determinism test; property tests on fills |
| 3 | RVS-1: statistics, ledger, gates G0–G6, verdict report | Statistics reproduce published reference values; planted leak is caught |
| 4 | PropSim: rule engine, firm files, Monte Carlo, sizing optimiser | Simple cases match the closed-form barrier probabilities within simulation error; each rule has a unit test |
| 5 | Portfolio layer and G7 | Equal-risk baseline; stressed-correlation run |
| 6 | Mission M0 calibration; thresholds frozen | Targets in section 6.6 met, or the shortfall reported with the tuned values |
| 7 | Workspace: `CLAUDE.md`, skills, red-team agent, docs, CLI | A new session can run `riz mission new` to a verdict using only the docs |
| 8 | Mission M1 kicks off | First real verdicts |

**Environment proposal for phase 0** (you approve it on a card):

- A personal environment named `rizalgostudio`.
- Exact hosts allowed:
  - PyTorch CPU wheels: `download.pytorch.org`
  - Storage and models: `huggingface.co` plus its file-transfer hosts
  - FX/CFD ticks: `datafeed.dukascopy.com`
  - Crypto: `data.binance.vision`, `api.binance.com`, `public.bybit.com`, `api.kraken.com`
  - Macro and positioning: `api.stlouisfed.org`, `fred.stlouisfed.org`, `www.cftc.gov`, `publicreporting.cftc.gov`
  - Futures and stocks: `hist.databento.com`, `data.alpaca.markets`, `query1.finance.yahoo.com`, `query2.finance.yahoo.com`
- A setup script that runs `uv sync` and pulls the data cache.

The alternative is unrestricted network access, which is simpler but removes a safety boundary; I recommend the allowlist.

**Scope of "one shot".** Phases 0 to 7 are one continuous build. Two things are bounded by the outside world, not by build effort: Dukascopy throttling (deep tick history arrives over days) and anything needing an account you have not created yet (Databento, Hugging Face, brokers).

---

## 12. Decisions needed

1. **Environment.** Approve the card in phase 0 (allowlist above), or tell me you prefer unrestricted access.
2. **Storage.** Create a free Hugging Face account and a write token; I will request it through the secure credential form (never paste it in chat). Without it, each new session re-downloads data from throttled sources.
3. **Futures data.**
   - (a) CFD proxies only for now (default);
   - (b) sign up for Databento and use the $125 credit;
   - (c) buy the FirstRate bundle for about $300.

   Real CME data is required before any futures-prop strategy can pass G2.
4. **Firms.** Confirm or change the first six programs to encode (FTMO 2-Step, FundingPips 2-Step, The5ers High Stakes, Tradeify, Topstep 50K, HyroTrader 2-Step). Tell me which firms you already hold accounts with.
5. **Thresholds.** Accept section 6.2 as provisional, to be frozen by M0.
6. **Later, not blocking:** the always-on execution host (Windows VPS for MT5; your own computer for Topstep).

---

## 13. Risks and limits

- **No plan guarantees an edge.** Most candidates will fail; the lab's value is finding that out cheaply and sizing the survivors correctly.
- **Research was not page-verified** (section 0). Firm rules also change monthly; several extracts conflicted (Topstep payout caps, MyFundedFutures account limits).
- **Costs are the weakest evidence area.** I found no independent measurement of retail slippage on micro futures or prop-firm CFD feeds. The cost model starts conservative and is corrected from our own fills during incubation.
- **Prop-firm fills are simulated** on many accounts, and firms can deny payouts under broad "exploiting the simulation" clauses. Strategies that depend on fills a real market would not give are excluded by the hold-time and limit-fill rules in G2.
- **Statistical power is limited** (section 6.5). A one-year lockbox cannot prove a Sharpe-1 edge; it can only fail to contradict it. That is why the deploy rule tests the half-edge case.
- **Licences.** Dukascopy and Databento data may not be redistributed, so storage stays private. Some model weights are non-commercial and are excluded.

---

## Appendix A: Evidence sources

Collected from search extracts on 10 November 2026; not opened in full.

**Backtest-to-live evidence**

- Wiecki et al., Quantopian study of 888 algorithms: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2745220
- Suhonen, Lennkh and Perez, 215 bank strategies, median Sharpe 1.20 backtest vs 0.31 live: https://alphaarchitect.com/looking-at-alternatives-avoid-complexity-and-magical-backtests/
- Falck, Rej and Thesmar, about 50% out-of-sample decay: https://arxiv.org/pdf/2105.01380
- Chen, shrinkage is identified but hurdles are not: https://arxiv.org/pdf/2204.10275

**Validation methods**

- Arian, Norouzi and Seco, cross-validation scheme comparison: https://www.sciencedirect.com/science/article/abs/pii/S0950705124011110
- López de Prado, Lipton and Zoonekynd, Sharpe ratio inference with replication code: https://github.com/zoonek/2025-sharpe-ratio
- Witzany, critique of CSCV and a Bayesian alternative: https://www.mdpi.com/2227-9091/9/1/18
- Engine divergence study: https://arxiv.org/abs/2603.20319
- Search-aware evaluation and the planted-oracle result: https://arxiv.org/pdf/2608.27734

**Monitoring and sizing**

- Philips, Yashchin and Stein, CUSUM for manager monitoring: https://www.northinfo.com/Documents/144.pdf
- Rej, Seager and Bouchaud, drawdown and Sharpe: https://arxiv.org/abs/1707.01457
- Busseti, Ryu and Boyd, risk-constrained Kelly: https://web.stanford.edu/~boyd/papers/kelly.html
- Hadjiliadis and Vecer, drawdown before rally: https://ideas.repec.org/a/taf/quantf/v6y2006i5p403-409.html

**Portfolio**

- DeMiguel, Garlappi and Uppal, 1/N: https://econpapers.repec.org/RePEc:oup:rfinst:v:22:y:2009:i:5:p:1915-1953
- Page and Panariello, when diversification fails: https://www.troweprice.com/content/dam/ide/articles/pdfs/2018/q4/when-diversification-fails.pdf

**AI-driven research**

- Post-cutoff decay of LLM trading agents: https://arxiv.org/abs/2510.07920
- FINSABER: https://arxiv.org/abs/2505.07078

**Prop firms (rules and statistics)**

- Topstep parameters and programme statistics: https://help.topstep.com/en/articles/8284197-trading-combine-parameters , https://www.topstep.com/our-program
- Topstep API policy: https://help.topstep.com/en/articles/11187768-topstepx-api-access
- FTMO objectives and forbidden practices: https://ftmo.com/en/trading-objectives/ , https://ftmo.com/en/forbidden-trading-practices/
- FundingPips conduct rules: https://help.fundingpips.com/hc/en-us/articles/34505029138449-Trading-Conduct-and-Security-Standards
- Tradeify guidelines: https://help.tradeify.co/en/articles/10468318-guidelines-for-traders
- Apex automation ban: https://support.apextraderfunding.com/hc/en-us/articles/31519788944411-Performance-Account-PA-and-Compliance
- Industry payout dataset: https://financemagnates.com/forex/analysis/exclusive-only-7-of-300000-prop-trading-accounts-achieved-payouts

**Data and tooling**

- Databento credits and pricing: https://databento.com/docs/faqs/usage-pricing-and-data-credits
- FirstRate futures bundle: https://firstratedata.com/b/29/futures-most-active
- Hugging Face storage limits: https://huggingface.co/docs/hub/storage-limits
- Foundation models on financial returns: https://arxiv.org/pdf/2606.27100 , https://arxiv.org/abs/2507.07296v1
