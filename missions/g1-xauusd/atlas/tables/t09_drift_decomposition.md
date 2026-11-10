**Where does gold's average daily drift accrue? Gap and sessions, bps per trading day (complete days)**

Cells tested (largest |t| expected by chance alone, independent cells): K=6: E[max|t|]=1.65, 95th pct 2.63; K=18: E[max|t|]=2.12, 95th pct 2.98.

gap+roll is a sum of two rows above it, not an extra cell. Components add up to the close-to-close day return. The configured swap on a long gold position is 1.0 bp per night (configs/costs.yaml), which a position held through the 17:00 NY roll pays; the lab's primary metric judges timing net of average exposure, so a long bias earns no credit.

| component | n_days | mean_bps_per_day | t | share_of_total_drift | mean_2015-17 | t_2015-17 | mean_2018-19 | t_2018-19 | mean_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|
| gap (17:00 -> 18:00 NY, incl. weekend) | 1,748 | 1.38 | 4.98 | 0.586 | 0.389 | 1.07 | 1.35 | 3.38 | 2.90 | 4.21 |
| roll session 18-20 NY | 1,748 | 1.27 | 2.95 | 0.538 | 2.03 | 3.39 | 1.25 | 2.15 | 0.160 | 0.150 |
| gap + roll session (17:00 to 20:00 NY) | 1,748 | 2.65 | 5.34 | 1.12 | 2.42 | 3.48 | 2.59 | 3.61 | 3.06 | 2.57 |
| asia | 1,748 | 0.428 | 0.473 | 0.181 | 1.29 | 0.910 | -1.66 | -1.25 | 1.22 | 0.631 |
| london | 1,748 | -0.266 | -0.308 | -0.113 | -0.998 | -0.823 | 1.58 | 1.24 | -1.02 | -0.497 |
| overlap | 1,748 | 0.063 | 0.046 | 0.027 | -0.641 | -0.318 | 0.251 | 0.124 | 0.928 | 0.288 |
| nypm | 1,748 | -0.498 | -0.610 | -0.211 | -0.643 | -0.478 | -0.360 | -0.283 | -0.419 | -0.266 |
| day (close-to-close) | 1,748 | 2.36 | 1.14 | 1.00 | 1.39 | 0.453 | 2.40 | 0.798 | 3.77 | 0.801 |
