**Does price return into a fair value gap, and does it fill it? Real gaps vs two matched baselines (window of W bars, same trading day)**

Cells tested (largest |t| expected by chance alone, independent cells): K=8: E[max|t|]=1.78, 95th pct 2.73; K=24: E[max|t|]=2.24, 95th pct 3.07.

Entry = price trades back to the near edge of the zone; fill = trades through the far edge. B1 = random times (same hour, ATR quintile, sub-period) with a pseudo zone at the same distances; B2 = same 3-bar displacement, direction, session, sub-period but no gap. t clusters by trading day. Daily gaps are few, so sub-period t's are weak.

| tf | n_gaps | W_bars | P(enter within 1 bar) | P(enter within W) | B1 random times | B2 displacement matched | diff vs B2 | t vs B2 | P(fill within W) | fill B1 | fill B2 | fill diff vs B2 | fill t vs B2 | median minutes to enter | median minutes to fill | t_enter_vs_B2_2015-17 | t_fill_vs_B2_2015-17 | t_enter_vs_B2_2018-19 | t_fill_vs_B2_2018-19 | t_enter_vs_B2_2020-21 | t_fill_vs_B2_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5m | 103,236 | 48 | 0.446 | 0.886 | 0.873 | 0.904 | -0.018 | -15.8 | 0.809 | 0.792 | 0.836 | -0.027 | -18.5 | 5.00 | 15.0 | -8.29 | -10.6 | -8.22 | -8.69 | -11.2 | -13.1 |
| 15m | 31,293 | 32 | 0.447 | 0.839 | 0.825 | 0.862 | -0.023 | -9.86 | 0.742 | 0.727 | 0.771 | -0.029 | -10.6 | 15.0 | 45.0 | -5.47 | -5.18 | -5.24 | -5.81 | -6.48 | -7.59 |
| 1h | 7,072 | 24 | 0.390 | 0.692 | 0.687 | 0.733 | -0.041 | -7.71 | 0.564 | 0.560 | 0.597 | -0.033 | -5.69 | 60.0 | 120 | -5.02 | -3.94 | -4.36 | -2.50 | -3.91 | -3.30 |
| 1d | 396 | 20 | 0.422 | 0.823 | 0.838 | 0.848 | 0.002 | 0.108 | 0.694 | 0.720 | 0.742 | -0.008 | -0.351 | 1,440 | 2,880 | 0.066 | 0.190 | 0.072 | 0.147 | 0.050 | -0.985 |
