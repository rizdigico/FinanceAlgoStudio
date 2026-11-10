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
