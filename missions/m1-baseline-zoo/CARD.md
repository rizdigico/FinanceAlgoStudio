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
Dated notes: what was tried, what was learned, what was abandoned and why.

## Outcome
Verdicts are written to `verdicts/` by the gauntlet. Summarise here when the mission closes,
including what did NOT work.
