# RVS-1: the validation standard

This is the authoritative description of the standard as implemented in
`src/rizalgo/validation/`. Threshold values live in `configs/validation.yaml`; their measured
error rates are in `docs/CALIBRATION_REPORT.md`. Where this document and
`docs/BUILD_PLAN.md` differ, this document wins (the differences are listed at the end).

## What it is for

A backtest can mislead in eight ways. Each gate covers exactly one.

| Gate | Failure mode | Type |
|---|---|---|
| G0 Registration | Untracked search and after-the-fact stories | Bookkeeping |
| G1 Integrity | Look-ahead, leakage, engine or accounting errors | Hard |
| G2 Costed economics | Edge smaller than real costs; unrealistic fills | Hard |
| G3 Evidence strength | Luck, and selection among many trials | Graded |
| G4 Generalisation | Parameters fitted to one sample | Graded |
| G5 Stress | Regime dependence; fragile execution assumptions | Graded |
| G6 Lockbox | Slow overfitting to all of the above | Hard, single use |
| G7 Portfolio and prop fit | Good alone, useless or dangerous in the book or under firm rules | Economic |
| G8 Incubation | Live differs from backtest | Live proof |

Hard gates are pass/fail because statistics cannot see those failures. Graded gates move a
candidate up or down a grade (A, B, C). The main output is the **planning Sharpe**, the edge
estimate that sets portfolio weight and feeds PropSim.

## The gates as implemented

### G0 Registration
`riz mission new` writes `missions/<id>/CARD.md`. `lab.trial` and `lab.validate` refuse to run
without it. Every distinct configuration evaluated is appended to `registry/trials.jsonl` with
its parameters, instruments, data hash and code commit. Re-running an identical configuration
on identical data is not a new trial.

### G1 Integrity (hard)
1. **Causality test.** Signals are recomputed on the history truncated at 8 random points
   (first three instruments). Any signal that changes when later data is removed is look-ahead.
2. **Determinism.** Two identical runs must give identical returns.
3. **Surrogate-market placebo.** The strategy is re-run on copies of the market in which every
   bar's return keeps its size and gets a random sign. Volatility, intraday range and spread
   are preserved; directional predictability is gone. A mean Sharpe above the threshold on
   these markets means the profit is not coming from the market. The share of surrogate runs
   that beat the real result is reported as `timing_p` (diagnostic only).
4. **Tripwire.** A net Sharpe above the tripwire fails until a manual leak audit clears it
   (`Candidate.leak_audit_cleared`).

### G2 Costed economics (hard)
Fills are pessimistic (rules below) and costs come from `configs/costs.yaml`. The candidate
must be profitable at modelled costs and at the hard cost multiple (spread, commission,
slippage and financing all scaled). The break-even cost multiple and the result under
optimistic intrabar ordering are reported. Fewer trades than the minimum gives a Park.

Fill rules:
- Market orders fill at the next bar's open on the correct side of the book, plus slippage.
- Stops fill at the stop price minus slippage, or at the open if price gapped through.
- Limit orders and targets need price to trade through the level, not touch it.
- A stop and a target reachable in the same bar: the stop is taken.
- A position opened inside a bar can be stopped in that bar but cannot reach its target in it.

### G4 Generalisation (graded; computed before G3)
Runs only when a search space is declared. Every configuration in the grid is evaluated and
logged as a trial. Then:
- **PBO** by combinatorially symmetric cross-validation on the configurations' daily returns.
- **Out-of-sample Sharpe distribution** by combinatorial purged cross-validation: in each
  split the best configuration on the training days is scored on the test days.

PBO above the maximum, or a non-positive median out-of-sample Sharpe, rejects. PBO between the
"good" level and the maximum costs one grade.

Walk-forward is not used as an overfitting test (it was the weakest scheme in the one
controlled comparison available). It is a deployment rehearsal only.

### G3 Evidence strength (graded)
- Sharpe ratio with a standard error adjusted for skew, kurtosis and autocorrelation
  (López de Prado, Lipton and Zoonekynd 2025 form).
- **Deflated Sharpe ratio**: the probability that the true Sharpe exceeds what the best of N
  noise trials would show. N is the raw number of trials logged for the mission. The spread of
  Sharpe ratios across those trials supplies the variance, so correlated variants of one idea
  are not over-penalised: their spread is small. With fewer than five trials the sampling
  variance is used, reduced by the trials' average correlation.
- Grade A, B or C by deflated Sharpe. Below grade C the candidate is parked if its undeflated
  probability of a positive Sharpe is high (promising but unproven), otherwise rejected.
- **Outlier dependence.** If the Sharpe turns negative after removing the best 1% of days, the
  grade drops by one.

### G5 Stress (graded)
Each failure costs one grade:
- One calendar year supplying more than the maximum share of profit (needs at least the
  minimum number of years).
- Unprofitable with a one-bar execution delay, with doubled slippage, or with 10% of entries
  randomly missed (each counted separately).
- A sign flip when any tunable parameter is moved by ±10%.

Finer parameter-plateau and noise-injection thresholds are deliberately absent: there is no
evidence linking them to live performance.

### Planning Sharpe
```
planning Sharpe = max(0, out-of-sample Sharpe − selection bias) × (1 − implementation haircut)
```
- Out-of-sample Sharpe is the cross-validated median when a grid was searched, otherwise the
  development Sharpe.
- Selection bias is the expected best-of-N noise Sharpe. With a cross-validated grid only the
  number of separate searches is charged (the search inside the grid is already paid for);
  without one, every trial is.
- The implementation haircut is a prior, to be replaced by the lab's own measured
  backtest-to-live ratio as incubated strategies accumulate.

A candidate with nothing left after selection bias is parked.

### G6 Lockbox (hard, single use)
All data from `lockbox.start` onward is sealed in the loader. `--open-lockbox` logs an unlock
in `registry/lockbox_unlocks.jsonl`, evaluates the frozen configuration once, and stores the
result in `registry/lockbox_results.jsonl`. A second request for the same configuration
returns the stored result. The candidate passes if the lockbox Sharpe is positive and not
below the lower bound of the interval predicted from development results. Each look is also
logged as a trial, so repeated attempts on one idea raise its own bar.

### G7 Portfolio and prop fit
`rizalgo.portfolio.build.marginal` reports what the candidate adds to the book under observed
and stressed correlations. PropSim (`riz propsim`) simulates the candidate or portfolio through
a programme's rules at the planning Sharpe, half of it, and zero. **Deploy rule: every component
is Component or Core, and expected value is positive at half the planning Sharpe.**

PropSim often shows positive value even at zero edge, because an evaluation caps the loss at
the fee while profits are shared. That value comes from risk-taking, not skill; firms treat it
as gambling and can refuse to pay, and a real zero-skill account loses to costs. It is reported
but never counted: the report states the value attributable to the validated edge (planning
minus zero-edge).

### G8 Incubation
`rizalgo.live.reconcile` compares live or demo fills with a backtest replay of the same days:
trade match, realised versus modelled slippage, delay. This tests implementation, so a few
dozen trades suffice. `rizalgo.validation.monitor` provides the CUSUM and drawdown-envelope
monitors for running strategies. If live slippage exceeds the model, the cost model is raised
and G2 is re-run.

## Verdicts

| Verdict | Meaning |
|---|---|
| `REJECT` | Failed G1 or G2, no statistical evidence (G3), or overfit (G4) |
| `PARK` | Not disproved but not proved: too few trades, weak after downgrades, nothing left after selection bias, or failed the lockbox. Kept for later |
| `ELIGIBLE` | Passed development gates; lockbox not yet opened |
| `COMPONENT` | Grade B or C and passed the lockbox: portfolio-eligible at its planning Sharpe |
| `CORE` | Grade A and passed the lockbox |

## Changing the standard

`configs/validation.yaml` is frozen after calibration. A change needs: a version bump, a dated
entry below with the reason and the evidence, a re-run of `riz calibrate`, and it must not be
made in the same change as a strategy that benefits from it.

### Change log
- 1.0-provisional (2026-11-10): initial thresholds, before calibration.
- 1.0 (2026-11-10): frozen after mission M0. The provisional thresholds met every target, so
  the values are unchanged. First calibrated on four crypto perpetuals (4.5 years), then re-run
  the same day on EURUSD, XAUUSD, US500 and BTCUSDT (9.5 years): the same thresholds were
  chosen, so the version did not change. `docs/CALIBRATION_REPORT.md` holds the second run.

- 1.0.1 (2026-11-10): correction to the G1 surrogate-market placebo, thresholds unchanged.
  Random signs on log returns left a positive drift of about half the variance, so an
  always-long position earned a Sharpe above 1 on crypto surrogates and long-biased
  strategies could fail G1 for the wrong reason (found by mission m4). The surrogate price is
  now a martingale, and measured financing follows the surrogate price level. No strategy's
  verdict depended on it: every m2-m4 candidate passed G1 and was parked on other grounds.

- 1.1 (2026-11-10): added the **holdout path** (`lab.confirm`, `run_holdout_gauntlet`), for
  missions that search widely. Exploration is confined to a discovery period; a candidate is
  then judged on a confirmation window the search never saw. G1 uses all development data; G2,
  G3 and G5 use the confirmation window only; G4 does not apply; G3 is charged for the
  mission's declared budget of confirmation looks, not for the number of configurations
  explored. By default the edge is measured net of holding the asset at the strategy's own
  average exposure, so that only timing counts. Thresholds are unchanged. Calibrated with the
  rest of the standard (best-of-100 data-mined strategies taken through the path: 3.3%
  accepted at zero costs, 0% at real costs; planted edges accepted 13%, 38%, 67% and 82% of
  the time at true Sharpe 0.5, 1.0, 1.5 and 2.0). `docs/CALIBRATION_REPORT.md` has the run.
- 1.1.1 (2026-11-10): correction to the holdout path's timing measure, thresholds unchanged.
  The static position it nets out (holding the asset at the strategy's average exposure) now
  pays the same financing the strategy pays. Before, a long-biased strategy was charged
  financing that its benchmark was not (found by gold family F3). The measure also now removes
  the average static return and keeps the strategy's own volatility in the denominator;
  netting the daily path gave near-static strategies a residual with almost no variance and a
  meaningless Sharpe (found by the lab's own test). Made before any candidate was confirmed.
- Cost model, XAUUSD (2026-11-10): changed from 3 bps spread plus 0.35 bps commission a side
  to a dollar-based estimate ($0.25 spread, $0.035 an ounce a side commission, 3 cents
  slippage a fill; about $0.38 round trip), on the owner's instruction to use estimates.
  Made before any gold candidate existed. It is an estimate from published broker and prop
  figures, not a measurement; `configs/costs.yaml` records the basis.

## Differences from `docs/BUILD_PLAN.md` section 6

1. A negative trimmed Sharpe costs one grade instead of failing outright, and each G5 failure
   costs one grade. Evidence says outlier dependence and fragility predict decay, not that
   they prove absence of edge.
2. The year-concentration test needs at least five calendar years; with fewer, one year above
   half the profit is common even for a real edge.
3. The G1 placebo is the surrogate-market test above, which also covers fitted models.
4. The lockbox is one global date for all instruments, so portfolios share one holdout.
5. The G6 interval is one-sided: a lockbox result better than predicted is not a failure.
6. The selection benchmark uses the raw trial count with the cross-trial spread of Sharpe
   ratios, in place of an "effective number of trials" from clustering (which understated the
   benchmark for correlated grids in testing).

## Not implemented yet

- Continuous futures construction and roll handling (no futures data on disk yet).
- News-window filtering from a historical economic calendar.
- A label-shuffle placebo specific to fitted models (the surrogate test covers leakage; a
  label shuffle would additionally measure a model's capacity to fit noise).
- Automatic use of the lab's measured backtest-to-live haircut (no live record exists yet).
