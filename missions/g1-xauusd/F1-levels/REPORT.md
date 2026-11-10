# F1: levels and liquidity (XAUUSD)

Discovery data only (2015-01 to 2021-12), in-sample, at the lab's gold cost estimate (about
$0.38 an ounce round trip). Written by the orchestrating session from the researcher's
hand-back. Full per-configuration results: `results/ALL_RUNS.md`, `results/SUMMARY.md`,
`results/robust.json`.

## Verdict

**Nothing nominated.** 372 configurations; the best timing Sharpe after costs is 0.87, below
the 1.0 bar and inside what the best of that many noise configurations would show (0.9 to 1.2).

## What exists gross

A first close beyond a visible extreme, held WITH the break to 16:30 New York, has a gross
Sharpe of about 0.5 to 1.1 per configuration (mean 0.48 over 139 configurations). This holds
for prior-day and prior-week extremes, morning opening ranges, swings, liquidity pools and
round numbers, and also for arbitrary placebo levels, so it is a property of range breaks in
general, not of particular levels. Costs take about one Sharpe point per trade a day, which is
the whole effect.

- **Continuation beats reversal on the same events.** Across 68 matched pairs, mean gross
  Sharpe is +0.51 WITH the break and -0.19 AGAINST it; WITH is better in 56 of 68.
- **Reversal at levels has no gross edge.** Sweeps, failed breaks, Judas swings and fades give
  gross -0.9 to +0.14 across 20 configurations, and -2 to -7 after costs.
- **Short holds (15-120 minutes) do not survive costs:** gross 0.42, timing -1.77 on average.

## What survives costs (weakly)

Only cells with few trades and large moves, timing Sharpe 0.5 to 0.9, break-even 2 to 5 times
modelled costs:

| Cell | Trades | Timing 1x | 2015-17 | 2018-19 | 2020-21 | Break-even |
|---|---|---|---|---|---|---|
| $20 first break, with prior-week direction, 15m | 219 | 0.87 | 1.54 | 0.35 | 0.27 | 3.9 |
| $50 first break, 3 ATR stop, 15m | 195 | 0.82 | -0.04 | 1.16 | 1.32 | 3.6 |
| London opening-range break, range >= 0.30 of yesterday's, 5m | 151 | 0.70 | 0.78 | 0.41 | 0.84 | 4.6 |
| $100 first break, 15m | 116 | 0.60 | 0.33 | 0.92 | 0.59 | 4.3 |
| Prior day + prior week break, 1h, 72-hour hold | 696 | 0.55 | 0.53 | 0.33 | 0.79 | 2.4 |

Why none qualifies: none reaches 1.0; removing the best 1% of days turns every intraday cell
negative; the $50 cells are flat in 2015-17; the leaders were chosen after several variants;
a $100 placebo offset by $37 matches the real $100 cell; the London opening-range filter works
only at exactly 08:00 London.

## Clearly absent

Reversal at levels in any session; equal highs/lows and swing extremes as magnets or walls;
confluence as an amplifier; a special role for the prior-day level over arbitrary nearby
levels; New York 08:30 and US cash-open range breaks; Asian range-size conditioning;
overnight-move, trend and volatility-regime filters on these events.

## Threats to validity

In-sample with 372 configurations; small samples (116 to 253 trades); fat-tail dependence;
mixed placebo evidence for round numbers; one flat cost model (real spreads are wider in Asia,
at the roll and around news); no news blackout applied.

## Toolkit notes raised

`rolling.shift` with a non-positive shift returns an unshifted copy; `rolling_mean` is
poisoned by a single NaN; `level_interactions().prior_touches` resets when the level value
changes; `opening_range(minutes=30)` on 1h bars gives no signals; `EventStrategy.flat_hour`
blocks entries until local midnight; the default ATR stop is in bar-timeframe ATR.
