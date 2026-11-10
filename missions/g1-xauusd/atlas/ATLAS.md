# Statistical atlas of XAUUSD (discovery data, 2015-01 to 2021-12)

Mission `g1-xauusd`. Purely descriptive: no backtest, no strategy, no profit-seeking search was run, nothing was written to the trial
ledger, and the confirmation window and lockbox were never touched (data was loaded only through
`lab.discovery_provider("g1-xauusd")`; `scripts/a00_checks.py` asserts that no bar after 2021-12-31 was loaded). Every number below is an
**in-sample descriptive statistic on discovery data**. It shows where structure exists to be tested, not that any of it survives costs or the
confirmation window. All tables are reproducible with `bash missions/g1-xauusd/atlas/scripts/run_all.sh` (about 90 seconds, at most 2 worker
processes, fixed random seed); the CSV behind every table is in `tables/`.

## 0. Conventions and how to read the tables

- **Prices** are vendor MID prices (the lab adds a constant modelled spread of 3 bps; the real spread is not observed). **Volume** is the vendor
  quote-tick count per minute, an activity proxy, not traded volume.
- **Trading day**: rolls at 17:00 New York; the market is shut 17:00-18:00 NY, so a day runs 18:00 NY (Sunday evening for Monday) to 17:00 NY.
  The day label is computed from NY wall-clock time (DST-safe). 1,806 trading days; 1,749 "complete" (at least 1,300 minutes). The 57 others
  are US-holiday stubs and the final day (data stops 2021-12-30 23:59 UTC, so 2021-12-31 holds 60 minutes); day-level tables use complete days.
- **Clocks**: hours are given in New York time and London time separately. London and New York change clocks on different dates, so for 119 of
  1,804 days (about three weeks in March and one in late October / early November) London is 4h ahead of New York instead of 5h; sessions and
  fixes are defined in the clock of their own market (see below).
- **Sessions** (partition of the trading day): `roll` 18:00-20:00 NY; `asia` 20:00 NY to 08:00 London (about 20:00-03:00 NY); `london`
  08:00 London to 08:00 NY; `overlap` 08:00-12:00 NY; `nypm` 12:00-17:00 NY. **Asian range** (levels, day types): fixed window 20:00-03:00 NY.
- **Sub-periods**: 2015-17 (749 complete days), 2018-19 (500), 2020-21 (500). An effect that appears in one sub-period only is labelled so.
- **Returns** are in bps of price (log return times 10,000) unless stated; "ATR" is the mean true range of the previous 14 completed trading days
  (known at the start of the day, ex ante); round-trip cost references: **4 bps** (lab model: 3 bps spread plus commission/slippage) and **2 bps** (raw-spread account).
- **Multiple testing**: every table caption states the number of cells K and the largest |t| expected from luck alone (expected maximum and 95th
  percentile of the maximum of K independent standard normals). Cells in one table are correlated (overlapping horizons, shared days), so treat
  these as lower bounds on how large noise can look. Section 11 counts, for every table, how many cells beat |t|>2 and |t|>3 against the number expected by chance.
- **t-statistics**: means use plain or cluster-robust (by trading day or calendar month) errors; autocorrelations and variance ratios use
  heteroskedasticity-robust (White / Lo-MacKinlay) errors; regressions and forecast comparisons use Newey-West. Matched-baseline differences cluster by trading day and
  ignore the baseline's own sampling error (the strata hold many observations) and its imperfect matching (calibrated with a placebo family in section 4).
- Sub-period sample sizes in the hour/session/weekday tables: 749 / 500 / 500 days; the `n` column is the full-sample count.

**Integrity checks**

- 1m bars: 2,475,682, first 2015-01-01 23:00:00+00:00, last 2021-12-30 23:59:00+00:00 (must be <= 2021-12-31 23:59 UTC): OK
- EURUSD 15m bars: 172,307, last 2021-12-30 23:45:00+00:00: OK
- US500 15m bars: 161,726, last 2021-12-30 23:45:00+00:00: OK
- ATR14 uses completed days only (truncation test over 1100 days): OK
- trailing-volatility regime uses past days only (truncation test): OK
- previous-day high is the previous row's high: OK
- trading days: 1806; complete (>=1300 minutes): 1749; partial: 57 (US holiday stubs and the final day)
- minutes flagged inside the 17:00-18:00 NY closure and dropped: 63 stray bars
- days with NY-London offset 4h: 119; offset 5h: 1685


---

## 1. Return, volatility and activity by time

### 1.1 Hour of day

Mean 1h return (open to close of the hourly bar) by New York hour, one observation per day. Hour 17 NY is the closure and is absent. The average drift of an hourly bar is only
+0.04-0.05 bps (the 17:00 to 18:00 gap returns are not part of any bar), so raw means and "excess" means coincide.

**Mean 1h return (open to close, bps) by New York hour of day, t-stat (one obs per day), by sub-period**

Cells tested (largest |t| expected by chance alone, independent cells): K=23: E[max|t|]=2.22, 95th pct 3.06; K=69: E[max|t|]=2.62, 95th pct 3.37.

Average 1h drift per sub-period (bps/hour): 2015-17: 0.052, 2018-19: 0.049, 2020-21: 0.035. Only complete trading days (>=1300 minutes).

| hour | n | mean | t | mean_2015-17 | t_2015-17 | mean_2018-19 | t_2018-19 | mean_2020-21 | t_2020-21 | sd_bps |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1,749 | 0.316 | 1.25 | 0.617 | 1.74 | 0.052 | 0.159 | 0.129 | 0.208 | 10.5 |
| 1 | 1,749 | 0.354 | 1.09 | 1.08 | 2.27 | -0.189 | -0.406 | -0.198 | -0.267 | 13.5 |
| 2 | 1,749 | -0.542 | -1.31 | -1.66 | -2.81 | -0.994 | -1.60 | 1.58 | 1.66 | 17.3 |
| 3 | 1,749 | 0.425 | 0.951 | -0.269 | -0.402 | 0.981 | 1.54 | 0.910 | 0.893 | 18.7 |
| 4 | 1,749 | 0.145 | 0.410 | -0.514 | -1.02 | 0.790 | 1.38 | 0.487 | 0.613 | 14.8 |
| 5 | 1,749 | -0.575 | -1.69 | -0.616 | -1.24 | 0.585 | 1.21 | -1.67 | -2.12 | 14.2 |
| 6 | 1,749 | -0.158 | -0.417 | 0.135 | 0.277 | -0.266 | -0.626 | -0.490 | -0.478 | 15.9 |
| 7 | 1,749 | -0.255 | -0.634 | 0.111 | 0.191 | -0.598 | -1.02 | -0.460 | -0.489 | 16.8 |
| 8 | 1,747 | 0.137 | 0.186 | -0.455 | -0.397 | 0.339 | 0.329 | 0.825 | 0.505 | 30.8 |
| 9 | 1,748 | -0.975 | -1.33 | -1.08 | -0.943 | -0.704 | -0.688 | -1.09 | -0.677 | 30.6 |
| 10 | 1,749 | 0.342 | 0.496 | 0.221 | 0.238 | 0.600 | 0.565 | 0.265 | 0.160 | 28.8 |
| 11 | 1,749 | 0.629 | 1.24 | 0.824 | 1.15 | 0.003 | 0.004 | 0.962 | 0.807 | 21.1 |
| 12 | 1,749 | -0.682 | -1.68 | -0.856 | -1.40 | -0.021 | -0.035 | -1.08 | -1.20 | 16.9 |
| 13 | 1,749 | -0.007 | -0.017 | -0.150 | -0.241 | 0.112 | 0.170 | 0.088 | 0.114 | 16.5 |
| 14 | 1,749 | 0.377 | 0.795 | 0.890 | 1.16 | -0.160 | -0.219 | 0.146 | 0.153 | 19.8 |
| 15 | 1,749 | -0.351 | -0.967 | -0.572 | -1.05 | -0.490 | -0.966 | 0.118 | 0.143 | 15.2 |
| 16 | 1,749 | 0.163 | 0.660 | 0.024 | 0.069 | 0.200 | 0.595 | 0.335 | 0.560 | 10.3 |
| 18 | 1,744 | 0.352 | 0.839 | 1.04 | 2.40 | 0.667 | 1.36 | -0.985 | -0.806 | 17.5 |
| 19 | 1,748 | 0.860 | 3.02 | 1.04 | 2.48 | 0.576 | 1.61 | 0.877 | 1.28 | 11.9 |
| 20 | 1,749 | 0.364 | 0.991 | 0.447 | 0.792 | 0.559 | 1.000 | 0.046 | 0.057 | 15.4 |
| 21 | 1,749 | 0.123 | 0.273 | 0.289 | 0.424 | -0.259 | -0.404 | 0.257 | 0.252 | 18.9 |
| 22 | 1,749 | 0.086 | 0.285 | 0.518 | 1.02 | -0.552 | -1.38 | 0.077 | 0.126 | 12.6 |
| 23 | 1,749 | -0.063 | -0.220 | 0.140 | 0.269 | -0.106 | -0.323 | -0.324 | -0.600 | 12.0 |


London clock (same bars, grouped by London hour):

**Mean 1h return (open to close, bps) by London hour of day, t-stat (one obs per day), by sub-period**

Cells tested (largest |t| expected by chance alone, independent cells): K=24: E[max|t|]=2.24, 95th pct 3.07; K=72: E[max|t|]=2.64, 95th pct 3.38.

Average 1h drift per sub-period (bps/hour): 2015-17: 0.052, 2018-19: 0.049, 2020-21: 0.035. Only complete trading days (>=1300 minutes).

| hour | n | mean | t | mean_2015-17 | t_2015-17 | mean_2018-19 | t_2018-19 | mean_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1,749 | 0.611 | 2.10 | 0.890 | 2.11 | 0.713 | 1.91 | 0.093 | 0.131 |
| 1 | 1,749 | 0.162 | 0.411 | 0.337 | 0.576 | 0.447 | 0.799 | -0.383 | -0.420 |
| 2 | 1,749 | 0.401 | 0.941 | 0.403 | 0.605 | -0.139 | -0.220 | 0.939 | 1.03 |
| 3 | 1,749 | -0.052 | -0.174 | 0.464 | 0.907 | -0.868 | -2.20 | -0.009 | -0.015 |
| 4 | 1,749 | -0.023 | -0.079 | 0.157 | 0.302 | -0.064 | -0.196 | -0.253 | -0.425 |
| 5 | 1,749 | 0.294 | 1.17 | 0.849 | 2.32 | 0.183 | 0.544 | -0.428 | -0.719 |
| 6 | 1,749 | 0.630 | 1.86 | 1.01 | 2.10 | -0.039 | -0.081 | 0.725 | 0.902 |
| 7 | 1,749 | -0.916 | -2.22 | -1.89 | -3.14 | -1.28 | -2.08 | 0.901 | 0.962 |
| 8 | 1,749 | 0.619 | 1.41 | -0.136 | -0.205 | 1.26 | 2.01 | 1.11 | 1.13 |
| 9 | 1,749 | 0.072 | 0.201 | -0.541 | -1.12 | 0.585 | 1.00 | 0.479 | 0.564 |
| 10 | 1,749 | -0.643 | -1.70 | -0.513 | -1.02 | 0.501 | 1.04 | -1.98 | -2.04 |
| 11 | 1,749 | -0.187 | -0.538 | -0.135 | -0.277 | -0.207 | -0.503 | -0.245 | -0.278 |
| 12 | 1,749 | -0.133 | -0.307 | 0.082 | 0.137 | -0.235 | -0.370 | -0.354 | -0.339 |
| 13 | 1,747 | 0.118 | 0.162 | -0.227 | -0.196 | -0.274 | -0.267 | 1.03 | 0.648 |
| 14 | 1,748 | -0.950 | -1.28 | -1.31 | -1.15 | -0.581 | -0.577 | -0.772 | -0.459 |
| 15 | 1,749 | 0.370 | 0.547 | 0.580 | 0.637 | 0.987 | 0.927 | -0.563 | -0.350 |
| 16 | 1,749 | 0.648 | 1.32 | 0.625 | 0.868 | -0.346 | -0.473 | 1.68 | 1.50 |
| 17 | 1,749 | -0.728 | -1.86 | -0.926 | -1.52 | 0.172 | 0.288 | -1.33 | -1.60 |
| 18 | 1,749 | 0.131 | 0.289 | 0.186 | 0.245 | 0.420 | 0.600 | -0.242 | -0.284 |
| 19 | 1,749 | 0.278 | 0.660 | 0.599 | 0.944 | -0.296 | -0.421 | 0.371 | 0.424 |
| 20 | 1,749 | -0.228 | -0.638 | -0.518 | -0.976 | -0.747 | -1.52 | 0.726 | 0.876 |
| 21 | 1,630 | 0.005 | 0.022 | 0.020 | 0.056 | 0.273 | 0.776 | -0.284 | -0.507 |
| 22 | 115 | -2.87 | -1.46 | 1.17 | 0.985 | -0.853 | -0.918 | -10.1 | -1.66 |
| 23 | 1,747 | 0.776 | 1.90 | 1.12 | 2.60 | 0.742 | 1.51 | 0.293 | 0.249 |


**Findings.**

- **Direction by hour: nothing beyond chance.** Of 23 New York hours, one has |t|>3 (hour 19 NY, +0.86 bps, t=3.0, positive in all three
  sub-periods: +1.04, +0.58, +0.88 bps; chance expectation for the largest of 23 is 2.2 with a 95th percentile of 3.1). With sub-periods
  included (69 cells) the largest is -2.81 (hour 02 NY, 2015-17 only; its sign flips to +1.58 in 2020-21). London hours: 07:00-08:00 London is
  -0.9 bps (t=-2.2), with t=-3.1 in 2015-17, -2.1 in 2018-19 and +1.0 in 2020-21 (nine of 72 sub-period cells exceed |t|=2 against 3.3 expected, section 11). Largest mean magnitudes are about 1 bp (about 3 bps at London hour 22, which exists only in 115 days).
- **Volatility by hour is enormous and stable.** Mean |1h return| is 21.8 bps at 08:00 NY, 21.3 at 09:00, 19.6 at 10:00 and 6.4-7.7 bps at 23:00, 00:00,
  16:00 and 19:00 NY; relative range runs from 0.58 (23:00 NY) to 1.85 (08:00 NY) of the average hour, with the same ordering in each sub-period
  (profile correlation between sub-periods 0.96-0.99, section 3). The relative level of the 08:00-11:00 NY block is 1.3-1.85x average.

**Volatility, range and activity by New York hour: level relative to the same day's average hour (1.0 = average)**

Cells tested (largest |t| expected by chance alone, independent cells): K=23: E[max|t|]=2.22, 95th pct 3.06.

rel_* = mean over days of (hourly value / that day's mean over hours); t_* tests rel=1 with month-clustered errors. ticks_per_min = vendor tick count per minute (activity proxy, not volume). abs_over_4bp_cost = mean |1h return| / 4 bps.

| hour | n | mean_abs_bps | range_bps | abs_over_4bp_cost | ticks_per_min | rel_range | t_range | rel_range_2015-17 | rel_range_2018-19 | rel_range_2020-21 | rel_ticks | t_ticks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1,749 | 7.08 | 14.8 | 1.77 | 65.9 | 0.607 | -32.1 | 0.601 | 0.596 | 0.626 | 0.539 | -31.4 |
| 1 | 1,749 | 9.39 | 19.2 | 2.35 | 87.1 | 0.797 | -21.2 | 0.774 | 0.799 | 0.829 | 0.719 | -22.2 |
| 2 | 1,749 | 11.9 | 24.2 | 2.98 | 125 | 1.01 | 0.742 | 0.958 | 1.07 | 1.03 | 1.04 | 2.87 |
| 3 | 1,749 | 13.0 | 26.9 | 3.26 | 143 | 1.12 | 7.93 | 1.08 | 1.17 | 1.13 | 1.19 | 16.2 |
| 4 | 1,749 | 10.4 | 22.7 | 2.60 | 124 | 0.953 | -3.65 | 0.910 | 0.967 | 1.00 | 1.03 | 2.51 |
| 5 | 1,749 | 9.78 | 21.1 | 2.45 | 112 | 0.877 | -9.69 | 0.868 | 0.869 | 0.897 | 0.933 | -6.83 |
| 6 | 1,749 | 9.60 | 21.0 | 2.40 | 104 | 0.860 | -11.6 | 0.856 | 0.831 | 0.897 | 0.865 | -13.5 |
| 7 | 1,749 | 11.6 | 24.6 | 2.90 | 123 | 1.03 | 2.57 | 1.03 | 1.04 | 1.02 | 1.02 | 1.81 |
| 8 | 1,747 | 21.8 | 43.9 | 5.45 | 207 | 1.85 | 26.5 | 1.89 | 1.80 | 1.86 | 1.75 | 35.0 |
| 9 | 1,748 | 21.3 | 43.9 | 5.33 | 243 | 1.83 | 32.6 | 1.84 | 1.75 | 1.92 | 2.04 | 37.2 |
| 10 | 1,749 | 19.6 | 41.4 | 4.91 | 243 | 1.71 | 29.2 | 1.67 | 1.66 | 1.82 | 2.02 | 37.6 |
| 11 | 1,749 | 14.5 | 31.3 | 3.62 | 191 | 1.30 | 18.4 | 1.29 | 1.32 | 1.29 | 1.58 | 35.9 |
| 12 | 1,749 | 11.7 | 24.4 | 2.93 | 144 | 1.01 | 0.847 | 1.04 | 1.05 | 0.934 | 1.18 | 12.4 |
| 13 | 1,749 | 11.3 | 24.5 | 2.81 | 136 | 1.02 | 1.00 | 1.06 | 1.09 | 0.874 | 1.11 | 7.77 |
| 14 | 1,749 | 11.4 | 23.8 | 2.85 | 121 | 0.971 | -1.52 | 1.02 | 1.04 | 0.837 | 0.981 | -1.24 |
| 15 | 1,749 | 10.1 | 20.7 | 2.52 | 109 | 0.839 | -10.6 | 0.869 | 0.830 | 0.804 | 0.885 | -7.03 |
| 16 | 1,749 | 6.80 | 14.5 | 1.70 | 39.3 | 0.587 | -40.8 | 0.608 | 0.554 | 0.587 | 0.334 | -64.1 |
| 18 | 1,744 | 8.75 | 19.0 | 2.19 | 44.5 | 0.750 | -11.9 | 0.746 | 0.738 | 0.769 | 0.368 | -51.3 |
| 19 | 1,748 | 7.69 | 16.7 | 1.92 | 58.0 | 0.679 | -21.6 | 0.715 | 0.664 | 0.639 | 0.478 | -28.9 |
| 20 | 1,749 | 10.5 | 22.1 | 2.64 | 95.3 | 0.913 | -4.75 | 0.915 | 0.933 | 0.888 | 0.790 | -11.3 |
| 21 | 1,749 | 12.2 | 24.7 | 3.05 | 112 | 1.01 | 0.231 | 1.00 | 0.982 | 1.04 | 0.918 | -4.00 |
| 22 | 1,749 | 7.86 | 17.1 | 1.96 | 84.2 | 0.702 | -24.8 | 0.689 | 0.684 | 0.739 | 0.691 | -23.3 |
| 23 | 1,749 | 6.43 | 14.3 | 1.61 | 66.7 | 0.579 | -42.9 | 0.587 | 0.564 | 0.581 | 0.546 | -35.9 |


London clock: the whole 13:00-16:00 London block (08:00-11:00 NY) carries 1.7-1.9x average range and 1.8-2.0x average ticks; London hours 21 and 23 (16:00 and 18:00 NY) have 0.33x and 0.37x
average ticks (London hour 22 occurs only in the 115 days when London is 4h ahead, and is mixed with the closure).

**Volatility, range and activity by London hour: level relative to the same day's average hour (1.0 = average)**

Cells tested (largest |t| expected by chance alone, independent cells): K=24: E[max|t|]=2.24, 95th pct 3.07.

rel_* = mean over days of (hourly value / that day's mean over hours); t_* tests rel=1 with month-clustered errors. ticks_per_min = vendor tick count per minute (activity proxy, not volume). abs_over_4bp_cost = mean |1h return| / 4 bps.

| hour | n | mean_abs_bps | range_bps | abs_over_4bp_cost | ticks_per_min | rel_range | t_range | rel_range_2015-17 | rel_range_2018-19 | rel_range_2020-21 | rel_ticks | t_ticks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1,749 | 7.88 | 17.0 | 1.97 | 60.3 | 0.692 | -20.3 | 0.726 | 0.685 | 0.650 | 0.499 | -26.4 |
| 1 | 1,749 | 10.9 | 22.7 | 2.73 | 97.8 | 0.932 | -3.42 | 0.941 | 0.945 | 0.907 | 0.809 | -9.84 |
| 2 | 1,749 | 11.8 | 24.0 | 2.94 | 110 | 0.981 | -0.737 | 0.970 | 0.961 | 1.02 | 0.901 | -4.74 |
| 3 | 1,749 | 7.76 | 16.8 | 1.94 | 83.1 | 0.693 | -25.0 | 0.683 | 0.674 | 0.727 | 0.681 | -23.5 |
| 4 | 1,749 | 6.43 | 14.2 | 1.61 | 65.8 | 0.575 | -44.1 | 0.582 | 0.561 | 0.579 | 0.540 | -35.9 |
| 5 | 1,749 | 7.30 | 15.2 | 1.83 | 67.4 | 0.623 | -29.5 | 0.621 | 0.610 | 0.638 | 0.552 | -29.9 |
| 6 | 1,749 | 9.63 | 19.5 | 2.41 | 88.2 | 0.811 | -18.5 | 0.782 | 0.820 | 0.843 | 0.730 | -21.3 |
| 7 | 1,749 | 11.9 | 24.4 | 2.98 | 127 | 1.01 | 1.02 | 0.964 | 1.07 | 1.03 | 1.06 | 3.94 |
| 8 | 1,749 | 12.9 | 26.9 | 3.22 | 144 | 1.12 | 8.07 | 1.09 | 1.17 | 1.13 | 1.20 | 17.1 |
| 9 | 1,749 | 10.4 | 22.6 | 2.61 | 123 | 0.945 | -4.26 | 0.892 | 0.970 | 0.998 | 1.01 | 1.44 |
| 10 | 1,749 | 9.82 | 21.3 | 2.46 | 111 | 0.877 | -9.23 | 0.869 | 0.867 | 0.899 | 0.929 | -7.20 |
| 11 | 1,749 | 9.63 | 21.0 | 2.41 | 105 | 0.864 | -11.2 | 0.865 | 0.825 | 0.904 | 0.869 | -12.9 |
| 12 | 1,749 | 12.3 | 25.8 | 3.07 | 129 | 1.08 | 4.77 | 1.07 | 1.10 | 1.06 | 1.07 | 4.01 |
| 13 | 1,747 | 21.7 | 44.0 | 5.42 | 209 | 1.86 | 26.6 | 1.89 | 1.80 | 1.86 | 1.77 | 34.6 |
| 14 | 1,748 | 21.2 | 43.6 | 5.29 | 243 | 1.82 | 31.6 | 1.82 | 1.73 | 1.90 | 2.03 | 37.4 |
| 15 | 1,749 | 19.5 | 41.1 | 4.87 | 241 | 1.70 | 28.9 | 1.65 | 1.65 | 1.83 | 2.00 | 36.2 |
| 16 | 1,749 | 14.2 | 30.7 | 3.55 | 189 | 1.27 | 17.2 | 1.28 | 1.29 | 1.25 | 1.56 | 33.8 |
| 17 | 1,749 | 11.6 | 24.3 | 2.89 | 142 | 1.01 | 0.547 | 1.03 | 1.04 | 0.930 | 1.16 | 11.8 |
| 18 | 1,749 | 11.9 | 24.9 | 2.96 | 136 | 1.03 | 1.77 | 1.08 | 1.11 | 0.875 | 1.11 | 7.86 |
| 19 | 1,749 | 10.9 | 23.4 | 2.71 | 119 | 0.954 | -2.47 | 0.993 | 1.01 | 0.835 | 0.971 | -1.90 |
| 20 | 1,749 | 9.87 | 20.1 | 2.47 | 104 | 0.818 | -12.7 | 0.847 | 0.808 | 0.783 | 0.843 | -8.55 |
| 21 | 1,630 | 6.62 | 14.1 | 1.65 | 39.0 | 0.584 | -40.0 | 0.605 | 0.553 | 0.584 | 0.332 | -62.3 |
| 22 | 115 | 10.6 | 25.2 | 2.66 | 42.5 | 0.725 | -3.47 | 0.667 | 0.536 | 0.989 | 0.334 | -16.0 |
| 23 | 1,747 | 8.57 | 18.6 | 2.14 | 44.8 | 0.742 | -12.9 | 0.742 | 0.739 | 0.746 | 0.371 | -51.2 |


(The t-statistics in the volatility tables test "equal to the average hour"; they are huge by construction and only the stability across sub-periods carries information.)

### 1.2 Sessions

**Session return (first open to last close, bps), volatility per sqrt(hour), range and ticks**

Cells tested (largest |t| expected by chance alone, independent cells): K=5: E[max|t|]=1.57, 95th pct 2.57; K=15: E[max|t|]=2.05, 95th pct 2.93.

Sessions: roll 18-20 NY; asia 20 NY to 08 London; london 08 London to 08 NY; overlap 08-12 NY; nypm 12-17 NY. Complete trading days only.

| session | n | mean | t | n_2015-17 | mean_2015-17 | t_2015-17 | n_2018-19 | mean_2018-19 | t_2018-19 | n_2020-21 | mean_2020-21 | t_2020-21 | sd_bps | mean_hours | mean_range_bps | rv_bps | vol_per_sqrt_hour_bps | ticks_per_min | vol_per_sqrt_h_2015-17 | vol_per_sqrt_h_2018-19 | vol_per_sqrt_h_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| roll | 1,749 | 1.28 | 2.98 | 749 | 2.06 | 3.44 | 500 | 1.25 | 2.15 | 500 | 0.160 | 0.150 | 18.0 | 1.99 | 25.2 | 22.4 | 11.7 | 51.2 | 11.4 | 8.81 | 15.1 |
| asia | 1,749 | 0.420 | 0.465 | 749 | 1.27 | 0.897 | 500 | -1.66 | -1.25 | 500 | 1.22 | 0.631 | 37.8 | 7.07 | 54.9 | 40.5 | 13.3 | 91.2 | 13.0 | 10.6 | 16.4 |
| london | 1,749 | -0.308 | -0.356 | 749 | -1.10 | -0.901 | 500 | 1.58 | 1.24 | 500 | -1.02 | -0.497 | 36.2 | 4.93 | 52.3 | 38.6 | 15.7 | 121 | 15.1 | 12.4 | 19.8 |
| overlap | 1,749 | 0.137 | 0.099 | 749 | -0.468 | -0.232 | 500 | 0.251 | 0.124 | 500 | 0.928 | 0.288 | 58.0 | 4.00 | 83.3 | 57.1 | 26.3 | 221 | 26.0 | 20.6 | 32.6 |
| nypm | 1,749 | -0.516 | -0.631 | 749 | -0.683 | -0.508 | 500 | -0.360 | -0.283 | 500 | -0.419 | -0.266 | 34.1 | 4.99 | 49.5 | 39.0 | 15.1 | 110 | 15.1 | 12.7 | 17.4 |


- Volatility per square-root-hour is 11.7 bps in the roll session, 13.3 in Asia, 15.7 in the London morning, **26.3 in the overlap (08-12 NY)** and 15.1 in the NY afternoon;
  ticks per minute follow the same order (51, 91, 121, 221, 110). The overlap is 1.7-2.2x as volatile per unit time as any other session.
- **Session direction**: only the roll session (18:00-20:00 NY) stands out: +1.28 bps, t=3.0 (K=5: chance 95th percentile 2.6), but positive and significant in 2015-17 (+2.06, t=3.4) and 2018-19 (+1.25, t=2.2) and
  absent in 2020-21 (+0.16, t=0.15). Section 1.4 shows that this belongs together with the gap that precedes it.

### 1.3 Weekday, day of month, month of year

**Trading-day close-to-close return (bps), range and ticks by weekday of the trading day (Mon day starts Sunday 18:00 NY)**

Cells tested (largest |t| expected by chance alone, independent cells): K=5: E[max|t|]=1.57, 95th pct 2.57; K=15: E[max|t|]=2.05, 95th pct 2.93.

rel_* relative to the average day of the same complete week; wd 0=Mon .. 4=Fri.

| wd | n | mean | t | n_2015-17 | mean_2015-17 | t_2015-17 | n_2018-19 | mean_2018-19 | t_2018-19 | n_2020-21 | mean_2020-21 | t_2020-21 | sd_bps | mean_abs_bps | range_bps | rel_range | t_range | rel_ticks | t_ticks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 329 | -0.595 | -0.129 | 140 | -7.22 | -1.08 | 95 | -4.04 | -0.648 | 94 | 12.7 | 1.17 | 83.4 | 59.4 | 124 | 0.937 | -3.02 | 0.954 | -4.86 |
| 1 | 361 | -1.83 | -0.397 | 155 | -3.80 | -0.620 | 102 | 2.95 | 0.460 | 104 | -3.61 | -0.310 | 87.7 | 61.3 | 125 | 0.953 | -2.60 | 0.984 | -2.90 |
| 2 | 361 | 3.54 | 0.815 | 155 | 3.89 | 0.586 | 102 | 7.29 | 1.10 | 104 | -0.640 | -0.068 | 82.7 | 62.8 | 131 | 1.03 | 1.82 | 1.01 | 2.02 |
| 3 | 355 | 2.68 | 0.575 | 152 | 0.300 | 0.043 | 101 | 1.75 | 0.236 | 102 | 7.14 | 0.708 | 87.8 | 64.0 | 132 | 1.04 | 2.27 | 1.04 | 7.54 |
| 4 | 342 | 8.04 | 1.65 | 146 | 13.6 | 1.75 | 100 | 3.60 | 0.529 | 96 | 4.17 | 0.394 | 90.2 | 65.3 | 135 | 1.04 | 1.76 | 1.01 | 0.838 |


- **Weekday returns: nothing** (largest |t|=1.65, Friday +8.0 bps). Activity has a small weekday shape: Monday ticks 0.95x average (t=-4.9) and range 0.94x (t=-3.0);
  Thursday ticks 1.04x (t=7.5) and range 1.04x (t=2.3). Tiny in size (4-6%), stable in sign.

Day of month (31 cells; only rows with |t|>=1.5 overall or |t|>=2.5 in a sub-period are shown; the rest is in `tables/t01_day_of_month.csv`):

**Trading-day return (bps), range and ticks by calendar day of month (31 cells, about 55-60 days each)**

Cells tested (largest |t| expected by chance alone, independent cells): K=31: E[max|t|]=2.34, 95th pct 3.15; K=93: E[max|t|]=2.72, 95th pct 3.45.

rel_* relative to the average day of the same calendar month. About 7 independent observations per year per cell; day-of-month cells 29-31 are thin.

| day | n | mean | t | mean_2015-17 | t_2015-17 | mean_2018-19 | t_2018-19 | mean_2020-21 | t_2020-21 | rel_range | t_range |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 54 | 17.1 | 1.57 | 16.1 | 1.20 | -14.3 | -0.543 | 48.1 | 2.77 | 1.07 | 1.39 |
| 3 | 55 | 11.7 | 0.819 | -5.19 | -0.234 | 41.5 | 2.58 | 8.17 | 0.254 | 1.13 | 2.71 |
| 10 | 58 | 14.1 | 1.66 | 21.6 | 1.74 | -0.218 | -0.014 | 16.7 | 0.952 | 0.914 | -2.12 |
| 20 | 59 | 14.2 | 1.22 | -14.1 | -0.712 | 22.0 | 1.09 | 51.7 | 3.47 | 0.971 | -0.435 |
| 24 | 52 | 29.9 | 1.85 | 10.3 | 0.374 | 58.4 | 3.77 | 31.9 | 0.937 | 1.02 | 0.234 |
| 30 | 54 | -25.4 | -2.41 | -43.1 | -2.51 | -9.58 | -0.613 | -16.5 | -0.788 | 0.955 | -1.01 |
| 31 | 32 | 22.4 | 1.56 | 33.7 | 2.55 | 13.3 | 0.608 | 14.2 | 0.269 | 0.934 | -1.07 |


- **Day of month: nothing.** The largest full-sample |t| is 2.4 (day 30), against 2.3 expected from luck for 31 cells; sub-period exceedances (e.g. day 24 in 2018-19) are one-period-only and appear as often as chance predicts (6 of 93 sub-period cells above |t|=2 versus 4.2 expected).

Month of year (7 observations per cell; t has about 6 degrees of freedom, so read the sign counts):

**Calendar month: monthly return (bps), and volatility/range/ticks relative to the year's average month**

Cells tested (largest |t| expected by chance alone, independent cells): K=12: E[max|t|]=1.96, 95th pct 2.86.

Only 7 observations per cell (one per year): t has about 6 degrees of freedom (5% critical value 2.45), so read years_positive and the sub-period means rather than t. Sub-period columns hold 2-3 years each.

| month | n_years | mean_monthly_bps | t | years_positive | mean_2015-17 | pos_2015-17 | mean_2018-19 | pos_2018-19 | mean_2020-21 | pos_2020-21 | rel_vol | rel_range | rel_ticks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 7 | 358 | 2.77 | 6 | 593 | 3/3 | 305 | 2/2 | 60.5 | 1/2 | 1.06 | 1.04 | 1.04 |
| 2 | 7 | 6.69 | 0.028 | 2 | 318 | 2/3 | -149 | 0/2 | -305 | 0/2 | 1.10 | 1.09 | 1.13 |
| 3 | 7 | -86.5 | -2.17 | 2 | -97.2 | 1/3 | -52.6 | 1/2 | -104 | 0/2 | 1.18 | 1.21 | 1.10 |
| 4 | 7 | 217 | 1.96 | 5 | 214 | 3/3 | -73.1 | 0/2 | 512 | 2/2 | 0.960 | 0.958 | 0.888 |
| 5 | 7 | 82.1 | 0.553 | 5 | -170 | 2/3 | 33.3 | 1/2 | 509 | 2/2 | 0.879 | 0.882 | 0.918 |
| 6 | 7 | 60.5 | 0.270 | 3 | 155 | 1/3 | 205 | 1/2 | -226 | 1/2 | 0.985 | 0.971 | 0.934 |
| 7 | 7 | 102 | 0.514 | 5 | -108 | 2/3 | -113 | 1/2 | 632 | 2/2 | 0.967 | 0.999 | 0.956 |
| 8 | 7 | 134 | 0.949 | 3 | 145 | 2/3 | 273 | 1/2 | -23.3 | 0/2 | 1.15 | 1.13 | 1.06 |
| 9 | 7 | -248 | -4.31 | 0 | -197 | 0/3 | -227 | 0/2 | -345 | 0/2 | 0.992 | 0.989 | 1.04 |
| 10 | 7 | 66.7 | 0.851 | 4 | -40.9 | 1/3 | 229 | 2/2 | 65.9 | 1/2 | 0.913 | 0.921 | 1.02 |
| 11 | 7 | -309 | -2.39 | 2 | -445 | 1/3 | -153 | 1/2 | -259 | 0/2 | 1.01 | 0.991 | 1.01 |
| 12 | 7 | 205 | 1.98 | 5 | -19.5 | 1/3 | 321 | 2/2 | 425 | 2/2 | 0.810 | 0.826 | 0.909 |


- **September was negative in all seven years (mean -248 bps, 0 of 7 positive)**; January was positive in 6 of 7 (+358 bps); November -309 (2 of 7 positive); March -87 (2 of 7), December +205 (5 of 7).
  Seven same-sign years happen with probability 1.6% per cell (about 17% for at least one cell among 12): this is **consistent with chance** and is not evidence of seasonality; it is listed so
  that nobody discovers it again by accident. Volatility seasonality by month: December (0.83x average range) and May (0.88x) are quieter than average (t=-4.5 and -3.4 with 6 degrees of freedom, 12 cells; holiday liquidity is a plausible reason for December), March and August busier (1.21x, 1.13x; |t|<1.5).

### 1.4 The 17:00 NY roll: gap, reopen and thin hours

**Gap between the last close before the 17:00 NY roll / weekend and the next open (bps)**

Cells tested (largest |t| expected by chance alone, independent cells): K=2: E[max|t|]=1.13, 95th pct 2.24; K=6: E[max|t|]=1.65, 95th pct 2.63.

The gap is not part of any intraday bar return above; a strategy holding through the roll earns it.

| gap | n | mean | t | n_2015-17 | mean_2015-17 | t_2015-17 | n_2018-19 | mean_2018-19 | t_2018-19 | n_2020-21 | mean_2020-21 | t_2020-21 | sd_bps | mean_abs_bps | share_abs_gt_4bp | share_abs_gt_10bp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| daily (17:00 -> 18:00 NY) | 1,443 | 0.729 | 6.30 | 619 | 0.486 | 2.47 | 412 | 1.16 | 5.87 | 412 | 0.668 | 3.42 | 4.40 | 2.85 | 0.218 | 0.032 |
| weekend (Fri close -> Sun 18:00 NY open) | 361 | 4.19 | 3.24 | 153 | 0.439 | 0.253 | 104 | 2.36 | 1.29 | 104 | 11.5 | 3.72 | 24.6 | 11.9 | 0.598 | 0.274 |


- The gap between the last close before 17:00 NY and the 18:00 reopen averages **+0.73 bps** on weekdays (t=6.3; positive in all three sub-periods: +0.49, +1.16, +0.67) and **+4.2 bps over the weekend** (t=3.2, but +0.4, +2.4 and +11.5 bps: concentrated in 2020-21).
  22% of weekday gaps exceed 4 bps in absolute value; the weekend gap has a standard deviation of 24.6 bps.
- The first five minutes after the reopen are thin and wide: ticks per minute are 0.61x (weekday reopen) and 1.05x (Sunday open) of the 20:00-21:00 NY level, but the 1-minute range is 1.3x and 2.6x of it, and at the Sunday open the 1-minute range averages 7.0 bps over the first five minutes.

**First hour after the 18:00 NY reopen: activity and 1-minute range in 5-minute buckets**

Relative columns divide by the same statistic for 20:00-21:00 NY (hour 2-3 of the trading day).

| open | minutes_after_18:00NY | n_minutes | ticks_per_min | range_1m_bps | range_vs_20-21NY | ticks_vs_20-21NY |
|---|---|---|---|---|---|---|
| Mon-Thu evening reopen | 0-5 | 7,073 | 57.5 | 3.02 | 1.29 | 0.614 |
| Mon-Thu evening reopen | 5-10 | 7,064 | 39.4 | 1.76 | 0.756 | 0.420 |
| Mon-Thu evening reopen | 10-15 | 7,061 | 37.5 | 1.59 | 0.681 | 0.400 |
| Mon-Thu evening reopen | 30-35 | 7,063 | 39.5 | 1.44 | 0.618 | 0.421 |
| Mon-Thu evening reopen | 55-60 | 7,058 | 40.4 | 1.35 | 0.580 | 0.431 |
| Sunday open | 0-5 | 1,624 | 107 | 6.96 | 2.61 | 1.05 |
| Sunday open | 5-10 | 1,631 | 74.0 | 3.92 | 1.47 | 0.725 |
| Sunday open | 10-15 | 1,633 | 66.0 | 3.36 | 1.26 | 0.646 |
| Sunday open | 15-20 | 1,629 | 60.5 | 2.94 | 1.10 | 0.592 |
| Sunday open | 20-25 | 1,624 | 56.2 | 2.64 | 0.991 | 0.550 |
| Sunday open | 25-30 | 1,626 | 51.4 | 2.51 | 0.941 | 0.503 |
| Sunday open | 30-35 | 1,634 | 56.6 | 2.49 | 0.933 | 0.554 |
| Sunday open | 35-40 | 1,631 | 54.3 | 2.30 | 0.864 | 0.532 |
| Sunday open | 40-45 | 1,627 | 52.1 | 2.19 | 0.820 | 0.510 |
| Sunday open | 45-50 | 1,631 | 56.0 | 2.21 | 0.829 | 0.548 |
| Sunday open | 50-55 | 1,633 | 53.3 | 2.15 | 0.808 | 0.522 |
| Sunday open | 55-60 | 1,633 | 49.4 | 2.21 | 0.828 | 0.483 |


**Where a constant 3 bps spread is likely misleading** (the real spread is not observed; tick count is the proxy). Median quote ticks per minute are far below the all-hours median in hours 16 NY (0.33x),
18 NY (0.34x), 19 NY (0.45x), 00 NY (0.54x) and 23 NY (0.56x); the median 1-minute high-low range is below the modelled 3 bps spread in every hour except 08-10 NY. A typical 1h move is only 1.6-2.2 times a 4 bps round trip in the thin hours,
against 4.9-5.5 times at 08-10 NY.

**Hours where a constant 3 bps spread is likely misleading (activity proxies; real spread is not observed in mid data)**

Quote tick counts are an activity proxy: a thin hour usually carries a wider real spread. var_ratio_1h_over_1m below 1 means 1-minute returns reverse inside the hour (noise / stale quotes).

| ny_hour | minutes | ticks_per_min_median | median_1m_range_bps | flat_minute_share | ticks_vs_overall_median | range_1m_over_3bp_spread | var_ratio_1h_over_1m | mean_abs_1h_bps | abs1h_over_4bp | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 104,865 | 53.0 | 1.18 | 0.002 | 0.541 | 0.393 | 0.815 | 7.08 | 1.77 | thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |
| 1 | 104,903 | 74.0 | 1.62 | 7.0e-04 | 0.755 | 0.541 | 0.951 | 9.39 | 2.35 | median 1m range below the modelled spread |
| 2 | 104,924 | 113 | 2.23 | 1.1e-04 | 1.15 | 0.742 | 1.02 | 11.9 | 2.98 | median 1m range below the modelled spread |
| 3 | 104,938 | 130 | 2.43 | 3.8e-05 | 1.33 | 0.811 | 0.949 | 13.0 | 3.26 | median 1m range below the modelled spread |
| 4 | 104,930 | 112 | 2.09 | 1.3e-04 | 1.14 | 0.697 | 0.774 | 10.4 | 2.60 | median 1m range below the modelled spread |
| 5 | 104,936 | 100 | 1.94 | 1.6e-04 | 1.02 | 0.646 | 0.746 | 9.78 | 2.45 | median 1m range below the modelled spread |
| 6 | 104,931 | 92.0 | 1.83 | 2.6e-04 | 0.939 | 0.609 | 0.945 | 9.60 | 2.40 | median 1m range below the modelled spread |
| 7 | 104,932 | 109 | 2.14 | 5.7e-05 | 1.11 | 0.712 | 0.835 | 11.6 | 2.90 | median 1m range below the modelled spread |
| 8 | 104,787 | 187 | 3.68 | 0.000 | 1.91 | 1.23 | 0.997 | 21.8 | 5.45 | - |
| 9 | 104,902 | 222 | 4.09 | 9.5e-06 | 2.27 | 1.36 | 1.01 | 21.3 | 5.33 | - |
| 10 | 104,936 | 224 | 3.89 | 9.5e-06 | 2.29 | 1.30 | 0.967 | 19.6 | 4.91 | - |
| 11 | 104,923 | 174 | 2.99 | 1.9e-05 | 1.78 | 0.998 | 0.862 | 14.5 | 3.62 | median 1m range below the modelled spread |
| 12 | 104,939 | 127 | 2.34 | 2.9e-05 | 1.30 | 0.780 | 0.846 | 11.7 | 2.93 | median 1m range below the modelled spread |
| 13 | 104,937 | 118 | 2.22 | 1.0e-04 | 1.20 | 0.740 | 0.793 | 11.3 | 2.81 | median 1m range below the modelled spread |
| 14 | 104,933 | 98.0 | 1.87 | 2.5e-04 | 1.00 | 0.623 | 0.945 | 11.4 | 2.85 | median 1m range below the modelled spread |
| 15 | 104,930 | 92.0 | 1.73 | 3.5e-04 | 0.939 | 0.577 | 0.834 | 10.1 | 2.52 | median 1m range below the modelled spread |
| 16 | 104,380 | 32.0 | 1.06 | 0.009 | 0.327 | 0.352 | 0.762 | 6.80 | 1.70 | thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |
| 18 | 104,268 | 33.0 | 1.16 | 0.009 | 0.337 | 0.386 | 0.889 | 8.75 | 2.19 | post-roll reopen; thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |
| 19 | 104,722 | 44.0 | 1.29 | 0.004 | 0.449 | 0.429 | 0.859 | 7.69 | 1.92 | post-roll reopen; thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |
| 20 | 104,917 | 81.0 | 1.86 | 5.8e-04 | 0.827 | 0.619 | 0.890 | 10.5 | 2.64 | median 1m range below the modelled spread |
| 21 | 104,922 | 96.0 | 1.98 | 5.0e-04 | 0.980 | 0.658 | 0.965 | 12.2 | 3.05 | median 1m range below the modelled spread |
| 22 | 104,878 | 72.0 | 1.54 | 8.9e-04 | 0.735 | 0.514 | 0.879 | 7.86 | 1.96 | median 1m range below the modelled spread |
| 23 | 104,867 | 55.0 | 1.20 | 0.002 | 0.561 | 0.400 | 0.894 | 6.43 | 1.61 | thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |


**What this suggests testing.**
(1) Any intraday rule should be evaluated hour by hour or at least split into the 08:00-11:00 NY block and the rest, because the ratio of typical move to cost differs by a factor of 3.
(2) A cost model with an hour-dependent spread multiplier (wider at 16:00-20:00 NY and 23:00-01:00 NY); until costs are measured, strategies that fill in those hours are overstated.
(3) The 17:00-20:00 NY window (gap plus roll session) as a long-bias bucket (section 1.4 and ranked fact 3).

**What this says is not there.** No weekday, day-of-month or month-of-year effect in returns that is distinguishable from chance; no hour-of-day directional bias other than the 19:00 NY / roll-session drift; no stable difference of direction between sessions.

---

## 2. Serial dependence across horizons

**Autocorrelation of returns by horizon and lag, heteroskedasticity-robust t (White), by sub-period**

Cells tested (largest |t| expected by chance alone, independent cells): K=30: E[max|t|]=2.32, 95th pct 3.14; K=90: E[max|t|]=2.71, 95th pct 3.45.

1m/5m/15m/1h/1d returns: close-to-close, NaN across gaps. 4h: open-to-close of 240-minute bars anchored at the 18:00 NY trading-day start, paired only inside a trading day. Daily: close-to-close trading days, complete days only.

| horizon | lag | n | rho | t | n_2015-17 | rho_2015-17 | t_2015-17 | n_2018-19 | rho_2018-19 | t_2018-19 | n_2020-21 | rho_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1m | 1 | 2,472,021 | -0.021 | -8.13 | 1,059,243 | -0.015 | -3.83 | 706,144 | -0.029 | -9.14 | 706,634 | -0.024 | -5.16 |
| 1m | 2 | 2,472,021 | -0.016 | -5.72 | 1,059,241 | -0.014 | -4.68 | 706,145 | -0.004 | -1.34 | 706,633 | -0.022 | -3.96 |
| 1m | 3 | 2,472,019 | -0.005 | -2.76 | 1,059,240 | -0.007 | -2.34 | 706,143 | 2.0e-04 | 0.074 | 706,632 | -0.006 | -1.80 |
| 1m | 4 | 2,472,015 | -0.004 | -1.89 | 1,059,239 | -0.006 | -2.14 | 706,139 | -0.001 | -0.541 | 706,631 | -0.002 | -0.631 |
| 1m | 5 | 2,472,015 | -0.002 | -1.23 | 1,059,238 | 0.004 | 1.50 | 706,139 | -0.003 | -1.26 | 706,630 | -0.008 | -2.28 |
| 5m | 1 | 491,813 | -0.032 | -6.31 | 210,652 | -0.022 | -3.63 | 140,640 | -0.024 | -4.10 | 140,521 | -0.044 | -4.42 |
| 5m | 2 | 491,809 | 0.002 | 0.467 | 210,650 | 0.006 | 1.15 | 140,637 | -0.009 | -1.49 | 140,520 | 0.002 | 0.274 |
| 5m | 3 | 491,807 | -0.003 | -0.908 | 210,649 | 0.004 | 0.737 | 140,635 | -0.002 | -0.378 | 140,519 | -0.010 | -1.46 |
| 5m | 4 | 491,807 | 9.9e-04 | 0.294 | 210,648 | 0.001 | 0.295 | 140,635 | 0.005 | 0.959 | 140,518 | -7.2e-04 | -0.117 |
| 5m | 5 | 491,803 | 1.0e-03 | 0.320 | 210,647 | -0.004 | -1.04 | 140,631 | -2.3e-04 | -0.049 | 140,517 | 0.006 | 1.13 |
| 15m | 1 | 161,539 | -0.018 | -2.89 | 69,198 | -8.3e-04 | -0.106 | 46,196 | -0.015 | -1.45 | 46,145 | -0.035 | -2.98 |
| 15m | 2 | 161,536 | -0.003 | -0.527 | 69,196 | -0.010 | -1.29 | 46,194 | 0.010 | 1.26 | 46,144 | -0.002 | -0.179 |
| 15m | 3 | 161,535 | -0.005 | -0.931 | 69,195 | -0.001 | -0.169 | 46,193 | 0.003 | 0.381 | 46,143 | -0.012 | -1.10 |
| 15m | 4 | 161,539 | 0.012 | 2.25 | 69,194 | 0.016 | 2.02 | 46,193 | -0.006 | -0.727 | 46,146 | 0.016 | 1.60 |
| 15m | 5 | 161,532 | 0.001 | 0.270 | 69,193 | 0.002 | 0.223 | 46,189 | 0.001 | 0.175 | 46,142 | 0.001 | 0.132 |
| 1h | 1 | 37,693 | 0.004 | 0.371 | 16,153 | 0.016 | 0.971 | 10,781 | -0.006 | -0.326 | 10,759 | -0.003 | -0.170 |
| 1h | 2 | 37,692 | 0.013 | 1.47 | 16,153 | -0.009 | -0.739 | 10,780 | 0.011 | 0.902 | 10,757 | 0.036 | 2.18 |
| 1h | 3 | 37,688 | -0.007 | -0.830 | 16,151 | -0.002 | -0.141 | 10,778 | 0.021 | 1.75 | 10,755 | -0.025 | -1.39 |
| 1h | 4 | 37,686 | -0.006 | -0.611 | 16,150 | 0.003 | 0.293 | 10,777 | -0.004 | -0.313 | 10,753 | -0.015 | -0.817 |
| 1h | 5 | 37,685 | -0.005 | -0.713 | 16,149 | -0.020 | -2.04 | 10,776 | 0.013 | 1.13 | 10,752 | 0.001 | 0.075 |
| 4h (within trading day) | 1 | 8,968 | 0.006 | 0.336 | 3,842 | 0.026 | 1.10 | 2,564 | -0.023 | -0.765 | 2,562 | -0.002 | -0.070 |
| 4h (within trading day) | 2 | 7,163 | -0.016 | -1.23 | 3,069 | -0.031 | -1.68 | 2,048 | 0.005 | 0.291 | 2,046 | -0.013 | -0.495 |
| 4h (within trading day) | 3 | 5,358 | -0.012 | -0.726 | 2,296 | -0.010 | -0.551 | 1,532 | -0.031 | -1.68 | 1,530 | -0.006 | -0.175 |
| 4h (within trading day) | 4 | 3,554 | -5.3e-04 | -0.024 | 1,523 | -0.040 | -1.84 | 1,016 | 0.037 | 1.46 | 1,015 | 0.018 | 0.375 |
| 4h (within trading day) | 5 | 1,750 | 0.045 | 1.04 | 750 | 0.080 | 1.51 | 500 | 0.009 | 0.151 | 500 | 0.015 | 0.158 |
| 1d | 1 | 1,699 | 0.027 | 0.947 | 727 | -0.004 | -0.103 | 485 | -0.063 | -1.35 | 485 | 0.089 | 1.66 |
| 1d | 2 | 1,691 | 6.6e-04 | 0.021 | 723 | -0.004 | -0.104 | 482 | 0.040 | 0.808 | 482 | -0.013 | -0.217 |
| 1d | 3 | 1,689 | 0.019 | 0.694 | 721 | 0.081 | 1.96 | 481 | -0.033 | -0.650 | 481 | -0.020 | -0.413 |
| 1d | 4 | 1,688 | -0.026 | -0.847 | 720 | 0.061 | 1.59 | 480 | -0.069 | -1.47 | 480 | -0.093 | -1.57 |
| 1d | 5 | 1,687 | -0.049 | -1.59 | 719 | 0.030 | 0.685 | 480 | -0.061 | -1.29 | 479 | -0.122 | -2.17 |


**Variance ratios VR(q) = Var(q-period return) / (q x Var(base return)), robust z* (Lo-MacKinlay, heteroskedasticity-robust)**

Cells tested (largest |t| expected by chance alone, independent cells): K=15: E[max|t|]=2.05, 95th pct 2.93; K=45: E[max|t|]=2.47, 95th pct 3.25.

VR<1: mean reversion at that scale relative to the base scale; VR>1: trending. z* tests VR=1. Trading-time series (roll / weekend gap returns removed) for 1m/5m/1h bases; the 1d base is true close-to-close and includes gaps. Overlapping windows; z* is robust to heteroskedasticity but NOT to the heavy tails of 2020.

| base | q | horizon | VR | z | VR_2015-17 | z_2015-17 | VR_2018-19 | z_2018-19 | VR_2020-21 | z_2020-21 | n_base |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1m | 5 | 5m | 0.941 | -10.5 | 0.952 | -6.33 | 0.948 | -7.81 | 0.929 | -6.76 | 2,475,682 |
| 1m | 15 | 15m | 0.910 | -9.34 | 0.935 | -4.71 | 0.923 | -6.71 | 0.884 | -6.68 | 2,475,682 |
| 1m | 30 | 30m | 0.901 | -7.91 | 0.931 | -3.77 | 0.914 | -5.56 | 0.870 | -5.81 | 2,475,682 |
| 1m | 60 | 1h | 0.893 | -6.80 | 0.923 | -3.33 | 0.918 | -3.98 | 0.856 | -5.11 | 2,475,682 |
| 5m | 3 | 15m | 0.959 | -5.62 | 0.975 | -2.83 | 0.963 | -4.33 | 0.943 | -3.98 | 495,460 |
| 5m | 12 | 1h | 0.938 | -4.12 | 0.969 | -1.61 | 0.953 | -2.37 | 0.905 | -3.33 | 495,460 |
| 5m | 48 | 4h | 0.946 | -2.12 | 0.985 | -0.465 | 0.960 | -1.15 | 0.906 | -1.96 | 495,460 |
| 5m | 276 | 1d (23h) | 0.937 | -1.33 | 0.969 | -0.512 | 0.946 | -0.829 | 0.905 | -1.05 | 495,460 |
| 1h | 4 | 4h | 1.02 | 0.797 | 1.01 | 0.511 | 1.01 | 0.370 | 1.02 | 0.525 | 41,316 |
| 1h | 23 | 1d (23h) | 1.01 | 0.165 | 0.999 | -0.010 | 1.01 | 0.127 | 1.02 | 0.190 | 41,316 |
| 1h | 115 | 1w (5d) | 1.09 | 0.982 | 1.09 | 0.843 | 0.956 | -0.326 | 1.14 | 0.751 | 41,316 |
| 1d | 2 | 2d | 1.03 | 0.966 | 0.997 | -0.080 | 0.938 | -1.37 | 1.09 | 1.70 | 1,806 |
| 1d | 5 | 1w | 1.05 | 0.773 | 1.07 | 0.963 | 0.899 | -0.984 | 1.07 | 0.599 | 1,806 |
| 1d | 10 | 2w | 1.00 | 0.020 | 1.22 | 1.83 | 0.797 | -1.29 | 0.853 | -0.787 | 1,806 |
| 1d | 21 | 1mo | 0.975 | -0.171 | 1.22 | 1.15 | 0.893 | -0.446 | 0.753 | -0.878 | 1,806 |


**Local scaling exponent H between scales (0.5 = random walk, >0.5 trending, <0.5 mean-reverting); 95% month-block bootstrap CI**

Cells tested (largest |t| expected by chance alone, independent cells): K=6: E[max|t|]=1.65, 95th pct 2.63; K=18: E[max|t|]=2.12, 95th pct 2.98.

H = 0.5 * d log E[r^2(q)] / d log q on non-overlapping q-minute returns in trading time. 2,000 bootstrap draws over calendar months (84 blocks; 24-36 per sub-period). Intraday volatility seasonality inflates H between scales that straddle session changes (e.g. 1h-4h), so H>0.5 there is partly a clock effect, not trending.

| band | H_all | ci_lo_all | ci_hi_all | H_2015-17 | ci_lo_2015-17 | ci_hi_2015-17 | H_2018-19 | ci_lo_2018-19 | ci_hi_2018-19 | H_2020-21 | ci_lo_2020-21 | ci_hi_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1m-5m | 0.483 | 0.478 | 0.488 | 0.489 | 0.482 | 0.495 | 0.484 | 0.480 | 0.489 | 0.478 | 0.471 | 0.486 |
| 5m-15m | 0.483 | 0.473 | 0.493 | 0.485 | 0.477 | 0.493 | 0.486 | 0.476 | 0.497 | 0.480 | 0.461 | 0.503 |
| 15m-1h | 0.498 | 0.491 | 0.505 | 0.504 | 0.495 | 0.514 | 0.494 | 0.480 | 0.506 | 0.494 | 0.482 | 0.506 |
| 1h-4h | 0.501 | 0.485 | 0.520 | 0.504 | 0.478 | 0.536 | 0.528 | 0.506 | 0.546 | 0.486 | 0.465 | 0.507 |
| 4h-1d | 0.494 | 0.467 | 0.520 | 0.486 | 0.438 | 0.524 | 0.491 | 0.466 | 0.516 | 0.503 | 0.462 | 0.543 |
| 1d-1w | 0.538 | 0.476 | 0.591 | 0.555 | 0.489 | 0.610 | 0.429 | 0.295 | 0.529 | 0.556 | 0.432 | 0.642 |


**Findings.**

- **Below one hour gold mean-reverts slightly; from one hour to one month it is a random walk.** Lag-1 autocorrelation: 1m -0.021 (t=-8.1), 5m -0.032 (t=-6.3), 15m -0.018 (t=-2.9), then 1h +0.004 (t=0.4),
  4h +0.006 (t=0.3), 1d +0.027 (t=0.9). The 1m and 5m values are negative in each of the three sub-periods (5m: -0.022, -0.024, -0.044; the 2020-21 value is the strongest).
- **Variance ratios agree**: relative to 1-minute variance, VR(5m)=0.94, VR(15m)=0.91, VR(1h)=0.89 (z*=-6.8, robust to heteroskedasticity); relative to the 5-minute base VR(1h)=0.94 (z*=-4.1), VR(4h)=0.95 (z*=-2.1), VR(1d)=0.94 (z*=-1.3); from the hourly base
  VR(4h)=1.015, VR(1d)=1.007, VR(1w)=1.09 (z*=1.0); from the daily base VR(2d)=1.03, VR(1w)=1.05, VR(2w)=1.00, VR(1mo)=0.98, all |z*|<1.
- **Hurst-style scaling** (month-block bootstrap): H=0.483 (95% CI 0.478-0.488) between 1 and 5 minutes, 0.483 (0.473-0.493) between 5 and 15 minutes, 0.498 (0.491-0.505) between 15 and 60 minutes, 0.501 (0.485-0.520) between 1 and 4 hours,
  0.494 (0.467-0.520) between 4 hours and a day, **0.538 (0.476-0.591) between a day and a week** (not distinguishable from 0.5). In 2018-19 the 1h-4h band is 0.528 (0.506-0.546): a one-sub-period departure, partly a clock effect (volatility seasonality straddling session boundaries).
  So: **mean-reverting only below 15 minutes (H about 0.48), random-walk above; no scale shows trending with uncertainty excluding zero.**
- Economic size of the sub-hour reversal is small (section 2.3 and ranked fact 6): after the largest 10% of 5-minute falls the next bar returns +0.32 bps (t=8.6, stable +0.18/+0.32/+0.46 across sub-periods), after the largest 1% of falls +1.0 bps; after rises the reversal is weaker (-0.23 bps, -0.42 bps for the top 1%).

### 2.1 Sign persistence by session and volatility regime

**Lag-1 autocorrelation of 15-minute returns by session and trailing volatility regime (consecutive bars inside one session)**

Cells tested (largest |t| expected by chance alone, independent cells): K=15: E[max|t|]=2.05, 95th pct 2.93; K=45: E[max|t|]=2.47, 95th pct 3.25.

Regime = tercile of the previous 5 days' realised variance ranked against the previous 250 days (causal). p_same_sign = share of consecutive 15m bars with equal sign (50% = none). The row regime='all' is a summary and is excluded from the cell count.

| session | regime | n | rho1 | t | p_same_sign | n_2015-17 | rho1_2015-17 | t_2015-17 | n_2018-19 | rho1_2018-19 | t_2018-19 | n_2020-21 | rho1_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| roll | low | 4,274 | -0.164 | -1.11 | 0.467 | 2,206 | -0.139 | -2.01 | 1,008 | -0.128 | -3.25 | 1,060 | -0.172 | -0.889 |
| roll | mid | 3,308 | 0.047 | 0.864 | 0.485 | 1,146 | 0.020 | 0.518 | 956 | -0.024 | -0.573 | 1,206 | 0.083 | 0.826 |
| roll | high | 2,849 | -0.102 | -2.37 | 0.469 | 894 | -0.081 | -1.29 | 1,128 | -0.068 | -1.07 | 827 | -0.121 | -1.81 |
| roll | all | 10,801 | -0.099 | -1.45 | 0.474 | 4,616 | -0.065 | -1.92 | 3,092 | -0.068 | -1.75 | 3,093 | -0.118 | -1.11 |
| asia | low | 19,490 | 0.007 | 0.381 | 0.481 | 10,062 | 0.020 | 0.738 | 4,585 | 0.015 | 0.840 | 4,843 | -0.021 | -0.619 |
| asia | mid | 14,991 | -0.030 | -2.02 | 0.476 | 5,181 | -0.032 | -1.32 | 4,367 | 0.003 | 0.092 | 5,443 | -0.040 | -1.77 |
| asia | high | 12,961 | 0.035 | 1.60 | 0.481 | 4,059 | 0.026 | 0.528 | 5,116 | 0.034 | 1.34 | 3,786 | 0.042 | 1.40 |
| asia | all | 49,203 | 0.010 | 0.866 | 0.480 | 21,063 | 0.009 | 0.436 | 14,068 | 0.022 | 1.35 | 14,072 | 0.007 | 0.381 |
| london | low | 13,393 | -0.040 | -2.37 | 0.467 | 6,954 | -0.070 | -2.89 | 3,140 | 0.023 | 1.07 | 3,299 | -0.024 | -0.752 |
| london | mid | 10,383 | -0.043 | -1.39 | 0.470 | 3,605 | -0.012 | -0.419 | 2,992 | -0.004 | -0.188 | 3,786 | -0.074 | -1.32 |
| london | high | 8,889 | -0.033 | -1.93 | 0.474 | 2,795 | -0.025 | -1.02 | 3,532 | -0.036 | -1.63 | 2,562 | -0.036 | -1.28 |
| london | all | 33,802 | -0.037 | -2.98 | 0.469 | 14,491 | -0.035 | -2.36 | 9,664 | -0.014 | -1.02 | 9,647 | -0.046 | -1.96 |
| overlap | low | 10,725 | 0.022 | 1.59 | 0.476 | 5,550 | 0.040 | 1.92 | 2,520 | 0.009 | 0.409 | 2,655 | 7.9e-04 | 0.033 |
| overlap | mid | 8,257 | -0.004 | -0.261 | 0.484 | 2,860 | -4.1e-04 | -0.013 | 2,400 | -0.004 | -0.164 | 2,997 | -0.007 | -0.306 |
| overlap | high | 7,120 | -0.017 | -0.861 | 0.480 | 2,235 | 0.008 | 0.297 | 2,820 | -0.031 | -0.901 | 2,065 | -0.024 | -0.712 |
| overlap | all | 27,047 | 5.6e-04 | 0.055 | 0.479 | 11,590 | 0.022 | 1.59 | 7,740 | -0.016 | -0.787 | 7,717 | -0.013 | -0.720 |
| nypm | low | 13,185 | -0.016 | -0.947 | 0.465 | 6,858 | -0.009 | -0.402 | 3,044 | -0.023 | -0.568 | 3,283 | -0.027 | -0.875 |
| nypm | mid | 10,233 | -0.045 | -2.80 | 0.479 | 3,540 | -0.006 | -0.229 | 2,996 | -0.076 | -2.01 | 3,697 | -0.067 | -2.78 |
| nypm | high | 8,891 | -0.072 | -2.73 | 0.480 | 2,785 | -1.0e-03 | -0.027 | 3,529 | -0.030 | -0.886 | 2,577 | -0.122 | -2.77 |
| nypm | all | 33,473 | -0.051 | -3.63 | 0.474 | 14,347 | -0.012 | -0.749 | 9,569 | -0.037 | -1.68 | 9,557 | -0.095 | -3.33 |


- At 15 minutes the NY afternoon is the most mean-reverting session (-0.051, t=-3.6; -0.095 in 2020-21), London next (-0.037, t=-3.0), Asia and the overlap about zero. By volatility regime (causal terciles of trailing 5-day variance) the NY afternoon is -0.016 (low), -0.045 (mid), -0.072 (high): reversal grows with volatility (t=-2.7 in the high tercile; 2020-21 -0.122, t=-2.8), but the sign changes across sub-periods
  in several cells and 2015-17 shows none in the NY afternoon (-0.012). One-sub-period: roll/low (rho=-0.13, t=-3.3 in 2018-19; negative in all three sub-periods, 4,274 bars).
- Probability that the next 15-minute bar has the same sign as the last is 46.5-48.5% in every session and regime (never above 50%; zero-return ties are only 0.4% of bars).

**Lag-1 return autocorrelation by session at 1m, 5m, 1h**

Cells tested (largest |t| expected by chance alone, independent cells): K=14: E[max|t|]=2.02, 95th pct 2.91; K=42: E[max|t|]=2.45, 95th pct 3.23.

Consecutive bars inside the same session only.

| tf | session | n | rho1 | t | n_2015-17 | rho1_2015-17 | t_2015-17 | n_2018-19 | rho1_2018-19 | t_2018-19 | n_2020-21 | rho1_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1m | roll | 212,002 | -0.019 | -0.779 | 90,795 | -0.022 | -1.68 | 60,391 | -0.011 | -0.644 | 60,816 | -0.019 | -0.466 |
| 1m | asia | 763,064 | -0.019 | -3.19 | 326,746 | -0.016 | -1.26 | 218,048 | -0.032 | -5.31 | 218,270 | -0.018 | -2.90 |
| 1m | london | 532,280 | -0.029 | -5.39 | 228,181 | -0.013 | -2.24 | 152,166 | -0.038 | -6.65 | 151,933 | -0.040 | -3.77 |
| 1m | overlap | 430,991 | -0.014 | -4.01 | 184,678 | -0.011 | -1.81 | 123,306 | -0.023 | -3.88 | 123,007 | -0.015 | -2.51 |
| 1m | nypm | 526,471 | -0.032 | -6.64 | 225,752 | -0.024 | -3.48 | 150,170 | -0.036 | -4.84 | 150,549 | -0.037 | -4.21 |
| 5m | roll | 39,612 | -0.066 | -1.03 | 16,933 | -0.050 | -3.06 | 11,332 | -0.046 | -1.81 | 11,347 | -0.079 | -0.706 |
| 5m | asia | 151,224 | -0.024 | -2.51 | 64,734 | -0.023 | -1.18 | 43,242 | -0.006 | -0.649 | 43,248 | -0.032 | -2.84 |
| 5m | london | 105,018 | -0.038 | -4.20 | 45,019 | -0.026 | -2.85 | 30,024 | -0.036 | -4.05 | 29,975 | -0.049 | -2.73 |
| 5m | overlap | 84,758 | -0.024 | -3.37 | 36,317 | -0.013 | -1.32 | 24,252 | -0.021 | -1.89 | 24,189 | -0.035 | -2.72 |
| 5m | nypm | 103,988 | -0.044 | -5.04 | 44,558 | -0.029 | -2.83 | 29,727 | -0.032 | -2.26 | 29,703 | -0.062 | -3.63 |
| 1h | asia | 10,947 | 0.020 | 0.621 | 4,686 | 0.079 | 1.16 | 3,130 | -0.027 | -0.927 | 3,131 | -0.024 | -0.714 |
| 1h | london | 7,097 | 0.020 | 0.599 | 3,043 | -0.001 | -0.052 | 2,029 | -0.014 | -0.584 | 2,025 | 0.048 | 0.721 |
| 1h | overlap | 5,408 | 0.024 | 1.04 | 2,319 | 6.6e-04 | 0.022 | 1,548 | 0.025 | 0.458 | 1,541 | 0.043 | 1.12 |
| 1h | nypm | 7,032 | -0.036 | -1.71 | 3,017 | 0.026 | 0.947 | 2,011 | -0.049 | -1.47 | 2,004 | -0.106 | -2.39 |


### 2.2 Session-to-session and daily dependence

**Does one session's return predict the next session's return (same trading day)? correlation, robust t**

Cells tested (largest |t| expected by chance alone, independent cells): K=10: E[max|t|]=1.88, 95th pct 2.80; K=30: E[max|t|]=2.32, 95th pct 3.14.

day_prev = previous trading day's close-to-close return. Returns in bps; robust (White-type) se for the correlation.

| predictor | target | n | corr | t | beta_bps_per_bp | n_2015-17 | corr_2015-17 | t_2015-17 | n_2018-19 | corr_2018-19 | t_2018-19 | n_2020-21 | corr_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| roll | asia | 1,749 | -0.066 | -1.03 | -0.139 | 749 | 6.1e-04 | 0.005 | 500 | -0.112 | -1.81 | 500 | -0.113 | -1.13 |
| asia | london | 1,749 | 0.011 | 0.241 | 0.010 | 749 | -0.066 | -1.61 | 500 | -0.034 | -0.770 | 500 | 0.108 | 1.10 |
| london | overlap | 1,749 | 0.002 | 0.042 | 0.003 | 749 | 0.028 | 0.647 | 500 | 0.021 | 0.445 | 500 | -0.027 | -0.261 |
| overlap | nypm | 1,749 | 0.006 | 0.221 | 0.004 | 749 | -0.011 | -0.298 | 500 | 0.002 | 0.048 | 500 | 0.029 | 0.469 |
| roll | london | 1,749 | 0.023 | 0.536 | 0.047 | 749 | 0.074 | 1.15 | 500 | -0.098 | -1.89 | 500 | 0.027 | 0.362 |
| asia | overlap | 1,749 | 0.014 | 0.391 | 0.021 | 749 | 0.010 | 0.250 | 500 | -0.042 | -0.877 | 500 | 0.042 | 0.567 |
| london | nypm | 1,749 | 3.0e-04 | 0.010 | 2.9e-04 | 749 | -0.032 | -0.796 | 500 | 0.007 | 0.164 | 500 | 0.034 | 0.498 |
| day_prev | roll | 1,747 | 0.015 | 0.345 | 0.003 | 747 | -0.023 | -0.387 | 500 | 0.009 | 0.111 | 500 | 0.048 | 0.645 |
| day_prev | asia | 1,747 | -0.064 | -1.95 | -0.028 | 747 | -0.026 | -0.710 | 500 | -0.069 | -1.33 | 500 | -0.101 | -1.49 |
| day_prev | london | 1,747 | 0.072 | 1.85 | 0.030 | 747 | -0.005 | -0.117 | 500 | 0.012 | 0.247 | 500 | 0.163 | 2.05 |


**Daily return autocorrelation, lags 1-20 trading days**

Cells tested (largest |t| expected by chance alone, independent cells): K=7: E[max|t|]=1.72, 95th pct 2.68; K=21: E[max|t|]=2.19, 95th pct 3.03.

| lag_days | n | rho | t | n_2015-17 | rho_2015-17 | t_2015-17 | n_2018-19 | rho_2018-19 | t_2018-19 | n_2020-21 | rho_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1,699 | 0.027 | 0.947 | 727 | -0.004 | -0.103 | 485 | -0.063 | -1.35 | 485 | 0.089 | 1.66 |
| 2 | 1,691 | 6.6e-04 | 0.021 | 723 | -0.004 | -0.104 | 482 | 0.040 | 0.808 | 482 | -0.013 | -0.217 |
| 3 | 1,689 | 0.019 | 0.694 | 721 | 0.081 | 1.96 | 481 | -0.033 | -0.650 | 481 | -0.020 | -0.413 |
| 4 | 1,688 | -0.026 | -0.847 | 720 | 0.061 | 1.59 | 480 | -0.069 | -1.47 | 480 | -0.093 | -1.57 |
| 5 | 1,687 | -0.049 | -1.59 | 719 | 0.030 | 0.685 | 480 | -0.061 | -1.29 | 479 | -0.122 | -2.17 |
| 10 | 1,682 | -0.018 | -0.645 | 714 | -0.016 | -0.407 | 476 | -0.032 | -0.703 | 474 | -0.015 | -0.298 |
| 20 | 1,680 | -0.037 | -1.30 | 708 | -0.031 | -0.709 | 467 | 0.025 | 0.536 | 468 | -0.070 | -1.43 |


- No session's return predicts the next session's (largest |t|=1.95; 10 cells, 30 with sub-periods, largest sub-period |t|=2.05). Previous-day return versus the next day's London-morning return: +0.07 (t=1.85) overall, +0.16 (t=2.05) only in 2020-21.
- Daily autocorrelations at lags 1-20 are all within noise (largest |t|=1.6; 2020-21 lag 5 is -0.12, t=-2.2, one sub-period).

### 2.3 Size of the sub-hour reversal in bps

**Mean return of the NEXT bar after a small / large bar return (bps): sub-hour reversal in numbers**

Cells tested (largest |t| expected by chance alone, independent cells): K=15: E[max|t|]=2.05, 95th pct 2.93.

Compare the 'mean NEXT bar return' column with a round-trip cost of 2-4 bps. Next-bar returns after large moves are signed (a positive number after a fall means a bounce). t clusters by trading day.

| bar | last bar return | n | mean last bar (bps) | mean NEXT bar return (bps) | t | reversal per unit of last move | next_2015-17 | next_2018-19 | next_2020-21 |
|---|---|---|---|---|---|---|---|---|---|
| 1m | bottom 1% (largest falls) | 24,721 | -10.6 | 0.279 | 4.98 | 0.026 | 0.196 | 0.504 | 0.280 |
| 1m | bottom 10% | 247,203 | -4.21 | 0.073 | 8.32 | 0.017 | 0.052 | 0.129 | 0.067 |
| 1m | middle 80% | 1,977,615 | 0.003 | -0.001 | -1.03 | 0.425 | 1.2e-04 | -0.003 | -0.003 |
| 1m | top 10% | 247,203 | 4.19 | -0.056 | -7.06 | 0.013 | -0.050 | -0.079 | -0.049 |
| 1m | top 1% (largest rises) | 24,721 | 10.4 | -0.116 | -2.45 | 0.011 | 0.024 | -0.282 | -0.178 |
| 5m | bottom 1% (largest falls) | 4,919 | -23.3 | 1.00 | 4.98 | 0.043 | 0.782 | 0.681 | 1.23 |
| 5m | bottom 10% | 49,182 | -9.26 | 0.316 | 8.62 | 0.034 | 0.179 | 0.317 | 0.463 |
| 5m | middle 80% | 393,449 | 0.013 | -0.008 | -1.10 | 0.596 | 8.5e-04 | -0.014 | -0.014 |
| 5m | top 10% | 49,182 | 9.18 | -0.234 | -6.58 | 0.026 | -0.179 | -0.083 | -0.368 |
| 5m | top 1% (largest rises) | 4,919 | 22.3 | -0.416 | -2.25 | 0.019 | -0.130 | 0.153 | -0.787 |
| 15m | bottom 1% (largest falls) | 1,616 | -40.1 | 0.246 | 0.481 | 0.006 | 0.302 | -1.29 | 0.609 |
| 15m | bottom 10% | 16,154 | -15.9 | 0.412 | 4.01 | 0.026 | 0.277 | 0.281 | 0.627 |
| 15m | middle 80% | 129,231 | 0.035 | -0.049 | -2.25 | 1.38 | -0.050 | -0.018 | -0.082 |
| 15m | top 10% | 16,154 | 15.7 | -2.6e-04 | -0.003 | 1.6e-05 | 0.146 | 0.011 | -0.160 |
| 15m | top 1% (largest rises) | 1,616 | 38.2 | -0.453 | -0.982 | 0.012 | 0.641 | -1.16 | -1.22 |


**What this suggests testing.** (1) Do not chase the last 5-minute extreme: entries in the direction of a large 1-5 minute move face a small negative drift (about 0.2-1.0 bps), relevant to execution timing and for stop placement.
(2) Mean-reversion strategies at 1-15 minutes have a statistical basis but a gross edge of about 0.3-1 bp per trade against 2-4 bps of cost: only worth testing combined with something that raises the
size of the expected move (for example the 08:00-11:00 NY block, or a volatility-regime filter).
(3) For anything holding more than an hour, assume a random walk: skill must come from selection of when to be exposed, not from extrapolation.

**What this says is not there.** No trend persistence at any scale from 1 hour to 1 month (the 1d-1w point estimate is 0.54 with a confidence interval spanning 0.48-0.59); no session-to-session momentum or reversal; no daily
autocorrelation; no sign persistence above 50% anywhere.

---

## 3. Volatility

### 3.1 Clustering and seasonality

**Volatility clustering: autocorrelation of daily volatility proxies (robust t)**

Cells tested (largest |t| expected by chance alone, independent cells): K=28: E[max|t|]=2.30, 95th pct 3.12; K=84: E[max|t|]=2.69, 95th pct 3.43.

Complete trading days; consecutive rows (holiday gaps ignored). Squared returns are dominated by few days, so their ACF is the least reliable.

| series | lag_days | n | rho | t | n_2015-17 | rho_2015-17 | t_2015-17 | n_2018-19 | rho_2018-19 | t_2018-19 | n_2020-21 | rho_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| log realised variance (5m) | 1 | 1,748 | 0.689 | 16.7 | 748 | 0.544 | 11.8 | 499 | 0.578 | 9.00 | 499 | 0.723 | 8.45 |
| log realised variance (5m) | 2 | 1,747 | 0.634 | 16.4 | 747 | 0.488 | 10.9 | 498 | 0.501 | 8.46 | 498 | 0.645 | 8.20 |
| log realised variance (5m) | 3 | 1,746 | 0.610 | 16.2 | 746 | 0.473 | 11.2 | 497 | 0.484 | 8.13 | 497 | 0.592 | 7.83 |
| log realised variance (5m) | 5 | 1,744 | 0.562 | 15.2 | 744 | 0.415 | 10.9 | 495 | 0.445 | 7.96 | 495 | 0.526 | 6.88 |
| log realised variance (5m) | 10 | 1,739 | 0.507 | 15.3 | 739 | 0.399 | 10.3 | 490 | 0.362 | 6.63 | 490 | 0.413 | 6.58 |
| log realised variance (5m) | 20 | 1,729 | 0.424 | 15.1 | 729 | 0.341 | 9.83 | 480 | 0.335 | 5.76 | 480 | 0.172 | 3.10 |
| log realised variance (5m) | 60 | 1,689 | 0.208 | 8.22 | 689 | 0.209 | 6.33 | 440 | 0.035 | 0.717 | 440 | -0.040 | -0.818 |
| log daily range | 1 | 1,748 | 0.312 | 10.3 | 748 | 0.164 | 4.59 | 499 | 0.228 | 4.69 | 499 | 0.355 | 5.58 |
| log daily range | 2 | 1,747 | 0.351 | 11.7 | 747 | 0.234 | 6.30 | 498 | 0.224 | 4.78 | 498 | 0.405 | 6.60 |
| log daily range | 3 | 1,746 | 0.316 | 11.3 | 746 | 0.215 | 5.74 | 497 | 0.228 | 5.13 | 497 | 0.311 | 5.74 |
| log daily range | 5 | 1,744 | 0.301 | 10.7 | 744 | 0.182 | 5.11 | 495 | 0.214 | 4.56 | 495 | 0.323 | 5.68 |
| log daily range | 10 | 1,739 | 0.284 | 10.3 | 739 | 0.215 | 5.67 | 490 | 0.216 | 4.90 | 490 | 0.223 | 4.28 |
| log daily range | 20 | 1,729 | 0.234 | 9.58 | 729 | 0.203 | 5.64 | 480 | 0.138 | 2.87 | 480 | 0.087 | 1.84 |
| log daily range | 60 | 1,689 | 0.090 | 3.62 | 689 | 0.097 | 2.58 | 440 | -0.009 | -0.189 | 440 | -0.001 | -0.030 |
| \|daily return\| | 1 | 1,747 | 0.034 | 1.07 | 747 | -0.029 | -0.861 | 499 | -0.011 | -0.238 | 499 | 0.048 | 0.812 |
| \|daily return\| | 2 | 1,746 | 0.113 | 3.50 | 746 | -0.004 | -0.113 | 498 | 0.059 | 1.10 | 498 | 0.184 | 3.10 |
| \|daily return\| | 3 | 1,745 | 0.090 | 3.44 | 745 | 0.083 | 2.21 | 497 | 0.078 | 1.72 | 497 | 0.053 | 1.19 |
| \|daily return\| | 5 | 1,743 | 0.087 | 2.78 | 743 | 0.049 | 1.23 | 495 | 0.028 | 0.577 | 495 | 0.091 | 1.64 |
| \|daily return\| | 10 | 1,738 | 0.090 | 3.16 | 738 | 0.069 | 1.98 | 490 | 0.068 | 1.47 | 490 | 0.069 | 1.34 |
| \|daily return\| | 20 | 1,728 | 0.074 | 2.69 | 728 | 0.058 | 1.45 | 480 | -0.012 | -0.229 | 480 | 0.058 | 1.26 |
| \|daily return\| | 60 | 1,688 | 0.016 | 0.678 | 688 | 0.052 | 1.19 | 440 | -0.052 | -1.000 | 440 | -0.022 | -0.506 |


**Intraday volatility clustering: autocorrelation of seasonally adjusted |15-minute return|**

Cells tested (largest |t| expected by chance alone, independent cells): K=6: E[max|t|]=1.65, 95th pct 2.63; K=18: E[max|t|]=2.12, 95th pct 2.98.

Absolute return divided by its mean for the same New York 15-minute slot. Lag 92 is about one trading day. Lags that straddle a market closure pair with NaN-free neighbours only when the chain of bars is complete in the raw index (approximate).

| lag_15m_bars | approx_lag | n | rho | t | n_2015-17 | rho_2015-17 | t_2015-17 | n_2018-19 | rho_2018-19 | t_2018-19 | n_2020-21 | rho_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 15 min | 161,539 | 0.260 | 19.1 | 69,198 | 0.229 | 13.1 | 46,196 | 0.183 | 16.8 | 46,145 | 0.277 | 11.1 |
| 2 | 30 min | 161,536 | 0.223 | 22.9 | 69,196 | 0.193 | 11.3 | 46,194 | 0.158 | 16.8 | 46,144 | 0.235 | 15.8 |
| 4 | 60 min | 161,539 | 0.195 | 18.2 | 69,194 | 0.167 | 6.95 | 46,193 | 0.121 | 15.3 | 46,146 | 0.207 | 18.1 |
| 8 | 120 min | 161,532 | 0.162 | 20.0 | 69,191 | 0.133 | 8.92 | 46,186 | 0.097 | 13.7 | 46,141 | 0.171 | 14.4 |
| 16 | 240 min | 161,521 | 0.145 | 24.9 | 69,182 | 0.102 | 11.8 | 46,178 | 0.088 | 13.4 | 46,131 | 0.160 | 16.6 |
| 92 | 1380 min | 163,185 | 0.123 | 24.2 | 69,850 | 0.072 | 16.3 | 46,600 | 0.072 | 12.2 | 46,553 | 0.142 | 14.6 |


- Daily realised variance is highly persistent: lag-1 autocorrelation of log RV is 0.69 (t=16.7), 0.56 at 5 days, 0.42 at 20 days and 0.21 at 60 days; the long tail is a discovery-period feature of 2015-17 (0.21 at lag 60) and absent later (0.04, -0.04).
  A single AR(1) (coefficient 0.69, half-life 1.8 days) understates the memory: the 20-day autocorrelation (0.42) is far above 0.69^20.
- Intraday: seasonally adjusted |15-minute returns| have autocorrelation 0.26 at 15 minutes, 0.16 at two hours and 0.12 one trading day later (t about 24; all three sub-periods). Absolute and squared **daily returns** cluster far less (lag-2 0.11) than log RV; use realised measures.

Intraday variance profile in 30-minute NY slots (slots with share >= 1.5x or <= 0.5x of a flat share; all 46 slots are in the CSV):

**Intraday variance profile: share of the day's realised variance by New York 30-minute slot (1.0 = flat share)**

Cells tested (largest |t| expected by chance alone, independent cells): K=46: E[max|t|]=2.48, 95th pct 3.26; K=138: E[max|t|]=2.85, 95th pct 3.56.

Slots start at 18:00 NY. The profile is very stable across sub-periods (see rel_* columns).

| slot_NY | n_days | rel_variance_share | t_vs_flat | rel_2015-17 | rel_2018-19 | rel_2020-21 |
|---|---|---|---|---|---|---|
| 00:00 | 1,749 | 0.284 | -60.6 | 0.293 | 0.266 | 0.288 |
| 00:30 | 1,749 | 0.412 | -26.3 | 0.392 | 0.401 | 0.455 |
| 01:00 | 1,749 | 0.439 | -31.9 | 0.377 | 0.473 | 0.499 |
| 08:00 | 1,747 | 2.31 | 17.5 | 2.35 | 2.22 | 2.34 |
| 08:30 | 1,747 | 3.35 | 19.4 | 3.50 | 3.28 | 3.21 |
| 09:00 | 1,748 | 2.43 | 19.4 | 2.51 | 2.32 | 2.40 |
| 09:30 | 1,749 | 3.12 | 22.6 | 2.94 | 2.73 | 3.76 |
| 10:00 | 1,749 | 2.96 | 23.5 | 2.85 | 2.81 | 3.29 |
| 10:30 | 1,749 | 2.08 | 19.7 | 2.03 | 1.92 | 2.31 |
| 11:00 | 1,749 | 1.73 | 14.4 | 1.64 | 1.85 | 1.73 |
| 16:00 | 1,749 | 0.340 | -47.3 | 0.372 | 0.331 | 0.301 |
| 16:30 | 1,749 | 0.338 | -40.3 | 0.364 | 0.278 | 0.361 |
| 18:00 | 1,745 | 0.480 | -13.2 | 0.490 | 0.429 | 0.515 |
| 18:30 | 1,744 | 0.417 | -25.2 | 0.402 | 0.362 | 0.494 |
| 19:00 | 1,748 | 0.473 | -20.3 | 0.542 | 0.415 | 0.428 |
| 19:30 | 1,748 | 0.449 | -30.9 | 0.467 | 0.465 | 0.407 |
| 22:00 | 1,749 | 0.492 | -30.8 | 0.468 | 0.483 | 0.537 |
| 22:30 | 1,749 | 0.429 | -31.8 | 0.417 | 0.427 | 0.449 |
| 23:00 | 1,749 | 0.369 | -33.7 | 0.364 | 0.348 | 0.398 |
| 23:30 | 1,749 | 0.277 | -52.8 | 0.311 | 0.261 | 0.241 |


- Peaks: 08:30 NY (3.35x flat), 09:30 (3.12x), 10:00 (2.96x), 09:00 (2.43x), 08:00 (2.31x), 10:30 (2.08x), 11:00 (1.73x); 03:00 NY (London open, 1.20x) is a minor peak. Troughs: 00:00 and 23:30 NY (0.28x), 16:00-16:30 NY (0.34x), 18:30 NY (0.42x).
  The profile is the same in all three sub-periods (correlations 0.99, 0.97, 0.96); the 08:00 slot is already 2.3x flat (pre-release positioning and, plausibly, the 08:20 NY COMEX floor open; not verifiable from this data), well before the 08:30 release itself.
- **Clock check.** The US-data spike stays at 08:30 New York time in the 119 days when London is 4h (not 5h) ahead, and does not move to 07:30 (about 1.0x):

**Clock check: the US-data spike sits at 08:30 New York time whether or not London is 4h or 5h ahead**

If vendor timestamps followed a fixed UTC offset the spike would move one hour against the New York clock in the offset-4h weeks.

| days | n_days | rel_share_NY_08:30 | rel_share_NY_09:30 | rel_share_NY_07:30 | ratio_0830_over_0930 |
|---|---|---|---|---|---|
| NY-London offset 5h (usual) | 1,630 | 3.41 | 3.12 | 1.00 | 1.09 |
| offset 4h (US on summer time, UK not) | 119 | 2.59 | 3.04 | 0.985 | 0.852 |


(The lower 08:30/09:30 ratio in the 4h-offset weeks reflects heavy non-US-data days such as March 2020; the spike stays at 2.6x flat there.)

### 3.2 Forecasting realised volatility out of sample

**Out-of-sample forecast of next trading day's log realised variance (benchmark: expanding mean of log RV)**

Cells tested (largest |t| expected by chance alone, independent cells): K=6: E[max|t|]=1.65, 95th pct 2.63; K=18: E[max|t|]=2.12, 95th pct 2.98.

R2_oos = 1 - SSE(model)/SSE(expanding mean). Origins 2017-01 .. 2021-12 (training window grows from 2015; HAR coefficients refit every 21 days). t_DM = Diebold-Mariano style t of the squared-error difference vs the benchmark (Newey-West, 10 lags). Raw log forecasts of naive/EWMA/trailing means carry a level bias, which lowers their R2; HAR re-estimates the level.

| model | n | R2_oos | n_2017 | R2_oos_2017 | n_2018-19 | R2_oos_2018-19 | n_2020-21 | R2_oos_2020-21 | t_DM | t_DM_2017 | t_DM_2018-19 | t_DM_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| expanding_mean | 1,249 | 0.000 | 250 | 0.000 | 500 | 0.000 | 499 | 0.000 | - | - | - | - |
| naive_1d | 1,249 | 0.500 | 250 | 0.410 | 500 | 0.352 | 499 | 0.617 | 3.86 | 3.45 | 4.15 | 2.61 |
| ewma094 | 1,249 | 0.514 | 250 | 0.613 | 500 | 0.465 | 499 | 0.508 | 4.40 | 6.99 | 6.36 | 2.34 |
| mean_5d | 1,249 | 0.573 | 250 | 0.600 | 500 | 0.493 | 499 | 0.609 | 4.49 | 6.05 | 6.63 | 2.57 |
| mean_22d | 1,249 | 0.505 | 250 | 0.627 | 500 | 0.459 | 499 | 0.489 | 4.42 | 7.29 | 6.02 | 2.31 |
| HAR | 1,249 | 0.627 | 250 | 0.626 | 500 | 0.555 | 499 | 0.668 | 5.21 | 6.60 | 7.86 | 3.01 |
| HAR+range | 1,249 | 0.627 | 250 | 0.625 | 500 | 0.555 | 499 | 0.668 | 5.20 | 6.63 | 7.86 | 3.00 |


**Out-of-sample forecast of a session's log realised variance, information set = start of that session**

Cells tested (largest |t| expected by chance alone, independent cells): K=12: E[max|t|]=1.96, 95th pct 2.86; K=36: E[max|t|]=2.39, 95th pct 3.19.

Benchmark: expanding mean of that session's log RV (a pure seasonal constant). 'preceding session' = the session just before on the same day (roll->asia, asia->london, london->overlap, overlap->nypm). Origins 2017-2021.

| session | model | n | R2_oos | n_2017 | R2_oos_2017 | n_2018-19 | R2_oos_2018-19 | n_2020-21 | R2_oos_2020-21 | t_DM | t_DM_2017 | t_DM_2018-19 | t_DM_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| asia | seasonal_mean | 1,246 | 0.000 | 248 | 0.000 | 499 | 0.000 | 499 | 0.000 | - | - | - | - |
| asia | same_session_yesterday | 1,246 | 0.449 | 248 | 0.425 | 499 | 0.341 | 499 | 0.515 | 3.78 | 3.55 | 3.08 | 2.43 |
| asia | same_session_5d_mean | 1,246 | 0.549 | 248 | 0.587 | 499 | 0.475 | 499 | 0.574 | 4.70 | 5.34 | 4.47 | 2.73 |
| asia | OLS(prev day, same session 5d, preceding session) | 1,246 | 0.682 | 248 | 0.614 | 499 | 0.604 | 499 | 0.749 | 5.62 | 5.98 | 5.67 | 3.45 |
| london | seasonal_mean | 1,250 | 0.000 | 250 | 0.000 | 500 | 0.000 | 500 | 0.000 | - | - | - | - |
| london | same_session_yesterday | 1,250 | 0.370 | 250 | 0.410 | 500 | 0.071 | 500 | 0.492 | 3.62 | 2.79 | 0.738 | 2.93 |
| london | same_session_5d_mean | 1,250 | 0.494 | 250 | 0.522 | 500 | 0.324 | 500 | 0.560 | 4.89 | 3.48 | 3.93 | 3.35 |
| london | OLS(prev day, same session 5d, preceding session) | 1,250 | 0.655 | 250 | 0.626 | 500 | 0.503 | 500 | 0.735 | 6.02 | 5.16 | 6.08 | 4.02 |
| overlap | seasonal_mean | 1,246 | 0.000 | 250 | 0.000 | 500 | 0.000 | 496 | 0.000 | - | - | - | - |
| overlap | same_session_yesterday | 1,246 | 0.106 | 250 | -0.053 | 500 | -0.103 | 496 | 0.325 | 1.11 | -0.429 | -1.16 | 1.79 |
| overlap | same_session_5d_mean | 1,246 | 0.401 | 250 | 0.418 | 500 | 0.230 | 496 | 0.517 | 4.50 | 4.90 | 3.09 | 2.95 |
| overlap | OLS(prev day, same session 5d, preceding session) | 1,246 | 0.498 | 250 | 0.449 | 500 | 0.368 | 496 | 0.613 | 5.79 | 5.89 | 6.16 | 3.55 |
| nypm | seasonal_mean | 1,248 | 0.000 | 250 | 0.000 | 500 | 0.000 | 498 | 0.000 | - | - | - | - |
| nypm | same_session_yesterday | 1,248 | 0.095 | 250 | -0.260 | 500 | -0.074 | 498 | 0.332 | 0.848 | -1.96 | -0.861 | 1.56 |
| nypm | same_session_5d_mean | 1,248 | 0.237 | 250 | -0.021 | 500 | 0.081 | 498 | 0.432 | 2.19 | -0.191 | 1.01 | 2.10 |
| nypm | OLS(prev day, same session 5d, preceding session) | 1,248 | 0.434 | 250 | 0.293 | 500 | 0.336 | 498 | 0.549 | 4.29 | 3.23 | 6.23 | 2.77 |


**Out-of-sample HAR forecast of next-day volatility, sorted into quintiles: what realised range follows (bps)**

Top-quintile forecast days have a realised range 2.0x that of bottom-quintile days (forecasts made with data to the previous close; 2017-2021).

| forecast quintile | n_days | forecast daily vol (bps) | realised daily range (bps) | realised \|daily return\| (bps) | range / 4 bp cost | range_bps_2015-17 | range_bps_2018-19 | range_bps_2020-21 |
|---|---|---|---|---|---|---|---|---|
| 1 | 250 | 54.1 | 92.1 | 46.8 | 23.0 | 101 | 89.7 | 113 |
| 2 | 250 | 61.3 | 98.1 | 46.5 | 24.5 | 97.3 | 97.7 | 104 |
| 3 | 249 | 69.6 | 112 | 56.7 | 28.1 | 97.8 | 105 | 133 |
| 4 | 250 | 81.9 | 131 | 60.9 | 32.8 | 119 | 149 | 127 |
| 5 | 250 | 114 | 188 | 89.3 | 46.9 | - | 155 | 192 |


**Volatility: summary statistics quoted in the text**

| stat | value |
|---|---|
| AR(1) coefficient of daily log RV | 0.687 |
| half-life of a log-RV shock (days), AR(1) | 1.85 |
| HAR forecast: R2 in variance levels (OOS, vs expanding mean) | 0.456 |
| HAR forecast: Mincer-Zarnowitz slope (OOS) | 1.07 |
| HAR forecast: Mincer-Zarnowitz R2 (OOS, log) | 0.610 |
| corr(Asia move 20-03 NY, rest-of-day move 03-17 NY) | 0.018 |
|   robust t of that correlation | 0.536 |
| corr of variance profile 2015-17 vs 2018-19 | 0.989 |
| corr of variance profile 2015-17 vs 2020-21 | 0.972 |
| corr of variance profile 2018-19 vs 2020-21 | 0.963 |


- **Next-day volatility is strongly forecastable.** Out of sample (2017-2021, expanding window), the HAR model (yesterday, 5-day and 22-day trailing log RV) explains 62.7% of the variance of next day's log RV beyond the expanding-mean benchmark (2017: 62.6%, 2018-19: 55.5%, 2020-21: 66.8%; t_DM 3.0-7.9);
  naive "yesterday" gives 50%, a 5-day mean 57%, EWMA(0.94) 51%. In variance levels the HAR R² is 45.6%; the Mincer-Zarnowitz slope is 1.07 (R² 0.61). Adding yesterday's range adds nothing.
- **Next-session volatility**, information set = start of the session: R² of the OLS forecast (previous-day RV, same-session 5-day mean, preceding session RV) is 0.68 (Asia), 0.655 (London), 0.50 (overlap) and 0.43 (NY afternoon); lowest in 2018-19 (0.60, 0.50, 0.37, 0.34), highest in 2020-21 (0.75, 0.74, 0.61, 0.55).
  The preceding session on the same day carries a lot (adding the previous day's RV and the preceding session lifts R² by 0.10-0.20 over the same-session 5-day mean alone).
- Economic meaning: days forecast in the top quintile realised an average range of 188 bps against 92 bps in the bottom quintile (2.0x), i.e. a 4 bps cost is 2.1% of the day's range in the top quintile and 4.3% in the bottom one.

### 3.3 Range expansion after compression

**Range expansion after compression: next day's range relative to the 20-day average range**

Cells tested (largest |t| expected by chance alone, independent cells): K=4: E[max|t|]=1.46, 95th pct 2.49; K=8: E[max|t|]=1.78, 95th pct 2.73.

Compression is defined from the day's own range (fixed rules, not tuned). Whether compression carries information beyond ordinary volatility persistence is tested next (regression table).

| compression | period | n_events | next_range_over_20d_avg_after | same_after_other_days | diff | t_diff | P(next range > 20d avg) after | P(...) other days |
|---|---|---|---|---|---|---|---|---|
| NR7 (narrowest range of last 7 days) | all | 255 | 0.980 | 1.02 | -0.036 | -1.32 | 0.396 | 0.393 |
| NR7 (narrowest range of last 7 days) | 2015-17 | 111 | 0.995 | 1.00 | -0.007 | -0.168 | 0.423 | 0.389 |
| NR7 (narrowest range of last 7 days) | 2018-19 | 74 | 0.979 | 1.01 | -0.033 | -0.690 | 0.392 | 0.390 |
| NR7 (narrowest range of last 7 days) | 2020-21 | 70 | 0.959 | 1.04 | -0.084 | -1.62 | 0.357 | 0.401 |
| range <= 60% of previous 20-day average | all | 231 | 1.01 | 1.01 | -0.005 | -0.155 | 0.433 | 0.387 |
| range <= 60% of previous 20-day average | 2015-17 | 110 | 1.03 | 0.995 | 0.038 | 0.817 | 0.436 | 0.387 |
| range <= 60% of previous 20-day average | 2018-19 | 54 | 0.980 | 1.01 | -0.030 | -0.607 | 0.426 | 0.386 |
| range <= 60% of previous 20-day average | 2020-21 | 67 | 0.986 | 1.04 | -0.051 | -0.940 | 0.433 | 0.389 |


**Does compression add information beyond volatility persistence? (log next-day range regression)**

Cells tested (largest |t| expected by chance alone, independent cells): K=2: E[max|t|]=1.13, 95th pct 2.24.

| term | coef | t_NW | note |
|---|---|---|---|
| const | 0.836 | 3.59 | dependent: log next-day range; n=1733; R2=0.237 |
| log range today | 0.110 | 2.49 | dependent: log next-day range; n=1733; R2=0.237 |
| log 20d avg range | 0.700 | 12.2 | dependent: log next-day range; n=1733; R2=0.237 |
| NR7 dummy | -0.003 | -0.107 | dependent: log next-day range; n=1733; R2=0.237 |
| range<=60% dummy | 0.096 | 2.62 | dependent: log next-day range; n=1733; R2=0.237 |


**Hourly: next hour's range (relative to its seasonal mean) after three consecutive quiet hours (mean relative range < 0.8)**

Cells tested (largest |t| expected by chance alone, independent cells): K=1: E[max|t|]=0.80, 95th pct 1.96; K=4: E[max|t|]=1.46, 95th pct 2.49.

t_diff treats hours as independent (overstates significance: volatility clusters); read it as an upper bound.

| period | n_after_quiet | next_hour_range_vs_seasonal_after_quiet | after_other_hours | diff | t_diff |
|---|---|---|---|---|---|
| all | 12,532 | 0.800 | 1.14 | -0.335 | -47.9 |
| 2015-17 | 5,554 | 0.820 | 1.09 | -0.266 | -25.7 |
| 2018-19 | 3,164 | 0.818 | 1.11 | -0.295 | -26.6 |
| 2020-21 | 3,814 | 0.758 | 1.23 | -0.475 | -30.6 |


- **No expansion after compression in raw terms**: next day's range relative to the 20-day average is 0.98 after an NR7 day (1.02 otherwise; t=-1.3) and 1.01 after a day with range under 60% of its 20-day average (1.01 otherwise; t=-0.2). The
  hourly version goes the other way: after three consecutive quiet hours the next hour's range is 0.80x its seasonal mean versus 1.14x after other hours (quiet hours are followed by quiet hours: volatility clustering, not expansion; the t=-48 treats hours as independent and overstates the evidence).
- Once ordinary persistence is controlled for (regression of log next-day range on today's and the 20-day log range), a day with range under 60% of its average is followed by a range 9.6% larger than the linear model predicts (t=2.6, one of two compression flags tested: for K=2 the expected largest |t| is 1.1 and its 95th percentile 2.2); the NR7 flag adds nothing (-0.3%).
  This is a mean-reversion-of-volatility nonlinearity of modest size, not a trading signal.

### 3.4 Asian range and the rest of the day

**Asian range (20:00-03:00 NY, fixed) in ATR units and the rest of the trading day (03:00-17:00 NY)**

Cells tested (largest |t| expected by chance alone, independent cells): K=5: E[max|t|]=1.57, 95th pct 2.57.

Quintiles of Asian range / ATR14 (cut points from the whole discovery sample, a descriptive split). ATR14 = mean daily true range of the previous 14 completed days (causal). t_rest_vs_all compares rest-of-day range/ATR with the all-days mean (month-clustered).

| asia_range_quintile | n | asia_range_over_ATR14 | rest_of_day_range_over_ATR14 | rest_over_asia_range | P(breaks Asian high or low) | P(breaks both) | P(closes above Asian high) | P(closes below Asian low) | t_rest_vs_all | rest_ATR_2015-17 | rest_ATR_2018-19 | rest_ATR_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 348 | 0.230 | 0.842 | 3.31 | 1.00 | 0.563 | 0.388 | 0.411 | -2.60 | 0.856 | 0.838 | 0.819 |
| 2 | 347 | 0.310 | 0.856 | 2.43 | 0.997 | 0.533 | 0.357 | 0.329 | -1.50 | 0.889 | 0.801 | 0.857 |
| 3 | 348 | 0.379 | 0.878 | 2.04 | 1.00 | 0.385 | 0.376 | 0.351 | -0.674 | 0.875 | 0.909 | 0.851 |
| 4 | 347 | 0.470 | 0.888 | 1.68 | 0.986 | 0.291 | 0.326 | 0.337 | -0.212 | 0.823 | 0.949 | 0.911 |
| 5 | 348 | 0.752 | 1.00 | 1.31 | 0.934 | 0.193 | 0.279 | 0.259 | 3.67 | 0.968 | 0.956 | 1.08 |


**log(rest-of-day range / ATR14) on log(Asian range / ATR14), with and without log ATR14 in bps**

Cells tested (largest |t| expected by chance alone, independent cells): K=1: E[max|t|]=0.80, 95th pct 1.96; K=4: E[max|t|]=1.46, 95th pct 2.49.

| period | n | corr(log asia range, log rest-of-day range) | slope_simple | t_simple | R2_simple | slope_controlling_ATR | t_controlling_ATR |
|---|---|---|---|---|---|---|---|
| all | 1,738 | 0.180 | 0.180 | 6.71 | 0.033 | 0.166 | 6.25 |
| 2015-17 | 738 | 0.139 | 0.134 | 3.30 | 0.019 | 0.131 | 3.22 |
| 2018-19 | 500 | 0.141 | 0.145 | 3.64 | 0.020 | 0.126 | 3.12 |
| 2020-21 | 500 | 0.271 | 0.277 | 5.14 | 0.074 | 0.239 | 4.54 |


- The Asian range (20:00-03:00 NY) is a small and only weakly informative share of the day: 0.23-0.75 ATR by quintile against a rest-of-day range of 0.84-1.00 ATR. The log-log slope of rest-of-day range on Asian range is 0.18 (t=6.7; R² 3.3%), 0.13 / 0.15 / 0.28 in the three sub-periods;
  it survives controlling for the ATR level (0.17, t=6.3). A wider Asian session is followed by a wider rest of the day, but only about 0.16 ATR (19%) more range between the narrowest and widest quintile.
- The rest of the day breaks at least one side of the Asian range on 93-100% of days, both sides on 56% of days after a narrow Asian session (Q1) and 19% after a wide one (Q5). It closes above the Asian high on 28-39% of days and below the Asian low on 26-41%.
- **Direction**: the correlation between the Asian move and the 03:00-17:00 NY move is 0.018 (t=0.5).

**What this suggests testing.** (1) Volatility targeting and event-time scaling are well supported: forecast risk with a HAR-type model (R² 0.6) and size positions by it; every trade-level cost/benefit estimate should be conditioned on the forecast daily range.
(2) Gate strategies by the forecast session range (for example trade only when the forecast session range is large relative to cost). (3) Use the Asian range only as a volatility forecast for the rest of day (narrow Asia: both sides broken in 56% of days: range-fade rules face a coin flip).

**What this says is not there.** No range expansion after compression beyond what volatility persistence implies; no directional information in the Asian session; no volatility forecasting gain from yesterday's range once RV is used; no change in the intraday volatility shape across 2015-2021.

---

## 4. Behaviour around reference levels, against a matched baseline

Levels are causal: PDH / PDL / PDC (previous trading day's high / low / close), PWH / PWL (previous trading week's high / low), ASH / ASL (high / low of the Asian window, valid from 03:00 NY), R50 ($50 multiples), R10 ($10 multiples that are not $50 multiples) and ROFF
($3 and $7 above each multiple of $10: placebo round-number-like levels with no clustering story). Events are first touches on 5-minute bars after a 30-minute dead zone; the touch bar is classified by its own close as a **break** (closed beyond the level) or a **sweep** (pierced and closed back inside).
Forward returns are measured from the touch bar's close, signed so that **positive = continued through the level, negative = reversed away**.

**Matched baseline** (essential; without it every level looks special): for the same NY hour, ATR quintile, sub-period and distance (in ATR) between the previous close and the level, pseudo-levels are placed relative to the previous close of every other bar and the identical first-touch rule and classification applied; each real event is compared with the mean of
pseudo events in its own stratum and class. Real minus baseline isolates what the level adds. **Calibration**: ROFF levels (nothing special about them) should show zero difference; they show a sweep rate +2.5 pp above baseline (t=3.8) and forward return
differences of up to 3.6 bps (4h break, t=-1.9; other cells within 2.4 bps), which is the size of the baseline's residual imperfection. Differences of that size or smaller are not evidence.

### 4.1 Frequency of touches

**Frequency of first touches per level family, and touch probability vs a distance-matched placebo**

Cells tested (largest |t| expected by chance alone, independent cells): K=10: E[max|t|]=1.88, 95th pct 2.80; K=30: E[max|t|]=2.32, 95th pct 3.14.

Groups = trading days (trading weeks for PWH/PWL; days from 03:00 NY for ASH/ASL). 'diff' = P(touched before the group ends) minus the probability that a pseudo level at the same signed distance (ATR units, from the close at the end of the 30-minute dead zone) is reached.

| family | groups | levels | touched_in_first_30min (no event) | eligible | first touches (events) | events per group | median_touch_hour_NY | P(touch) real | P(touch) matched placebo | diff | t | diff_2015-17 | t_2015-17 | diff_2018-19 | t_2018-19 | diff_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PDH | 1,805 | 1,805 | 109 | 1,696 | 773 | 0.428 | 10.0 | 0.456 | 0.475 | -0.019 | -1.88 | -0.018 | -1.17 | -0.024 | -1.23 | -0.016 | -0.836 |
| PDL | 1,805 | 1,805 | 41 | 1,764 | 779 | 0.432 | 9.00 | 0.444 | 0.452 | -0.009 | -0.836 | -0.009 | -0.548 | -0.021 | -1.08 | 0.004 | 0.208 |
| PDC | 1,805 | 1,805 | 1,337 | 468 | 404 | 0.224 | 19.0 | 0.862 | 0.840 | 0.022 | 1.53 | 9.2e-04 | 0.043 | 0.043 | 1.71 | 0.048 | 1.50 |
| PWH | 365 | 365 | 22 | 343 | 166 | 0.455 | 9.00 | 0.517 | 0.520 | -0.003 | -0.104 | 0.040 | 1.07 | -0.048 | -1.16 | -0.021 | -0.434 |
| PWL | 365 | 365 | 10 | 355 | 149 | 0.408 | 9.00 | 0.456 | 0.477 | -0.021 | -0.861 | -0.023 | -0.597 | -0.001 | -0.031 | -0.039 | -0.858 |
| ASH | 1,805 | 1,805 | 383 | 1,422 | 858 | 0.475 | 7.00 | 0.601 | 0.622 | -0.022 | -1.78 | -0.020 | -1.08 | -0.026 | -1.07 | -0.020 | -0.928 |
| ASL | 1,805 | 1,805 | 361 | 1,444 | 871 | 0.483 | 7.00 | 0.603 | 0.622 | -0.018 | -1.53 | -0.047 | -2.61 | -0.021 | -0.921 | 0.025 | 1.13 |
| R50 | 614 | 626 | 73 | 553 | 553 | 0.901 | 9.00 | - | - | - | - | - | - | - | - | - | - |
| R10 | 1,577 | 2,640 | 321 | 2,319 | 2,319 | 1.47 | 10.0 | - | - | - | - | - | - | - | - | - | - |
| ROFF | 1,714 | 6,576 | 777 | 5,799 | 5,799 | 3.38 | 10.0 | - | - | - | - | - | - | - | - | - | - |


- First touches per day: PDH 0.43, PDL 0.43, ASH 0.48, ASL 0.48, PDC 0.22 (most previous closes are touched in the first 30 minutes after the reopen, so they give no event), PWH/PWL 0.4-0.5 per week, **R50 0.9, R10 1.5, ROFF 3.4** per day.
- Touch probability is geometry, not a property of the level: for levels outside the dead-zone range, PDH is touched 45.6% of the time versus 47.5% for a pseudo-level at the same distance (diff -1.9 pp, t=-1.9), ASH 60.1% vs 62.2% (t=-1.8), PWH 51.7% vs 52.0%. No family differs by more than 2.2 pp. By session: PDH/PDL touches are
  50% in roll+Asia, 18-21% London morning, 25-27% overlap; ASH/ASL touches fall 53-54% in the London morning and 38-40% in the overlap (by construction, after 03:00 NY).

### 4.2 Sweep or break at the first touch

**How often is the first touch a sweep (pierced, closed back inside) vs a matched baseline of pseudo levels**

Cells tested (largest |t| expected by chance alone, independent cells): K=10: E[max|t|]=1.88, 95th pct 2.80; K=30: E[max|t|]=2.32, 95th pct 3.14.

| family | n_events | P(sweep \| first touch) real | P(sweep) matched baseline | diff | t | share_dir_up | diff_2015-17 | t_2015-17 | diff_2018-19 | t_2018-19 | diff_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PDH | 748 | 0.417 | 0.507 | -0.090 | -5.11 | 0.992 | -0.123 | -4.56 | -0.088 | -2.66 | -0.046 | -1.42 |
| PDL | 761 | 0.451 | 0.528 | -0.077 | -4.39 | 0.004 | -0.109 | -4.11 | -0.050 | -1.51 | -0.055 | -1.65 |
| PDC | 388 | 0.497 | 0.516 | -0.018 | -0.723 | 0.294 | -0.036 | -1.02 | 0.012 | 0.267 | -0.020 | -0.341 |
| PWH | 157 | 0.408 | 0.499 | -0.092 | -2.40 | 0.949 | -0.181 | -3.29 | -0.002 | -0.028 | -0.032 | -0.418 |
| PWL | 143 | 0.448 | 0.535 | -0.087 | -2.14 | 0.007 | -0.154 | -2.49 | 0.002 | 0.026 | -0.076 | -0.969 |
| ASH | 835 | 0.453 | 0.510 | -0.057 | -3.38 | 1.00 | -0.037 | -1.43 | -0.096 | -2.93 | -0.054 | -1.73 |
| ASL | 836 | 0.493 | 0.529 | -0.036 | -2.09 | 0.000 | -0.080 | -3.08 | -0.023 | -0.704 | 0.016 | 0.505 |
| R50 | 545 | 0.499 | 0.524 | -0.025 | -1.20 | 0.494 | -0.051 | -1.44 | -0.025 | -0.562 | -0.005 | -0.159 |
| R10 | 2,251 | 0.536 | 0.521 | 0.015 | 1.46 | 0.494 | -0.003 | -0.202 | -0.022 | -0.983 | 0.049 | 3.08 |
| ROFF | 5,668 | 0.545 | 0.520 | 0.025 | 3.82 | 0.490 | 0.038 | 3.59 | 0.023 | 1.62 | 0.014 | 1.44 |


- **Prior-day and prior-week extremes and Asian extremes are broken at the touch bar more often than matched pseudo-levels.** P(sweep | first touch) is 41.7% for PDH vs 50.7% baseline (-9.0 pp, t=-5.1; -12.3, -8.8, -4.6 pp in the three sub-periods: weakening), PDL 45.1% vs 52.8% (-7.7 pp, t=-4.4), PWH 40.8% vs 49.9% (-9.2 pp, t=-2.4), PWL 44.8% vs 53.5% (-8.7 pp, t=-2.1), ASH 45.3% vs 51.0% (-5.7 pp, t=-3.4), ASL 49.3% vs 52.9% (-3.6 pp, t=-2.1).
  PDC (-1.8 pp), R50 (-2.5 pp) and R10 (+1.5 pp) are not distinguishable from the baseline calibration error. In plain words: a first touch of yesterday's high or low is **less** likely to be a rejection candle than a random equally distant price; "stop-run reversals" are not more frequent at obvious levels, they are rarer.

### 4.3 Forward returns after the first touch (1h and rest of the day; the full set with 15m and 4h is in `tables/t04_level_events_compact.csv`, the R_atr version in `t04_level_events_full.csv`)

**First touch of a level: signed forward return (bps; positive = continued in the approach direction) vs the matched baseline**

Cells tested (largest |t| expected by chance alone, independent cells): K=80: E[max|t|]=2.67, 95th pct 3.41; K=240: E[max|t|]=3.02, 95th pct 3.70.

diff_bps = real event minus matched baseline mean (event strata: hour, ATR quintile, sub-period, distance bin, direction, class); t_diff clusters by trading day. Horizons are strongly overlapping, so the effective number of independent cells is well below K. The baseline's own sampling error is not included in t_diff (strata hold many pseudo events). R_atr versions are in t04_level_events_full.csv.

| family | class | horizon | n | event_bps | baseline_bps | diff_bps | t_diff | diff_bps_2015-17 | t_2015-17 | diff_bps_2018-19 | t_2018-19 | diff_bps_2020-21 | t_2020-21 | same_sign_3_periods |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PDH | break | 1h | 434 | 2.53 | 0.770 | 1.76 | 1.56 | 2.56 | 1.41 | 0.795 | 0.475 | 1.55 | 0.653 | True |
| PDH | break | RD | 436 | 0.572 | -1.10 | 1.67 | 0.513 | 4.60 | 0.958 | -2.72 | -0.544 | 1.78 | 0.241 | False |
| PDH | sweep | 1h | 311 | 1.47 | 0.717 | 0.753 | 0.593 | -0.687 | -0.347 | -0.843 | -0.383 | 3.84 | 1.59 | False |
| PDH | sweep | RD | 312 | 5.26 | 2.01 | 3.25 | 0.802 | 4.36 | 0.596 | 2.59 | 0.457 | 2.50 | 0.338 | True |
| PDL | break | 1h | 414 | -2.99 | -1.27 | -1.72 | -1.31 | -0.289 | -0.148 | -0.646 | -0.277 | -5.34 | -2.04 | True |
| PDL | break | RD | 418 | -8.19 | -0.934 | -7.25 | -1.99 | -6.85 | -1.29 | -4.64 | -0.883 | -10.7 | -1.24 | True |
| PDL | sweep | 1h | 341 | -0.389 | -0.691 | 0.302 | 0.217 | 1.22 | 0.641 | 0.132 | 0.064 | -0.823 | -0.241 | False |
| PDL | sweep | RD | 343 | 4.12 | 0.885 | 3.23 | 0.782 | 2.86 | 0.535 | 0.779 | 0.141 | 6.35 | 0.587 | True |
| PDC | break | 1h | 195 | 0.670 | -1.12 | 1.79 | 1.30 | 0.865 | 0.566 | 4.25 | 1.82 | 0.221 | 0.045 | True |
| PDC | break | RD | 195 | 12.3 | -2.99 | 15.3 | 2.89 | 20.1 | 2.84 | 4.90 | 0.822 | 19.3 | 1.02 | True |
| PDC | sweep | 1h | 192 | 1.27 | -0.505 | 1.77 | 1.74 | 1.61 | 1.10 | 0.081 | 0.073 | 5.20 | 1.55 | True |
| PDC | sweep | RD | 193 | 4.37 | -2.25 | 6.62 | 1.20 | 2.04 | 0.227 | 11.0 | 1.74 | 11.2 | 0.789 | True |
| PWH | break | 1h | 93 | 5.87 | 0.821 | 5.05 | 1.92 | 5.95 | 1.76 | -3.94 | -0.639 | 12.5 | 2.58 | False |
| PWH | break | RD | 93 | -1.45 | -0.650 | -0.798 | -0.087 | -5.85 | -0.523 | 8.09 | 0.841 | 0.928 | 0.032 | False |
| PWH | sweep | 1h | 63 | 3.48 | 0.832 | 2.65 | 0.640 | 1.08 | 0.137 | 6.55 | 1.70 | 0.521 | 0.060 | True |
| PWH | sweep | RD | 64 | -4.50 | 0.400 | -4.90 | -0.568 | -9.93 | -0.637 | 12.1 | 0.849 | -17.3 | -1.21 | False |
| PWL | break | 1h | 78 | 3.88 | 1.94 | 1.93 | 0.576 | 2.16 | 0.447 | 2.78 | 0.490 | 0.657 | 0.085 | True |
| PWL | break | RD | 79 | -3.04 | 3.11 | -6.14 | -0.811 | -11.0 | -1.29 | 10.7 | 1.59 | -13.5 | -0.562 | False |
| PWL | sweep | 1h | 64 | 5.77 | 2.31 | 3.47 | 0.696 | 3.44 | 0.566 | -0.893 | -0.148 | 8.83 | 0.620 | False |
| PWL | sweep | RD | 64 | 8.93 | 2.70 | 6.23 | 0.788 | 22.6 | 1.98 | -4.59 | -0.363 | -2.35 | -0.133 | False |
| ASH | break | 1h | 456 | -0.475 | 0.176 | -0.651 | -0.541 | 0.128 | 0.063 | -1.11 | -0.767 | -1.31 | -0.529 | False |
| ASH | break | RD | 457 | 0.097 | -2.78 | 2.88 | 0.989 | -0.158 | -0.034 | 2.61 | 0.633 | 7.40 | 1.20 | False |
| ASH | sweep | 1h | 375 | 1.66 | 0.625 | 1.04 | 0.877 | -0.972 | -0.527 | 0.057 | 0.029 | 4.79 | 2.17 | False |
| ASH | sweep | RD | 377 | 2.81 | 0.281 | 2.53 | 0.791 | 2.97 | 0.642 | -2.86 | -0.510 | 6.06 | 0.918 | False |
| ASL | break | 1h | 424 | -0.489 | 0.480 | -0.970 | -0.665 | -0.317 | -0.143 | -1.17 | -0.649 | -1.84 | -0.528 | True |
| ASL | break | RD | 424 | 2.35 | 1.49 | 0.861 | 0.263 | 1.36 | 0.346 | -2.34 | -0.475 | 3.35 | 0.379 | False |
| ASL | sweep | 1h | 411 | -0.358 | 0.924 | -1.28 | -0.978 | 0.699 | 0.358 | -2.62 | -1.40 | -2.57 | -0.913 | False |
| ASL | sweep | RD | 412 | 0.660 | 2.23 | -1.57 | -0.486 | 0.756 | 0.153 | -1.95 | -0.338 | -4.08 | -0.661 | False |
| R50 | break | 1h | 271 | 4.23 | 0.134 | 4.09 | 1.86 | 2.65 | 0.679 | 4.18 | 1.66 | 5.23 | 1.35 | True |
| R50 | break | RD | 273 | 12.1 | 0.786 | 11.4 | 2.02 | -4.23 | -0.497 | 18.1 | 2.47 | 20.5 | 1.96 | False |
| R50 | sweep | 1h | 272 | 2.05 | 0.829 | 1.22 | 0.580 | 3.25 | 0.802 | 2.01 | 0.751 | -0.581 | -0.173 | False |
| R50 | sweep | RD | 272 | -2.65 | 2.53 | -5.18 | -1.17 | -1.52 | -0.202 | 5.99 | 0.790 | -13.0 | -1.82 | False |
| R10 | break | 1h | 1,040 | -0.407 | 0.215 | -0.623 | -0.584 | 1.54 | 1.16 | 0.867 | 0.676 | -3.60 | -1.58 | False |
| R10 | break | RD | 1,044 | -4.33 | -0.421 | -3.91 | -1.40 | 1.67 | 0.445 | -2.43 | -0.636 | -10.2 | -1.78 | False |
| R10 | sweep | 1h | 1,194 | 1.24 | 0.363 | 0.876 | 0.983 | -0.827 | -0.542 | 0.406 | 0.277 | 2.44 | 1.71 | False |
| R10 | sweep | RD | 1,207 | 2.57 | 1.02 | 1.55 | 0.553 | -3.06 | -0.794 | -4.10 | -1.04 | 7.62 | 1.51 | False |
| ROFF | break | 1h | 2,559 | -1.46 | -0.033 | -1.43 | -1.51 | -0.459 | -0.376 | -2.84 | -2.43 | -1.48 | -0.807 | True |
| ROFF | break | RD | 2,579 | -3.47 | -1.05 | -2.41 | -0.950 | 0.826 | 0.247 | -3.95 | -1.35 | -4.18 | -0.844 | False |
| ROFF | sweep | 1h | 3,065 | -0.638 | 0.237 | -0.875 | -1.37 | -0.802 | -0.953 | -0.599 | -0.710 | -1.07 | -0.857 | True |
| ROFF | sweep | RD | 3,086 | 2.06 | 0.556 | 1.51 | 0.647 | -0.127 | -0.048 | -0.613 | -0.212 | 3.98 | 0.835 | False |


Distribution of the same forward returns in ATR units (event vs pooled pseudo-event baseline; 1h and rest of day, selected families):

**Distribution of the signed forward return after a first touch, in daily-ATR14 units (positive = continued through the level)**

Event quantiles vs pooled pseudo-event baseline quantiles (the pooled baseline is not re-weighted to the events' strata, so it only shows the scale and shape of the distribution; the matched comparison is the table above). 0.25 ATR is about 30 bps.

| family | class | horizon | n_events | event_p10 | event_p25 | event_p50 | event_p75 | event_p90 | baseline_p10 | baseline_p50 | baseline_p90 | event P(R>+0.25 ATR) | baseline P(R>+0.25 ATR) | event P(R<-0.25 ATR) | baseline P(R<-0.25 ATR) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PDH | break | 1h | 434 | -0.174 | -0.083 | -0.002 | 0.089 | 0.208 | -0.179 | -0.013 | 0.184 | 0.081 | 0.063 | 0.035 | 0.050 |
| PDH | break | RD | 436 | -0.644 | -0.305 | 0.008 | 0.317 | 0.749 | -0.639 | -0.017 | 0.657 | 0.280 | 0.267 | 0.291 | 0.282 |
| PDH | sweep | 1h | 311 | -0.152 | -0.087 | 3.8e-04 | 0.079 | 0.194 | -0.163 | -0.009 | 0.167 | 0.064 | 0.055 | 0.039 | 0.039 |
| PDH | sweep | RD | 312 | -0.620 | -0.292 | -0.003 | 0.369 | 0.756 | -0.609 | -0.009 | 0.661 | 0.321 | 0.272 | 0.285 | 0.270 |
| PDL | break | 1h | 414 | -0.228 | -0.122 | -0.022 | 0.082 | 0.223 | -0.190 | -0.014 | 0.198 | 0.082 | 0.072 | 0.092 | 0.057 |
| PDL | break | RD | 418 | -0.771 | -0.405 | -0.083 | 0.242 | 0.575 | -0.637 | -0.018 | 0.653 | 0.242 | 0.266 | 0.349 | 0.280 |
| PDL | sweep | 1h | 341 | -0.188 | -0.095 | -0.019 | 0.092 | 0.218 | -0.171 | -0.009 | 0.180 | 0.067 | 0.063 | 0.062 | 0.045 |
| PDL | sweep | RD | 343 | -0.608 | -0.332 | -0.019 | 0.316 | 0.721 | -0.603 | -0.008 | 0.652 | 0.277 | 0.271 | 0.289 | 0.268 |
| PDC | break | 1h | 195 | -0.124 | -0.062 | 0.001 | 0.052 | 0.102 | -0.162 | -0.012 | 0.160 | 0.051 | 0.050 | 0.000 | 0.039 |
| PDC | break | RD | 195 | -0.566 | -0.247 | 0.066 | 0.304 | 0.640 | -0.647 | -0.017 | 0.661 | 0.308 | 0.268 | 0.246 | 0.286 |
| PDC | sweep | 1h | 192 | -0.111 | -0.050 | -7.6e-04 | 0.079 | 0.147 | -0.148 | -0.008 | 0.149 | 0.026 | 0.044 | 0.010 | 0.032 |
| PDC | sweep | RD | 193 | -0.730 | -0.331 | 0.033 | 0.429 | 0.848 | -0.620 | -0.009 | 0.675 | 0.358 | 0.274 | 0.306 | 0.277 |
| ASH | break | 1h | 456 | -0.196 | -0.099 | -0.017 | 0.082 | 0.183 | -0.200 | -0.014 | 0.218 | 0.057 | 0.083 | 0.061 | 0.064 |
| ASH | break | RD | 457 | -0.522 | -0.268 | -0.031 | 0.276 | 0.579 | -0.529 | -0.017 | 0.556 | 0.276 | 0.243 | 0.278 | 0.246 |
| ASH | sweep | 1h | 375 | -0.150 | -0.079 | -0.005 | 0.086 | 0.186 | -0.184 | -0.010 | 0.206 | 0.072 | 0.076 | 0.048 | 0.054 |
| ASH | sweep | RD | 377 | -0.565 | -0.246 | 0.017 | 0.282 | 0.575 | -0.520 | -0.011 | 0.555 | 0.276 | 0.246 | 0.244 | 0.236 |
| ASL | break | 1h | 424 | -0.209 | -0.098 | -0.009 | 0.089 | 0.195 | -0.202 | -0.014 | 0.220 | 0.068 | 0.084 | 0.075 | 0.065 |
| ASL | break | RD | 424 | -0.567 | -0.287 | -0.027 | 0.281 | 0.627 | -0.530 | -0.017 | 0.556 | 0.264 | 0.243 | 0.288 | 0.247 |
| ASL | sweep | 1h | 411 | -0.195 | -0.100 | -0.002 | 0.079 | 0.180 | -0.185 | -0.010 | 0.207 | 0.061 | 0.077 | 0.056 | 0.054 |
| ASL | sweep | RD | 412 | -0.510 | -0.205 | -0.021 | 0.281 | 0.550 | -0.521 | -0.011 | 0.555 | 0.262 | 0.246 | 0.223 | 0.236 |
| R50 | break | 1h | 271 | -0.203 | -0.089 | 0.020 | 0.139 | 0.282 | -0.178 | -0.013 | 0.182 | 0.122 | 0.062 | 0.077 | 0.049 |
| R50 | break | RD | 273 | -0.664 | -0.281 | 0.007 | 0.383 | 0.794 | -0.642 | -0.018 | 0.657 | 0.337 | 0.266 | 0.286 | 0.283 |
| R50 | sweep | 1h | 272 | -0.198 | -0.095 | -0.017 | 0.102 | 0.274 | -0.161 | -0.008 | 0.166 | 0.125 | 0.054 | 0.062 | 0.039 |
| R50 | sweep | RD | 272 | -0.615 | -0.295 | -0.003 | 0.321 | 0.609 | -0.611 | -0.008 | 0.662 | 0.301 | 0.273 | 0.276 | 0.271 |


Cells with |t|>=1.9 against the baseline (all horizons):

**First touch of a level: signed forward return (bps; positive = continued in the approach direction) vs the matched baseline**

Cells tested (largest |t| expected by chance alone, independent cells): K=80: E[max|t|]=2.67, 95th pct 3.41; K=240: E[max|t|]=3.02, 95th pct 3.70.

diff_bps = real event minus matched baseline mean (event strata: hour, ATR quintile, sub-period, distance bin, direction, class); t_diff clusters by trading day. Horizons are strongly overlapping, so the effective number of independent cells is well below K. The baseline's own sampling error is not included in t_diff (strata hold many pseudo events). R_atr versions are in t04_level_events_full.csv.

| family | class | horizon | n | event_bps | baseline_bps | diff_bps | t_diff | diff_bps_2015-17 | t_2015-17 | diff_bps_2018-19 | t_2018-19 | diff_bps_2020-21 | t_2020-21 | same_sign_3_periods |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PDH | break | 15m | 436 | 1.28 | -0.170 | 1.45 | 2.19 | 2.21 | 1.84 | 0.180 | 0.234 | 1.62 | 1.28 | True |
| PDL | break | 4h | 396 | -4.84 | -0.307 | -4.53 | -2.09 | -3.63 | -1.11 | -5.13 | -1.46 | -5.40 | -1.17 | True |
| PDL | break | RD | 418 | -8.19 | -0.934 | -7.25 | -1.99 | -6.85 | -1.29 | -4.64 | -0.883 | -10.7 | -1.24 | True |
| PDC | break | 15m | 195 | 0.946 | -0.706 | 1.65 | 1.96 | 1.42 | 1.61 | 1.23 | 1.08 | 3.03 | 0.869 | True |
| PDC | break | RD | 195 | 12.3 | -2.99 | 15.3 | 2.89 | 20.1 | 2.84 | 4.90 | 0.822 | 19.3 | 1.02 | True |
| PWH | break | 1h | 93 | 5.87 | 0.821 | 5.05 | 1.92 | 5.95 | 1.76 | -3.94 | -0.639 | 12.5 | 2.58 | False |
| R50 | break | 15m | 273 | 3.84 | -0.024 | 3.86 | 2.91 | 0.879 | 0.364 | 2.04 | 1.23 | 7.32 | 3.30 | True |
| R50 | break | RD | 273 | 12.1 | 0.786 | 11.4 | 2.02 | -4.23 | -0.497 | 18.1 | 2.47 | 20.5 | 1.96 | False |
| R50 | sweep | 15m | 272 | 2.70 | 0.407 | 2.30 | 2.44 | 5.69 | 3.12 | 2.53 | 1.58 | -0.200 | -0.145 | False |


- Out of 80 family x class x horizon cells, 6 exceed |t|=2 (3.6 expected by chance, and the horizons overlap); the largest is 2.91 (R50 break at 15 minutes), against an expected maximum of 2.7 and a 95th percentile of 3.4 for 80 independent cells (a 26% chance that the largest of 80 reaches 2.9). **The effects are small**: PDH break +1.45 bps over 15 minutes (t=2.2, same sign in the three sub-periods but only 2015-17 individually near significance),
  PDC break +15.3 bps to the end of the day (t=2.9; +20.1, +4.9, +19.3 bps across sub-periods; 195 events, about 28 a year), R50 break +3.9 bps over 15 minutes (t=2.9) and +11.4 bps to the end of the day (t=2.0; 273 events, about 39 a year; strongest in 2020-21: +7.3 bps at 15m, t=3.3, and +20.5 bps RD),
  R50 sweep +2.3 bps over 15 minutes (t=2.4; but 5.7, 2.5, -0.2 bps by sub-period: fading). PDL breaks differ in the **opposite** sense: -4.5 bps over 4h (t=-2.1) and -7.3 bps to the end of day (t=-2.0). The sign convention is the approach direction (down, for PDL), so a negative number means that after a close below yesterday's low price continued down **less** than after a matched pseudo-level, i.e. partly reversed back up. All other ASH/ASL/PW/R10/ROFF cells are inside +-3 bps with |t|<2, and ROFF (the placebo) is equally mixed.
- Movement size after a touch does not change except for R50 (|1h move| 2.4 bps larger than baseline, t=2.4) and PWH to end of day (+7.0 bps, t=1.9): see `tables/t04_post_touch_magnitude.csv`.

**What this suggests testing.** (1) The $50-multiple break (close beyond on the first 5-minute touch) and the prior-day-close break as the two highest-priority level hypotheses: they have the largest effect (4-15 bps), the same sign in all three sub-periods for PDC and for R50 at 15 minutes and 1 hour, and few events (28-39 a year), so
they need the confirmation window to be decided and must be treated as the largest-selection cells in this section. (2) The rejection-candle story (sweep then reverse) should be tested with the opposite expectation: first touches of prior-day/week/Asian extremes are *more* likely to close beyond than a random level, so any fade needs a filter that raises the sweep probability.
(3) Use PDH/PDL touches as a volatility timing device only if a conditional effect appears; the unconditional continuation is under 2 bps.

**What this says is not there.** Touch frequency and post-touch volatility are not special beyond distance geometry; ASH/ASL, PWH/PWL, R10 and the placebo ROFF levels show no forward-return difference larger than the baseline's calibration error; no level shows an after-touch edge of more than about 5 bps in all three sub-periods apart from the PDC and $50 cells above.

---

## 5. Fair value gaps (three-candle imbalances)

**Fair value gaps: frequency and size by timeframe**

Size = distance between the two zone edges. Eligible bars: three consecutive bars inside one trading day (daily: three consecutive complete days).

| tf | bars_eligible | bullish | bearish | share_of_bars_forming_gap | gaps_per_trading_day | median_size_bps | mean_size_bps | p90_size_bps | median_size_ATR14 | share_size_gt_4bp | share_size_gt_2bp | share_forming_2015-17 | share_forming_2018-19 | share_forming_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5m | 476,077 | 52,117 | 51,119 | 0.217 | 59.0 | 1.55 | 2.72 | 6.17 | 0.013 | 0.192 | 0.415 | 0.213 | 0.223 | 0.216 |
| 15m | 156,374 | 15,868 | 15,425 | 0.200 | 17.9 | 2.74 | 4.90 | 11.1 | 0.023 | 0.375 | 0.602 | 0.196 | 0.208 | 0.198 |
| 1h | 36,486 | 3,587 | 3,485 | 0.194 | 4.04 | 6.07 | 10.7 | 25.1 | 0.050 | 0.632 | 0.793 | 0.190 | 0.205 | 0.188 |
| 1d | 1,738 | 221 | 175 | 0.228 | 0.226 | 39.6 | 54.6 | 121 | 0.338 | 0.924 | 0.962 | 0.241 | 0.202 | 0.234 |


**Does price return into a fair value gap, and does it fill it? Real gaps vs two matched baselines (window of W bars, same trading day)**

Cells tested (largest |t| expected by chance alone, independent cells): K=8: E[max|t|]=1.78, 95th pct 2.73; K=24: E[max|t|]=2.24, 95th pct 3.07.

Entry = price trades back to the near edge of the zone; fill = trades through the far edge. B1 = random times (same hour, ATR quintile, sub-period) with a pseudo zone at the same distances; B2 = same 3-bar displacement, direction, session, sub-period but no gap. t clusters by trading day. Daily gaps are few, so sub-period t's are weak.

| tf | n_gaps | W_bars | P(enter within 1 bar) | P(enter within W) | B1 random times | B2 displacement matched | diff vs B2 | t vs B2 | P(fill within W) | fill B1 | fill B2 | fill diff vs B2 | fill t vs B2 | median minutes to enter | median minutes to fill | t_enter_vs_B2_2015-17 | t_fill_vs_B2_2015-17 | t_enter_vs_B2_2018-19 | t_fill_vs_B2_2018-19 | t_enter_vs_B2_2020-21 | t_fill_vs_B2_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5m | 103,236 | 48 | 0.446 | 0.886 | 0.873 | 0.904 | -0.018 | -15.8 | 0.809 | 0.792 | 0.836 | -0.027 | -18.5 | 5.00 | 15.0 | -8.29 | -10.6 | -8.22 | -8.69 | -11.2 | -13.1 |
| 15m | 31,293 | 32 | 0.447 | 0.839 | 0.825 | 0.862 | -0.023 | -9.86 | 0.742 | 0.727 | 0.771 | -0.029 | -10.6 | 15.0 | 45.0 | -5.47 | -5.18 | -5.24 | -5.81 | -6.48 | -7.59 |
| 1h | 7,072 | 24 | 0.390 | 0.692 | 0.687 | 0.733 | -0.041 | -7.71 | 0.564 | 0.560 | 0.597 | -0.033 | -5.69 | 60.0 | 120 | -5.02 | -3.94 | -4.36 | -2.50 | -3.91 | -3.30 |
| 1d | 396 | 20 | 0.422 | 0.823 | 0.838 | 0.848 | 0.002 | 0.108 | 0.694 | 0.720 | 0.742 | -0.008 | -0.351 | 1,440 | 2,880 | 0.066 | 0.190 | 0.072 | 0.147 | 0.050 | -0.985 |


**Fill probability by gap size tercile (within W bars), real vs displacement-matched baseline**

Cells tested (largest |t| expected by chance alone, independent cells): K=12: E[max|t|]=1.96, 95th pct 2.86.

| tf | size_tercile | n | mean_size_bps | P(enter) | B2 enter | t_enter_vs_B2 | P(fill) | B2 fill | t_fill_vs_B2 |
|---|---|---|---|---|---|---|---|---|---|
| 5m | small | 34,412 | 0.440 | 0.895 | 0.906 | -5.98 | 0.876 | 0.883 | -3.67 |
| 5m | medium | 34,412 | 1.61 | 0.890 | 0.905 | -8.48 | 0.830 | 0.848 | -8.81 |
| 5m | large | 34,412 | 6.12 | 0.872 | 0.901 | -14.7 | 0.721 | 0.777 | -20.7 |
| 15m | small | 10,431 | 0.755 | 0.853 | 0.866 | -3.90 | 0.828 | 0.837 | -2.55 |
| 15m | medium | 10,431 | 2.85 | 0.841 | 0.865 | -6.37 | 0.770 | 0.790 | -4.67 |
| 15m | large | 10,431 | 11.1 | 0.824 | 0.855 | -8.04 | 0.629 | 0.688 | -12.0 |
| 1h | small | 2,358 | 1.64 | 0.714 | 0.751 | -4.48 | 0.684 | 0.708 | -2.74 |
| 1h | medium | 2,357 | 6.28 | 0.713 | 0.753 | -4.69 | 0.617 | 0.640 | -2.49 |
| 1h | large | 2,357 | 24.1 | 0.650 | 0.694 | -4.95 | 0.390 | 0.442 | -5.49 |
| 1d | small | 132 | 10.4 | 0.795 | 0.838 | 0.258 | 0.765 | 0.806 | 0.182 |
| 1d | medium | 132 | 40.9 | 0.795 | 0.842 | -0.743 | 0.720 | 0.746 | -0.465 |
| 1d | large | 132 | 112 | 0.879 | 0.867 | 0.988 | 0.598 | 0.662 | -0.263 |


**Forward return in the direction of the gap (bps): after formation (from the close of the completing bar) and after the first return into the zone**

Cells tested (largest |t| expected by chance alone, independent cells): K=24: E[max|t|]=2.24, 95th pct 3.07; K=72: E[max|t|]=2.64, 95th pct 3.38.

horizon_bars: 1, 4, 16 bars of the timeframe (e.g. 5m: 5m, 20m, 80m; 1h: 1h, 4h, 16h). Signed: bullish gaps count +, bearish gaps count -. diff = real minus matched baseline (B1 random times, B2 displacement matched, hierarchical strata). t clusters by trading day (daily gaps: by day).

| stage | tf | horizon_bars | n | mean_bps | B1_bps | B2_bps | diff_vs_B2_bps | t_vs_B2 | diff_vs_B1_bps | t_vs_B1 | P_continue | diffB2_2015-17 | t_2015-17 | diffB2_2018-19 | t_2018-19 | diffB2_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| formation | 5m | 1 | 102,877 | -0.061 | 0.006 | -0.129 | 0.067 | 3.81 | -0.068 | -3.82 | 0.471 | 0.049 | 1.75 | 0.048 | 1.93 | 0.113 | 2.96 |
| formation | 5m | 4 | 101,752 | -0.051 | 0.019 | -0.218 | 0.167 | 4.15 | -0.071 | -1.77 | 0.472 | 0.195 | 3.16 | 0.030 | 0.553 | 0.267 | 2.92 |
| formation | 5m | 16 | 97,216 | -0.053 | 0.025 | -0.342 | 0.289 | 3.28 | -0.078 | -0.889 | 0.483 | 0.408 | 3.09 | 0.184 | 1.54 | 0.225 | 1.09 |
| formation | 15m | 1 | 30,984 | -0.055 | 0.014 | -0.117 | 0.062 | 1.14 | -0.069 | -1.28 | 0.466 | -0.018 | -0.210 | 0.144 | 1.86 | 0.093 | 0.763 |
| formation | 15m | 4 | 30,105 | -0.123 | 0.018 | -0.226 | 0.103 | 0.828 | -0.141 | -1.13 | 0.471 | 0.097 | 0.542 | 0.019 | 0.112 | 0.199 | 0.666 |
| formation | 15m | 16 | 25,901 | -0.026 | 0.015 | 0.095 | -0.121 | -0.431 | -0.042 | -0.147 | 0.493 | -0.371 | -0.875 | -0.251 | -0.642 | 0.380 | 0.587 |
| formation | 1h | 1 | 6,721 | -0.071 | 0.001 | 0.410 | -0.481 | -2.18 | -0.072 | -0.332 | 0.479 | -0.967 | -2.86 | -0.497 | -1.42 | 0.257 | 0.541 |
| formation | 1h | 4 | 5,857 | 0.391 | -0.026 | 0.718 | -0.327 | -0.589 | 0.417 | 0.752 | 0.506 | 0.512 | 0.646 | 0.370 | 0.449 | -2.31 | -1.76 |
| formation | 1h | 16 | 1,654 | 0.896 | -0.300 | 1.52 | -0.622 | -0.293 | 1.20 | 0.562 | 0.482 | -1.22 | -0.394 | -5.33 | -1.72 | 5.28 | 1.06 |
| formation | 1d | 1 | 327 | -0.994 | 0.981 | 6.52 | -7.51 | -1.46 | -1.97 | -0.386 | 0.511 | -2.48 | -0.383 | -16.1 | -1.98 | -8.26 | -0.624 |
| formation | 1d | 4 | 327 | -3.23 | 3.30 | 7.33 | -10.6 | -1.08 | -6.53 | -0.664 | 0.477 | -2.17 | -0.157 | -23.2 | -1.77 | -13.4 | -0.558 |
| formation | 1d | 16 | 325 | 22.4 | 8.10 | 16.0 | 6.38 | 0.343 | 14.3 | 0.785 | 0.508 | 14.1 | 0.471 | -24.5 | -0.954 | 22.2 | 0.592 |
| entry | 5m | 1 | 91,003 | 0.164 | 0.047 | 0.094 | 0.070 | 3.48 | 0.117 | 5.92 | 0.510 | 0.098 | 3.16 | 0.046 | 1.65 | 0.053 | 1.19 |
| entry | 5m | 4 | 89,876 | 0.183 | 0.054 | 0.155 | 0.028 | 0.745 | 0.129 | 3.47 | 0.505 | 0.143 | 2.47 | -0.063 | -1.19 | -0.045 | -0.533 |
| entry | 5m | 16 | 85,911 | 0.211 | 0.107 | 0.122 | 0.089 | 1.24 | 0.104 | 1.47 | 0.502 | 0.135 | 1.19 | -0.080 | -0.753 | 0.197 | 1.27 |
| entry | 15m | 1 | 25,959 | 0.203 | -0.007 | 0.062 | 0.141 | 2.20 | 0.211 | 3.31 | 0.515 | 0.188 | 1.96 | -0.032 | -0.348 | 0.253 | 1.72 |
| entry | 15m | 4 | 25,271 | 0.123 | 0.052 | 0.046 | 0.077 | 0.611 | 0.071 | 0.569 | 0.505 | 0.179 | 0.979 | -0.055 | -0.278 | 0.065 | 0.230 |
| entry | 15m | 16 | 21,763 | 0.195 | -0.075 | 0.181 | 0.013 | 0.052 | 0.270 | 1.06 | 0.502 | 0.028 | 0.076 | 0.036 | 0.095 | -0.032 | -0.053 |
| entry | 1h | 1 | 4,702 | 0.097 | -0.063 | -0.030 | 0.127 | 0.351 | 0.160 | 0.447 | 0.521 | 1.01 | 2.07 | -0.334 | -0.566 | -0.695 | -0.813 |
| entry | 1h | 4 | 4,065 | 0.958 | -0.444 | 0.270 | 0.688 | 1.00 | 1.40 | 2.07 | 0.504 | 2.43 | 2.41 | -0.417 | -0.443 | -0.715 | -0.433 |
| entry | 1h | 16 | 689 | -5.48 | -2.25 | -0.563 | -4.92 | -1.67 | -3.24 | -1.14 | 0.443 | -4.66 | -1.07 | -3.04 | -0.651 | -7.30 | -1.10 |
| entry | 1d | 1 | 128 | 6.41 | 1.18 | 6.21 | 0.203 | 0.025 | 5.23 | 0.674 | 0.547 | -3.28 | -0.273 | -4.36 | -0.235 | 10.2 | 0.785 |
| entry | 1d | 4 | 128 | 10.2 | -0.673 | -2.12 | 12.3 | 0.831 | 10.8 | 0.769 | 0.578 | -2.32 | -0.115 | 19.8 | 0.633 | 35.3 | 1.18 |
| entry | 1d | 16 | 126 | 2.43 | 1.21 | 33.0 | -30.6 | -1.08 | 1.22 | 0.046 | 0.492 | -34.5 | -0.896 | -39.4 | -0.665 | -15.7 | -0.263 |


**Findings.**

- **Gaps are common and small.** About one bar in five completes a gap (21.7% of 5m bars, 20.0% of 15m, 19.4% of 1h, 22.8% of daily bars): 59 per day on 5m, 18 on 15m, 4.0 on 1h, 0.23 on 1d. Median size 1.5 bps (5m; 19% exceed 4 bps), 2.7 bps (15m; 37% exceed 4 bps), 6.1 bps (1h; 63%), 40 bps (1d; 92%). Half or more of 5m gaps are smaller than the 3 bps modelled spread. Frequencies are the same in the three sub-periods (19-24%).
- **Gaps are refilled almost always, quickly, and no more than a random zone would be.** Within the trading day, price re-enters the gap zone (within 48 5m bars) after 88.6% of 5m gaps (median 5 minutes), fills it completely after 80.9% (median 15 minutes); 15m gaps 83.9% / 74.2%, 1h gaps 69.2% / 56.4% (within the day), daily gaps 82.3% / 69.4% within 20 days. A random pseudo-zone at the same distance, same hour and volatility (B1) is re-entered 87.3% / 79.2% (5m), 82.5% / 72.7% (15m), 68.7% / 56.0% (1h): **the high fill rates are geometry (the zone is close to the price), not a property of the gap.**
  Against the displacement-matched baseline (B2: same 3-bar move, no gap) the real gaps are **less** often revisited (-1.8 pp, -2.3 pp, -4.1 pp for 5m, 15m, 1h; t=-15.8, -9.9, -7.7, same sign in all three sub-periods): a gap marks a more impulsive move that retraces slightly less. Large gaps fill least (5m, largest tercile: 72.1% fill vs 77.7% in the baseline, t=-20.7). Daily gaps show no difference (+0.2 pp, t=0.1; 396 gaps). Sensitivity: re-running the baseline with 12 instead of 5 zone-distance bins shifts these differences by about 0.5 pp (5m: -1.4 pp vs B2, +1.8 pp vs B1), so read them as -1 to -4 pp, not as precise values.
- **Forward returns are negligible.** After formation, 5m gaps drift +0.07 / +0.17 / +0.29 bps over 1 / 4 / 16 bars above B2 (t=3.8, 4.2, 3.3) but -0.07 to -0.08 bps below B1 (random times); other timeframes |t|<2.2 and the signs change with the sub-period. After the first re-entry into the zone the difference to B2 is +0.07 bps (5m, 1 bar, t=3.5) and +0.14 bps (15m, 1 bar, t=2.2), +0.69 bps (1h, 4 bars, t=1.0), and the largest mean in bps, -4.9 bps at 1h/16 bars, has t=-1.7 on 689 events. Everything is smaller than 1 bp apart from the daily and 1h/16-bar cells that are not significant.

**What this suggests testing.** Nothing directional as a standalone idea: the gap is a by-product of impulsive moves. If a "return to the gap" entry is tested, expect fills that look like 85-90% (5m) but come with no excess return; the useful question is whether the gap adds information to an impulse-continuation rule on top of displacement size (it
adds almost nothing here: +0.1 to +0.3 bps).

**What this says is not there.** No excess fill probability, no excess forward return worth more than a fraction of a basis point, no consistent sub-period pattern, at any of the four timeframes.

---

## 6. Large moves, data hours and the London fixes

### 6.1 Moves larger than 2 and 3 trailing standard deviations

**How often a 1h move exceeds k trailing hour-matched standard deviations (fat tails vs normal)**

| threshold_sd | period | hours | share_up | share_down | normal_expectation_each_side |
|---|---|---|---|---|---|
| 2 | all | 39,895 | 0.036 | 0.035 | 0.023 |
| 2 | 2015-17 | 16,899 | 0.034 | 0.034 | 0.023 |
| 2 | 2018-19 | 11,499 | 0.037 | 0.034 | 0.023 |
| 2 | 2020-21 | 11,497 | 0.036 | 0.038 | 0.023 |
| 3 | all | 39,895 | 0.012 | 0.012 | 0.001 |
| 3 | 2015-17 | 16,899 | 0.012 | 0.012 | 0.001 |
| 3 | 2018-19 | 11,499 | 0.012 | 0.011 | 0.001 |
| 3 | 2020-21 | 11,497 | 0.011 | 0.013 | 0.001 |


**After a 1-hour move larger than 2 or 3 trailing standard deviations: signed forward return (continuation positive) vs ordinary hourly moves**

Cells tested (largest |t| expected by chance alone, independent cells): K=36: E[max|t|]=2.39, 95th pct 3.19; K=108: E[max|t|]=2.77, 95th pct 3.49.

Forward windows start at the close of the large bar. 'both' signs each event by its own direction. diff = event minus matched baseline (same NY hour, ATR quintile, sub-period, direction; baseline = hourly moves with 0.5<=|z|<=1.5). t clusters by trading day. Events cluster in time (volatility bursts), so effective sample sizes are smaller than n.

| k_sd | move | horizon | n | trigger_bps | cont_bps | t | baseline_bps | diff_bps | t_diff | P_continue | diff_2015-17 | t_2015-17 | diff_2018-19 | t_2018-19 | diff_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | up (z>k) | next 1h | 1,421 | 38.1 | -0.124 | -0.155 | -0.221 | 0.097 | 0.121 | 0.458 | 1.24 | 1.12 | 0.657 | 0.855 | -2.09 | -0.984 |
| 2 | up (z>k) | next 4h | 1,421 | 38.1 | -0.369 | -0.224 | 0.468 | -0.837 | -0.508 | 0.508 | 0.878 | 0.317 | 0.175 | 0.097 | -4.30 | -1.18 |
| 2 | up (z>k) | next ~1 day | 1,421 | 38.1 | -0.742 | -0.207 | 2.15 | -2.90 | -0.798 | 0.507 | -3.43 | -0.607 | 3.30 | 0.691 | -8.52 | -1.04 |
| 2 | down (z<-k) | next 1h | 1,391 | 40.9 | -1.11 | -1.60 | -0.702 | -0.411 | -0.586 | 0.434 | -1.10 | -1.24 | -0.563 | -0.677 | 0.619 | 0.352 |
| 2 | down (z<-k) | next 4h | 1,391 | 40.9 | 0.141 | 0.100 | -0.851 | 0.992 | 0.679 | 0.468 | -1.95 | -1.08 | -2.32 | -1.57 | 7.76 | 2.13 |
| 2 | down (z<-k) | next ~1 day | 1,391 | 40.9 | -1.04 | -0.264 | -2.71 | 1.67 | 0.417 | 0.463 | -3.69 | -0.743 | -4.61 | -1.03 | 14.2 | 1.43 |
| 2 | both (continuation +) | next 1h | 2,812 | 39.5 | -0.613 | -1.21 | -0.459 | -0.154 | -0.304 | 0.446 | 0.085 | 0.127 | 0.076 | 0.128 | -0.698 | -0.538 |
| 2 | both (continuation +) | next 4h | 2,812 | 39.5 | -0.117 | -0.121 | -0.185 | 0.068 | 0.070 | 0.488 | -0.518 | -0.364 | -1.01 | -0.902 | 1.90 | 0.805 |
| 2 | both (continuation +) | next ~1 day | 2,812 | 39.5 | -0.891 | -0.468 | -0.253 | -0.638 | -0.329 | 0.485 | -3.56 | -1.35 | -0.467 | -0.194 | 3.16 | 0.660 |
| 3 | up (z>k) | next 1h | 462 | 53.0 | 0.624 | 0.338 | -0.407 | 1.03 | 0.560 | 0.459 | 6.21 | 2.33 | -0.983 | -0.609 | -4.91 | -1.05 |
| 3 | up (z>k) | next 4h | 462 | 53.0 | 1.81 | 0.601 | 0.444 | 1.37 | 0.459 | 0.504 | 7.60 | 1.54 | -2.45 | -0.558 | -4.34 | -0.775 |
| 3 | up (z>k) | next ~1 day | 462 | 53.0 | -2.89 | -0.440 | 2.33 | -5.22 | -0.786 | 0.500 | -3.08 | -0.309 | 12.0 | 1.39 | -26.3 | -1.74 |
| 3 | down (z<-k) | next 1h | 479 | 57.9 | -0.982 | -0.567 | -0.669 | -0.314 | -0.180 | 0.415 | -1.55 | -0.905 | -0.173 | -0.099 | 1.21 | 0.257 |
| 3 | down (z<-k) | next 4h | 479 | 57.9 | 1.80 | 0.635 | -0.854 | 2.66 | 0.907 | 0.466 | -2.00 | -0.610 | 1.25 | 0.507 | 9.94 | 1.30 |
| 3 | down (z<-k) | next ~1 day | 479 | 57.9 | 7.47 | 1.16 | -2.49 | 9.96 | 1.53 | 0.474 | 8.26 | 1.12 | -7.99 | -1.15 | 26.3 | 1.63 |
| 3 | both (continuation +) | next 1h | 941 | 55.5 | -0.193 | -0.164 | -0.540 | 0.347 | 0.294 | 0.437 | 2.29 | 1.56 | -0.597 | -0.480 | -1.58 | -0.513 |
| 3 | both (continuation +) | next 4h | 941 | 55.5 | 1.81 | 0.925 | -0.216 | 2.03 | 1.03 | 0.485 | 2.75 | 1.03 | -0.692 | -0.278 | 3.43 | 0.704 |
| 3 | both (continuation +) | next ~1 day | 941 | 55.5 | 2.39 | 0.682 | -0.124 | 2.51 | 0.700 | 0.487 | 2.65 | 0.532 | 2.47 | 0.484 | 2.35 | 0.278 |


- 3.6% of hours move more than 2 hour-matched standard deviations up and 3.5% down (normal: 2.3%), and 1.2% beyond 3 (normal 0.13%): fat tails, identical in the three sub-periods. Averages of the trigger move: 38-41 bps (2 sd), 53-58 bps (3 sd).
- **Neither continuation nor reversal.** The signed forward return after |z|>2 is -0.6 bps (next hour), -0.1 bps (4h), -0.9 bps (about one day) with |t|<1.3, and after |z|>3 -0.2, +1.8, +2.4 bps (|t|<0.9), none different from ordinary 0.5-1.5 sd hourly moves at the same hour and volatility (|t_diff|<1.6). Larger values appear only for individual directions and horizons, with |t|<1.7 over the full sample. In 2020-21 the downward 3-sd shocks show +10 bps (4h) and +26 bps (1 day) over the baseline (i.e. a bounce after a fall; t=1.3 and 1.6), while 2015-17 and 2018-19 show nothing like it (4h: -2.0 and +1.3 bps; 1 day: +8.3 and -8.0 bps): one-regime, not a finding.
- The plain trailing-120h standard deviation variant (no seasonal adjustment; the events are dominated by the high-volatility hours) shows +2.6 bps (next hour, |z|>3, t=1.9) and +3.7 bps (4h, t=1.6); this is the same effect as the hour of day, not a separate one (see `tables/t06_large_moves.csv`).

### 6.2 US data hours (08:30 and 14:00 NY) and the London fixes

FOMC (14:00 NY) and NFP / CPI (08:30 NY) days cannot be identified without a calendar: the 08:30 and 14:00 tables below mix release and no-release days. The first Friday of the month is used as an approximate NFP proxy (it is usually, not always, the release date).

**Volatility around scheduled releases and fixes: mean |1-minute return| relative to the quiet reference window (-60..-30 min)**

08:30 NY = US data; 10:00 NY = second-tier data and the 15:00 London PM fix in standard weeks; 14:00 NY mixes FOMC and no-FOMC days (cannot be separated without a calendar). London fixes use London local time. Ratio of 1 = same as the reference window.

| release | days | n_days | ratio_-30..-5 | ratio_-5..0 | ratio_0..5 | ratio_5..10 | ratio_10..30 | ratio_30..60 | mean_abs_1m_bps_at_0..5 | ratio_0..5_2015-17 | ratio_0..5_2018-19 | ratio_0..5_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 08:30 NY | all days | 1,749 | 1.48 | 1.46 | 2.56 | 1.78 | 1.57 | 1.61 | 4.00 | 2.87 | 2.51 | 2.23 |
| 08:30 NY | first Friday of month (NFP proxy) | 77 | 1.62 | 2.12 | 8.49 | 4.20 | 2.99 | 2.56 | 12.5 | 9.98 | 8.97 | 6.42 |
| 08:30 NY | Thursday (jobless claims) | 355 | 1.43 | 1.31 | 2.69 | 1.79 | 1.57 | 1.56 | 4.52 | 2.91 | 2.58 | 2.49 |
| 08:30 NY | Tue/Wed (no weekly regular) | 722 | 1.48 | 1.44 | 2.16 | 1.63 | 1.44 | 1.55 | 3.38 | 2.38 | 2.12 | 1.94 |
| 10:00 NY | all days | 1,749 | 1.15 | 1.02 | 1.40 | 1.11 | 1.01 | 0.943 | 3.54 | 1.37 | 1.38 | 1.45 |
| 14:00 NY | all days | 1,749 | 0.881 | 0.823 | 1.19 | 0.982 | 0.868 | 0.843 | 1.97 | 1.27 | 1.22 | 1.07 |
| 09:30 NY (US equity open) | all days | 1,749 | 0.937 | 0.780 | 1.14 | 1.07 | 0.994 | 0.995 | 3.15 | 1.02 | 1.13 | 1.28 |
| 10:30 London (AM fix) | all days | 1,749 | 0.987 | 0.978 | 1.24 | 0.937 | 0.920 | 0.942 | 1.70 | 1.30 | 1.16 | 1.22 |
| 15:00 London (PM fix) | all days | 1,749 | 1.13 | 0.996 | 1.38 | 1.09 | 0.995 | 0.931 | 3.50 | 1.34 | 1.37 | 1.43 |


**How often is the release window extreme (spike days)?**

FOMC meetings are about 8 per year (about 3% of days): a spike share of that order at 14:00 is consistent with FOMC days dominating the tail but cannot be confirmed without a calendar.

| release | threshold | days | share_of_days | days_count | share_ordinary_windows | per_year | share_2015-17 | share_2018-19 | share_2020-21 |
|---|---|---|---|---|---|---|---|---|---|
| 08:30 NY | \|first 5m move\| > 3 x median ordinary 5m \|move\| (2.7 bps) | 1,746 | 0.374 | 653 | 0.120 | 93.3 | 0.376 | 0.282 | 0.464 |
| 08:30 NY | \|first 5m move\| > 5 x median ordinary 5m \|move\| (2.7 bps) | 1,746 | 0.192 | 336 | 0.038 | 48.0 | 0.219 | 0.128 | 0.217 |
| 14:00 NY | \|first 5m move\| > 3 x median ordinary 5m \|move\| (2.7 bps) | 1,749 | 0.103 | 180 | 0.120 | 25.7 | 0.111 | 0.086 | 0.108 |
| 14:00 NY | \|first 5m move\| > 5 x median ordinary 5m \|move\| (2.7 bps) | 1,749 | 0.050 | 87 | 0.038 | 12.4 | 0.047 | 0.044 | 0.060 |


**After the first 5 minutes of the 08:30 / 14:00 / 10:00 / 09:30 NY hours: continuation (positive) or reversal (negative) of that move**

Cells tested (largest |t| expected by chance alone, independent cells): K=24: E[max|t|]=2.24, 95th pct 3.07; K=72: E[max|t|]=2.64, 95th pct 3.38.

First-5-minute move measured from the open of the release minute; forward windows start after it. Baseline = ordinary 5-minute windows (07:00-16:00 NY, away from the main release times) matched on |move| (sextiles of the real windows, in daily-ATR units), ATR quintile, sub-period and direction. 'top 20%' is chosen ex post by size (descriptive, not tradable as stated). FOMC / NFP days are not identified.

| release | days | horizon | n | first5_move_bps | cont_bps | t | baseline_bps | diff_bps | t_diff | P_continue | diff_2015-17 | t_2015-17 | diff_2018-19 | t_2018-19 | diff_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 08:30 NY | all days | 25m | 1,729 | 9.66 | 0.205 | 0.474 | -0.332 | 0.537 | 1.24 | 0.488 | 0.109 | 0.171 | -0.123 | -0.202 | 1.83 | 1.81 |
| 08:30 NY | all days | 85m | 1,729 | 9.66 | 0.445 | 0.514 | -0.298 | 0.743 | 0.857 | 0.488 | -0.064 | -0.048 | 0.257 | 0.210 | 2.42 | 1.28 |
| 08:30 NY | all days | rest of day | 1,529 | 9.79 | 2.32 | 1.46 | -0.499 | 2.82 | 1.77 | 0.504 | 0.902 | 0.399 | -2.38 | -0.898 | 9.10 | 2.76 |
| 08:30 NY | top 20% by \|move\| | 25m | 346 | 27.0 | 1.67 | 1.27 | -1.68 | 3.35 | 2.46 | 0.523 | 2.13 | 1.04 | 0.572 | 0.297 | 8.53 | 2.79 |
| 08:30 NY | top 20% by \|move\| | 85m | 346 | 27.0 | 1.57 | 0.644 | -2.70 | 4.27 | 1.69 | 0.491 | 3.28 | 0.907 | 1.90 | 0.461 | 8.60 | 1.48 |
| 08:30 NY | top 20% by \|move\| | rest of day | 305 | 27.3 | 3.85 | 0.980 | -3.45 | 7.30 | 1.81 | 0.525 | 2.92 | 0.533 | 14.4 | 1.73 | 10.1 | 1.22 |
| 14:00 NY | all days | 25m | 1,723 | 4.32 | 0.238 | 0.847 | -0.176 | 0.415 | 1.47 | 0.491 | 0.671 | 1.55 | 0.685 | 1.71 | -0.231 | -0.369 |
| 14:00 NY | all days | 85m | 1,723 | 4.32 | 0.235 | 0.491 | -0.111 | 0.346 | 0.722 | 0.485 | 1.64 | 2.09 | 0.188 | 0.255 | -1.38 | -1.46 |
| 14:00 NY | all days | rest of day | 1,523 | 4.41 | 0.005 | 0.009 | -0.152 | 0.157 | 0.252 | 0.478 | 1.28 | 1.37 | 0.671 | 0.664 | -1.74 | -1.40 |
| 14:00 NY | top 20% by \|move\| | 25m | 345 | 12.7 | 1.26 | 1.28 | -0.279 | 1.54 | 1.56 | 0.510 | 3.72 | 2.44 | -0.229 | -0.170 | -0.068 | -0.029 |
| 14:00 NY | top 20% by \|move\| | 85m | 345 | 12.7 | 1.65 | 0.983 | -0.267 | 1.92 | 1.12 | 0.458 | 6.99 | 2.50 | -3.20 | -1.35 | -0.593 | -0.164 |
| 14:00 NY | top 20% by \|move\| | rest of day | 312 | 12.7 | 2.19 | 0.997 | -0.239 | 2.43 | 1.10 | 0.471 | 7.37 | 2.28 | -1.69 | -0.597 | -1.69 | -0.325 |
| 10:00 NY | all days | 25m | 1,734 | 8.54 | -0.734 | -1.66 | -0.303 | -0.430 | -0.977 | 0.468 | -0.250 | -0.406 | -0.716 | -1.14 | -0.409 | -0.387 |
| 10:00 NY | all days | 85m | 1,734 | 8.54 | -1.12 | -1.51 | -0.264 | -0.855 | -1.15 | 0.475 | 0.149 | 0.151 | -1.75 | -1.56 | -1.44 | -0.790 |
| 10:00 NY | all days | rest of day | 1,534 | 8.80 | -1.61 | -1.28 | -0.375 | -1.23 | -0.980 | 0.481 | -0.551 | -0.311 | -2.76 | -1.24 | -1.12 | -0.434 |
| 10:00 NY | top 20% by \|move\| | 25m | 347 | 21.2 | -0.209 | -0.198 | -0.275 | 0.065 | 0.060 | 0.447 | -0.889 | -0.523 | 0.077 | 0.051 | 1.10 | 0.495 |
| 10:00 NY | top 20% by \|move\| | 85m | 347 | 21.2 | 0.458 | 0.222 | -0.629 | 1.09 | 0.514 | 0.499 | 1.61 | 0.585 | -0.005 | -0.002 | 1.34 | 0.278 |
| 10:00 NY | top 20% by \|move\| | rest of day | 312 | 21.7 | -0.195 | -0.067 | -0.987 | 0.792 | 0.268 | 0.490 | 1.37 | 0.294 | -8.52 | -1.74 | 5.25 | 1.000 |
| 09:30 NY | all days | 25m | 1,736 | 7.07 | 0.870 | 1.69 | -0.238 | 1.11 | 2.15 | 0.495 | 1.27 | 1.65 | 0.666 | 0.888 | 1.31 | 1.12 |
| 09:30 NY | all days | 85m | 1,736 | 7.07 | 0.750 | 0.881 | -0.104 | 0.854 | 1.00 | 0.503 | 0.364 | 0.321 | 0.105 | 0.084 | 2.32 | 1.11 |
| 09:30 NY | all days | rest of day | 1,536 | 7.29 | 1.87 | 1.32 | -0.042 | 1.91 | 1.35 | 0.508 | 2.77 | 1.41 | -1.76 | -0.741 | 3.28 | 1.10 |
| 09:30 NY | top 20% by \|move\| | 25m | 348 | 16.6 | 1.13 | 0.809 | -0.227 | 1.35 | 0.949 | 0.457 | 2.49 | 1.15 | 0.173 | 0.064 | 1.15 | 0.455 |
| 09:30 NY | top 20% by \|move\| | 85m | 348 | 16.6 | -1.37 | -0.631 | -0.056 | -1.31 | -0.593 | 0.443 | -1.99 | -0.777 | -2.12 | -0.791 | -0.214 | -0.045 |
| 09:30 NY | top 20% by \|move\| | rest of day | 311 | 17.0 | 1.68 | 0.501 | 0.154 | 1.53 | 0.442 | 0.495 | 3.48 | 0.706 | -0.653 | -0.141 | 0.999 | 0.155 |


**Returns around the London fixes (bps): 60 minutes before, the 5-minute fix window, 60 minutes after; and pre-to-post correlation**

Cells tested (largest |t| expected by chance alone, independent cells): K=8: E[max|t|]=1.78, 95th pct 2.73; K=24: E[max|t|]=2.24, 95th pct 3.07.

Times are London local time. For corr(pre, post) the 'mean_bps' columns hold the correlation. Fix-window |move| vs ordinary 5-minute windows (09:00-16:00 London, excluding the fixes): 10:30 London (AM fix): 0.97x (4.1 bps); 15:00 London (PM fix): 2.01x (8.5 bps).

| fix | window | n_all | mean_bps_all | t_all | n_2015-17 | mean_bps_2015-17 | t_2015-17 | n_2018-19 | mean_bps_2018-19 | t_2018-19 | n_2020-21 | mean_bps_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10:30 London (AM fix) | 60 min before fix | 1,749 | -0.380 | -1.05 | 749 | -1.17 | -2.49 | 500 | 0.882 | 1.77 | 500 | -0.461 | -0.501 |
| 10:30 London (AM fix) | fix 5 minutes | 1,749 | -0.232 | -1.66 | 749 | 0.183 | 0.861 | 500 | -0.027 | -0.147 | 500 | -1.06 | -3.29 |
| 10:30 London (AM fix) | 60 min after fix (from +5) | 1,749 | 0.458 | 1.31 | 749 | 0.918 | 1.81 | 500 | 0.207 | 0.490 | 500 | 0.018 | 0.022 |
| 10:30 London (AM fix) | corr(pre, post) | 1,749 | 0.093 | 0.896 | 749 | 0.080 | 0.889 | 500 | -0.022 | -0.445 | 500 | 0.135 | 0.703 |
| 15:00 London (PM fix) | 60 min before fix | 1,748 | -0.950 | -1.28 | 748 | -1.31 | -1.15 | 500 | -0.581 | -0.577 | 500 | -0.772 | -0.459 |
| 15:00 London (PM fix) | fix 5 minutes | 1,749 | -0.185 | -0.618 | 749 | 0.108 | 0.258 | 500 | 0.363 | 0.740 | 500 | -1.17 | -1.74 |
| 15:00 London (PM fix) | 60 min after fix (from +5) | 1,749 | 0.746 | 1.18 | 749 | 0.262 | 0.307 | 500 | 1.04 | 1.08 | 500 | 1.18 | 0.772 |
| 15:00 London (PM fix) | corr(pre, post) | 1,748 | 0.006 | 0.168 | 748 | -0.050 | -1.14 | 500 | 0.017 | 0.272 | 500 | 0.049 | 0.735 |


**Separating the London PM fix (15:00 London) from the 10:00 NY data hour: mean |5-minute move| (bps) in weeks with a 5h vs 4h London-New York offset**

In 4h-offset weeks 15:00 London falls at 11:00 NY and 10:00 NY falls at 14:00 London. If the spike follows the NY clock it is US data; if it follows the London clock it is the fix.

| weeks | days | ordinary 5m \|move\| (bps) | \|move\| 15:00 London | \|move\| 10:00 NY | \|move\| 10:30 London | \|move\| 08:30 NY |
|---|---|---|---|---|---|---|
| 5h offset (usual weeks) | 1,630 | 4.24 | 8.45 | 8.45 | 4.05 | 9.72 |
| 4h offset (US summer time, UK not) | 119 | 4.24 | 9.33 | 9.81 | 4.70 | 8.79 |


- **08:30 NY is the sharpest volatility event of the day**: the mean |1-minute return| in the first five minutes is 2.6x its level in the 07:30-08:00 reference window (4.0 bps vs 1.6 bps); on the first Friday of the month 8.5x (12.5 bps; 10.0, 9.0, 6.4x by sub-period), on Thursdays (jobless claims) 2.7x, on Tuesdays and Wednesdays 2.2x; 37% of days have a 5-minute move more than 3x the median ordinary 5-minute move at 08:30 (12% of ordinary windows do), 19% more than 5x (ordinary: 3.8%).
  The mean |5-minute move| at 08:30 is 9.7 bps (27 bps on the 20% largest days).
- **No directional edge from the first five minutes.** After the first 5 minutes of 08:30, the move continues by +0.2 bps over the next 25 minutes (t=0.5; baseline-adjusted difference +0.5 bps, t=1.2), +0.4 bps over 85 minutes and +2.3 bps (t=1.5) to the close; on the 20% largest 08:30 moves (chosen after the fact) +1.7 bps, +1.6, +3.9 bps (|t|<1.3; versus ordinary 5-minute windows of the same size +3.3, +4.3, +7.3 bps, t up to 2.5 at 25 minutes), but
  that is carried by **2020-21** (+8.5 bps at 25 minutes, t=2.8; +8.6 at 85 minutes; +10.1 to close) while 2015-17 and 2018-19 show only +0.6 to +3.3 bps (|t|<=1.0). For 14:00: +1.3 to +2.2 bps after the largest moves, positive in 2015-17 only (+3.7, +7.0, +7.4 bps; t=2.3-2.5). 14:00 shows no tail excess (10.3% of days above 3x the ordinary median against 12% of ordinary windows) and a 1.2x
  minute-volatility ratio in the first five minutes: the 8 FOMC meetings a year (about 3% of days) are invisible in this average.
- **London fixes**: the 10:30 London AM fix window has the same |5-minute move| as an ordinary window (0.97x: 4.1 vs 4.2 bps); the 15:00 London PM fix window has twice the ordinary move (2.0x, 8.5 bps), but it coincides with 10:00 NY data in standard weeks. In the 119 days where London is 4h ahead, 15:00 London (11:00 NY) shows 9.3 bps and 10:00 NY (14:00 London) 9.8 bps, both above the 4.2 bps ordinary level: the weeks
  include March 2020, so this cannot separate a fix effect from the US-data hour. **Direction**: 60 minutes before and after the fixes average -0.4 / +0.5 bps (AM) and -0.9 / +0.7 bps (PM), |t|<1.8 over the sample; the correlation between pre-fix and post-fix hour returns is 0.09 (AM, t=0.9) and 0.01 (PM, t=0.2). One sub-period cell (AM fix window, 2020-21: -1.06 bps, t=-3.3) is the largest exceedance of the section and does not repeat.

**What this suggests testing.** (1) Event-volatility structure rather than direction: the 08:30 NY window (especially first Fridays) offers 10-27 bps moves in 5 minutes, which is 2.5-7x a 4 bps cost; any strategy that can be positioned *before* the release (for example volatility breakout with a pre-release range) would be economically meaningful if the direction were unknown; test it as
a pre-release range-breakout with fixed time exit. (2) With a calendar (FOMC, NFP, CPI dates), repeat the 08:30 / 14:00 reaction tables on release days only; the current mixture dilutes any release-day effect to invisibility. (3) Treat the 2020-21 continuation after large 08:30 moves as a regime-dependent hypothesis, not a finding.

**What this says is not there.** No continuation or reversal after 2-3 sd hourly moves; no AM-fix effect; no pre/post-fix drift; no stable direction of the first-five-minutes reaction at 08:30 or 14:00 across sub-periods.

---

## 7. Cross-asset links (EURUSD as the dollar proxy, US500)

**Cross-correlation of gold returns with EURUSD and US500 returns at lags (positive lag = the other asset leads gold)**

Cells tested (largest |t| expected by chance alone, independent cells): K=50: E[max|t|]=2.51, 95th pct 3.28; K=150: E[max|t|]=2.88, 95th pct 3.58.

Robust t (White) for each lag; about 1.96 is the 5% band. 15m/1h lags are in bars of that size. Lag 0 is the contemporaneous correlation. US500 is a bid-only CFD with a corrected vendor clock: do not read anything finer than 15 minutes into it.

| pair | tf | lag | n | rho | t | rho_2015-17 | t_2015-17 | rho_2018-19 | t_2018-19 | rho_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gold vs EURUSD | 15m | -4 | 154,654 | 0.002 | 0.414 | 4.2e-04 | 0.058 | 0.007 | 1.14 | 0.002 | 0.252 |
| gold vs EURUSD | 15m | -3 | 156,389 | 0.001 | 0.273 | 0.012 | 1.84 | 0.001 | 0.224 | -0.018 | -2.31 |
| gold vs EURUSD | 15m | -2 | 158,126 | 0.003 | 0.745 | 0.005 | 0.678 | -8.5e-04 | -0.137 | 0.003 | 0.367 |
| gold vs EURUSD | 15m | -1 | 159,861 | -0.004 | -0.827 | -0.004 | -0.574 | -0.013 | -2.13 | 0.002 | 0.254 |
| gold vs EURUSD | 15m | 0 | 161,597 | 0.349 | 40.3 | 0.359 | 23.7 | 0.437 | 35.1 | 0.316 | 25.3 |
| gold vs EURUSD | 15m | 1 | 159,824 | 8.0e-04 | 0.175 | -0.002 | -0.245 | -0.008 | -1.12 | 0.010 | 1.32 |
| gold vs EURUSD | 15m | 2 | 158,050 | -0.004 | -0.842 | -2.8e-05 | -0.004 | -0.002 | -0.309 | -0.011 | -1.27 |
| gold vs EURUSD | 15m | 3 | 156,275 | 0.003 | 0.737 | 0.009 | 1.39 | 7.8e-04 | 0.129 | -0.006 | -0.789 |
| gold vs EURUSD | 15m | 4 | 154,502 | -0.002 | -0.347 | -0.006 | -0.753 | -0.003 | -0.568 | 0.004 | 0.547 |
| gold vs US500 | 15m | -4 | 151,243 | -0.006 | -0.902 | -0.007 | -0.916 | -0.008 | -1.18 | -0.003 | -0.231 |
| gold vs US500 | 15m | -3 | 152,997 | -0.003 | -0.546 | -0.007 | -0.909 | -0.004 | -0.571 | -5.2e-04 | -0.048 |
| gold vs US500 | 15m | -2 | 154,755 | -0.005 | -0.953 | 0.005 | 0.606 | -0.008 | -1.23 | -0.010 | -1.03 |
| gold vs US500 | 15m | -1 | 156,528 | 0.006 | 1.13 | 0.007 | 0.986 | 0.015 | 2.15 | 0.003 | 0.258 |
| gold vs US500 | 15m | 0 | 158,308 | -0.021 | -2.34 | -0.183 | -14.8 | -0.148 | -11.9 | 0.132 | 8.45 |
| gold vs US500 | 15m | 1 | 157,306 | -5.1e-04 | -0.081 | -0.008 | -1.10 | -0.016 | -1.95 | 0.010 | 0.859 |
| gold vs US500 | 15m | 2 | 156,758 | -0.001 | -0.230 | -0.002 | -0.225 | 0.002 | 0.278 | -0.002 | -0.229 |
| gold vs US500 | 15m | 3 | 156,202 | -0.001 | -0.204 | -0.009 | -1.36 | -0.004 | -0.700 | 0.005 | 0.522 |
| gold vs US500 | 15m | 4 | 154,416 | -0.008 | -1.54 | -0.014 | -1.65 | 6.7e-04 | 0.116 | -0.008 | -0.875 |
| gold vs EURUSD | 1h | -4 | 34,899 | 0.008 | 0.938 | 0.014 | 1.03 | 0.012 | 1.27 | -0.008 | -0.532 |
| gold vs EURUSD | 1h | -3 | 35,269 | -0.015 | -2.04 | -0.018 | -1.64 | 0.006 | 0.595 | -0.019 | -1.40 |
| gold vs EURUSD | 1h | -2 | 35,613 | 0.009 | 1.11 | 0.004 | 0.288 | 0.014 | 1.24 | 0.017 | 1.13 |
| gold vs EURUSD | 1h | -1 | 37,346 | 0.008 | 1.02 | 0.017 | 1.33 | 0.005 | 0.420 | -0.004 | -0.239 |
| gold vs EURUSD | 1h | 0 | 39,080 | 0.355 | 24.9 | 0.373 | 15.1 | 0.430 | 21.4 | 0.309 | 15.0 |
| gold vs EURUSD | 1h | 1 | 37,306 | -0.010 | -0.880 | -0.022 | -1.06 | -0.013 | -1.06 | 0.010 | 0.637 |
| gold vs EURUSD | 1h | 2 | 35,528 | -0.006 | -0.753 | -0.007 | -0.686 | 0.010 | 0.895 | -0.013 | -0.782 |
| gold vs EURUSD | 1h | 3 | 35,168 | 0.005 | 0.640 | 0.014 | 1.05 | 0.002 | 0.229 | -0.004 | -0.244 |
| gold vs EURUSD | 1h | 4 | 34,808 | -0.005 | -0.653 | -0.009 | -0.943 | 0.014 | 1.38 | -0.010 | -0.590 |
| gold vs US500 | 1h | -4 | 34,890 | 0.005 | 0.408 | 0.018 | 1.19 | -0.006 | -0.556 | -0.005 | -0.217 |
| gold vs US500 | 1h | -3 | 35,295 | -0.005 | -0.455 | 0.030 | 2.54 | -0.005 | -0.424 | -0.019 | -0.919 |
| gold vs US500 | 1h | -2 | 35,698 | 0.007 | 0.676 | -0.016 | -1.24 | -8.2e-04 | -0.069 | 0.025 | 1.32 |
| gold vs US500 | 1h | -1 | 37,489 | -0.008 | -0.716 | -0.013 | -0.856 | -0.017 | -1.28 | -0.002 | -0.099 |
| gold vs US500 | 1h | 0 | 39,275 | -0.025 | -1.71 | -0.194 | -9.31 | -0.162 | -7.21 | 0.142 | 5.39 |
| gold vs US500 | 1h | 1 | 37,501 | -0.013 | -1.08 | -0.036 | -1.84 | 0.002 | 0.120 | -0.004 | -0.206 |
| gold vs US500 | 1h | 2 | 35,708 | -0.010 | -1.04 | -0.027 | -2.14 | -0.001 | -0.107 | -0.004 | -0.229 |
| gold vs US500 | 1h | 3 | 35,298 | -0.002 | -0.214 | 0.006 | 0.467 | 0.003 | 0.306 | 0.008 | 0.380 |
| gold vs US500 | 1h | 4 | 34,888 | 0.014 | 1.28 | 0.007 | 0.653 | 0.005 | 0.509 | 0.002 | 0.092 |
| gold vs EURUSD | 1d | -3 | 1,729 | 0.030 | 1.07 | 0.012 | 0.316 | 0.002 | 0.038 | 0.081 | 1.29 |
| gold vs EURUSD | 1d | -2 | 1,730 | 0.035 | 1.30 | 0.035 | 0.963 | -0.041 | -1.05 | 0.087 | 1.37 |
| gold vs EURUSD | 1d | -1 | 1,731 | 0.046 | 1.74 | 0.002 | 0.062 | 0.077 | 1.84 | 0.111 | 1.85 |
| gold vs EURUSD | 1d | 0 | 1,732 | 0.361 | 11.0 | 0.339 | 6.32 | 0.493 | 9.43 | 0.354 | 6.47 |
| gold vs EURUSD | 1d | 1 | 1,731 | 0.019 | 0.697 | 0.027 | 0.700 | -0.067 | -1.26 | 0.057 | 0.968 |
| gold vs EURUSD | 1d | 2 | 1,730 | -0.012 | -0.438 | -0.003 | -0.089 | 0.014 | 0.341 | -0.048 | -0.785 |
| gold vs EURUSD | 1d | 3 | 1,729 | -0.044 | -1.55 | -0.036 | -1.05 | 0.003 | 0.063 | -0.101 | -1.34 |
| gold vs US500 | 1d | -3 | 1,740 | -0.002 | -0.053 | 0.031 | 0.636 | 0.043 | 0.922 | -0.039 | -0.686 |
| gold vs US500 | 1d | -2 | 1,741 | 0.052 | 1.20 | -0.058 | -1.26 | 0.005 | 0.104 | 0.137 | 1.69 |
| gold vs US500 | 1d | -1 | 1,742 | 0.060 | 1.40 | -0.005 | -0.115 | 0.148 | 2.97 | 0.068 | 0.848 |
| gold vs US500 | 1d | 0 | 1,743 | -0.014 | -0.284 | -0.204 | -3.41 | -0.108 | -2.19 | 0.135 | 1.51 |
| gold vs US500 | 1d | 1 | 1,742 | 0.005 | 0.144 | 0.019 | 0.433 | -0.041 | -0.742 | 0.016 | 0.223 |
| gold vs US500 | 1d | 2 | 1,741 | 0.041 | 1.17 | 0.055 | 1.36 | -0.020 | -0.437 | 0.057 | 0.887 |
| gold vs US500 | 1d | 3 | 1,740 | -0.020 | -0.526 | 0.030 | 0.830 | -0.042 | -1.01 | -0.041 | -0.575 |


**Do the other asset's last 4 returns predict the target after the target's own last 4 returns? (joint Wald test, Newey-West)**

Cells tested (largest |t| expected by chance alone, independent cells): K=12: E[max|t|]=1.96, 95th pct 2.86; K=36: E[max|t|]=2.39, 95th pct 3.19.

dR2_pct = increase in R-squared (percentage points) from adding the other asset's 4 lags. wald_p tests all 4 lag coefficients = 0. bps_per_1sd_move_of_lag1 = coefficient on lag 1 times one standard deviation of the other asset's bar return, in bps of the target.

| pair | tf | target | other asset's lags | n | sum_coef | first-lag t | bps_per_1sd_move_of_lag1 | dR2_pct | wald_p | wald_p_2015-17 | wald_p_2018-19 | wald_p_2020-21 | dR2_pct_2015-17 | dR2_pct_2018-19 | dR2_pct_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gold & EURUSD | 15m | gold | EURUSD | 154,395 | 0.006 | 1.29 | 0.061 | 0.005 | 0.256 | 0.283 | 0.855 | 0.100 | 0.027 | 0.006 | 0.037 |
| gold & EURUSD | 15m | EURUSD | gold | 154,435 | 0.006 | 1.34 | 0.037 | 0.005 | 0.736 | 0.540 | 0.746 | 0.290 | 0.018 | 0.007 | 0.029 |
| gold & US500 | 15m | gold | US500 | 150,793 | -0.007 | -0.156 | -0.009 | 0.006 | 0.876 | 0.189 | 0.179 | 0.519 | 0.033 | 0.032 | 0.067 |
| gold & US500 | 15m | US500 | gold | 149,251 | -0.010 | 1.30 | 0.083 | 0.014 | 0.341 | 0.798 | 0.129 | 0.864 | 0.011 | 0.036 | 0.010 |
| gold & EURUSD | 1h | gold | EURUSD | 31,909 | -0.037 | -1.29 | -0.333 | 0.048 | 0.228 | 0.190 | 0.240 | 0.582 | 0.192 | 0.073 | 0.053 |
| gold & EURUSD | 1h | EURUSD | gold | 31,950 | 0.008 | 0.504 | 0.051 | 0.029 | 0.176 | 0.490 | 0.360 | 0.309 | 0.040 | 0.070 | 0.093 |
| gold & US500 | 1h | gold | US500 | 32,071 | -0.012 | -1.07 | -0.221 | 0.037 | 0.218 | 0.178 | 0.995 | 0.561 | 0.128 | 0.002 | -0.010 |
| gold & US500 | 1h | US500 | gold | 32,055 | 0.014 | -0.771 | -0.206 | 0.025 | 0.561 | 0.075 | 0.789 | 0.592 | 0.104 | 0.030 | 0.088 |
| gold & EURUSD | 1d | gold | EURUSD | 1,725 | -0.117 | 0.309 | 0.755 | 0.309 | 0.377 | 0.298 | 0.900 | 0.641 | 0.491 | 0.280 | 1.24 |
| gold & EURUSD | 1d | EURUSD | gold | 1,724 | 0.054 | 2.07 | 2.99 | 0.869 | 0.014 | 0.587 | 0.074 | 0.101 | 0.534 | 1.24 | 2.22 |
| gold & US500 | 1d | gold | US500 | 1,736 | 0.048 | 0.302 | 1.16 | 0.237 | 0.715 | 0.377 | 0.855 | 0.423 | 0.657 | 0.399 | 1.19 |
| gold & US500 | 1d | US500 | gold | 1,735 | 0.154 | 1.66 | 6.08 | 0.703 | 0.476 | 0.206 | 0.020 | 0.388 | 1.01 | 2.60 | 2.69 |


**Contemporaneous correlation of gold with EURUSD and US500 by year, session, gold volatility regime and equity day type**

Cells tested (largest |t| expected by chance alone, independent cells): K=72: E[max|t|]=2.64, 95th pct 3.38.

1h correlations use hourly bar returns; 1d use trading-day close-to-close. The equity day type is defined from the same day's US500 move (ex post, descriptive). Session rows exist only for 1h (daily rows are blank).

| pair | regime | value | n_1h | corr_1h | t_vs_0_1h | n_1d | corr_1d | t_vs_0_1d |
|---|---|---|---|---|---|---|---|---|
| gold vs EURUSD | year | 2015 | 5,644 | 0.362 | 10.5 | 248 | 0.285 | 3.94 |
| gold vs EURUSD | year | 2016 | 5,652 | 0.332 | 6.67 | 250 | 0.346 | 2.92 |
| gold vs EURUSD | year | 2017 | 5,623 | 0.510 | 14.9 | 250 | 0.485 | 6.38 |
| gold vs EURUSD | year | 2018 | 5,636 | 0.530 | 19.2 | 250 | 0.572 | 7.47 |
| gold vs EURUSD | year | 2019 | 5,635 | 0.348 | 11.0 | 250 | 0.436 | 5.72 |
| gold vs EURUSD | year | 2020 | 5,293 | 0.254 | 9.55 | 235 | 0.293 | 4.06 |
| gold vs EURUSD | year | 2021 | 5,597 | 0.413 | 13.0 | 249 | 0.451 | 5.56 |
| gold vs EURUSD | session | roll | 1,778 | 0.248 | 5.67 | - | - | - |
| gold vs EURUSD | session | asia | 12,610 | 0.280 | 7.34 | - | - | - |
| gold vs EURUSD | session | london | 8,823 | 0.289 | 16.0 | - | - | - |
| gold vs EURUSD | session | overlap | 7,142 | 0.401 | 16.8 | - | - | - |
| gold vs EURUSD | session | nypm | 8,727 | 0.438 | 11.3 | - | - | - |
| gold vs EURUSD | gold vol regime (causal tercile) | low | 15,478 | 0.437 | 15.2 | 682 | 0.448 | 9.15 |
| gold vs EURUSD | gold vol regime (causal tercile) | mid | 11,896 | 0.381 | 21.1 | 529 | 0.406 | 7.99 |
| gold vs EURUSD | gold vol regime (causal tercile) | high | 10,329 | 0.289 | 10.9 | 461 | 0.319 | 4.71 |
| gold vs EURUSD | equity day type (ex post) | US500 day < -1% | 3,648 | 0.245 | 4.94 | 166 | 0.196 | 1.59 |
| gold vs EURUSD | equity day type (ex post) | US500 day > +1% | 4,586 | 0.294 | 8.01 | 208 | 0.271 | 3.38 |
| gold vs EURUSD | equity day type (ex post) | US500 day within +-1% | 29,686 | 0.398 | 25.8 | 1,353 | 0.424 | 12.9 |
| gold vs US500 | year | 2015 | 5,643 | -0.092 | -3.57 | 248 | -0.077 | -1.14 |
| gold vs US500 | year | 2016 | 5,647 | -0.274 | -6.92 | 250 | -0.340 | -2.80 |
| gold vs US500 | year | 2017 | 5,518 | -0.270 | -10.8 | 245 | -0.226 | -2.86 |
| gold vs US500 | year | 2018 | 5,638 | -0.063 | -2.91 | 250 | 0.020 | 0.326 |
| gold vs US500 | year | 2019 | 5,625 | -0.288 | -6.65 | 250 | -0.255 | -3.23 |
| gold vs US500 | year | 2020 | 5,609 | 0.147 | 4.18 | 251 | 0.139 | 1.19 |
| gold vs US500 | year | 2021 | 5,595 | 0.146 | 6.22 | 249 | 0.141 | 2.15 |
| gold vs US500 | session | roll | 1,787 | -0.134 | -2.78 | - | - | - |
| gold vs US500 | session | asia | 12,686 | -0.024 | -0.641 | - | - | - |
| gold vs US500 | session | london | 8,847 | -0.083 | -3.79 | - | - | - |
| gold vs US500 | session | overlap | 7,174 | -0.025 | -0.856 | - | - | - |
| gold vs US500 | session | nypm | 8,781 | 0.017 | 0.657 | - | - | - |
| gold vs US500 | gold vol regime (causal tercile) | low | 15,486 | -0.068 | -3.09 | 682 | -0.022 | -0.481 |
| gold vs US500 | gold vol regime (causal tercile) | mid | 12,038 | -0.051 | -3.23 | 535 | -0.071 | -1.50 |
| gold vs US500 | gold vol regime (causal tercile) | high | 10,375 | 0.015 | 0.539 | 466 | 0.032 | 0.344 |
| gold vs US500 | equity day type (ex post) | US500 day < -1% | 3,665 | 0.044 | 0.933 | 168 | 0.116 | 0.833 |
| gold vs US500 | equity day type (ex post) | US500 day > +1% | 4,691 | -0.036 | -0.878 | 214 | 0.057 | 0.288 |
| gold vs US500 | equity day type (ex post) | US500 day within +-1% | 29,900 | -0.046 | -4.11 | 1,361 | -0.025 | -0.814 |


**US500 clock check: mean |15-minute return| (bps) around the 09:30 NY equity open, by year and in the weeks when London is 4h vs 5h ahead of New York**

A vendor clock off by an hour in part of the year would flatten the 09:30/09:15 ratio (about 2-3 when aligned) in that part.

| sample | bars | \|r\|_08:30 | \|r\|_09:15 | \|r\|_09:30 | \|r\|_09:45 | \|r\|_10:30 | ratio_0930_over_0915 | ratio_0830_over_0815 |
|---|---|---|---|---|---|---|---|---|
| 2015 | 23,442 | 9.36 | 6.00 | 19.1 | 11.8 | 12.4 | 3.19 | 1.93 |
| 2016 | 23,422 | 6.96 | 5.17 | 14.3 | 11.2 | 10.2 | 2.77 | 1.44 |
| 2017 | 22,682 | 3.56 | 2.86 | 7.94 | 6.52 | 5.83 | 2.77 | 1.23 |
| 2018 | 23,434 | 7.26 | 5.74 | 13.5 | 12.9 | 11.7 | 2.35 | 1.40 |
| 2019 | 22,774 | 6.48 | 4.98 | 13.2 | 9.74 | 9.23 | 2.66 | 1.61 |
| 2020 | 22,715 | 12.5 | 9.67 | 23.7 | 22.0 | 16.8 | 2.45 | 1.25 |
| 2021 | 22,780 | 7.32 | 4.94 | 14.2 | 12.2 | 9.66 | 2.88 | 1.64 |
| weeks with 5h offset (all years) | 150,672 | 7.46 | 5.39 | 14.7 | 11.8 | 10.6 | 2.73 | 1.50 |
| weeks with 4h offset (all years) | 10,577 | 10.3 | 9.06 | 21.5 | 20.0 | 14.7 | 2.38 | 1.24 |


- **Gold and EURUSD move together and neither leads.** The contemporaneous correlation is +0.35 at 15 minutes (t=40), +0.355 at 1 hour and +0.36 daily, and stable in sign and roughly in size across sub-periods (+0.36, +0.44, +0.32 at 15 minutes); by year it ranges from 0.25 (2020) to 0.53 (2018) at 1h. It is higher in low-volatility regimes (0.44) than in high-volatility ones (0.29) and in the NY afternoon (0.44) than in Asia (0.28).
  At every non-zero lag at 15 minutes and 1 hour the correlation is below 0.016 in absolute value (|t|<2.1; the largest, 1h lag -3, is -0.015 with t=-2.0, one cell of 44). At daily frequency gold's return correlates +0.046 with EURUSD of the **next** day (gold leads, t=1.7), and gold's four daily lags add 0.87 pp of R² to EURUSD's own lags (Wald p=0.014, 2015-17 p=0.59, 2018-19 0.07, 2020-21 0.10): one of 12 lead tests, at the 1.4% level; with 12 true nulls the smallest p-value falls below 1.4% about 16% of the time. The 15m and 1h tests give p between 0.18 and 0.88.
- **Gold and US500: a regime flip, no lead.** The full-sample correlation is about zero (-0.02 at 15m and 1h, -0.01 daily) because the sign changes: 1h correlation by year is -0.09 (2015), -0.27 (2016), -0.27 (2017), -0.06 (2018), -0.29 (2019), then **+0.15 (2020) and +0.15 (2021)** (|t| 3-11). Daily: -0.08, -0.34, -0.23, +0.02, -0.26, +0.14, +0.14. Correlation is negative in the London morning (-0.08, t=-3.8) and the roll session (-0.13) and zero in the NY afternoon (+0.02). There is no lead in either direction (|rho|<0.015 at 15m and 1h at all lags, no joint test below p=0.075 except one daily 2018-19 cell at 0.020).
- **US500 clock is sound at 15 minutes**: the 09:30 equity-open spike is 2.4-3.2x the 09:15 level in every year and 2.4x in the 4h-offset weeks (2.7x elsewhere).

**What this suggests testing.** (1) Treat EURUSD as a contemporaneous risk factor (about 12% of gold's variance at 1h, rho 0.35): an EURUSD residual (gold move not explained by the dollar) for entry timing or exposure netting, rather than a lead-lag signal. (2) For portfolio construction, do not assume the US500 hedge: the sign of the gold-equity correlation depends on the regime (negative to 2019, positive 2020-21).

**What this says is not there.** No exploitable lead or lag between gold and EURUSD or US500 at 15 minutes, 1 hour or 1 day beyond the 5% level expected from chance; no stable sign of the gold-equity correlation.

---

## 8. Day-level regimes

Definitions fixed before looking: efficiency = |close - open| / (high - low) over the trading day; trend day if efficiency >= 0.50, range day if <= 0.25, otherwise mixed (robustness split 0.6 / 0.2 reported for base rates). Information sets: 03:00 NY (end of the Asian window) and the previous close.

**Day types: base rates (trend: efficiency >= 0.5, range: <= 0.25; alt split 0.6 / 0.2)**

The last two rows simulate driftless Gaussian random walks (276 five-minute steps a day) to show what these classes would give by chance, with constant volatility and with gold's intraday volatility profile.

| period | days | P(trend) | P(mixed) | P(range) | P(trend) alt 0.6/0.2 | P(mixed) alt 0.6/0.2 | P(range) alt 0.6/0.2 | mean_efficiency | mean_range_over_ATR14 | P(trend day closes up \| trend) |
|---|---|---|---|---|---|---|---|---|---|---|
| all | 1,738 | 0.424 | 0.314 | 0.262 | 0.300 | 0.495 | 0.204 | 0.442 | 1.03 | 0.506 |
| 2015-17 | 738 | 0.427 | 0.335 | 0.238 | 0.308 | 0.503 | 0.190 | 0.449 | 1.01 | 0.473 |
| 2018-19 | 500 | 0.436 | 0.288 | 0.276 | 0.296 | 0.490 | 0.214 | 0.439 | 1.02 | 0.505 |
| 2020-21 | 500 | 0.408 | 0.308 | 0.284 | 0.294 | 0.490 | 0.216 | 0.436 | 1.05 | 0.559 |
| random-walk reference (constant volatility) | 20,000 | 0.483 | 0.271 | 0.246 | 0.369 | 0.436 | 0.196 | 0.481 | - | - |
| random-walk reference (empirical intraday volatility profile) | 20,000 | 0.488 | 0.268 | 0.243 | 0.371 | 0.435 | 0.193 | 0.483 | - | - |


**What known by 03:00 NY (or the previous close) changes the probability of a trend day / range day?**

Cells tested (largest |t| expected by chance alone, independent cells): K=42: E[max|t|]=2.45, 95th pct 3.23; K=126: E[max|t|]=2.82, 95th pct 3.54.

Base rates (all days): P(trend)=0.424, P(range)=0.262. z = (bin rate - base rate)/sqrt(base(1-base)/n) (binomial; days treated as independent). Quintile/tercile cut points are taken from the whole discovery sample (a descriptive split). Bins of one predictor are not independent cells.

| predictor | bin | n | P(trend) | z_trend | P(range) | z_range | mean_eff | P(trend)_2015-17 | z_2015-17 | P(trend)_2018-19 | z_2018-19 | P(trend)_2020-21 | z_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| \|Asian net move\| / ATR14 | Q5 | 348 | 0.503 | 2.98 | 0.230 | -1.38 | 0.497 | 0.525 | 2.35 | 0.467 | 0.653 | 0.510 | 2.08 |
| Asian efficiency \|net\|/range | Q1 | 580 | 0.378 | -2.26 | 0.281 | 1.02 | 0.408 | 0.356 | -2.20 | 0.422 | -0.348 | 0.368 | -1.11 |
| Asian efficiency \|net\|/range | Q3 | 579 | 0.475 | 2.48 | 0.237 | -1.41 | 0.480 | 0.490 | 2.02 | 0.472 | 0.952 | 0.454 | 1.15 |
| prior day type | trend | 738 | 0.404 | -1.11 | 0.295 | 2.04 | 0.428 | 0.406 | -0.735 | 0.416 | -0.611 | 0.387 | -0.603 |
| prior day efficiency | Q1 | 580 | 0.441 | 0.844 | 0.212 | -2.75 | 0.461 | 0.442 | 0.470 | 0.439 | 0.088 | 0.443 | 0.927 |
| prior day efficiency | Q3 | 579 | 0.382 | -2.06 | 0.316 | 2.94 | 0.414 | 0.386 | -1.32 | 0.380 | -1.43 | 0.377 | -0.815 |
| prior day range / ATR14 | Q5 | 348 | 0.365 | -2.23 | 0.322 | 2.52 | 0.414 | 0.338 | -2.14 | 0.336 | -2.08 | 0.434 | 0.533 |


**Does today's type depend on yesterday's type? (transition probabilities; chi-square p for independence)**

Cells tested (largest |t| expected by chance alone, independent cells): K=1: E[max|t|]=0.80, 95th pct 1.96; K=4: E[max|t|]=1.46, 95th pct 2.49.

| period | prior day | n | P(trend today) | P(mixed today) | P(range today) | chi2_p_all_rows |
|---|---|---|---|---|---|---|
| all | trend | 738 | 0.404 | 0.301 | 0.295 | 0.087 |
| all | mixed | 544 | 0.439 | 0.312 | 0.248 | 0.087 |
| all | range | 456 | 0.439 | 0.336 | 0.226 | 0.087 |


**Does the direction of the Asian-session move (20:00-03:00 NY) predict the direction of 03:00-17:00 NY?**

Cells tested (largest |t| expected by chance alone, independent cells): K=5: E[max|t|]=1.57, 95th pct 2.57; K=15: E[max|t|]=2.05, 95th pct 2.93.

| \|Asian move\| quintile | n | mean_\|asian move\|_ATR | P(rest of day moves with Asia) | t_vs_50% | mean rest-of-day return in Asian direction (bps) | t | P_same_2015-17 | bps_2015-17 | P_same_2018-19 | bps_2018-19 | P_same_2020-21 | bps_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q1 | 348 | 0.031 | 0.494 | -0.214 | -5.20 | -1.38 | 0.500 | -6.64 | 0.526 | 4.42 | 0.457 | -11.9 |
| Q2 | 347 | 0.092 | 0.493 | -0.268 | -0.985 | -0.226 | 0.460 | -4.64 | 0.539 | 4.33 | 0.500 | -0.290 |
| Q3 | 348 | 0.168 | 0.466 | -1.29 | -0.530 | -0.135 | 0.453 | -5.00 | 0.464 | -4.59 | 0.485 | 10.6 |
| Q4 | 347 | 0.262 | 0.516 | 0.590 | 3.18 | 0.758 | 0.531 | 2.17 | 0.536 | 2.22 | 0.467 | 6.00 |
| Q5 | 348 | 0.484 | 0.506 | 0.214 | 8.48 | 1.99 | 0.539 | 7.74 | 0.467 | -2.82 | 0.500 | 21.6 |


**Out-of-sample forecast of trend / range days from information known at 03:00 NY (expanding-window logistic regression, refit each year)**

Cells tested (largest |t| expected by chance alone, independent cells): K=8: E[max|t|]=1.78, 95th pct 2.73; K=8: E[max|t|]=1.78, 95th pct 2.73.

Features: Asian range and overnight range (log, ATR units), |Asian move|, Asian efficiency, prior-day efficiency and range, volatility regime rank, opening gap, weekday dummies. AUC 0.5 = no skill. 95% interval from 400 day-resampling bootstraps (ignores serial dependence).

| target | OOS sample | n_days | base rate | AUC | AUC_ci_lo | AUC_ci_hi | Brier skill vs base rate | P(event \| top-20% forecast) | P(event \| bottom-20% forecast) |
|---|---|---|---|---|---|---|---|---|---|
| trend day | 2017-21 (all OOS) | 1,250 | 0.436 | 0.539 | 0.509 | 0.572 | -0.003 | 0.504 | 0.412 |
| trend day | 2017 | 250 | 0.492 | 0.615 | 0.546 | 0.685 | 0.041 | 0.720 | 0.460 |
| trend day | 2018-19 | 500 | 0.436 | 0.511 | 0.464 | 0.565 | -0.032 | 0.450 | 0.430 |
| trend day | 2020-21 | 500 | 0.408 | 0.537 | 0.486 | 0.590 | 0.002 | 0.480 | 0.390 |
| range day | 2017-21 (all OOS) | 1,250 | 0.272 | 0.530 | 0.493 | 0.566 | -0.010 | 0.316 | 0.244 |
| range day | 2017 | 250 | 0.240 | 0.567 | 0.480 | 0.654 | 0.008 | 0.320 | 0.220 |
| range day | 2018-19 | 500 | 0.276 | 0.502 | 0.447 | 0.562 | -0.026 | 0.340 | 0.300 |
| range day | 2020-21 | 500 | 0.284 | 0.530 | 0.473 | 0.583 | -0.002 | 0.310 | 0.210 |


**Out-of-sample R-squared for log(day range / ATR14) from the same 03:00 NY information set**

Cells tested (largest |t| expected by chance alone, independent cells): K=1: E[max|t|]=0.80, 95th pct 1.96; K=3: E[max|t|]=1.33, 95th pct 2.39.

| OOS sample | n_days | R2_oos log(range/ATR14) | t_DM |
|---|---|---|---|
| 2017-21 (all OOS) | 1,250 | 0.191 | 5.91 |
| 2017 | 250 | 0.128 | 2.20 |
| 2018-19 | 500 | 0.148 | 4.19 |
| 2020-21 | 500 | 0.248 | 4.14 |


- **Gold has fewer trend days than a random walk.** 42.4% of days have efficiency >= 0.5 against 48.8% for a driftless Gaussian walk that follows the same intraday volatility profile (P(range): 26.2% vs 24.4%; mean efficiency 0.44 vs 0.48): compatible with the sub-hour mean reversion of section 2. Stable across sub-periods (42.7%, 43.6%, 40.8%); the alternative thresholds 0.6/0.2 give 30.0% trend vs 37.1% for the random walk.
- **Day type is essentially unpredictable at 03:00 NY.** Out of sample (expanding logistic regression refit yearly, 2017-2021) the AUC for a trend day is 0.54 (95% interval 0.51-0.57; 0.62 in 2017, 0.51 in 2018-19, 0.54 in 2020-21), for a range day 0.53 (0.49-0.56), Brier skill about zero; the top-quintile forecast raises P(trend) from the 43.6% base rate to 50.4% and the bottom quintile lowers it to 41.2%. The largest single predictor bins:
  |Asian net move| in the top quintile has P(trend)=50.3% (z=3.0; 52.5%, 46.7%, 51.0% in sub-periods: not consistent), Asian efficiency in the top tercile 47.5% (z=2.5), a prior day with range in the top quintile of ATR 36.5% (z=-2.2; -2.1, -2.1, +0.5 in the sub-periods). Weekday, volatility regime, opening gap and prior-day type carry nothing (prior day's type: chi-square p=0.09, and
  0.32, 0.82, 0.20 within sub-periods). Of the 84 predictor-bin cells, 9 have |z|>2 (3.8 expected) and none exceeds 3.
- **The day's range is predictable (it is the volatility result again)**: out-of-sample R² of log(range/ATR14) from the 03:00 NY information is 0.19 (t_DM=5.9; 0.13, 0.15, 0.25 by sub-period).
- **Direction**: the Asian move does not predict the sign of the rest of the day (P=46.6-51.6% across the quintiles of |Asian move|; the largest quintile: +8.5 bps in the Asian direction, t=2.0; +7.7, -2.8, +21.6 bps across sub-periods).

**What this suggests testing.** Use day-type labels (a transformation of efficiency) only as conditioning variables for position size or stop width after the fact, not as predictable regimes; the ex-ante signal is volatility, not trendiness. If a trend-following rule is
tested, it competes with a world that has about 6 percentage points fewer trend days than chance.

**What this says is not there.** No predictable trend/range classification from the Asian session, the prior day, the weekday, the volatility regime or the opening gap; no Asian-session directional lead.

---

## 9. Ranked list: the ten most promising structural facts for strategy design

Ranking weighs strength of evidence (sample, stability over 2015-17 / 2018-19 / 2020-21, robustness to chance) and usefulness for design. "Size" is the gross
economic effect in bps per event, set against the lab's modelled round-trip cost of about 4 bps and a raw-spread account at about 2 bps. Two kinds of facts appear: **enabling** (they say where or when an edge could pay its costs) and
**directional** (candidate sources of edge). Honest summary: the enabling facts are strong; the directional facts are all smaller than 4 bps except two selected cells.

| Rank | Type | Structural fact (discovery data, descriptive) | Strength of evidence | Economic size | vs 4 bps cost | vs 2 bps cost |
|---|---|---|---|---|---|---|
| 1 | enabling | **Hour-of-day volatility and activity seasonality**: 08:00-11:00 NY (US data, COMEX open, equity open) has 1.3-1.85x average range and 1.8-2.0x average ticks; 23:00-01:00 and 16:00 NY about 0.6x | Very strong; profile identical across sub-periods (correlation 0.96-0.99); t 20-40 | Mean abs 1h move 19.6-21.8 bps at 08-10 NY vs 6.4-7.7 bps in thin hours | 4.9-5.5x vs 1.6-1.9x | 9.8-10.9x vs 3.2-3.8x |
| 2 | enabling | **Volatility is forecastable out of sample** (HAR on trailing RV: R² 0.63 next day; 0.43-0.68 for next session); persistence, clustering (15m abs-return ACF 0.26) | Very strong; positive in every sub-period (R² 0.63 in 2017, 0.56 in 2018-19, 0.67 in 2020-21; t_DM 3.0-7.9) | Forecast top vs bottom quintile realised range 188 vs 92 bps (2.0x) | Cost = 2.1% vs 4.3% of the day's range | 1.1% vs 2.2% |
| 3 | directional (long) | **Gold's drift accrues between 17:00 and 20:00 NY**: gap +1.38 bps/day (t=5.0) plus roll session +1.27 bps (t=2.9) = **+2.65 bps/day (t=5.3)**, 112% of the full-day drift (2.36 bps, t=1.1); the other three sessions net -0.3 bps | Moderate: positive in all three sub-periods (2.42 / 2.59 / 3.06 bps; t 3.5 / 3.6 / 2.6) but the mix moves from the roll session (2.0 to 0.2) to the gap (0.4 to 2.9); may be a thin-hour mid-quote artefact; long bias earns no credit in the lab's timing metric (net of average exposure) and a long pays 1 bp/night swap | +2.65 bps gross per day; exposure-matched timing excess about +2.3 bps per day | 0.7x (net negative after one round trip) | 1.3x (marginal, before swap) |
| 4 | enabling | **Thin hours: constant 3 bps spread likely understated** at 16:00, 18:00-19:00, 23:00-00:00 NY (0.33-0.56x median ticks; median 1m range 1.1-1.3 bps; Sunday open: 1-minute range 7 bps over the first five minutes); the 1m median range is below the modelled spread in 20 of 23 hours | Strong (descriptive; real spread unobserved) | Not quantifiable from mid data; a typical 1h move there is only 6.4-8.8 bps | 1.6-2.2x a 4 bps cost | 3.2-4.4x |
| 5 | directional | **First touches of prior-day / prior-week / Asian extremes are broken at the touch bar more often than a matched baseline** (sweep rate -9.0 pp PDH, t=-5.1; -7.7 PDL; -9.2 PWH; -8.7 PWL; -5.7 ASH); fading "liquidity sweeps" faces a headwind; continuation after PDH break +1.45 bps / 15m | Moderate: large t but fades (PDH -12.3, -8.8, -4.6 pp); calibration error of the baseline about 2.5 pp | +1 to +2 bps continuation; up to +5 bps (PWH break 1h, t=1.9) | 0.25-0.5x (PWH: 1.3x) | 0.5-1x (PWH: 2.5x) |
| 6 | directional | **Sub-hour mean reversion** (lag-1 ACF 1m -0.021, 5m -0.032, 15m -0.018; VR(1h) 0.89; H=0.48 below 15 minutes); next bar after the largest 10% of 5-minute falls +0.32 bps (t=8.6), after the largest 1% +1.0 bps (t=5.0) | Strong and stable in sign (all sub-periods), but tiny | 0.3-1.0 bps per bar; the reversal after rises is weaker (-0.2 to -0.4 bps) | 0.1-0.25x | 0.15-0.5x |
| 7 | directional | **Prior-day-close break continues to the close of day**: first touch of the previous close (after the first 30 minutes) closing beyond it, then +15.3 bps vs matched baseline (195 events, about 28 a year) | Weak: t=2.9 is the largest of 80 cells (26% chance of that by luck); +20.1, +4.9, +19.3 bps by sub-period (same sign) but the 15m, 1h, 4h cells are +1.7, +1.8, +1.6 bps (t 2.0, 1.3, 0.6) | +15 bps (rest of day) | 3.8x if real | 7.6x if real |
| 8 | directional | **$50 round-number break continues** (close beyond on the first 5-minute touch): +3.9 bps / 15m (t=2.9), +4.1 / 1h (t=1.9), +11.4 / rest of day (t=2.0); 273 events, about 39 a year; strongest 2020-21 (+7.3 bps / 15m, t=3.3), 2015-17 near zero at RD | Weak: one of 10 level families; $10 and placebo levels show nothing; the same-sign pattern holds at 15m and 1h only | +4 to +11 bps | 1.0-2.8x if real | 2-5.7x if real |
| 9 | enabling | **08:30 NY release volatility**: first 5 minutes 2.6x the pre-release level (8.5x on first Fridays); 37% of days with a 5m move >3x the ordinary median; first-5-minute mean absolute move 9.7 bps (27 bps on the top 20% of days) | Very strong for volatility; direction not predictable (continuation +0.2 bps / 25 min, t=0.5; 2020-21 only +8.5 bps, t=2.8) | Mean absolute move 9.7 bps, top 20%: 27 bps | 2.4x / 6.7x | 4.8x / 13x |
| 10 | enabling | **Gold-EURUSD correlation +0.35 at 15m, 1h and 1d (range 0.25-0.53 by year), no lead or lag; gold-US500 flips sign (-0.27 in 2016-17 and 2019, +0.15 in 2020-21)** | Strong (t 25-40 at lag 0; stable); no lead-lag (absolute correlation below 0.016 at all other lags) | Explains about 12% of gold's variance at 1h; no standalone return | n/a (risk factor) | n/a |

The Asian range as a volatility predictor (slope 0.18, t=6.7, R² 3.3%; narrow Asian session -> both sides broken on 56% of days vs 19% when wide) ranks just outside the ten.

**What the ranking does not claim.** Nothing in the directional rows (3, 5-8) has been shown to survive a 2-4 bps cost, a trial count, or the confirmation window. Ranks 7 and 8 are single selected cells whose t-statistics are about what the largest of 80 cells produces by chance.

---

## 10. Main things that are not there (summary)

- Direction by hour, session, weekday, day of month or month of year (only a post-roll bucket, section 1.4 and ranked fact 3).
- Trend persistence at any horizon from 1 hour to 1 month; session-to-session momentum or reversal; daily autocorrelation; sign persistence above 50%.
- Any range expansion after compression beyond ordinary volatility persistence; any directional signal in the Asian session or the prior day; any ex-ante predictability of trend / range days (AUC 0.54).
- Special touch frequency, post-touch volatility or excess forward returns at the levels tested beyond the small, selected cells in section 4.
- Excess fill probability or forward returns for fair value gaps beyond a fraction of a basis point.
- Continuation or reversal after 2-3 sd hourly moves; an AM-fix effect; pre/post-fix drift; a stable direction for the 08:30 / 14:00 reaction.
- A lead-lag relationship between gold and EURUSD or US500; a stable sign for gold-equity correlation.

## 11. Multiple testing at a glance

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


## 12. Data problems, limits and what could not be done

**Data problems found**
1. **Mid prices with a modelled spread.** The real spread (and its hourly pattern) is unobserved; hours of thin quoting (tick counts 0.33-0.56x median) are where the constant 3 bps is most likely wrong. The tick-count volume is a quote-activity proxy.
2. **63 stray 1-minute bars inside the 17:00-18:00 NY closure** were dropped. 2,911 minute-level gaps exist: 1,212 daily closures, about 360 weekends, 961 single missing minutes (treated as continuous), plus holiday stubs; **57 partial trading days** (US holiday stubs of about 1,140 minutes and the final day, 60 minutes) are excluded from day-level tables.
3. **The last trading day is cut**: discovery data stop at 2021-12-30 23:59 UTC (18:59 NY), so 2021-12-31 holds only 60 minutes; this is a boundary of the data window, not a vendor defect.
4. **Lab 1-day bars roll at 22:00 UTC** (17:00 NY in winter, 18:00 NY in summer); this is equivalent to the 17:00-NY day only because the market is closed between 17:00 and 18:00 NY. The atlas builds its own trading days from 1-minute bars (checked: lab 5m, 15m and 1h bars equal a resample of the 1m bars exactly).
5. **The 17:00-20:00 NY drift (+2.65 bps/day) is measured on mid quotes in the thinnest hours** and cannot be checked against bid/ask data with what is available; a quote artefact cannot be excluded.
6. **US500 is a bid-only CFD series with a corrected vendor clock**: used only at 15 minutes and above; the 09:30 NY equity-open spike sits at the right slot in every year (ratio 2.4-3.2x) and in the 4h-offset weeks.
7. The **matched baseline** in section 4 has a calibration error of about 2.5 pp in sweep rate and 1-1.5 bps in forward returns (placebo family ROFF), and the displacement-matched baseline in section 5 uses a random 150,000-bar pool, so tiny differences (<0.3 bps) there are not meaningful; the fill-probability differences move by about 0.5 pp when the zone-distance bins are made finer (5 to 12).

**Could not do**
- Identify FOMC, NFP, CPI or other release days (no calendar): 08:30 and 14:00 results mix release and no-release days. (The first Friday of the month was used as an NFP proxy for volatility only.)
- Measure spreads or fill quality by hour; test costs against bid/ask quotes; use traded volume.
- Examine the effect of the 2022+ regime (by rule: confirmation window and lockbox unseen); every result is in-sample and several (post-roll drift, level breaks, 2020-21 continuations) are visibly sub-period dependent.
- Fixed parameters (efficiency thresholds 0.5/0.25, 30-minute dead zone, regime terciles, logistic regularisation C=0.5, distance bins) were set before looking and not tuned; no threshold search was made. Day-type bins use cut points from the full discovery sample (descriptive split, flagged in captions).

**Reproduction.** `bash missions/g1-xauusd/atlas/scripts/run_all.sh` runs `a00_checks.py` (data window, causality truncation tests, bookkeeping) and `a01` to `a10`, then `build_atlas.py`, which inlines tables into this file from `ATLAS_template.md`. Shared helpers: `scripts/common.py`.
`tables/day_features.csv` holds one row per complete trading day with the causal day-level features (known at 03:00 NY or the previous close) and the day type, for later missions.
