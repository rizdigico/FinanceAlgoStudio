# Mission m1-baseline-zoo: Baseline strategy zoo on EURUSD and XAUUSD

Created 2026-11-10. Status: open.

## Hypothesis
Textbook trend, breakout, mean-reversion and time-of-day rules, sized by volatility, earn a positive net return on EURUSD and XAUUSD after realistic costs.

## Mechanism
Why should this edge exist, and who is on the other side of the trade?

Trend and breakout: slow diffusion of macro information and hedging flows; the losers are liquidity providers fading moves. Mean reversion: short-term liquidity demand; the losers are impatient traders. Time of day: session liquidity patterns. These effects are widely known, so decay is expected and a failure here is informative, not surprising.

## Scope (fixed before the first run)
- Instruments: EURUSD, XAUUSD
- Bar size(s): 1 hour for trend, breakout, mean reversion and time of day; 5 minutes for the
  opening-range breakout
- Parameters that may be searched, and their ranges: each strategy's declared grid in
  `src/rizalgo/strategies/library.py` (6 to 9 configurations each), nothing else
- Primary metric: net Sharpe after costs
- Planned number of configurations: about 50 across six strategies

Purpose: first end-to-end run of the lab on real data. The strategies are benchmarks, and the
expected outcome for most of them is Reject or Park.

## Log
- 2026-11-10: Ran each strategy at its default parameters with its declared grid through
  RVS-1 on EURUSD and XAUUSD (1h; 5m for the opening-range breakout), development data
  2015-01 to 2024-06. Lockbox not opened. Costs as in `configs/costs.yaml`.

## Outcome
All six rejected at G2 (not profitable after costs). Net annual Sharpe at defaults:
atr_trend -0.30, trend_ema -0.43, donchian -0.72, orb -1.02, meanrev_z -1.16,
time_of_day -1.90. Nothing reached the statistical gates.

What this does and does not show: the default configurations of these textbook rules have no
net edge on these two instruments at these bar sizes. Only the defaults were submitted; the
other grid members were not evaluated because the gauntlet stops at the first hard failure.
Useful next steps, each a new mission: lower-turnover variants (daily bars), the wider
instrument set once its history lands, and filters that trade only when the expected move is
large relative to cost.

A PropSim run on `atr_trend-1h` is in `propsim/` as a pipeline check. It has no validated
edge, so it shows the zero-edge case only.
