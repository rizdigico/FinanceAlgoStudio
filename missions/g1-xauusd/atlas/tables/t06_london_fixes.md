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
