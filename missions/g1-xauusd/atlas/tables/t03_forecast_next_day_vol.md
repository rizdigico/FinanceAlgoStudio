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
