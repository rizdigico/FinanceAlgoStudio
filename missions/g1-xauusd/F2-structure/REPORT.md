# F2: imbalance and market structure (XAUUSD)

Discovery data only (2015-01 to 2021-12), in-sample, at the lab's gold cost estimate (about
$0.38 an ounce round trip). Written by the orchestrating session from the researcher's
hand-back. Full per-configuration results: `results/ALL_RESULTS.md`, `results/TOP10.md`,
`results/gap_timeframe_table.json`, `results/h6_event_study.md`, `results/round3_detail.json`.

## Verdict

**Fair value gaps, order blocks, displacement and the "full model" show no tradable edge on
gold on any timeframe. Nothing nominated.** 365 configurations (323 strategies, 42 placebo
runs). Break-of-structure continuation with a higher-timeframe trend filter is the only
positive family (best timing Sharpe 0.78, below the 1.0 bar), and a plain channel breakout
with the same filter matches it gross: it is trend-following, not structure-specific.

## Fair value gaps by timeframe

Execution on 5m bars, gap size at least 0.3 ATR of the gap timeframe, 2R target.
Cells are gross / net / trades; placebo gaps have the same size, distance and time of day on
random days.

| Entry | 5m gap | 15m | 1h | 4h | 1d |
|---|---|---|---|---|---|
| Limit at edge | -7.8 / -22.2 / 17,506 | -4.1 / -8.3 / 5,891 | -1.3 / -2.7 / 1,680 | -1.1 / -1.3 / 471 | -0.2 / -0.2 / 114 |
| Placebo, same entry (gross) | -6.9 | -3.7 | -1.8 | -1.1 | not run |
| Market after first touch | 1.0 / -15.5 / 18,120 | 0.6 / -7.9 / 7,211 | 0.7 / -2.2 / 2,150 | -0.1 / -1.0 / 610 | 0.0 / -0.2 / 138 |
| Placebo, same entry (gross) | 1.1 | 0.3 | 0.3 | -0.2 | not run |
| Confirming close | 0.1 / -11.3 / 11,482 | 0.0 / -5.2 / 4,082 | 0.7 / -0.9 / 1,163 | -0.2 / -0.7 / 311 | 0.1 / -0.1 / 59 |
| Average stop | $0.66 | $1.29 | $2.64 | $4.89 | $12.72 |
| Cost as a share of one R | 58% | 29% | 14% | 8% | 3% |

**No timeframe has an edge.** Real gaps behave like placebo gaps in every cell. Larger
timeframes lose less only because the cost is a smaller share of the risk. The strongly
negative gross of limit entries comes from the engine's conservative fill rules acting on
tight stops, and the placebo reproduces it.

## The full model and its ablation

As practitioners describe it (4h bias, sweep of a prior-day or Asian extreme, displacement gap,
retest in a killzone, stop beyond the sweep): gross 0.20, net -1.31, 621 trades. In a 16-way
ablation with market entry after the touch, gross is flat across every combination (0.3 to
1.4; full model 0.87, no ingredient at all 1.37). Each ingredient only cuts the trade count,
which cuts cost drag. No ingredient carries a result because there is no result.

## Other hypotheses

- **Gap quality filters** (size, displacement, killzone, session, higher-timeframe bias,
  premium/discount, structure alignment, first touch, age, volatility rank): none gives a
  positive net. Best with at least 150 trades: -0.27.
- **Order blocks** (50 configurations): best net -0.60 with at least 150 trades.
- **Change-of-character reversals:** nothing (best net -0.04).
- **Displacement:** mild exhaustion after wide 5m bars (-0.33 bps over the next hour), about a
  tenth of the cost. Following or fading is net negative everywhere.

## The near miss (not nominated)

Break of structure on 15m (5-bar swings), entered at the next open when the 1h trend agrees,
stop beyond the last swing, 4R target, flat at 16:30 New York: timing 0.75, gross 1.41, 706
trades, break-even 2.1 times costs; sub-periods 0.56 / 0.39 / 1.34; long leg 0.22, short leg
0.88; 0.37 without the ten best days. Neighbouring swing sizes give 0.22 and 0.29. It beats a
random-time placebo (gross 1.4 against about 0.1) but is the best of about 100 structure
configurations.

## Threats to validity

One definition per concept; 2 to 5 placebo seeds per cell; no filtered or order-block
placebo; one flat cost model; no news filter; the Asian killzone, breaker blocks and partial
exits were not tested.

## Toolkit notes raised

Higher-timeframe gap retests cannot be tracked on a lower timeframe with the toolkit alone
(the researcher wrote a zone kernel in `setups.py` that could be promoted); `Evaluation`
carries no trade list; `lab.scan` takes no execution config.
