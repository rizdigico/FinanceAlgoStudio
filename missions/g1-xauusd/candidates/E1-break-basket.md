# Candidate E1: break-continuation basket (confirmation look 1 of 8)

Specification: `basket.py` in this folder (four members, frozen weights). Verdict files:
`../verdicts/E1-break-basket.md` and `.json`.

## Why it was put forward

Families F1, F2 and F3 each found the same gross effect on discovery data: after a first close
beyond a visible extreme, gold tends to keep going for the rest of the session. No single
expression reached the nomination bar (best timing Sharpe 0.87). The basket takes one
expression from each line of work, chosen by one rule fixed before the basket was evaluated
(the best near-miss that was positive in all three discovery sub-periods with at least 150
trades), at equal risk. The members' daily returns are nearly uncorrelated (0.08 to 0.20).

## Discovery (2015-2021, in-sample)

Timing Sharpe 1.16 after costs; 1.42 / 0.59 / 1.35 by sub-period; positive in all seven
years; 1,329 trades; gross 1.73; 0.90 at 1.5 times costs and 0.60 at 2 times; average exposure
about zero; 0.22 without the best 1% of days. These numbers are inflated: each member was the
best of its family's search.

## Confirmation (2022-01 to 2024-06, unseen): REJECT

| | Result |
|---|---|
| Net Sharpe | 0.45 (timing 0.45; 526 trades over 644 days) |
| Standard error | 0.62 |
| Deflated Sharpe, 8 looks charged | 0.20 (needs 0.50) |
| Probability the true Sharpe is above zero | 0.76 |
| Break-even cost multiple | 2.0 |
| G1 integrity, G5 execution stress | pass |
| Outlier dependence | fails: not positive without the best 1% of days |

The effect kept its sign out of sample and survived doubled costs, but at about 40% of its
discovery size, and a Sharpe of 0.45 over two and a half years cannot be told apart from zero.
It is not an edge by the lab's standard. The lockbox was not opened.

## What it means for the programme

The break-continuation effect is probably real and small (a true Sharpe somewhere around 0.5
for the basket). To become tradable it has to be concentrated: fewer, better-selected events.
That is what the machine-learning family (F5) and the calendar and cross-asset family (F4)
are testing.
