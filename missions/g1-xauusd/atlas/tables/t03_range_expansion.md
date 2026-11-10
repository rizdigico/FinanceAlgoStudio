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
