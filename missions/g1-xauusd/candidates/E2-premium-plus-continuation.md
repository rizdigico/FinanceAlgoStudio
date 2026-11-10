# Candidate E2: release-day premium plus high-volatility continuation (confirmation look 2 of 8)

Specification: `e2.py` in this folder (two members, frozen equal-risk weights). Verdict files:
`../verdicts/E2-premium-plus-continuation.md` and `.json`.

## Members

- **Release-day long** (family F4): long gold from 19:00 New York the evening before a CPI or
  FOMC-decision day to 16:30 on the day; no stop; nothing executed near the release.
  Discovery timing Sharpe 1.03 on 129 trades.
- **High-volatility break continuation** (family F5): first close beyond a prior day, week or
  month extreme, the London opening range or a round number, traded with the break, only when
  forecast volatility relative to the 14-day ATR is in the top quarter; flat by 14:00 New York.
  Discovery timing Sharpe 0.81 over 2015-2021 (0.94 over 2017-2021) on 342 trades.

Daily-return correlation between the two: 0.04. Each was its family's closest cell and fell
short alone; the pair was fixed before being evaluated together.

## Discovery (2015-2021, in-sample)

Timing Sharpe 1.27 after costs; 0.83 / 1.34 / 1.73 by sub-period; positive in all seven
years; 471 trades; 1.18 at 1.5 times costs, 1.03 at 2 times, 0.74 at 3 times; 0.45 without the
best 1% of days. Inflated by selection, as for E1.

## Confirmation (2022-01 to 2024-06, unseen): REJECT

| | Result |
|---|---|
| Net Sharpe | 0.63 (timing 0.55; 228 trades over 644 days) |
| Standard error | 0.64 |
| Deflated Sharpe, 8 looks charged | 0.27 (needs 0.50) |
| Probability the true Sharpe is above zero | 0.81 |
| Break-even cost multiple | 3.3 |
| G1 integrity, G5 execution stress | pass |
| Outlier dependence | fails: not positive without the best 1% of days |

Same shape as E1: the sign held out of sample and it survives three times the modelled costs,
at about 45% of its discovery size. Over two and a half years that cannot be told apart from
zero, so it is not an edge by the lab's standard. The lockbox was not opened.

## Reading the two looks together

Two different candidates, both positive on unseen data (0.45 and 0.63), both rejected for lack
of evidence, not for losing money. A window of two and a half years has a standard error of
about 0.63 on a Sharpe ratio; it can certify a Sharpe of 1.5 and cannot certify 0.5. More
unseen data is the only honest way to settle it: gold from 2003 to 2014 (never used by the
search) and, last, the lockbox.
