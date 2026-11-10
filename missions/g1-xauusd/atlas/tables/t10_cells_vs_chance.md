**Multiple testing at a glance: how many cells beat |t|>2 and |t|>3 versus the count expected if every cell were pure noise**

'Expected by chance' assumes independent standard-normal t; cells within a table are correlated (overlapping horizons, shared samples), so the true spread of the counts is wider than independent cells imply and a few extra exceedances are unremarkable. Cells whose t is huge by construction (volatility profiles, lag-0 correlations) are excluded or listed separately.

| table | cells | n_cells | \|t\|>2 | expected_by_chance_(2) | \|t\|>3 | expected_by_chance_(3) | max\|t\| | where_max |
|---|---|---|---|---|---|---|---|---|
| 1 mean 1h return by NY hour | full sample | 23 | 1 | 1.05 | 1 | 0.062 | 3.02 | 19 [t] |
| 1 mean 1h return by NY hour | sub-periods | 69 | 5 | 3.14 | 0 | 0.186 | 2.81 | 2 [t_2015-17] |
| 1 mean 1h return by London hour | full sample | 24 | 2 | 1.09 | 0 | 0.065 | 2.22 | 7 [t] |
| 1 mean 1h return by London hour | sub-periods | 72 | 9 | 3.28 | 1 | 0.194 | 3.14 | 7 [t_2015-17] |
| 1 relative range by NY hour (vs 1.0) | full sample | 23 | 18 | 1.05 | 17 | 0.062 | 42.9 | 23 [t_range] |
| 1 session returns | full sample | 5 | 1 | 0.228 | 0 | 0.013 | 2.98 | roll [t] |
| 1 session returns | sub-periods | 15 | 2 | 0.683 | 1 | 0.040 | 3.44 | roll [t_2015-17] |
| 1 weekday returns | full sample | 5 | 0 | 0.228 | 0 | 0.013 | 1.65 | 4 [t] |
| 1 weekday returns | sub-periods | 15 | 0 | 0.683 | 0 | 0.040 | 1.75 | 4 [t_2015-17] |
| 1 day-of-month returns | full sample | 31 | 1 | 1.41 | 0 | 0.084 | 2.41 | 30 [t] |
| 1 day-of-month returns | sub-periods | 93 | 6 | 4.23 | 2 | 0.251 | 3.77 | 24 [t_2018-19] |
| 1 month-of-year returns (7 obs per cell, t has ~6 df) | full sample | 12 | 4 | 0.546 | 1 | 0.032 | 4.31 | 9 [t] |
| 2 autocorrelations | full sample | 30 | 6 | 1.37 | 3 | 0.081 | 8.13 | 1m/1 [t] |
| 2 autocorrelations | sub-periods | 90 | 16 | 4.10 | 8 | 0.243 | 9.14 | 1m/1 [t_2018-19] |
| 2 variance ratios (z*) | full sample | 15 | 7 | 0.683 | 6 | 0.040 | 10.5 | 1m/5 [z] |
| 2 variance ratios (z*) | sub-periods | 45 | 17 | 2.05 | 15 | 0.121 | 7.81 | 1m/5 [z_2018-19] |
| 2 lag-1 ACF 15m by session x regime | full sample | 15 | 5 | 0.683 | 0 | 0.040 | 2.80 | nypm/mid [t] |
| 2 lag-1 ACF 15m by session x regime | sub-periods | 45 | 6 | 2.05 | 1 | 0.121 | 3.25 | roll/low [t_2018-19] |
| 2 lag-1 ACF by session at 1m/5m/1h | full sample | 14 | 8 | 0.637 | 7 | 0.038 | 6.64 | 1m/nypm [t] |
| 2 lag-1 ACF by session at 1m/5m/1h | sub-periods | 42 | 20 | 1.91 | 10 | 0.113 | 6.65 | 1m/london [t_2018-19] |
| 2 session-to-session predictability | full sample | 10 | 0 | 0.455 | 0 | 0.027 | 1.95 | day_prev/asia [t] |
| 2 session-to-session predictability | sub-periods | 30 | 1 | 1.37 | 0 | 0.081 | 2.05 | day_prev/london [t_2020-21] |
| 2 daily ACF lags 1-20 | full sample | 7 | 0 | 0.319 | 0 | 0.019 | 1.59 | 5 [t] |
| 2 daily ACF lags 1-20 | sub-periods | 21 | 1 | 0.956 | 0 | 0.057 | 2.17 | 5 [t_2020-21] |
| 4 level first-touch forward returns vs baseline | full sample | 80 | 6 | 3.64 | 0 | 0.216 | 2.91 | R50/break/15m [t_diff] |
| 4 level first-touch forward returns vs baseline | sub-periods | 240 | 15 | 10.9 | 2 | 0.648 | 3.30 | R50/break/15m [t_2020-21] |
| 4 sweep rate vs baseline | full sample | 10 | 7 | 0.455 | 4 | 0.027 | 5.11 | PDH [t] |
| 4 sweep rate vs baseline | sub-periods | 30 | 9 | 1.37 | 6 | 0.081 | 4.56 | PDH [t_2015-17] |
| 4 touch probability vs distance-matched placebo | full sample | 7 | 0 | 0.319 | 0 | 0.019 | 1.88 | PDH [t] |
| 4 touch probability vs distance-matched placebo | sub-periods | 21 | 1 | 0.956 | 0 | 0.057 | 2.61 | ASL [t_2015-17] |
| 5 FVG entry/fill vs displacement-matched baseline | full sample | 8 | 6 | 0.364 | 6 | 0.022 | 18.5 | 5m [fill t vs B2] |
| 5 FVG entry/fill vs displacement-matched baseline | sub-periods | 24 | 18 | 1.09 | 17 | 0.065 | 13.1 | 5m [t_fill_vs_B2_2020-21] |
| 5 FVG forward returns vs displacement-matched baseline | full sample | 24 | 6 | 1.09 | 4 | 0.065 | 4.15 | formation/5m/4 [t_vs_B2] |
| 5 FVG forward returns vs displacement-matched baseline | sub-periods | 72 | 9 | 3.28 | 3 | 0.194 | 3.16 | formation/5m/4 [t_2015-17] |
| 6 large hourly moves vs ordinary moves (main variant) | full sample | 18 | 0 | 0.819 | 0 | 0.049 | 1.53 | 3/down (z<-k)/next ~1 day [t_diff] |
| 6 large hourly moves vs ordinary moves (main variant) | sub-periods | 54 | 2 | 2.46 | 0 | 0.146 | 2.33 | 3/up (z>k)/next 1h [t_2015-17] |
| 6 release reactions vs ordinary 5m windows | full sample | 24 | 2 | 1.09 | 0 | 0.065 | 2.46 | 08:30 NY/top 20% by \|move\|/25m [t_diff] |
| 6 release reactions vs ordinary 5m windows | sub-periods | 72 | 6 | 3.28 | 0 | 0.194 | 2.79 | 08:30 NY/top 20% by \|move\|/25m [t_2020-21] |
| 6 London fix windows (mean return t) | full sample | 8 | 0 | 0.364 | 0 | 0.022 | 1.66 | 10:30 London (AM fix)/fix 5 minutes [t_all] |
| 6 London fix windows (mean return t) | sub-periods | 24 | 2 | 1.09 | 1 | 0.065 | 3.29 | 10:30 London (AM fix)/fix 5 minutes [t_2020-21] |
| 7 cross-correlations at non-zero lags | full sample | 44 | 1 | 2.00 | 0 | 0.119 | 2.04 | gold vs EURUSD/1h/-3 [t] |
| 7 cross-correlations at non-zero lags | sub-periods | 132 | 6 | 6.01 | 0 | 0.356 | 2.97 | gold vs US500/1d/-1 [t_2018-19] |
| 8 day-type predictor bins (z for trend) | full sample | 84 | 9 | 3.82 | 0 | 0.227 | 2.98 | \|Asian net move\| / ATR14/Q5 [z_trend] |
| 8 day-type predictor bins (z for trend) | sub-periods | 126 | 8 | 5.73 | 0 | 0.340 | 2.69 | \|Asian net move\| / ATR14/Q1 [z_2015-17] |
