**Gap between the last close before the 17:00 NY roll / weekend and the next open (bps)**

Cells tested (largest |t| expected by chance alone, independent cells): K=2: E[max|t|]=1.13, 95th pct 2.24; K=6: E[max|t|]=1.65, 95th pct 2.63.

The gap is not part of any intraday bar return above; a strategy holding through the roll earns it.

| gap | n | mean | t | n_2015-17 | mean_2015-17 | t_2015-17 | n_2018-19 | mean_2018-19 | t_2018-19 | n_2020-21 | mean_2020-21 | t_2020-21 | sd_bps | mean_abs_bps | share_abs_gt_4bp | share_abs_gt_10bp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| daily (17:00 -> 18:00 NY) | 1,443 | 0.729 | 6.30 | 619 | 0.486 | 2.47 | 412 | 1.16 | 5.87 | 412 | 0.668 | 3.42 | 4.40 | 2.85 | 0.218 | 0.032 |
| weekend (Fri close -> Sun 18:00 NY open) | 361 | 4.19 | 3.24 | 153 | 0.439 | 0.253 | 104 | 2.36 | 1.29 | 104 | 11.5 | 3.72 | 24.6 | 11.9 | 0.598 | 0.274 |
