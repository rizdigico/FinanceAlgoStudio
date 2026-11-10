**After a 1-hour move larger than 2 or 3 trailing standard deviations: signed forward return (continuation positive) vs ordinary hourly moves**

Cells tested (largest |t| expected by chance alone, independent cells): K=36: E[max|t|]=2.39, 95th pct 3.19; K=108: E[max|t|]=2.77, 95th pct 3.49.

Forward windows start at the close of the large bar. 'both' signs each event by its own direction. diff = event minus matched baseline (same NY hour, ATR quintile, sub-period, direction; baseline = hourly moves with 0.5<=|z|<=1.5). t clusters by trading day. Events cluster in time (volatility bursts), so effective sample sizes are smaller than n.

| variant | k_sd | move | horizon | n | trigger_bps | cont_bps | t | baseline_bps | diff_bps | t_diff | P_continue | diff_2015-17 | t_2015-17 | diff_2018-19 | t_2018-19 | diff_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hour-matched sd (main) | 2 | up (z>k) | next 1h | 1,421 | 38.1 | -0.124 | -0.155 | -0.221 | 0.097 | 0.121 | 0.458 | 1.24 | 1.12 | 0.657 | 0.855 | -2.09 | -0.984 |
| hour-matched sd (main) | 2 | up (z>k) | next 4h | 1,421 | 38.1 | -0.369 | -0.224 | 0.468 | -0.837 | -0.508 | 0.508 | 0.878 | 0.317 | 0.175 | 0.097 | -4.30 | -1.18 |
| hour-matched sd (main) | 2 | up (z>k) | next ~1 day | 1,421 | 38.1 | -0.742 | -0.207 | 2.15 | -2.90 | -0.798 | 0.507 | -3.43 | -0.607 | 3.30 | 0.691 | -8.52 | -1.04 |
| hour-matched sd (main) | 2 | down (z<-k) | next 1h | 1,391 | 40.9 | -1.11 | -1.60 | -0.702 | -0.411 | -0.586 | 0.434 | -1.10 | -1.24 | -0.563 | -0.677 | 0.619 | 0.352 |
| hour-matched sd (main) | 2 | down (z<-k) | next 4h | 1,391 | 40.9 | 0.141 | 0.100 | -0.851 | 0.992 | 0.679 | 0.468 | -1.95 | -1.08 | -2.32 | -1.57 | 7.76 | 2.13 |
| hour-matched sd (main) | 2 | down (z<-k) | next ~1 day | 1,391 | 40.9 | -1.04 | -0.264 | -2.71 | 1.67 | 0.417 | 0.463 | -3.69 | -0.743 | -4.61 | -1.03 | 14.2 | 1.43 |
| hour-matched sd (main) | 2 | both (continuation +) | next 1h | 2,812 | 39.5 | -0.613 | -1.21 | -0.459 | -0.154 | -0.304 | 0.446 | 0.085 | 0.127 | 0.076 | 0.128 | -0.698 | -0.538 |
| hour-matched sd (main) | 2 | both (continuation +) | next 4h | 2,812 | 39.5 | -0.117 | -0.121 | -0.185 | 0.068 | 0.070 | 0.488 | -0.518 | -0.364 | -1.01 | -0.902 | 1.90 | 0.805 |
| hour-matched sd (main) | 2 | both (continuation +) | next ~1 day | 2,812 | 39.5 | -0.891 | -0.468 | -0.253 | -0.638 | -0.329 | 0.485 | -3.56 | -1.35 | -0.467 | -0.194 | 3.16 | 0.660 |
| hour-matched sd (main) | 3 | up (z>k) | next 1h | 462 | 53.0 | 0.624 | 0.338 | -0.407 | 1.03 | 0.560 | 0.459 | 6.21 | 2.33 | -0.983 | -0.609 | -4.91 | -1.05 |
| hour-matched sd (main) | 3 | up (z>k) | next 4h | 462 | 53.0 | 1.81 | 0.601 | 0.444 | 1.37 | 0.459 | 0.504 | 7.60 | 1.54 | -2.45 | -0.558 | -4.34 | -0.775 |
| hour-matched sd (main) | 3 | up (z>k) | next ~1 day | 462 | 53.0 | -2.89 | -0.440 | 2.33 | -5.22 | -0.786 | 0.500 | -3.08 | -0.309 | 12.0 | 1.39 | -26.3 | -1.74 |
| hour-matched sd (main) | 3 | down (z<-k) | next 1h | 479 | 57.9 | -0.982 | -0.567 | -0.669 | -0.314 | -0.180 | 0.415 | -1.55 | -0.905 | -0.173 | -0.099 | 1.21 | 0.257 |
| hour-matched sd (main) | 3 | down (z<-k) | next 4h | 479 | 57.9 | 1.80 | 0.635 | -0.854 | 2.66 | 0.907 | 0.466 | -2.00 | -0.610 | 1.25 | 0.507 | 9.94 | 1.30 |
| hour-matched sd (main) | 3 | down (z<-k) | next ~1 day | 479 | 57.9 | 7.47 | 1.16 | -2.49 | 9.96 | 1.53 | 0.474 | 8.26 | 1.12 | -7.99 | -1.15 | 26.3 | 1.63 |
| hour-matched sd (main) | 3 | both (continuation +) | next 1h | 941 | 55.5 | -0.193 | -0.164 | -0.540 | 0.347 | 0.294 | 0.437 | 2.29 | 1.56 | -0.597 | -0.480 | -1.58 | -0.513 |
| hour-matched sd (main) | 3 | both (continuation +) | next 4h | 941 | 55.5 | 1.81 | 0.925 | -0.216 | 2.03 | 1.03 | 0.485 | 2.75 | 1.03 | -0.692 | -0.278 | 3.43 | 0.704 |
| hour-matched sd (main) | 3 | both (continuation +) | next ~1 day | 941 | 55.5 | 2.39 | 0.682 | -0.124 | 2.51 | 0.700 | 0.487 | 2.65 | 0.532 | 2.47 | 0.484 | 2.35 | 0.278 |
| plain trailing 120h sd (unadjusted) | 2 | up (z>k) | next 1h | 1,084 | 47.6 | 1.19 | 1.36 | -0.284 | 1.47 | 1.67 | 0.487 | 1.90 | 1.18 | 0.386 | 0.357 | 2.03 | 1.22 |
| plain trailing 120h sd (unadjusted) | 2 | up (z>k) | next 4h | 1,084 | 47.6 | 1.67 | 1.09 | 0.417 | 1.26 | 0.814 | 0.516 | 2.84 | 1.07 | 1.67 | 0.688 | -1.73 | -0.631 |
| plain trailing 120h sd (unadjusted) | 2 | up (z>k) | next ~1 day | 1,083 | 47.6 | 5.59 | 1.68 | 2.36 | 3.23 | 0.960 | 0.539 | 2.30 | 0.427 | 2.73 | 0.532 | 5.27 | 0.743 |
| plain trailing 120h sd (unadjusted) | 2 | down (z<-k) | next 1h | 1,082 | 50.7 | 0.149 | 0.158 | -0.497 | 0.647 | 0.669 | 0.463 | -1.39 | -1.17 | 2.67 | 2.03 | 1.71 | 0.721 |
| plain trailing 120h sd (unadjusted) | 2 | down (z<-k) | next 4h | 1,082 | 50.7 | 1.34 | 0.812 | -0.674 | 2.01 | 1.19 | 0.498 | -1.72 | -0.789 | 1.60 | 0.669 | 7.37 | 1.85 |
| plain trailing 120h sd (unadjusted) | 2 | down (z<-k) | next ~1 day | 1,082 | 50.7 | -4.56 | -1.37 | -1.78 | -2.77 | -0.816 | 0.457 | -6.08 | -1.35 | -0.734 | -0.151 | -0.030 | -0.004 |
| plain trailing 120h sd (unadjusted) | 2 | both (continuation +) | next 1h | 2,166 | 49.2 | 0.668 | 1.04 | -0.391 | 1.06 | 1.63 | 0.475 | 0.256 | 0.262 | 1.43 | 1.66 | 1.86 | 1.24 |
| plain trailing 120h sd (unadjusted) | 2 | both (continuation +) | next 4h | 2,166 | 49.2 | 1.51 | 1.40 | -0.128 | 1.63 | 1.49 | 0.507 | 0.566 | 0.351 | 1.64 | 0.995 | 3.18 | 1.30 |
| plain trailing 120h sd (unadjusted) | 2 | both (continuation +) | next ~1 day | 2,165 | 49.2 | 0.520 | 0.270 | 0.291 | 0.229 | 0.115 | 0.498 | -1.88 | -0.647 | 1.14 | 0.379 | 2.41 | 0.540 |
| plain trailing 120h sd (unadjusted) | 3 | up (z>k) | next 1h | 383 | 65.8 | 4.23 | 2.26 | -0.375 | 4.60 | 2.45 | 0.496 | 5.82 | 1.55 | 2.75 | 1.25 | 4.71 | 1.86 |
| plain trailing 120h sd (unadjusted) | 3 | up (z>k) | next 4h | 383 | 65.8 | 5.31 | 1.81 | -0.044 | 5.35 | 1.82 | 0.525 | 9.84 | 1.83 | 5.68 | 1.26 | -2.13 | -0.510 |
| plain trailing 120h sd (unadjusted) | 3 | up (z>k) | next ~1 day | 382 | 65.8 | 7.40 | 1.52 | 2.82 | 4.59 | 0.926 | 0.558 | 6.41 | 0.829 | 12.4 | 1.47 | -7.00 | -0.724 |
| plain trailing 120h sd (unadjusted) | 3 | down (z<-k) | next 1h | 401 | 70.6 | 0.372 | 0.187 | -0.286 | 0.658 | 0.326 | 0.474 | -1.50 | -0.617 | 1.02 | 0.405 | 2.98 | 0.615 |
| plain trailing 120h sd (unadjusted) | 3 | down (z<-k) | next 4h | 401 | 70.6 | 1.60 | 0.481 | -0.539 | 2.14 | 0.620 | 0.511 | -1.86 | -0.451 | -1.45 | -0.421 | 9.72 | 1.15 |
| plain trailing 120h sd (unadjusted) | 3 | down (z<-k) | next ~1 day | 401 | 70.6 | -1.64 | -0.327 | -0.635 | -1.01 | -0.194 | 0.471 | -2.96 | -0.386 | -3.90 | -0.641 | 3.56 | 0.311 |
| plain trailing 120h sd (unadjusted) | 3 | both (continuation +) | next 1h | 784 | 68.2 | 2.26 | 1.67 | -0.329 | 2.59 | 1.90 | 0.485 | 2.18 | 0.990 | 1.93 | 1.16 | 3.73 | 1.28 |
| plain trailing 120h sd (unadjusted) | 3 | both (continuation +) | next 4h | 784 | 68.2 | 3.41 | 1.53 | -0.297 | 3.71 | 1.63 | 0.518 | 4.03 | 1.17 | 2.29 | 0.778 | 4.56 | 0.895 |
| plain trailing 120h sd (unadjusted) | 3 | both (continuation +) | next ~1 day | 783 | 68.3 | 2.77 | 0.889 | 1.05 | 1.72 | 0.541 | 0.513 | 1.75 | 0.365 | 4.68 | 0.982 | -1.01 | -0.148 |
