# F4: news calendar and cross-asset conditioning (XAUUSD)

Discovery data only (2015-01 to 2021-12), in-sample, at the lab's gold cost estimate (about
$0.38 an ounce round trip, flat). Written by the orchestrating session from the researcher's
hand-back. Full per-configuration results: `results/ALL_RESULTS.md`, `results/TOP10.md`,
`results/q1_decomposition.json`, `results/q2_compliance.md`, `results/q7_descriptive.json`.

## Verdict

**Nothing nominated.** 283 configurations (231 distinct after two bug fixes superseded 52
rows). Conditioning on releases and on the dollar or equities does not turn the continuation
effect into a tradable rule. One new and different observation came close: gold has risen on
CPI and FOMC-decision days.

## Answers

**Where the continuation effect lives.** Mostly on days with no major release. Quiet days
carry 58% to 102% of the gross profit for five of the six reference rules, on about 60% of
the trades. Tier-1 release days (payrolls, CPI, Fed decisions) are the weakest day type in
five of six rules and negative in three. Releases fatten both tails of the result; they do
not line up with the profit.

**What prop-compliant news blackouts cost.** Around tier-1 releases, essentially nothing:
timing Sharpe changes by -0.08 to +0.08 for the intraday rules, and improves for the 1h rules
because tier-1 days were their weak days. Extending the blackout to tier-2 releases hurts the
rules that hold London-morning trades across 08:30 and 10:00 New York.

**Dollar confirmation.** Breaks that the dollar confirms (EURUSD moving with gold) continue
somewhat less, not more. Gold-specific breaks (EURUSD flat) are at or above average, but the
effect is about one standard deviation of a random split and no variant reaches 1.0. Equities
give no stable sign.

**Release-driven setups.** Following or fading the initial move after a release, pre-release
drift, and day-before or day-after rules: best timing Sharpe 0.04 to 0.56, on few trades.
Direction after a release is not predictable, as the atlas found.

**Gold against its dollar beta.** No tradable catch-up or give-back (best 0.28).

## The closest candidate (not nominated): long gold through CPI and FOMC days

Long from 19:00 New York the evening before the release day to 16:30 on the release day,
volatility-targeted, no stop, held through the release with no execution inside any blackout
window.

| | Result (discovery data) |
|---|---|
| Timing Sharpe after costs | 1.03 (gross 1.22; 0.82 at three times costs) |
| Sub-periods 2015-17 / 2018-19 / 2020-21 | 0.95 / 1.14 / 1.03; positive in every calendar year |
| Trades | 129 |
| Break-even cost multiple | 8.8 |
| Against the same window on random weekdays | 99.98th percentile |
| Placebos (payroll days, tier-2 days, every weekday) | all negative |
| Where the move sits | +15.6 bps before the release, +7.7 bps in the 15 minutes after, +2.6 bps to the close |

On CPI days the move is gold-specific (EURUSD flat); on FOMC days the dollar also weakens.
The mechanism, if real, is an announcement premium: compensation for holding gold through
scheduled inflation and policy risk.

Why it was not nominated: 129 trades against the 150 required; it was found after looking at
13 event types and about 14 other day cuts; CPI and FOMC individually are only 2.5 and 2.2
standard deviations; without its best 1% of days it is flat.

## Threats to validity

In-sample with 283 configurations; two bugs fixed after first use (affected rows superseded,
the headline fell from 1.15 to 1.03); tier-2 ISM dates are rule-generated; the flat cost model
flatters anything traded near a release; blackout windows on 15m and 1h bars are much longer
than the real two minutes.
