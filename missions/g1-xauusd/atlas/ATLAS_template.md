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

{{table:a00_checks}}

---

## 1. Return, volatility and activity by time

### 1.1 Hour of day

Mean 1h return (open to close of the hourly bar) by New York hour, one observation per day. Hour 17 NY is the closure and is absent. The average drift of an hourly bar is only
+0.04-0.05 bps (the 17:00 to 18:00 gap returns are not part of any bar), so raw means and "excess" means coincide.

{{table:t01_ret_hour_ny::cols=hour;n;mean;t;mean_2015-17;t_2015-17;mean_2018-19;t_2018-19;mean_2020-21;t_2020-21;sd_bps}}

London clock (same bars, grouped by London hour):

{{table:t01_ret_hour_ldn::cols=hour;n;mean;t;mean_2015-17;t_2015-17;mean_2018-19;t_2018-19;mean_2020-21;t_2020-21}}

**Findings.**

- **Direction by hour: nothing beyond chance.** Of 23 New York hours, one has |t|>3 (hour 19 NY, +0.86 bps, t=3.0, positive in all three
  sub-periods: +1.04, +0.58, +0.88 bps; chance expectation for the largest of 23 is 2.2 with a 95th percentile of 3.1). With sub-periods
  included (69 cells) the largest is -2.81 (hour 02 NY, 2015-17 only; its sign flips to +1.58 in 2020-21). London hours: 07:00-08:00 London is
  -0.9 bps (t=-2.2), with t=-3.1 in 2015-17, -2.1 in 2018-19 and +1.0 in 2020-21 (nine of 72 sub-period cells exceed |t|=2 against 3.3 expected, section 11). Largest mean magnitudes are about 1 bp (about 3 bps at London hour 22, which exists only in 115 days).
- **Volatility by hour is enormous and stable.** Mean |1h return| is 21.8 bps at 08:00 NY, 21.3 at 09:00, 19.6 at 10:00 and 6.4-7.7 bps at 23:00, 00:00,
  16:00 and 19:00 NY; relative range runs from 0.58 (23:00 NY) to 1.85 (08:00 NY) of the average hour, with the same ordering in each sub-period
  (profile correlation between sub-periods 0.96-0.99, section 3). The relative level of the 08:00-11:00 NY block is 1.3-1.85x average.

{{table:t01_vol_hour_ny::cols=hour;n;mean_abs_bps;range_bps;abs_over_4bp_cost;ticks_per_min;rel_range;t_range;rel_range_2015-17;rel_range_2018-19;rel_range_2020-21;rel_ticks;t_ticks}}

London clock: the whole 13:00-16:00 London block (08:00-11:00 NY) carries 1.7-1.9x average range and 1.8-2.0x average ticks; London hours 21 and 23 (16:00 and 18:00 NY) have 0.33x and 0.37x
average ticks (London hour 22 occurs only in the 115 days when London is 4h ahead, and is mixed with the closure).

{{table:t01_vol_hour_ldn::cols=hour;n;mean_abs_bps;range_bps;abs_over_4bp_cost;ticks_per_min;rel_range;t_range;rel_range_2015-17;rel_range_2018-19;rel_range_2020-21;rel_ticks;t_ticks}}

(The t-statistics in the volatility tables test "equal to the average hour"; they are huge by construction and only the stability across sub-periods carries information.)

### 1.2 Sessions

{{table:t01_session}}

- Volatility per square-root-hour is 11.7 bps in the roll session, 13.3 in Asia, 15.7 in the London morning, **26.3 in the overlap (08-12 NY)** and 15.1 in the NY afternoon;
  ticks per minute follow the same order (51, 91, 121, 221, 110). The overlap is 1.7-2.2x as volatile per unit time as any other session.
- **Session direction**: only the roll session (18:00-20:00 NY) stands out: +1.28 bps, t=3.0 (K=5: chance 95th percentile 2.6), but positive and significant in 2015-17 (+2.06, t=3.4) and 2018-19 (+1.25, t=2.2) and
  absent in 2020-21 (+0.16, t=0.15). Section 1.4 shows that this belongs together with the gap that precedes it.

### 1.3 Weekday, day of month, month of year

{{table:t01_weekday}}

- **Weekday returns: nothing** (largest |t|=1.65, Friday +8.0 bps). Activity has a small weekday shape: Monday ticks 0.95x average (t=-4.9) and range 0.94x (t=-3.0);
  Thursday ticks 1.04x (t=7.5) and range 1.04x (t=2.3). Tiny in size (4-6%), stable in sign.

Day of month (31 cells; only rows with |t|>=1.5 overall or |t|>=2.5 in a sub-period are shown; the rest is in `tables/t01_day_of_month.csv`):

{{table:t01_day_of_month::cols=day;n;mean;t;mean_2015-17;t_2015-17;mean_2018-19;t_2018-19;mean_2020-21;t_2020-21;rel_range;t_range::query=abs(t) >= 1.5 or abs(`t_2015-17`) >= 2.5 or abs(`t_2018-19`) >= 2.5 or abs(`t_2020-21`) >= 2.5}}

- **Day of month: nothing.** The largest full-sample |t| is 2.4 (day 30), against 2.3 expected from luck for 31 cells; sub-period exceedances (e.g. day 24 in 2018-19) are one-period-only and appear as often as chance predicts (6 of 93 sub-period cells above |t|=2 versus 4.2 expected).

Month of year (7 observations per cell; t has about 6 degrees of freedom, so read the sign counts):

{{table:t01_month_of_year::cols=month;n_years;mean_monthly_bps;t;years_positive;mean_2015-17;pos_2015-17;mean_2018-19;pos_2018-19;mean_2020-21;pos_2020-21;rel_vol;rel_range;rel_ticks}}

- **September was negative in all seven years (mean -248 bps, 0 of 7 positive)**; January was positive in 6 of 7 (+358 bps); November -309 (2 of 7 positive); March -87 (2 of 7), December +205 (5 of 7).
  Seven same-sign years happen with probability 1.6% per cell (about 17% for at least one cell among 12): this is **consistent with chance** and is not evidence of seasonality; it is listed so
  that nobody discovers it again by accident. Volatility seasonality by month: December (0.83x average range) and May (0.88x) are quieter than average (t=-4.5 and -3.4 with 6 degrees of freedom, 12 cells; holiday liquidity is a plausible reason for December), March and August busier (1.21x, 1.13x; |t|<1.5).

### 1.4 The 17:00 NY roll: gap, reopen and thin hours

{{table:t01_roll_gap}}

- The gap between the last close before 17:00 NY and the 18:00 reopen averages **+0.73 bps** on weekdays (t=6.3; positive in all three sub-periods: +0.49, +1.16, +0.67) and **+4.2 bps over the weekend** (t=3.2, but +0.4, +2.4 and +11.5 bps: concentrated in 2020-21).
  22% of weekday gaps exceed 4 bps in absolute value; the weekend gap has a standard deviation of 24.6 bps.
- The first five minutes after the reopen are thin and wide: ticks per minute are 0.61x (weekday reopen) and 1.05x (Sunday open) of the 20:00-21:00 NY level, but the 1-minute range is 1.3x and 2.6x of it, and at the Sunday open the 1-minute range averages 7.0 bps over the first five minutes.

{{table:t01_postroll_profile::query=`open` == "Sunday open" or `minutes_after_18:00NY` in ["0-5", "5-10", "10-15", "30-35", "55-60"]}}

**Where a constant 3 bps spread is likely misleading** (the real spread is not observed; tick count is the proxy). Median quote ticks per minute are far below the all-hours median in hours 16 NY (0.33x),
18 NY (0.34x), 19 NY (0.45x), 00 NY (0.54x) and 23 NY (0.56x); the median 1-minute high-low range is below the modelled 3 bps spread in every hour except 08-10 NY. A typical 1h move is only 1.6-2.2 times a 4 bps round trip in the thin hours,
against 4.9-5.5 times at 08-10 NY.

{{table:t01_spread_flags}}

**What this suggests testing.**
(1) Any intraday rule should be evaluated hour by hour or at least split into the 08:00-11:00 NY block and the rest, because the ratio of typical move to cost differs by a factor of 3.
(2) A cost model with an hour-dependent spread multiplier (wider at 16:00-20:00 NY and 23:00-01:00 NY); until costs are measured, strategies that fill in those hours are overstated.
(3) The 17:00-20:00 NY window (gap plus roll session) as a long-bias bucket (section 1.4 and ranked fact 3).

**What this says is not there.** No weekday, day-of-month or month-of-year effect in returns that is distinguishable from chance; no hour-of-day directional bias other than the 19:00 NY / roll-session drift; no stable difference of direction between sessions.

---

## 2. Serial dependence across horizons

{{table:t02_acf}}

{{table:t02_variance_ratios}}

{{table:t02_hurst_bands}}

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

{{table:t02_sign_persistence_15m}}

- At 15 minutes the NY afternoon is the most mean-reverting session (-0.051, t=-3.6; -0.095 in 2020-21), London next (-0.037, t=-3.0), Asia and the overlap about zero. By volatility regime (causal terciles of trailing 5-day variance) the NY afternoon is -0.016 (low), -0.045 (mid), -0.072 (high): reversal grows with volatility (t=-2.7 in the high tercile; 2020-21 -0.122, t=-2.8), but the sign changes across sub-periods
  in several cells and 2015-17 shows none in the NY afternoon (-0.012). One-sub-period: roll/low (rho=-0.13, t=-3.3 in 2018-19; negative in all three sub-periods, 4,274 bars).
- Probability that the next 15-minute bar has the same sign as the last is 46.5-48.5% in every session and regime (never above 50%; zero-return ties are only 0.4% of bars).

{{table:t02_acf_by_session}}

### 2.2 Session-to-session and daily dependence

{{table:t02_session_to_session}}

{{table:t02_daily_acf}}

- No session's return predicts the next session's (largest |t|=1.95; 10 cells, 30 with sub-periods, largest sub-period |t|=2.05). Previous-day return versus the next day's London-morning return: +0.07 (t=1.85) overall, +0.16 (t=2.05) only in 2020-21.
- Daily autocorrelations at lags 1-20 are all within noise (largest |t|=1.6; 2020-21 lag 5 is -0.12, t=-2.2, one sub-period).

### 2.3 Size of the sub-hour reversal in bps

{{table:t09_reversal_by_move_size}}

**What this suggests testing.** (1) Do not chase the last 5-minute extreme: entries in the direction of a large 1-5 minute move face a small negative drift (about 0.2-1.0 bps), relevant to execution timing and for stop placement.
(2) Mean-reversion strategies at 1-15 minutes have a statistical basis but a gross edge of about 0.3-1 bp per trade against 2-4 bps of cost: only worth testing combined with something that raises the
size of the expected move (for example the 08:00-11:00 NY block, or a volatility-regime filter).
(3) For anything holding more than an hour, assume a random walk: skill must come from selection of when to be exposed, not from extrapolation.

**What this says is not there.** No trend persistence at any scale from 1 hour to 1 month (the 1d-1w point estimate is 0.54 with a confidence interval spanning 0.48-0.59); no session-to-session momentum or reversal; no daily
autocorrelation; no sign persistence above 50% anywhere.

---

## 3. Volatility

### 3.1 Clustering and seasonality

{{table:t03_vol_clustering_daily::query=`series` in ["log realised variance (5m)", "log daily range", "|daily return|"]}}

{{table:t03_vol_clustering_intraday}}

- Daily realised variance is highly persistent: lag-1 autocorrelation of log RV is 0.69 (t=16.7), 0.56 at 5 days, 0.42 at 20 days and 0.21 at 60 days; the long tail is a discovery-period feature of 2015-17 (0.21 at lag 60) and absent later (0.04, -0.04).
  A single AR(1) (coefficient 0.69, half-life 1.8 days) understates the memory: the 20-day autocorrelation (0.42) is far above 0.69^20.
- Intraday: seasonally adjusted |15-minute returns| have autocorrelation 0.26 at 15 minutes, 0.16 at two hours and 0.12 one trading day later (t about 24; all three sub-periods). Absolute and squared **daily returns** cluster far less (lag-2 0.11) than log RV; use realised measures.

Intraday variance profile in 30-minute NY slots (slots with share >= 1.5x or <= 0.5x of a flat share; all 46 slots are in the CSV):

{{table:t03_intraday_variance_profile::query=rel_variance_share >= 1.5 or rel_variance_share <= 0.5}}

- Peaks: 08:30 NY (3.35x flat), 09:30 (3.12x), 10:00 (2.96x), 09:00 (2.43x), 08:00 (2.31x), 10:30 (2.08x), 11:00 (1.73x); 03:00 NY (London open, 1.20x) is a minor peak. Troughs: 00:00 and 23:30 NY (0.28x), 16:00-16:30 NY (0.34x), 18:30 NY (0.42x).
  The profile is the same in all three sub-periods (correlations 0.99, 0.97, 0.96); the 08:00 slot is already 2.3x flat (pre-release positioning and, plausibly, the 08:20 NY COMEX floor open; not verifiable from this data), well before the 08:30 release itself.
- **Clock check.** The US-data spike stays at 08:30 New York time in the 119 days when London is 4h (not 5h) ahead, and does not move to 07:30 (about 1.0x):

{{table:t03_dst_clock_check}}

(The lower 08:30/09:30 ratio in the 4h-offset weeks reflects heavy non-US-data days such as March 2020; the spike stays at 2.6x flat there.)

### 3.2 Forecasting realised volatility out of sample

{{table:t03_forecast_next_day_vol}}

{{table:t03_forecast_next_session_vol}}

{{table:t09_vol_forecast_economics}}

{{table:t03_summary_stats}}

- **Next-day volatility is strongly forecastable.** Out of sample (2017-2021, expanding window), the HAR model (yesterday, 5-day and 22-day trailing log RV) explains 62.7% of the variance of next day's log RV beyond the expanding-mean benchmark (2017: 62.6%, 2018-19: 55.5%, 2020-21: 66.8%; t_DM 3.0-7.9);
  naive "yesterday" gives 50%, a 5-day mean 57%, EWMA(0.94) 51%. In variance levels the HAR R² is 45.6%; the Mincer-Zarnowitz slope is 1.07 (R² 0.61). Adding yesterday's range adds nothing.
- **Next-session volatility**, information set = start of the session: R² of the OLS forecast (previous-day RV, same-session 5-day mean, preceding session RV) is 0.68 (Asia), 0.655 (London), 0.50 (overlap) and 0.43 (NY afternoon); lowest in 2018-19 (0.60, 0.50, 0.37, 0.34), highest in 2020-21 (0.75, 0.74, 0.61, 0.55).
  The preceding session on the same day carries a lot (adding the previous day's RV and the preceding session lifts R² by 0.10-0.20 over the same-session 5-day mean alone).
- Economic meaning: days forecast in the top quintile realised an average range of 188 bps against 92 bps in the bottom quintile (2.0x), i.e. a 4 bps cost is 2.1% of the day's range in the top quintile and 4.3% in the bottom one.

### 3.3 Range expansion after compression

{{table:t03_range_expansion}}

{{table:t03_range_expansion_regression}}

{{table:t03_range_expansion_hourly}}

- **No expansion after compression in raw terms**: next day's range relative to the 20-day average is 0.98 after an NR7 day (1.02 otherwise; t=-1.3) and 1.01 after a day with range under 60% of its 20-day average (1.01 otherwise; t=-0.2). The
  hourly version goes the other way: after three consecutive quiet hours the next hour's range is 0.80x its seasonal mean versus 1.14x after other hours (quiet hours are followed by quiet hours: volatility clustering, not expansion; the t=-48 treats hours as independent and overstates the evidence).
- Once ordinary persistence is controlled for (regression of log next-day range on today's and the 20-day log range), a day with range under 60% of its average is followed by a range 9.6% larger than the linear model predicts (t=2.6, one of two compression flags tested: for K=2 the expected largest |t| is 1.1 and its 95th percentile 2.2); the NR7 flag adds nothing (-0.3%).
  This is a mean-reversion-of-volatility nonlinearity of modest size, not a trading signal.

### 3.4 Asian range and the rest of the day

{{table:t03_asia_range_quintiles}}

{{table:t03_asia_range_regression}}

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

{{table:t04_touch_frequency}}

- First touches per day: PDH 0.43, PDL 0.43, ASH 0.48, ASL 0.48, PDC 0.22 (most previous closes are touched in the first 30 minutes after the reopen, so they give no event), PWH/PWL 0.4-0.5 per week, **R50 0.9, R10 1.5, ROFF 3.4** per day.
- Touch probability is geometry, not a property of the level: for levels outside the dead-zone range, PDH is touched 45.6% of the time versus 47.5% for a pseudo-level at the same distance (diff -1.9 pp, t=-1.9), ASH 60.1% vs 62.2% (t=-1.8), PWH 51.7% vs 52.0%. No family differs by more than 2.2 pp. By session: PDH/PDL touches are
  50% in roll+Asia, 18-21% London morning, 25-27% overlap; ASH/ASL touches fall 53-54% in the London morning and 38-40% in the overlap (by construction, after 03:00 NY).

### 4.2 Sweep or break at the first touch

{{table:t04_sweep_rate}}

- **Prior-day and prior-week extremes and Asian extremes are broken at the touch bar more often than matched pseudo-levels.** P(sweep | first touch) is 41.7% for PDH vs 50.7% baseline (-9.0 pp, t=-5.1; -12.3, -8.8, -4.6 pp in the three sub-periods: weakening), PDL 45.1% vs 52.8% (-7.7 pp, t=-4.4), PWH 40.8% vs 49.9% (-9.2 pp, t=-2.4), PWL 44.8% vs 53.5% (-8.7 pp, t=-2.1), ASH 45.3% vs 51.0% (-5.7 pp, t=-3.4), ASL 49.3% vs 52.9% (-3.6 pp, t=-2.1).
  PDC (-1.8 pp), R50 (-2.5 pp) and R10 (+1.5 pp) are not distinguishable from the baseline calibration error. In plain words: a first touch of yesterday's high or low is **less** likely to be a rejection candle than a random equally distant price; "stop-run reversals" are not more frequent at obvious levels, they are rarer.

### 4.3 Forward returns after the first touch (1h and rest of the day; the full set with 15m and 4h is in `tables/t04_level_events_compact.csv`, the R_atr version in `t04_level_events_full.csv`)

{{table:t04_level_events_compact::cols=family;class;horizon;n;event_bps;baseline_bps;diff_bps;t_diff;diff_bps_2015-17;t_2015-17;diff_bps_2018-19;t_2018-19;diff_bps_2020-21;t_2020-21;same_sign_3_periods::query=horizon in ["1h", "RD"]}}

Distribution of the same forward returns in ATR units (event vs pooled pseudo-event baseline; 1h and rest of day, selected families):

{{table:t04_forward_distribution::cols=family;class;horizon;n_events;event_p10;event_p25;event_p50;event_p75;event_p90;baseline_p10;baseline_p50;baseline_p90;event P(R>+0.25 ATR);baseline P(R>+0.25 ATR);event P(R<-0.25 ATR);baseline P(R<-0.25 ATR)::query=horizon in ["1h", "RD"] and family in ["PDH", "PDL", "PDC", "ASH", "ASL", "R50"]}}

Cells with |t|>=1.9 against the baseline (all horizons):

{{table:t04_level_events_compact::cols=family;class;horizon;n;event_bps;baseline_bps;diff_bps;t_diff;diff_bps_2015-17;t_2015-17;diff_bps_2018-19;t_2018-19;diff_bps_2020-21;t_2020-21;same_sign_3_periods::query=abs(t_diff) >= 1.9}}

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

{{table:t05_fvg_frequency}}

{{table:t05_fvg_fill}}

{{table:t05_fvg_fill_by_size}}

{{table:t05_fvg_forward}}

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

{{table:t06_large_move_frequency}}

{{table:t06_large_moves::query=`variant` == "hour-matched sd (main)"::cols=k_sd;move;horizon;n;trigger_bps;cont_bps;t;baseline_bps;diff_bps;t_diff;P_continue;diff_2015-17;t_2015-17;diff_2018-19;t_2018-19;diff_2020-21;t_2020-21}}

- 3.6% of hours move more than 2 hour-matched standard deviations up and 3.5% down (normal: 2.3%), and 1.2% beyond 3 (normal 0.13%): fat tails, identical in the three sub-periods. Averages of the trigger move: 38-41 bps (2 sd), 53-58 bps (3 sd).
- **Neither continuation nor reversal.** The signed forward return after |z|>2 is -0.6 bps (next hour), -0.1 bps (4h), -0.9 bps (about one day) with |t|<1.3, and after |z|>3 -0.2, +1.8, +2.4 bps (|t|<0.9), none different from ordinary 0.5-1.5 sd hourly moves at the same hour and volatility (|t_diff|<1.6). Larger values appear only for individual directions and horizons, with |t|<1.7 over the full sample. In 2020-21 the downward 3-sd shocks show +10 bps (4h) and +26 bps (1 day) over the baseline (i.e. a bounce after a fall; t=1.3 and 1.6), while 2015-17 and 2018-19 show nothing like it (4h: -2.0 and +1.3 bps; 1 day: +8.3 and -8.0 bps): one-regime, not a finding.
- The plain trailing-120h standard deviation variant (no seasonal adjustment; the events are dominated by the high-volatility hours) shows +2.6 bps (next hour, |z|>3, t=1.9) and +3.7 bps (4h, t=1.6); this is the same effect as the hour of day, not a separate one (see `tables/t06_large_moves.csv`).

### 6.2 US data hours (08:30 and 14:00 NY) and the London fixes

FOMC (14:00 NY) and NFP / CPI (08:30 NY) days cannot be identified without a calendar: the 08:30 and 14:00 tables below mix release and no-release days. The first Friday of the month is used as an approximate NFP proxy (it is usually, not always, the release date).

{{table:t06_release_vol}}

{{table:t06_release_tails}}

{{table:t06_release_reaction::cols=release;days;horizon;n;first5_move_bps;cont_bps;t;baseline_bps;diff_bps;t_diff;P_continue;diff_2015-17;t_2015-17;diff_2018-19;t_2018-19;diff_2020-21;t_2020-21}}

{{table:t06_london_fixes}}

{{table:t06_pm_fix_vs_us_data}}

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

{{table:t07_crosscorr}}

{{table:t07_lead_after_own_lags}}

{{table:t07_corr_by_regime}}

{{table:t07_us500_clock_check}}

- **Gold and EURUSD move together and neither leads.** The contemporaneous correlation is +0.35 at 15 minutes (t=40), +0.355 at 1 hour and +0.36 daily, and stable in sign and roughly in size across sub-periods (+0.36, +0.44, +0.32 at 15 minutes); by year it ranges from 0.25 (2020) to 0.53 (2018) at 1h. It is higher in low-volatility regimes (0.44) than in high-volatility ones (0.29) and in the NY afternoon (0.44) than in Asia (0.28).
  At every non-zero lag at 15 minutes and 1 hour the correlation is below 0.016 in absolute value (|t|<2.1; the largest, 1h lag -3, is -0.015 with t=-2.0, one cell of 44). At daily frequency gold's return correlates +0.046 with EURUSD of the **next** day (gold leads, t=1.7), and gold's four daily lags add 0.87 pp of R² to EURUSD's own lags (Wald p=0.014, 2015-17 p=0.59, 2018-19 0.07, 2020-21 0.10): one of 12 lead tests, at the 1.4% level; with 12 true nulls the smallest p-value falls below 1.4% about 16% of the time. The 15m and 1h tests give p between 0.18 and 0.88.
- **Gold and US500: a regime flip, no lead.** The full-sample correlation is about zero (-0.02 at 15m and 1h, -0.01 daily) because the sign changes: 1h correlation by year is -0.09 (2015), -0.27 (2016), -0.27 (2017), -0.06 (2018), -0.29 (2019), then **+0.15 (2020) and +0.15 (2021)** (|t| 3-11). Daily: -0.08, -0.34, -0.23, +0.02, -0.26, +0.14, +0.14. Correlation is negative in the London morning (-0.08, t=-3.8) and the roll session (-0.13) and zero in the NY afternoon (+0.02). There is no lead in either direction (|rho|<0.015 at 15m and 1h at all lags, no joint test below p=0.075 except one daily 2018-19 cell at 0.020).
- **US500 clock is sound at 15 minutes**: the 09:30 equity-open spike is 2.4-3.2x the 09:15 level in every year and 2.4x in the 4h-offset weeks (2.7x elsewhere).

**What this suggests testing.** (1) Treat EURUSD as a contemporaneous risk factor (about 12% of gold's variance at 1h, rho 0.35): an EURUSD residual (gold move not explained by the dollar) for entry timing or exposure netting, rather than a lead-lag signal. (2) For portfolio construction, do not assume the US500 hedge: the sign of the gold-equity correlation depends on the regime (negative to 2019, positive 2020-21).

**What this says is not there.** No exploitable lead or lag between gold and EURUSD or US500 at 15 minutes, 1 hour or 1 day beyond the 5% level expected from chance; no stable sign of the gold-equity correlation.

---

## 8. Day-level regimes

Definitions fixed before looking: efficiency = |close - open| / (high - low) over the trading day; trend day if efficiency >= 0.50, range day if <= 0.25, otherwise mixed (robustness split 0.6 / 0.2 reported for base rates). Information sets: 03:00 NY (end of the Asian window) and the previous close.

{{table:t08_base_rates}}

{{table:t08_day_type_predictors::cols=predictor;bin;n;P(trend);z_trend;P(range);z_range;mean_eff;P(trend)_2015-17;z_2015-17;P(trend)_2018-19;z_2018-19;P(trend)_2020-21;z_2020-21::query=abs(z_trend) >= 1.9 or abs(z_range) >= 1.9}}

{{table:t08_type_transitions::query=period == "all"}}

{{table:t08_asia_direction}}

{{table:t08_day_type_oos}}

{{table:t08_day_range_oos}}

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

{{table:t10_cells_vs_chance}}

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
