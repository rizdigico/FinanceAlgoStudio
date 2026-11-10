# F5: machine learning (XAUUSD)

Discovery data only (2015-01 to 2021-12; walk-forward predictions 2017-2021), at the lab's gold
cost estimate (about $0.38 an ounce round trip). Written by the orchestrating session from the
researcher's hand-back. Full per-configuration results: `results/ALL_RUNS.md`,
`results/SUMMARY.md`, `results/null_percentiles*.csv`, `results/feature_*.csv`.

## Verdict

**Nothing nominated. Machine learning added nothing.** 112 model configurations.

- **Selecting which break events to take (meta-labelling):** all 30 learned selectors
  (gradient boosting, ridge, logit, a convolutional network, a recurrent network; several
  labels, feature sets and event pools) did no better than random selection at the same trade
  count, and mostly slightly worse. Walk-forward timing Sharpe -1.22 to -0.16 (median -0.75)
  against -0.19 on average for random selection. Out-of-sample rank correlation between score
  and outcome: -0.06 to +0.01; classifier AUC 0.48 to 0.50.
- **Direct prediction of the next 2 to 8 hours:** 23 configurations, best timing Sharpe -0.25,
  none above zero. The models were not simply long.
- **Sequence models:** six variants, best -0.16 (AUC 0.502).
- **Learned volatility timing:** a learned range forecast does not beat a plain volatility
  forecast ratio as a gate; two-stage models were worse.
- **Features:** no stable signal in a 58-feature screen. The largest correlations are
  artefacts of monthly clustering.

## The one cell above random selection (not ML, not nominated)

From a pool of 6,559 break-continuation events (first close beyond the previous day, week or
month extreme, the London opening range, or a $10/$20/$50/$100 round number, traded with the
break): keep the events whose forecast daily volatility (HAR model) relative to the 14-day ATR
is in the top quarter of the trailing 400 events, and flatten at 14:00 New York.

| | Result |
|---|---|
| Walk-forward 2017-2021 timing Sharpe | 0.94 (0.54 / 0.60 / 1.42 for 2017-18 / 2019 / 2020-21) |
| 2015-07 to 2016-12 | 0.97 |
| Trades | 342 in 2017-2021 |
| Break-even cost multiple | 3.9 |
| Against random selection at the same count | 99.7th percentile |
| Neighbouring settings (share kept 20-30%, flat 13:00-15:00) | 0.51 to 0.95 |

Why it was not nominated: just under the 1.0 bar; the short leg carries it (mean +0.117 R a
trade against +0.009 long); without its ten best days the Sharpe falls from 0.88 to 0.34; it
was picked from about 30 one-feature variants; family F3 reported the same kind of gate.

## Leakage checks

Signals and event features were rebuilt from data truncated at several points (gold, EURUSD
and US500 together) and matched the full-series values in every case; a deliberately leaky
control was caught; models trained on shuffled labels behaved like random selection; refits
are purged by label end; thresholds are trailing quantiles of earlier scores.

## Threats to validity

Seven years and about 1,000 clustered events a year: the effective sample is days, so the
verdict is "no evidence", not "proved absent". One cost model, no news blackout. Not done:
5-minute event models, learned exit rules, per-family models for the F1 cells.
