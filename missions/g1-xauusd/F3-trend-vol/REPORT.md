# F3: trend, momentum, volatility regimes and sessions (XAUUSD)

Discovery data only (2015-01 to 2021-12), in-sample, at the lab's gold cost estimate (about
$0.38 an ounce round trip). Written by the orchestrating session from the researcher's
hand-back. Full per-configuration results: `results/ALL_RESULTS.md`, `results/summary.txt`,
`results/robust_profile1.json`, `results/robust_profile2.json`,
`results/h6_sizing_common_window.json`.

## Verdict

**Nothing nominated.** 260 configurations. The best timing Sharpe after costs is 0.67 on 63
trades; the best two-sided result with at least 150 trades is 0.42. Across all 260, gross
Sharpe has mean 0.20 (gold's drift; most rules are net long) and standard deviation 0.36,
which is the noise level expected from seven years of data. The best of 260 noise-only
configurations would show about 1.0, above everything observed.

## Results by hypothesis (timing Sharpe at standard costs)

| Hypothesis | Result |
|---|---|
| Momentum, 1 hour to 25 weeks | -0.37 to +0.33 with no pattern; the positive spots have negative neighbours. Long legs earn the drift, so timing is about zero |
| Trend only in high or rising volatility, or with higher-timeframe agreement | Lower in all four base rules. Rejected |
| Compression to expansion | Does not help; after NR4/NR7 days the break fails more often than it continues |
| First break of the previous day's range, London morning | Gross 0.57 to 0.70 in 12 of 21 variants, both legs positive; about 0.4 after costs once a volatility condition cuts trades. Ranges from 2-3 days back give gross 0.46 to 0.52, so the level-specific part is about 0.15 |
| Session drifts (Asia long, New York short) | Negative after costs. The 19:00-21:00 New York long is the largest gross effect (1.15) and loses 1.51 after costs |
| Session-to-session momentum | Negative net in both signs, with one exception at 0.19 |
| Cost-and-range gating | Helps trend rules by 0.1 to 0.2; a volatility-forecast gate lifts the first-break rule from 0.06 to 0.42. An enabler, not an edge |
| Volatility-forecast sizing | The forecast is better (out-of-sample R-squared 0.63 against 0.50 to 0.57) but Sharpe differences between estimators are at most 0.1. Re-sizing at all during a hold is what matters |
| Pullback against breakout entries | Pullbacks -0.17 to -0.28, breakouts -0.05 to -0.09. Both absent |
| Reversal after 2-3 sigma hourly moves | The gross direction is continuation, not reversal, and costs consume it |
| Intraday-only versions | Worse by 0.3 to 0.6; flat over the weekend is neutral |

## Robustness of the leading rows

Only one is positive in all three sub-periods: previous-day first break in low volatility,
entries 03:00-05:00 New York (0.37 / 0.28 / 0.58, overall 0.41, 253 trades, break-even 2.6).
Every leading row loses its edge when its ten best days (of about 1,750) are removed.

## Threats to validity

260 correlated configurations (60 to 100 effectively independent); seven years; fat-tail
dependence; one flat cost model; no cross-asset or calendar conditioning, so the London-morning
continuation could be news-driven.

## Toolkit notes raised

The static benchmark in the timing measure did not pay long financing (fixed after this
report); `vol_target_units` gives zero size for the first 20 days; running-sum rolling features
are poisoned by a single NaN; holiday early closes execute at the 18:00 New York reopening.
