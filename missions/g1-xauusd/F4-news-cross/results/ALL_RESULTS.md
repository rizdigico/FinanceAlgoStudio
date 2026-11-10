All 283 distinct scanned configurations (52 superseded v1 rows flagged).

| # | hyp | strategy | bars | configuration | gross | 0.5x | 1x | timing 1x | 3x | trades | break-even |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Q1 r0 | event | 15m | `reference f1_round_event2` | 1.094 | 0.981 | 0.867 | 0.867 |  | 219 | 4.52 |
| 2 | Q1 r0 | event | 15m | `reference f2_bos` | 1.406 | 1.108 | 0.765 | 0.759 |  | 706 | 2.14 |
| 3 | Q1 r0 | event | 5m | `reference f1_orb` | 0.871 | 0.782 | 0.692 | 0.695 |  | 151 | 4.62 |
| 4 | Q1 r0 | f3_break | 1h | `reference f3_break {"comp": "lowvol", "cthr": 0.3, "e1": 30.0, "exit_h": 40.0}` | 0.683 | 0.553 | 0.421 | 0.414 |  | 253 | 2.59 |
| 5 | Q1 r0 | f3_break | 1h | `reference f3_break {"comp": "none", "cthr": 0.3, "e1": 32.0, "exit_h": 40.0}` | 0.67 | 0.46 | 0.25 | 0.239 |  | 744 | 1.59 |
| 6 | Q1 r0 | f3_break | 15m | `reference f3_break {"comp": "none", "cthr": 0.3, "e1": 32.0, "exit_h": 40.5}` | 0.293 | 0.076 | -0.141 | -0.152 |  | 821 | 0.68 |
| 7 | Q2 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": true}` | 1.143 | 1.029 | 0.913 | 0.913 | 0.226 | 220 | 3.66 |
| 8 | Q2 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": false}` | 1.223 | 1.053 | 0.881 | 0.87 | 0.175 | 253 | 3.49 |
| 9 | Q2 r1 | f4_overlay | 15m | `{"base": "structure_break_1h_trend", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": false}` | 1.494 | 1.202 | 0.846 | 0.841 | -0.416 | 701 | 2.36 |
| 10 | Q2 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": true}` | 1.096 | 0.964 | 0.829 | 0.829 | 0.026 | 235 | 3.07 |
| 11 | Q2 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": false}` | 1.051 | 0.929 | 0.805 | 0.806 | 0.071 | 218 | 3.2 |
| 12 | Q2 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": false}` | 1.1 | 0.957 | 0.813 | 0.805 | 0.226 | 253 | 3.76 |
| 13 | Q2 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": true}` | 1.093 | 0.94 | 0.786 | 0.778 | 0.158 | 282 | 3.5 |
| 14 | Q2 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": false}` | 1.004 | 0.87 | 0.734 | 0.735 | -0.04 | 212 | 2.89 |
| 15 | Q2 r1 | f4_overlay | 15m | `{"base": "structure_break_1h_trend", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": true}` | 1.392 | 1.07 | 0.711 | 0.705 | -0.56 | 723 | 2.15 |
| 16 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": true}` | 0.835 | 0.737 | 0.637 | 0.64 | 0.187 | 163 | 3.82 |
| 17 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 5.0, "blk_after": 5.0, "blk_tier": "t1", "reentry": true}` | 0.835 | 0.737 | 0.637 | 0.64 | 0.187 | 163 | 3.82 |
| 18 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": false}` | 0.801 | 0.706 | 0.61 | 0.616 | 0.179 | 151 | 3.83 |
| 19 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 5.0, "blk_after": 5.0, "blk_tier": "t1", "reentry": false}` | 0.801 | 0.706 | 0.61 | 0.616 | 0.179 | 151 | 3.83 |
| 20 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 15.0, "blk_after": 15.0, "blk_tier": "t1", "reentry": true}` | 0.81 | 0.711 | 0.611 | 0.614 | 0.16 | 161 | 3.7 |
| 21 | Q2 r1 | f4_overlay | 15m | `{"base": "structure_break_1h_trend", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": true}` | 1.355 | 1.001 | 0.605 | 0.599 | -0.774 | 789 | 1.92 |
| 22 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 15.0, "blk_after": 15.0, "blk_tier": "t1", "reentry": false}` | 0.78 | 0.685 | 0.589 | 0.595 | 0.157 | 151 | 3.72 |
| 23 | Q2 r1 | f4_overlay | 15m | `{"base": "structure_break_1h_trend", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": false}` | 1.251 | 0.932 | 0.541 | 0.535 | -0.795 | 692 | 1.85 |
| 24 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": true}` | 0.777 | 0.652 | 0.524 | 0.527 | -0.049 | 193 | 2.83 |
| 25 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 5.0, "blk_after": 5.0, "blk_tier": "t12", "reentry": true}` | 0.777 | 0.652 | 0.524 | 0.527 | -0.049 | 193 | 2.83 |
| 26 | Q2 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": true}` | 0.915 | 0.709 | 0.502 | 0.493 | -0.331 | 348 | 2.2 |
| 27 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 15.0, "blk_after": 15.0, "blk_tier": "t12", "reentry": true}` | 0.703 | 0.573 | 0.442 | 0.445 | -0.142 | 190 | 2.51 |
| 28 | Q2 r1 | f4_overlay | 1h | `{"base": "plain_pd_break_london_1h", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": true}` | 0.874 | 0.637 | 0.399 | 0.387 | -0.554 | 815 | 1.84 |
| 29 | Q2 r1 | f4_overlay | 1h | `{"base": "plain_pd_break_london_1h", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": false}` | 0.821 | 0.593 | 0.365 | 0.354 | -0.548 | 740 | 1.8 |
| 30 | Q2 r1 | f4_overlay | 1h | `{"base": "plain_pd_break_london_1h", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": false}` | 0.86 | 0.592 | 0.324 | 0.312 | -0.748 | 733 | 1.6 |
| 31 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": false}` | 0.5 | 0.385 | 0.268 | 0.275 | -0.216 | 151 | 2.11 |
| 32 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 5.0, "blk_after": 5.0, "blk_tier": "t12", "reentry": false}` | 0.5 | 0.385 | 0.268 | 0.275 | -0.216 | 151 | 2.11 |
| 33 | Q2 r1 | f4_overlay | 1h | `{"base": "plain_pd_break_london_1h", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": true}` | 0.87 | 0.561 | 0.251 | 0.24 | -0.984 | 1013 | 1.41 |
| 34 | Q2 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "blk_before": 15.0, "blk_after": 15.0, "blk_tier": "t12", "reentry": false}` | 0.436 | 0.318 | 0.199 | 0.206 | -0.292 | 151 | 1.82 |
| 35 | Q2 r1 | f4_overlay | 15m | `{"base": "plain_pd_break_london_15m", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": false}` | 0.422 | 0.188 | -0.047 | -0.059 | -0.984 | 821 | 0.9 |
| 36 | Q2 r1 | f4_overlay | 15m | `{"base": "plain_pd_break_london_15m", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": true}` | 0.436 | 0.191 | -0.055 | -0.067 | -1.033 | 905 | 0.89 |
| 37 | Q2 r1 | f4_overlay | 15m | `{"base": "plain_pd_break_london_15m", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": false}` | 0.463 | 0.192 | -0.079 | -0.092 | -1.158 | 821 | 0.85 |
| 38 | Q2 r1 | f4_overlay | 15m | `{"base": "plain_pd_break_london_15m", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": true}` | 0.384 | 0.067 | -0.25 | -0.262 | -1.506 | 1146 | 0.61 |
| 39 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "fomc", "day_dir": 1}` | 0.566 | 0.528 | 0.489 | 0.48 | 0.331 | 52 | 7.08 |
| 40 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": 1, "trend_h": 24.0, "trend_agree": 1}` | 0.602 | 0.5 | 0.398 | 0.393 | -0.02 | 89 | 2.91 |
| 41 | Q3 r1 | f4_release | 5m | `{"mode": "pre", "ev": "t1", "pre_h": 24.0, "side": 1}` | 0.776 | 0.609 | 0.442 | 0.333 | -0.229 | 211 | 2.32 |
| 42 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "fomc", "side": 1}` | 0.54 | 0.466 | 0.391 | 0.323 | 0.084 | 54 | 3.54 |
| 43 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 30, "hold_h": 0.0, "dir": -1}` | 0.556 | 0.433 | 0.31 | 0.318 | -0.187 | 210 | 2.25 |
| 44 | Q3 r1 | f4_release | 5m | `{"mode": "pre", "ev": "fomc", "pre_h": 24.0, "side": 1}` | 0.543 | 0.446 | 0.349 | 0.283 | -0.045 | 54 | 2.77 |
| 45 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "nfp", "side": 1}` | 0.443 | 0.387 | 0.331 | 0.28 | 0.104 | 78 | 3.92 |
| 46 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": -1, "trend_h": 24.0, "trend_agree": -1}` | 0.455 | 0.352 | 0.249 | 0.252 | -0.167 | 126 | 2.2 |
| 47 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 0.0, "dir": -1}` | 0.463 | 0.344 | 0.224 | 0.234 | -0.259 | 210 | 1.93 |
| 48 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "t1", "side": 1}` | 0.476 | 0.372 | 0.268 | 0.174 | -0.152 | 208 | 2.27 |
| 49 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "t1", "day_dir": 1}` | -0.409 | -0.41 | -0.411 | 0.06 | -0.414 | 7 | 0.0 |
| 50 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": 1, "eur_agree": -1}` | 0.186 | 0.119 | 0.052 | 0.05 | -0.216 | 50 | 1.39 |
| 51 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "cpi", "day_dir": 1}` | -0.428 | -0.428 | -0.428 | 0.042 | -0.43 | 3 | 0.0 |
| 52 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": 1, "min_z": 3.0}` | 0.233 | 0.136 | 0.039 | 0.036 | -0.349 | 112 | 1.2 |
| 53 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 5, "hold_h": 4.0, "dir": 1}` | 0.295 | 0.166 | 0.038 | 0.035 | -0.475 | 216 | 1.15 |
| 54 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "nfp", "day_dir": -1}` | -0.459 | -0.459 | -0.459 | 0.005 | -0.461 | 4 | 0.0 |
| 55 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "nfp", "day_dir": 1}` | 0.459 | 0.339 | 0.219 | -0.007 | -0.26 | 4 | 1.91 |
| 56 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 30, "hold_h": 1.0, "dir": 1}` | 0.401 | 0.195 | -0.013 | -0.014 | -0.837 | 216 | 0.97 |
| 57 | Q3 r1 | f4_release | 5m | `{"mode": "pre", "ev": "fomc", "pre_h": 4.0, "side": 1}` | 0.332 | 0.169 | 0.004 | -0.021 | -0.633 | 54 | 1.01 |
| 58 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": 1, "min_z": 1.5}` | 0.214 | 0.095 | -0.023 | -0.028 | -0.495 | 157 | 0.9 |
| 59 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": -1, "trend_h": 24.0, "trend_agree": -1}` | 0.346 | 0.15 | -0.046 | -0.042 | -0.826 | 344 | 0.88 |
| 60 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "cpi", "day_dir": -1}` | 0.428 | 0.307 | 0.185 | -0.043 | -0.299 | 3 | 1.76 |
| 61 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": 1, "min_z": 3.0}` | 0.231 | 0.088 | -0.055 | -0.057 | -0.624 | 206 | 0.81 |
| 62 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "t1", "day_dir": -1}` | 0.409 | 0.288 | 0.166 | -0.063 | -0.32 | 7 | 1.68 |
| 63 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "cpi", "side": -1}` | -0.09 | -0.156 | -0.222 | -0.101 | -0.481 | 80 | 0.0 |
| 64 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "cpi", "side": 1}` | 0.09 | 0.024 | -0.043 | -0.102 | -0.308 | 80 | 0.68 |
| 65 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 0.0, "dir": -1}` | 0.381 | 0.126 | -0.129 | -0.124 | -1.143 | 664 | 0.75 |
| 66 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": 1, "min_z": 1.5}` | 0.3 | 0.086 | -0.128 | -0.131 | -0.978 | 388 | 0.7 |
| 67 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": -1, "eur_agree": -1}` | 0.253 | 0.056 | -0.141 | -0.14 | -0.924 | 234 | 0.64 |
| 68 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": -1, "eur_agree": 1}` | 0.098 | -0.029 | -0.156 | -0.15 | -0.654 | 163 | 0.38 |
| 69 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 5, "hold_h": 0.0, "dir": -1}` | 0.03 | -0.084 | -0.198 | -0.189 | -0.648 | 210 | 0.13 |
| 70 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 5, "hold_h": 1.0, "dir": 1}` | 0.134 | -0.046 | -0.226 | -0.227 | -0.93 | 216 | 0.37 |
| 71 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 30, "hold_h": 4.0, "dir": -1}` | 0.063 | -0.089 | -0.241 | -0.235 | -0.834 | 216 | 0.21 |
| 72 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 5, "hold_h": 4.0, "dir": 1}` | 0.315 | 0.035 | -0.245 | -0.246 | -1.351 | 690 | 0.56 |
| 73 | Q3 r1 | f4_release | 5m | `{"mode": "pre", "ev": "t1", "pre_h": 4.0, "side": 1}` | 0.521 | 0.162 | -0.199 | -0.255 | -1.57 | 217 | 0.72 |
| 74 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 5, "hold_h": 0.0, "dir": 1}` | -0.03 | -0.143 | -0.257 | -0.261 | -0.705 | 210 | 0.0 |
| 75 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": -1}` | 0.01 | -0.134 | -0.278 | -0.271 | -0.844 | 216 | 0.04 |
| 76 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 1.0, "dir": 1}` | 0.15 | -0.073 | -0.296 | -0.298 | -1.168 | 216 | 0.34 |
| 77 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": 1}` | -0.01 | -0.155 | -0.3 | -0.303 | -0.87 | 216 | 0.0 |
| 78 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 30, "hold_h": 0.0, "dir": -1}` | 0.223 | -0.042 | -0.307 | -0.304 | -1.356 | 664 | 0.42 |
| 79 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": -1, "eur_agree": -1}` | -0.186 | -0.253 | -0.319 | -0.315 | -0.578 | 50 | 0.0 |
| 80 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": 1, "eur_agree": 1}` | -0.098 | -0.225 | -0.352 | -0.354 | -0.851 | 163 | 0.0 |
| 81 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 30, "hold_h": 4.0, "dir": 1}` | -0.063 | -0.215 | -0.367 | -0.37 | -0.968 | 216 | 0.0 |
| 82 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": 1, "trend_h": 24.0, "trend_agree": 1}` | 0.04 | -0.167 | -0.372 | -0.371 | -1.174 | 294 | 0.1 |
| 83 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": -1, "min_z": 3.0}` | -0.233 | -0.329 | -0.424 | -0.418 | -0.794 | 112 | 0.0 |
| 84 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": -1, "eur_agree": 1}` | 0.053 | -0.185 | -0.422 | -0.42 | -1.353 | 463 | 0.11 |
| 85 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": -1}` | 0.165 | -0.137 | -0.438 | -0.434 | -1.626 | 690 | 0.27 |
| 86 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": -1, "min_z": 1.5}` | -0.214 | -0.331 | -0.449 | -0.44 | -0.906 | 157 | 0.0 |
| 87 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 5, "hold_h": 0.0, "dir": -1}` | 0.038 | -0.206 | -0.449 | -0.446 | -1.414 | 664 | 0.08 |
| 88 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "nfp", "side": -1}` | -0.443 | -0.498 | -0.554 | -0.451 | -0.77 | 78 | 0.0 |
| 89 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": -1, "trend_h": 24.0, "trend_agree": 1}` | -0.04 | -0.246 | -0.453 | -0.454 | -1.264 | 294 | 0.0 |
| 90 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 5, "hold_h": 1.0, "dir": -1}` | -0.134 | -0.314 | -0.494 | -0.491 | -1.19 | 216 | 0.0 |
| 91 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "t1", "side": -1}` | -0.476 | -0.58 | -0.683 | -0.492 | -1.086 | 208 | 0.0 |
| 92 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": -1, "min_z": 3.0}` | -0.231 | -0.372 | -0.513 | -0.509 | -1.062 | 206 | 0.0 |
| 93 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 5, "hold_h": 0.0, "dir": 1}` | -0.038 | -0.282 | -0.525 | -0.527 | -1.486 | 664 | 0.0 |
| 94 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": 1, "eur_agree": 1}` | -0.053 | -0.291 | -0.529 | -0.53 | -1.466 | 463 | 0.0 |
| 95 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 5, "hold_h": 4.0, "dir": -1}` | -0.295 | -0.423 | -0.55 | -0.545 | -1.048 | 216 | 0.0 |
| 96 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "fomc", "side": -1}` | -0.54 | -0.613 | -0.684 | -0.547 | -0.952 | 54 | 0.0 |
| 97 | Q3 r1 | f4_release | 5m | `{"mode": "pre", "ev": "fomc", "pre_h": 24.0, "side": -1}` | -0.543 | -0.613 | -0.683 | -0.548 | -0.956 | 54 | 0.0 |
| 98 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 1.0, "dir": -1}` | -0.15 | -0.372 | -0.591 | -0.588 | -1.425 | 216 | 0.0 |
| 99 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 1.0, "dir": -1}` | 0.38 | -0.108 | -0.596 | -0.594 | -2.483 | 737 | 0.39 |
| 100 | Q3 r1 | f4_release | 5m | `{"mode": "pre", "ev": "fomc", "pre_h": 4.0, "side": -1}` | -0.332 | -0.492 | -0.647 | -0.596 | -1.196 | 54 | 0.0 |
| 101 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 30, "hold_h": 4.0, "dir": 1}` | 0.018 | -0.296 | -0.61 | -0.611 | -1.845 | 690 | 0.03 |
| 102 | Q3 r1 | f4_release (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "fomc", "day_dir": -1}` | -0.566 | -0.604 | -0.641 | -0.623 | -0.787 | 52 | 0.0 |
| 103 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": 1, "eur_agree": -1}` | -0.253 | -0.448 | -0.64 | -0.641 | -1.378 | 234 | 0.0 |
| 104 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 30, "hold_h": 4.0, "dir": -1}` | -0.018 | -0.331 | -0.644 | -0.642 | -1.867 | 690 | 0.0 |
| 105 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": 1, "trend_h": 24.0, "trend_agree": -1}` | -0.455 | -0.557 | -0.658 | -0.659 | -1.047 | 126 | 0.0 |
| 106 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 30, "hold_h": 1.0, "dir": 1}` | 0.244 | -0.219 | -0.681 | -0.681 | -2.459 | 737 | 0.26 |
| 107 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 0.0, "dir": 1}` | -0.463 | -0.582 | -0.7 | -0.705 | -1.16 | 210 | 0.0 |
| 108 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": -1, "min_z": 1.5}` | -0.3 | -0.513 | -0.725 | -0.719 | -1.55 | 388 | 0.0 |
| 109 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": 1, "trend_h": 24.0, "trend_agree": -1}` | -0.346 | -0.541 | -0.734 | -0.736 | -1.487 | 344 | 0.0 |
| 110 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 5, "hold_h": 1.0, "dir": -1}` | 0.152 | -0.294 | -0.739 | -0.738 | -2.472 | 737 | 0.17 |
| 111 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 30, "hold_h": 0.0, "dir": 1}` | -0.223 | -0.489 | -0.753 | -0.755 | -1.798 | 664 | 0.0 |
| 112 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 4.0, "dir": 1}` | -0.165 | -0.465 | -0.765 | -0.767 | -1.941 | 690 | 0.0 |
| 113 | Q3 r1 | f4_release | 5m | `{"mode": "pre", "ev": "t1", "pre_h": 24.0, "side": -1}` | -0.776 | -0.893 | -1.009 | -0.786 | -1.468 | 211 | 0.0 |
| 114 | Q3 r2 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "dir": -1, "trend_h": 24.0, "trend_agree": 1}` | -0.602 | -0.702 | -0.801 | -0.793 | -1.176 | 89 | 0.0 |
| 115 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 30, "hold_h": 0.0, "dir": 1}` | -0.556 | -0.679 | -0.8 | -0.804 | -1.272 | 210 | 0.0 |
| 116 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t1", "w": 30, "hold_h": 1.0, "dir": -1}` | -0.401 | -0.606 | -0.807 | -0.805 | -1.568 | 216 | 0.0 |
| 117 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 5, "hold_h": 4.0, "dir": -1}` | -0.315 | -0.594 | -0.873 | -0.871 | -1.969 | 690 | 0.0 |
| 118 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 0.0, "dir": 1}` | -0.381 | -0.635 | -0.887 | -0.89 | -1.882 | 664 | 0.0 |
| 119 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 5, "hold_h": 1.0, "dir": 1}` | -0.152 | -0.596 | -1.036 | -1.036 | -2.709 | 737 | 0.0 |
| 120 | Q3 r1 | f4_release | 5m | `{"mode": "pre", "ev": "t1", "pre_h": 4.0, "side": -1}` | -0.521 | -0.873 | -1.215 | -1.103 | -2.413 | 217 | 0.0 |
| 121 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 30, "hold_h": 1.0, "dir": -1}` | -0.244 | -0.706 | -1.164 | -1.163 | -2.912 | 737 | 0.0 |
| 122 | Q3 r1 | f4_release | 5m | `{"mode": "react", "ev": "t12", "w": 15, "hold_h": 1.0, "dir": 1}` | -0.38 | -0.865 | -1.345 | -1.346 | -3.151 | 737 | 0.0 |
| 123 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "fomc", "day_dir": 1}` | 0.566 | 0.528 | 0.489 | 0.48 | 0.331 | 52 | 7.08 |
| 124 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "fomc", "side": 1}` | 0.54 | 0.466 | 0.391 | 0.323 | 0.084 | 54 | 3.54 |
| 125 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "nfp", "side": 1}` | 0.443 | 0.387 | 0.331 | 0.28 | 0.104 | 78 | 3.92 |
| 126 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "cpi", "day_dir": -1}` | 0.382 | 0.32 | 0.257 | 0.276 | 0.004 | 72 | 3.03 |
| 127 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "t1", "side": 1}` | 0.476 | 0.372 | 0.268 | 0.174 | -0.152 | 208 | 2.27 |
| 128 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "t1", "day_dir": 1}` | 0.119 | 0.028 | -0.064 | -0.079 | -0.429 | 195 | 0.65 |
| 129 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "cpi", "side": -1}` | -0.09 | -0.156 | -0.222 | -0.101 | -0.481 | 80 | 0.0 |
| 130 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "cpi", "side": 1}` | 0.09 | 0.024 | -0.043 | -0.102 | -0.308 | 80 | 0.68 |
| 131 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "nfp", "day_dir": -1}` | -0.005 | -0.065 | -0.126 | -0.104 | -0.367 | 76 | 0.0 |
| 132 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "nfp", "day_dir": 1}` | 0.005 | -0.056 | -0.118 | -0.128 | -0.359 | 76 | 0.04 |
| 133 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "t1", "day_dir": -1}` | -0.119 | -0.21 | -0.301 | -0.27 | -0.662 | 195 | 0.0 |
| 134 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "nfp", "side": -1}` | -0.443 | -0.498 | -0.554 | -0.451 | -0.77 | 78 | 0.0 |
| 135 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "t1", "side": -1}` | -0.476 | -0.58 | -0.683 | -0.492 | -1.086 | 208 | 0.0 |
| 136 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "cpi", "day_dir": 1}` | -0.382 | -0.444 | -0.506 | -0.514 | -0.744 | 72 | 0.0 |
| 137 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "daybefore", "ev": "fomc", "side": -1}` | -0.54 | -0.613 | -0.684 | -0.547 | -0.952 | 54 | 0.0 |
| 138 | Q3 r1 | f4_release2 (SUPERSEDED) | 5m | `{"mode": "dayafter", "ev": "fomc", "day_dir": -1}` | -0.566 | -0.604 | -0.641 | -0.623 | -0.787 | 52 | 0.0 |
| 139 | Q3 r3 | f4_release4 | 5m | `{"mode": "dayafter", "ev": "fomc", "day_dir": 1}` | 0.642 | 0.603 | 0.564 | 0.555 | 0.403 | 54 | 7.84 |
| 140 | Q3 r3 | f4_release4 | 5m | `{"mode": "daybefore", "ev": "fomc", "side": 1}` | 0.54 | 0.466 | 0.391 | 0.323 | 0.084 | 54 | 3.54 |
| 141 | Q3 r3 | f4_release4 | 5m | `{"mode": "daybefore", "ev": "nfp", "side": 1}` | 0.373 | 0.314 | 0.254 | 0.202 | 0.015 | 83 | 3.13 |
| 142 | Q3 r3 | f4_release4 | 5m | `{"mode": "daybefore", "ev": "t1", "side": 1}` | 0.393 | 0.286 | 0.178 | 0.083 | -0.253 | 216 | 1.83 |
| 143 | Q3 r3 | f4_release4 | 5m | `{"mode": "dayafter", "ev": "t1", "day_dir": 1}` | 0.252 | 0.159 | 0.066 | 0.053 | -0.305 | 210 | 1.36 |
| 144 | Q3 r3 | f4_release4 | 5m | `{"mode": "dayafter", "ev": "nfp", "day_dir": -1}` | 0.116 | 0.053 | -0.009 | 0.011 | -0.26 | 81 | 0.92 |
| 145 | Q3 r3 | f4_release4 | 5m | `{"mode": "dayafter", "ev": "cpi", "day_dir": -1}` | 0.062 | 0.001 | -0.059 | -0.045 | -0.299 | 80 | 0.51 |
| 146 | Q3 r3 | f4_release4 | 5m | `{"mode": "daybefore", "ev": "cpi", "side": -1}` | -0.034 | -0.102 | -0.169 | -0.046 | -0.435 | 83 | 0.0 |
| 147 | Q3 r3 | f4_release4 | 5m | `{"mode": "daybefore", "ev": "cpi", "side": 1}` | 0.034 | -0.034 | -0.102 | -0.162 | -0.372 | 83 | 0.25 |
| 148 | Q3 r3 | f4_release4 | 5m | `{"mode": "dayafter", "ev": "cpi", "day_dir": 1}` | -0.062 | -0.122 | -0.182 | -0.189 | -0.421 | 80 | 0.0 |
| 149 | Q3 r3 | f4_release4 | 5m | `{"mode": "dayafter", "ev": "nfp", "day_dir": 1}` | -0.116 | -0.179 | -0.242 | -0.252 | -0.49 | 81 | 0.0 |
| 150 | Q3 r3 | f4_release4 | 5m | `{"mode": "daybefore", "ev": "nfp", "side": -1}` | -0.373 | -0.432 | -0.491 | -0.383 | -0.722 | 83 | 0.0 |
| 151 | Q3 r3 | f4_release4 | 5m | `{"mode": "dayafter", "ev": "t1", "day_dir": -1}` | -0.252 | -0.344 | -0.436 | -0.408 | -0.799 | 210 | 0.0 |
| 152 | Q3 r3 | f4_release4 | 5m | `{"mode": "daybefore", "ev": "t1", "side": -1}` | -0.393 | -0.5 | -0.606 | -0.411 | -1.023 | 216 | 0.0 |
| 153 | Q3 r3 | f4_release4 | 5m | `{"mode": "daybefore", "ev": "fomc", "side": -1}` | -0.54 | -0.613 | -0.684 | -0.547 | -0.952 | 54 | 0.0 |
| 154 | Q3 r3 | f4_release4 | 5m | `{"mode": "dayafter", "ev": "fomc", "day_dir": -1}` | -0.642 | -0.68 | -0.718 | -0.7 | -0.865 | 54 | 0.0 |
| 155 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "rho", "cls": "pos"}` | 0.951 | 0.917 | 0.883 | 0.884 |  | 52 | 11.64 |
| 156 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "flat", "W": 1.0}` | 0.925 | 0.869 | 0.812 | 0.808 |  | 80 | 7.3 |
| 157 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "evol", "cls": "lo"}` | 0.889 | 0.837 | 0.784 | 0.783 |  | 65 | 7.45 |
| 158 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "notconf", "W": 1.0}` | 1.23 | 1.031 | 0.772 | 0.765 |  | 412 | 2.62 |
| 159 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "flat", "W": 1.0}` | 1.205 | 1.021 | 0.769 | 0.764 |  | 327 | 2.68 |
| 160 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "eur", "cls": "conf", "W": 4.0}` | 0.905 | 0.825 | 0.745 | 0.753 |  | 117 | 5.21 |
| 161 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "eur", "cls": "conf", "W": 1.0}` | 0.895 | 0.815 | 0.734 | 0.738 |  | 133 | 5.1 |
| 162 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "rho", "cls": "neg"}` | 0.927 | 0.832 | 0.736 | 0.735 |  | 124 | 4.48 |
| 163 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "eur", "cls": "conf", "W": 2.0}` | 0.886 | 0.803 | 0.719 | 0.727 |  | 122 | 4.91 |
| 164 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "us", "cls": "agree", "W": 4.0}` | 1.075 | 0.942 | 0.688 | 0.684 |  | 171 | 2.54 |
| 165 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "rho", "cls": "pos"}` | 1.007 | 0.836 | 0.684 | 0.681 |  | 237 | 2.87 |
| 166 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "us", "cls": "riskoff", "W": 2.0}` | 0.749 | 0.707 | 0.665 | 0.662 |  | 65 | 7.84 |
| 167 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "notconf", "W": 2.0}` | 1.178 | 0.952 | 0.652 | 0.644 |  | 448 | 2.17 |
| 168 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "us", "cls": "riskoff", "W": 4.0}` | 0.729 | 0.686 | 0.643 | 0.639 |  | 64 | 7.45 |
| 169 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "conf", "W": 4.0}` | 1.089 | 0.888 | 0.633 | 0.629 |  | 283 | 2.28 |
| 170 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "us", "cls": "agree", "W": 4.0}` | 0.696 | 0.66 | 0.622 | 0.626 |  | 37 | 8.09 |
| 171 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "evol", "cls": "lo"}` | 0.773 | 0.691 | 0.607 | 0.606 |  | 114 | 4.35 |
| 172 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "notconf", "W": 1.0}` | 0.755 | 0.681 | 0.605 | 0.601 |  | 107 | 4.72 |
| 173 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "notconf", "W": 4.0}` | 0.752 | 0.671 | 0.589 | 0.59 |  | 106 | 4.36 |
| 174 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "flat", "W": 2.0}` | 1.058 | 0.847 | 0.571 | 0.563 |  | 349 | 2.11 |
| 175 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "eur", "cls": "flat", "W": 2.0}` | 0.667 | 0.607 | 0.546 | 0.544 |  | 65 | 5.1 |
| 176 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "notconf", "W": 4.0}` | 1.024 | 0.791 | 0.541 | 0.536 |  | 458 | 2.07 |
| 177 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "us", "cls": "riskon", "W": 4.0}` | 0.887 | 0.755 | 0.497 | 0.494 |  | 177 | 2.15 |
| 178 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "conf", "W": 4.0}` | 0.595 | 0.539 | 0.481 | 0.48 |  | 71 | 4.85 |
| 179 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "us", "cls": "riskoff", "W": 2.0}` | 0.792 | 0.651 | 0.48 | 0.48 |  | 181 | 2.52 |
| 180 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "evol", "cls": "lo"}` | 1.023 | 0.775 | 0.479 | 0.472 |  | 348 | 1.82 |
| 181 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "rho", "cls": "neg"}` | 1.005 | 0.767 | 0.454 | 0.449 |  | 460 | 1.8 |
| 182 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "us", "cls": "against", "W": 4.0}` | 0.564 | 0.507 | 0.451 | 0.447 |  | 64 | 4.65 |
| 183 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "flat", "W": 4.0}` | 0.566 | 0.501 | 0.434 | 0.436 |  | 72 | 4.1 |
| 184 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "us", "cls": "riskoff", "W": 4.0}` | 0.747 | 0.605 | 0.433 | 0.43 |  | 181 | 2.37 |
| 185 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "conf", "W": 2.0}` | 0.55 | 0.484 | 0.416 | 0.419 |  | 78 | 3.9 |
| 186 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "flat", "W": 2.0}` | 0.548 | 0.487 | 0.425 | 0.419 |  | 77 | 4.27 |
| 187 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "notconf", "W": 2.0}` | 0.578 | 0.498 | 0.416 | 0.414 |  | 111 | 3.46 |
| 188 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "us", "cls": "riskoff", "W": 2.0}` | 0.518 | 0.465 | 0.411 | 0.408 |  | 54 | 4.56 |
| 189 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "rho", "cls": "pos"}` | 0.503 | 0.441 | 0.379 | 0.384 |  | 90 | 3.92 |
| 190 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "eur", "cls": "flat", "W": 1.0}` | 0.473 | 0.406 | 0.337 | 0.334 |  | 59 | 3.35 |
| 191 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "eur", "cls": "notconf", "W": 4.0}` | 0.491 | 0.411 | 0.33 | 0.326 |  | 95 | 2.95 |
| 192 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "us", "cls": "riskon", "W": 4.0}` | 0.402 | 0.351 | 0.3 | 0.31 |  | 45 | 3.82 |
| 193 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "us", "cls": "riskon", "W": 2.0}` | 0.618 | 0.48 | 0.311 | 0.31 |  | 167 | 1.95 |
| 194 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "eur", "cls": "notconf", "W": 2.0}` | 0.462 | 0.386 | 0.309 | 0.305 |  | 91 | 2.92 |
| 195 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "us", "cls": "against", "W": 4.0}` | 0.565 | 0.425 | 0.257 | 0.255 |  | 187 | 1.83 |
| 196 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "evol", "cls": "hi"}` | 0.35 | 0.297 | 0.244 | 0.249 |  | 35 | 3.28 |
| 197 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "eur", "cls": "notconf", "W": 1.0}` | 0.419 | 0.335 | 0.249 | 0.246 |  | 81 | 2.42 |
| 198 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "conf", "W": 1.0}` | 0.778 | 0.529 | 0.247 | 0.245 |  | 342 | 1.43 |
| 199 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "us", "cls": "agree", "W": 4.0}` | 0.325 | 0.276 | 0.227 | 0.229 |  | 53 | 3.24 |
| 200 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "eur", "cls": "flat", "W": 4.0}` | 0.369 | 0.296 | 0.221 | 0.219 |  | 71 | 2.43 |
| 201 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "flat", "W": 4.0}` | 0.71 | 0.488 | 0.218 | 0.215 |  | 361 | 1.43 |
| 202 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "conf", "W": 2.0}` | 0.53 | 0.303 | 0.107 | 0.106 |  | 298 | 1.25 |
| 203 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "conf", "W": 1.0}` | 0.255 | 0.173 | 0.093 | 0.101 |  | 92 | 1.57 |
| 204 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "us", "cls": "riskoff", "W": 4.0}` | 0.158 | 0.1 | 0.041 | 0.037 |  | 49 | 1.35 |
| 205 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "rho", "cls": "neg"}` | 0.14 | 0.043 | -0.053 | -0.053 |  | 98 | 0.73 |
| 206 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "us", "cls": "riskon", "W": 2.0}` | 0.048 | -0.013 | -0.075 | -0.065 |  | 50 | 0.39 |
| 207 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "evol", "cls": "hi"}` | -0.044 | -0.09 | -0.135 | -0.139 |  | 34 | 0.0 |
| 208 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "us", "cls": "riskon", "W": 4.0}` | 0.007 | -0.068 | -0.143 | -0.139 |  | 53 | 0.05 |
| 209 | Q4 r1 | event | 15m | `{"base": "round20_first_break_weekly_bias", "cond": "us", "cls": "riskon", "W": 2.0}` | -0.024 | -0.112 | -0.2 | -0.193 |  | 53 | 0.0 |
| 210 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "evol", "cls": "hi"}` | 0.013 | -0.089 | -0.226 | -0.225 |  | 149 | 0.06 |
| 211 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "us", "cls": "against", "W": 4.0}` | -0.27 | -0.346 | -0.422 | -0.423 |  | 63 | 0.0 |
| 212 | Q5 r1 | f4_resid | 1h | `{"lb": 8, "thr": 3.0, "mode": "rev", "hold": 4}` | 0.524 | 0.402 | 0.279 | 0.28 |  | 135 | 2.11 |
| 213 | Q5 r1 | f4_resid | 1h | `{"lb": 8, "thr": 2.5, "mode": "rev", "hold": 8}` | 0.517 | 0.373 | 0.227 | 0.235 |  | 235 | 1.78 |
| 214 | Q5 r1 | f4_resid | 1h | `{"lb": 8, "thr": 2.5, "mode": "rev", "hold": 4}` | 0.534 | 0.339 | 0.144 | 0.148 |  | 236 | 1.37 |
| 215 | Q5 r1 | f4_resid | 1h | `{"lb": 8, "thr": 2.5, "mode": "rev", "hold": 6}` | 0.463 | 0.296 | 0.128 | 0.134 |  | 235 | 1.38 |
| 216 | Q5 r1 | f4_resid | 1h | `{"lb": 12, "thr": 2.5, "mode": "rev", "hold": 8}` | 0.362 | 0.241 | 0.119 | 0.126 |  | 176 | 1.49 |
| 217 | Q5 r1 | f4_resid | 1h | `{"lb": 6, "thr": 2.5, "mode": "rev", "hold": 4}` | 0.418 | 0.189 | -0.041 | -0.034 |  | 318 | 0.91 |
| 218 | Q5 r1 | f4_resid | 1h | `{"lb": 8, "thr": 2.5, "mode": "rev", "hold": 2}` | 0.349 | 0.12 | -0.11 | -0.109 |  | 251 | 0.76 |
| 219 | Q5 r1 | f4_resid | 1h | `{"lb": 12, "thr": 2.5, "mode": "rev", "hold": 4}` | 0.195 | 0.036 | -0.121 | -0.117 |  | 178 | 0.62 |
| 220 | Q5 r1 | f4_resid | 1h | `{"lb": 8, "thr": 2.0, "mode": "rev", "hold": 8}` | 0.256 | 0.045 | -0.167 | -0.154 |  | 464 | 0.61 |
| 221 | Q5 r1 | f4_resid | 1h | `{"lb": 2, "thr": 2.5, "mode": "mom", "hold": 2}` | 0.477 | 0.093 | -0.29 | -0.291 |  | 679 | 0.62 |
| 222 | Q5 r1 | f4_resid | 1h | `{"lb": 12, "thr": 2.0, "mode": "rev", "hold": 8}` | -0.037 | -0.221 | -0.405 | -0.399 |  | 336 | 0.0 |
| 223 | Q5 r1 | f4_resid | 1h | `{"lb": 4, "thr": 2.5, "mode": "mom", "hold": 2}` | 0.145 | -0.18 | -0.502 | -0.503 |  | 451 | 0.22 |
| 224 | Q5 r1 | f4_resid | 1h | `{"lb": 12, "thr": 2.0, "mode": "rev", "hold": 4}` | -0.052 | -0.288 | -0.521 | -0.515 |  | 355 | 0.0 |
| 225 | Q5 r1 | f4_resid | 1h | `{"lb": 8, "thr": 2.0, "mode": "rev", "hold": 4}` | -0.148 | -0.428 | -0.707 | -0.7 |  | 485 | 0.0 |
| 226 | Q7 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "days": "not_t1"}` | 1.073 | 0.969 | 0.862 | 0.865 |  | 190 | 4.75 |
| 227 | Q7 r1 | f4_overlay | 15m | `{"base": "structure_break_1h_trend", "days": "not_t1"}` | 1.377 | 1.108 | 0.772 | 0.767 |  | 614 | 2.22 |
| 228 | Q7 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "days": "not_t1"}` | 1.029 | 0.902 | 0.773 | 0.765 |  | 224 | 3.94 |
| 229 | Q7 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "days": "not_t12"}` | 1.007 | 0.889 | 0.768 | 0.759 |  | 163 | 4.1 |
| 230 | Q7 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "days": "only_none"}` | 1.007 | 0.889 | 0.768 | 0.759 |  | 163 | 4.1 |
| 231 | Q7 r1 | f4_overlay | 15m | `{"base": "structure_break_1h_trend", "days": "not_t12"}` | 1.253 | 1.024 | 0.731 | 0.727 |  | 426 | 2.32 |
| 232 | Q7 r1 | f4_overlay | 15m | `{"base": "structure_break_1h_trend", "days": "only_none"}` | 1.253 | 1.024 | 0.731 | 0.727 |  | 426 | 2.32 |
| 233 | Q7 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "days": "not_t12"}` | 0.849 | 0.758 | 0.666 | 0.669 |  | 129 | 4.39 |
| 234 | Q7 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "days": "only_none"}` | 0.849 | 0.758 | 0.666 | 0.669 |  | 129 | 4.39 |
| 235 | Q7 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "days": "not_t1"}` | 0.784 | 0.7 | 0.615 | 0.623 |  | 136 | 4.42 |
| 236 | Q7 r1 | f4_overlay | 1h | `{"base": "plain_pd_break_london_1h", "days": "not_t1"}` | 0.76 | 0.551 | 0.341 | 0.331 |  | 669 | 1.81 |
| 237 | Q7 r1 | f4_overlay | 1h | `{"base": "plain_pd_break_london_1h", "days": "not_t12"}` | 0.663 | 0.475 | 0.287 | 0.276 |  | 482 | 1.76 |
| 238 | Q7 r1 | f4_overlay | 1h | `{"base": "plain_pd_break_london_1h", "days": "only_none"}` | 0.663 | 0.475 | 0.287 | 0.276 |  | 482 | 1.76 |
| 239 | Q7 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "days": "not_t12"}` | 0.352 | 0.276 | 0.198 | 0.206 |  | 100 | 2.26 |
| 240 | Q7 r1 | f4_overlay | 5m | `{"base": "london_open_range_break", "days": "only_none"}` | 0.352 | 0.276 | 0.198 | 0.206 |  | 100 | 2.26 |
| 241 | Q7 r1 | f4_overlay | 15m | `{"base": "plain_pd_break_london_15m", "days": "not_t1"}` | 0.347 | 0.132 | -0.082 | -0.092 |  | 737 | 0.81 |
| 242 | Q7 r1 | f4_overlay | 15m | `{"base": "plain_pd_break_london_15m", "days": "not_t12"}` | 0.291 | 0.104 | -0.084 | -0.096 |  | 526 | 0.78 |
| 243 | Q7 r1 | f4_overlay | 15m | `{"base": "plain_pd_break_london_15m", "days": "only_none"}` | 0.291 | 0.104 | -0.084 | -0.096 |  | 526 | 0.78 |
| 244 | Q7 r2 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "end_L": 36.0, "side": 1}` | 1.441 | 1.366 | 1.289 | 1.229 | 0.967 | 123 | 8.48 |
| 245 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}` | 1.334 | 1.274 | 1.213 | 1.153 | 0.96 | 123 | 9.93 |
| 246 | Q7 r2 | f4_release3 (SUPERSEDED) | 30m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}` | 1.334 | 1.274 | 1.213 | 1.153 | 0.96 | 123 | 9.95 |
| 247 | Q7 r2 | f4_release3 (SUPERSEDED) | 5m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}` | 1.319 | 1.258 | 1.197 | 1.136 | 0.942 | 123 | 9.79 |
| 248 | Q7 r2 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 24.0, "side": 1}` | 1.262 | 1.199 | 1.134 | 1.086 | 0.867 | 123 | 9.04 |
| 249 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "cpi", "start_L": 19.0, "side": 1}` | 1.166 | 1.12 | 1.073 | 1.025 | 0.877 | 77 | 10.88 |
| 250 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 27.0, "side": 1}` | 1.086 | 1.021 | 0.954 | 0.915 | 0.681 | 123 | 7.72 |
| 251 | Q7 r2 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "end_L": 32.0, "side": 1}` | 1.231 | 1.097 | 0.959 | 0.88 | 0.378 | 123 | 4.25 |
| 252 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "t1", "start_L": 19.0, "side": 1}` | 1.055 | 0.977 | 0.897 | 0.825 | 0.575 | 201 | 6.46 |
| 253 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "fomc", "start_L": 19.0, "side": 1}` | 0.929 | 0.893 | 0.855 | 0.819 | 0.702 | 52 | 11.36 |
| 254 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "cpi", "start_L": 27.0, "side": 1}` | 0.938 | 0.887 | 0.835 | 0.804 | 0.622 | 77 | 8.42 |
| 255 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "t1", "start_L": 27.0, "side": 1}` | 0.995 | 0.914 | 0.831 | 0.784 | 0.497 | 201 | 5.9 |
| 256 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "fomc", "start_L": 32.0, "side": 1}` | 0.849 | 0.808 | 0.767 | 0.751 | 0.597 | 52 | 9.51 |
| 257 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "fomc", "start_L": 27.0, "side": 1}` | 0.805 | 0.765 | 0.725 | 0.7 | 0.557 | 52 | 9.23 |
| 258 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 32.0, "side": 1}` | 0.869 | 0.796 | 0.723 | 0.696 | 0.423 | 123 | 5.74 |
| 259 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "t1", "start_L": 32.0, "side": 1}` | 0.876 | 0.788 | 0.698 | 0.666 | 0.335 | 201 | 4.81 |
| 260 | Q7 r1 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "cpi", "start_L": 32.0, "side": 1}` | 0.631 | 0.572 | 0.512 | 0.491 | 0.268 | 77 | 5.13 |
| 261 | Q7 r2 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "nfp", "start_L": 19.0, "side": 1}` | 0.049 | 0.001 | -0.047 | -0.09 | -0.24 | 76 | 0.51 |
| 262 | Q7 r2 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "alldays", "start_L": 19.0, "side": 1}` | 0.222 | -0.068 | -0.358 | -0.613 | -1.518 | 1723 | 0.38 |
| 263 | Q7 r2 | f4_release3 (SUPERSEDED) | 15m | `{"mode": "evday", "ev": "t2_0830", "start_L": 19.0, "side": 1}` | -0.494 | -0.61 | -0.725 | -0.829 | -1.18 | 293 | 0.0 |
| 264 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "end_L": 36.0, "side": 1}` | 1.367 | 1.288 | 1.207 | 1.145 | 0.869 | 129 | 7.79 |
| 265 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}` | 1.218 | 1.154 | 1.089 | 1.027 | 0.822 | 129 | 8.76 |
| 266 | Q7 r3 | f4_release4 | 30m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}` | 1.215 | 1.152 | 1.087 | 1.025 | 0.821 | 129 | 8.77 |
| 267 | Q7 r3 | f4_release4 | 5m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}` | 1.205 | 1.141 | 1.076 | 1.014 | 0.807 | 129 | 8.65 |
| 268 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 24.0, "side": 1}` | 1.143 | 1.076 | 1.008 | 0.959 | 0.728 | 129 | 7.93 |
| 269 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi", "start_L": 19.0, "side": 1}` | 1.089 | 1.04 | 0.99 | 0.94 | 0.781 | 81 | 9.78 |
| 270 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "end_L": 32.0, "side": 1}` | 1.243 | 1.105 | 0.963 | 0.883 | 0.367 | 129 | 4.19 |
| 271 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 27.0, "side": 1}` | 0.971 | 0.903 | 0.833 | 0.792 | 0.548 | 129 | 6.7 |
| 272 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "fomc", "start_L": 19.0, "side": 1}` | 0.846 | 0.808 | 0.769 | 0.732 | 0.609 | 54 | 10.11 |
| 273 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi", "start_L": 27.0, "side": 1}` | 0.869 | 0.815 | 0.761 | 0.728 | 0.535 | 81 | 7.48 |
| 274 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "t1", "start_L": 19.0, "side": 1}` | 0.893 | 0.812 | 0.73 | 0.655 | 0.396 | 212 | 5.33 |
| 275 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "fomc", "start_L": 32.0, "side": 1}` | 0.748 | 0.706 | 0.663 | 0.647 | 0.487 | 54 | 8.25 |
| 276 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "t1", "start_L": 27.0, "side": 1}` | 0.861 | 0.777 | 0.691 | 0.643 | 0.346 | 212 | 4.97 |
| 277 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "fomc", "start_L": 27.0, "side": 1}` | 0.715 | 0.673 | 0.631 | 0.607 | 0.459 | 54 | 8.08 |
| 278 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 32.0, "side": 1}` | 0.721 | 0.645 | 0.569 | 0.541 | 0.258 | 129 | 4.63 |
| 279 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "t1", "start_L": 32.0, "side": 1}` | 0.71 | 0.618 | 0.526 | 0.493 | 0.153 | 212 | 3.81 |
| 280 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi", "start_L": 32.0, "side": 1}` | 0.531 | 0.469 | 0.406 | 0.383 | 0.15 | 81 | 4.16 |
| 281 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "nfp", "start_L": 19.0, "side": 1}` | -0.049 | -0.098 | -0.147 | -0.19 | -0.342 | 81 | 0.0 |
| 282 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "alldays", "start_L": 19.0, "side": 1}` | 0.165 | -0.132 | -0.428 | -0.687 | -1.612 | 1784 | 0.28 |
| 283 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "t2_0830", "start_L": 19.0, "side": 1}` | -0.466 | -0.585 | -0.703 | -0.808 | -1.169 | 304 | 0.0 |
