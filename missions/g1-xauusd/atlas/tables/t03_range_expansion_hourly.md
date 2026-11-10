**Hourly: next hour's range (relative to its seasonal mean) after three consecutive quiet hours (mean relative range < 0.8)**

Cells tested (largest |t| expected by chance alone, independent cells): K=1: E[max|t|]=0.80, 95th pct 1.96; K=4: E[max|t|]=1.46, 95th pct 2.49.

t_diff treats hours as independent (overstates significance: volatility clusters); read it as an upper bound.

| period | n_after_quiet | next_hour_range_vs_seasonal_after_quiet | after_other_hours | diff | t_diff |
|---|---|---|---|---|---|
| all | 12,532 | 0.800 | 1.14 | -0.335 | -47.9 |
| 2015-17 | 5,554 | 0.820 | 1.09 | -0.266 | -25.7 |
| 2018-19 | 3,164 | 0.818 | 1.11 | -0.295 | -26.6 |
| 2020-21 | 3,814 | 0.758 | 1.23 | -0.475 | -30.6 |
