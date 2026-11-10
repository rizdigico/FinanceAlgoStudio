# F2 results: all 365 configurations (discovery 2015-2021, in-sample)

Sharpe columns are annualised daily-return Sharpe at 0x (gross), 0.5x and 1x of the modelled costs; `timing 1x` is net of holding gold at the strategy's own average exposure. Sorted by hypothesis then timing Sharpe.

| hyp | setup | freq | params | gross | 0.5x | 1x | timing 1x | trades | break-even x | max DD |
|---|---|---|---|---|---|---|---|---|---|---|
| H1 | f2_fvg | 5m | `{"gap_tf": "1d", "mode": "confirm", "target_r": 2.0}` | 0.06 | -0.01 | -0.08 | -0.08 | 59 | 0.41 | 0.032 |
| H1 | f2_fvg | 5m | `{"entry": "edge", "gap_tf": "1d", "target_r": 2.0}` | -0.16 | -0.12 | -0.23 | -0.23 | 114 | 0.00 | 0.052 |
| H1 | f2_fvg | 5m | `{"gap_tf": "1d", "mode": "touch", "target_r": 2.0}` | -0.02 | -0.12 | -0.23 | -0.23 | 138 | 0.00 | 0.065 |
| H1 | f2_fvg | 5m | `{"entry": "mid", "gap_tf": "1d", "target_r": 2.0}` | -0.66 | -0.20 | -0.34 | -0.35 | 97 | 0.00 | 0.098 |
| H1 | f2_fvg | 5m | `{"flat_hour": null, "gap_tf": "1d", "max_hold_bars": 576, "target_r": 2.0}` | -0.23 | -0.43 | -0.46 | -0.47 | 144 | 0.00 | 0.110 |
| H1 | f2_fvg | 5m | `{"flat_hour": null, "gap_tf": "1d", "max_hold_bars": 576, "mode": "touch", "target_r": 2.0}` | -0.31 | -0.40 | -0.49 | -0.50 | 180 | 0.00 | 0.131 |
| H1 | f2_fvg | 5m | `{"gap_tf": "4h", "mode": "confirm", "target_r": 2.0}` | -0.18 | -0.48 | -0.72 | -0.73 | 311 | 0.00 | 0.198 |
| H1 | f2_fvg | 5m | `{"gap_tf": "4h", "mode": "touch", "target_r": 3.0}` | 0.12 | -0.28 | -0.75 | -0.76 | 607 | 0.14 | 0.336 |
| H1 | f2_fvg | 5m | `{"flat_hour": null, "gap_tf": "4h", "max_hold_bars": 576, "mode": "touch", "target_r": 2.0}` | 0.06 | -0.43 | -0.88 | -0.88 | 798 | 0.06 | 0.455 |
| H1 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "confirm", "target_r": 2.0}` | 0.74 | -0.10 | -0.89 | -0.89 | 1163 | 0.46 | 0.515 |
| H1 | f2_fvg | 5m | `{"entry": "mid", "gap_tf": "4h", "target_r": 2.0}` | -1.59 | -1.32 | -0.97 | -0.97 | 482 | 0.00 | 0.393 |
| H1 | f2_fvg | 5m | `{"gap_tf": "4h", "mode": "touch", "target_r": 2.0}` | -0.06 | -0.48 | -1.03 | -1.04 | 610 | 0.00 | 0.390 |
| H1 | f2_fvg | 5m | `{"entry": "edge", "gap_tf": "4h", "target_r": 2.0}` | -1.05 | -1.09 | -1.28 | -1.29 | 471 | 0.00 | 0.431 |
| H1 | f2_fvg | 5m | `{"gap_tf": "4h", "mode": "touch", "target_r": 1.0}` | -0.05 | -0.74 | -1.30 | -1.31 | 616 | 0.00 | 0.399 |
| H1 | f2_fvg | 5m | `{"flat_hour": null, "gap_tf": "4h", "max_hold_bars": 576, "target_r": 2.0}` | -1.56 | -1.56 | -1.46 | -1.47 | 590 | 0.00 | 0.618 |
| H1 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "target_r": 3.0}` | 0.84 | -0.45 | -1.70 | -1.71 | 2114 | 0.33 | 1.574 |
| H1 | f2_fvg | 5m | `{"flat_hour": null, "gap_tf": "1h", "max_hold_bars": 576, "mode": "touch", "target_r": 2.0}` | 0.92 | -0.41 | -1.77 | -1.79 | 2344 | 0.34 | 1.633 |
| H1 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "target_r": 2.0}` | 0.70 | -0.82 | -2.20 | -2.21 | 2150 | 0.24 | 1.694 |
| H1 | f2_fvg | 5m | `{"flat_hour": null, "gap_tf": "1h", "max_hold_bars": 576, "target_r": 2.0}` | -1.04 | -1.83 | -2.51 | -2.51 | 1833 | 0.00 | 1.999 |
| H1 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "target_r": 1.0}` | 0.97 | -0.94 | -2.67 | -2.68 | 2192 | 0.26 | 1.661 |
| H1 | f2_fvg | 5m | `{"entry": "edge", "gap_tf": "1h", "target_r": 2.0}` | -1.26 | -2.04 | -2.71 | -2.71 | 1680 | 0.00 | 1.840 |
| H1 | f2_fvg | 5m | `{"entry": "mid", "gap_tf": "1h", "target_r": 2.0}` | -3.43 | -3.71 | -3.97 | -3.97 | 1581 | 0.00 | 2.887 |
| H1 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "confirm", "target_r": 2.0}` | 0.04 | -2.58 | -5.23 | -5.23 | 4082 | 0.01 | 5.756 |
| H1 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "target_r": 3.0}` | 0.79 | -2.76 | -6.27 | -6.27 | 6900 | 0.11 | 10.944 |
| H1 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "target_r": 2.0}` | 0.61 | -3.61 | -7.86 | -7.86 | 7211 | 0.07 | 12.012 |
| H1 | f2_fvg | 5m | `{"entry": "edge", "gap_tf": "15m", "target_r": 2.0}` | -4.14 | -6.96 | -8.33 | -8.33 | 5891 | 0.00 | 11.417 |
| H1 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "target_r": 1.0}` | 0.71 | -5.16 | -10.23 | -10.23 | 7696 | 0.06 | 12.864 |
| H1 | f2_fvg | 5m | `{"gap_tf": "5m", "mode": "confirm", "target_r": 2.0}` | 0.10 | -5.89 | -11.27 | -11.27 | 11482 | 0.01 | 22.252 |
| H1 | f2_fvg | 5m | `{"entry": "mid", "gap_tf": "15m", "target_r": 2.0}` | -8.38 | -10.64 | -13.35 | -13.35 | 5423 | 0.00 | 17.217 |
| H1 | f2_fvg | 5m | `{"gap_tf": "5m", "mode": "touch", "target_r": 2.0}` | 0.98 | -7.99 | -15.45 | -15.44 | 18120 | 0.05 | 40.980 |
| H1 | f2_fvg | 5m | `{"entry": "edge", "gap_tf": "5m", "target_r": 2.0}` | -7.82 | -16.62 | -22.16 | -22.16 | 17506 | 0.00 | 51.938 |
| H1 | f2_fvg | 5m | `{"entry": "mid", "gap_tf": "5m", "target_r": 2.0}` | -16.61 | -24.66 | -29.67 | -29.67 | 16119 | 0.00 | 62.056 |
| H2 | f2_fvg | 5m | `{"gap_tf": "4h", "mode": "fail", "target_r": 2.0}` | 0.14 | -0.13 | -0.46 | -0.46 | 291 | 0.24 | 0.189 |
| H2 | f2_fvg | 5m | `{"gap_tf": "4h", "mode": "touch", "placebo_seed": 2, "target_r": 2.0}` | 0.32 | -0.19 | -0.73 | -0.75 | 581 | 0.31 | 0.317 |
| H2 | f2_fvg | 5m | `{"fail_stop": "atr", "gap_tf": "4h", "mode": "fail", "target_r": 2.0}` | 0.04 | -0.41 | -1.12 | -1.12 | 298 | 0.03 | 0.360 |
| H2 | f2_fvg | 5m | `{"gap_tf": "4h", "placebo_seed": 4, "target_r": 2.0}` | -1.10 | -1.09 | -1.12 | -1.13 | 367 | 0.00 | 0.328 |
| H2 | f2_fvg | 5m | `{"gap_tf": "4h", "placebo_seed": 5, "target_r": 2.0}` | -0.87 | -1.09 | -1.18 | -1.20 | 374 | 0.00 | 0.359 |
| H2 | f2_fvg | 5m | `{"gap_tf": "4h", "placebo_seed": 3, "target_r": 2.0}` | -1.19 | -1.30 | -1.18 | -1.20 | 382 | 0.00 | 0.343 |
| H2 | f2_fvg | 5m | `{"gap_tf": "4h", "mode": "touch", "placebo_seed": 1, "target_r": 2.0}` | -0.41 | -0.96 | -1.41 | -1.41 | 579 | 0.00 | 0.556 |
| H2 | f2_fvg | 5m | `{"gap_tf": "4h", "mode": "touch", "placebo_seed": 3, "target_r": 2.0}` | -0.55 | -0.93 | -1.43 | -1.45 | 616 | 0.00 | 0.531 |
| H2 | f2_fvg | 5m | `{"gap_tf": "4h", "placebo_seed": 2, "target_r": 2.0}` | -1.12 | -1.36 | -1.47 | -1.48 | 358 | 0.00 | 0.434 |
| H2 | f2_fvg | 5m | `{"gap_tf": "4h", "placebo_seed": 1, "target_r": 2.0}` | -1.14 | -1.25 | -1.71 | -1.72 | 360 | 0.00 | 0.515 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "fail", "placebo_seed": 2, "target_r": 2.0}` | -0.11 | -0.92 | -1.73 | -1.72 | 930 | 0.00 | 0.952 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "fail", "placebo_seed": 1, "target_r": 2.0}` | -0.20 | -1.06 | -1.88 | -1.88 | 951 | 0.00 | 0.985 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "fail", "target_r": 2.0}` | -0.55 | -1.34 | -2.16 | -2.17 | 907 | 0.00 | 1.118 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "placebo_seed": 3, "target_r": 2.0}` | 0.91 | -0.74 | -2.26 | -2.25 | 1950 | 0.29 | 1.775 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "placebo_seed": 4, "target_r": 2.0}` | 0.22 | -1.15 | -2.61 | -2.61 | 1890 | 0.08 | 1.958 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "placebo_seed": 4, "target_r": 2.0}` | -1.44 | -2.08 | -2.61 | -2.61 | 1297 | 0.00 | 1.565 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "placebo_seed": 5, "target_r": 2.0}` | -1.89 | -2.27 | -2.77 | -2.77 | 1297 | 0.00 | 1.688 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "placebo_seed": 2, "target_r": 2.0}` | -1.80 | -2.43 | -2.86 | -2.86 | 1267 | 0.00 | 1.720 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "placebo_seed": 2, "target_r": 2.0}` | 0.27 | -1.37 | -2.97 | -2.97 | 1930 | 0.08 | 2.265 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "placebo_seed": 3, "target_r": 2.0}` | -1.35 | -1.97 | -3.03 | -3.04 | 1320 | 0.00 | 1.973 |
| H2 | f2_fvg | 5m | `{"fail_stop": "atr", "gap_tf": "1h", "mode": "fail", "target_r": 2.0}` | -0.71 | -1.75 | -3.08 | -3.09 | 933 | 0.00 | 1.648 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "placebo_seed": 1, "target_r": 2.0}` | -0.27 | -1.70 | -3.16 | -3.16 | 1964 | 0.00 | 2.324 |
| H2 | f2_fvg | 5m | `{"gap_tf": "1h", "placebo_seed": 1, "target_r": 2.0}` | -2.27 | -2.87 | -3.70 | -3.70 | 1331 | 0.00 | 2.233 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "fail", "placebo_seed": 1, "target_r": 2.0}` | 0.17 | -2.43 | -5.04 | -5.04 | 3378 | 0.03 | 5.184 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "fail", "placebo_seed": 2, "target_r": 2.0}` | -0.64 | -3.03 | -5.30 | -5.30 | 3417 | 0.00 | 5.582 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "fail", "target_r": 2.0}` | -0.90 | -3.37 | -5.67 | -5.67 | 3426 | 0.00 | 5.768 |
| H2 | f2_fvg | 5m | `{"fail_stop": "atr", "gap_tf": "15m", "mode": "fail", "target_r": 2.0}` | -0.46 | -3.22 | -6.12 | -6.12 | 3554 | 0.00 | 6.317 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "placebo_seed": 1, "target_r": 2.0}` | 0.63 | -3.65 | -7.77 | -7.77 | 6395 | 0.07 | 11.002 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "placebo_seed": 2, "target_r": 2.0}` | 0.43 | -4.02 | -8.03 | -8.02 | 6380 | 0.05 | 11.454 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "placebo_seed": 4, "target_r": 2.0}` | 0.31 | -3.90 | -8.03 | -8.02 | 6312 | 0.04 | 11.298 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "placebo_seed": 2, "target_r": 2.0}` | -3.23 | -5.84 | -8.26 | -8.25 | 4662 | 0.00 | 10.138 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "placebo_seed": 3, "target_r": 2.0}` | -0.01 | -4.51 | -8.40 | -8.40 | 6427 | 0.00 | 11.926 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "placebo_seed": 4, "target_r": 2.0}` | -3.85 | -6.44 | -8.49 | -8.49 | 4575 | 0.00 | 9.929 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "placebo_seed": 5, "target_r": 2.0}` | -3.63 | -5.96 | -8.49 | -8.49 | 4602 | 0.00 | 10.319 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "placebo_seed": 1, "target_r": 2.0}` | -4.05 | -6.60 | -8.59 | -8.59 | 4551 | 0.00 | 9.951 |
| H2 | f2_fvg | 5m | `{"gap_tf": "15m", "placebo_seed": 3, "target_r": 2.0}` | -3.86 | -6.57 | -8.95 | -8.96 | 4707 | 0.00 | 10.434 |
| H2 | f2_fvg | 5m | `{"fail_stop": "atr", "gap_tf": "5m", "mode": "fail", "target_r": 2.0}` | -0.40 | -5.47 | -9.77 | -9.77 | 9861 | 0.00 | 17.901 |
| H2 | f2_fvg | 5m | `{"gap_tf": "5m", "mode": "fail", "target_r": 2.0}` | -1.26 | -7.29 | -12.64 | -12.63 | 10481 | 0.00 | 24.046 |
| H2 | f2_fvg | 5m | `{"gap_tf": "5m", "mode": "touch", "placebo_seed": 1, "target_r": 2.0}` | 1.50 | -7.00 | -14.49 | -14.50 | 14767 | 0.09 | 33.029 |
| H2 | f2_fvg | 5m | `{"gap_tf": "5m", "mode": "touch", "placebo_seed": 2, "target_r": 2.0}` | 0.64 | -7.73 | -14.73 | -14.72 | 14791 | 0.04 | 34.403 |
| H2 | f2_fvg | 5m | `{"gap_tf": "5m", "placebo_seed": 1, "target_r": 2.0}` | -6.48 | -13.51 | -19.32 | -19.32 | 12899 | 0.00 | 39.471 |
| H2 | f2_fvg | 5m | `{"gap_tf": "5m", "placebo_seed": 3, "target_r": 2.0}` | -6.52 | -14.37 | -19.94 | -19.94 | 13014 | 0.00 | 39.833 |
| H2 | f2_fvg | 5m | `{"gap_tf": "5m", "placebo_seed": 2, "target_r": 2.0}` | -7.62 | -15.52 | -21.00 | -21.00 | 13047 | 0.00 | 41.097 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "min_size_atr": 1.0, "mode": "touch", "target_r": 2.0}` | 0.52 | 0.12 | -0.27 | -0.27 | 606 | 0.66 | 0.203 |
| H3 | f2_fvg | 5m | `{"bias": "4h", "gap_tf": "1h", "mode": "touch", "target_r": 2.0}` | 1.27 | 0.31 | -0.57 | -0.58 | 1110 | 0.69 | 0.422 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "min_size_atr": 0.6, "mode": "touch", "target_r": 2.0}` | 0.84 | 0.18 | -0.67 | -0.68 | 1185 | 0.56 | 0.447 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "kz": "both", "mode": "touch", "target_r": 2.0}` | 1.06 | 0.24 | -0.69 | -0.69 | 840 | 0.60 | 0.376 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "min_size_atr": 0.6, "target_r": 2.0}` | 0.23 | -0.23 | -0.91 | -0.91 | 931 | 0.24 | 0.499 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "need_disp": true, "target_r": 2.0}` | 0.71 | -0.19 | -1.00 | -1.01 | 1101 | 0.42 | 0.589 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "kz": "both", "target_r": 2.0}` | 0.47 | -0.22 | -1.07 | -1.07 | 663 | 0.34 | 0.515 |
| H3 | f2_fvg | 5m | `{"bias": "1d", "gap_tf": "1h", "mode": "touch", "target_r": 2.0}` | 0.67 | -0.25 | -1.08 | -1.08 | 946 | 0.38 | 0.587 |
| H3 | f2_fvg | 5m | `{"bias": "dayopen_disc", "gap_tf": "1h", "mode": "touch", "target_r": 2.0}` | 0.46 | -0.53 | -1.28 | -1.27 | 630 | 0.26 | 0.555 |
| H3 | f2_fvg | 5m | `{"bias": "4h", "gap_tf": "1h", "target_r": 2.0}` | -0.63 | -1.08 | -1.27 | -1.28 | 922 | 0.00 | 0.686 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "sig_session": "both", "target_r": 2.0}` | 0.26 | -0.55 | -1.37 | -1.38 | 848 | 0.16 | 0.773 |
| H3 | f2_fvg | 5m | `{"bias": "1h", "gap_tf": "1h", "mode": "touch", "target_r": 2.0}` | 0.78 | -0.39 | -1.43 | -1.44 | 1516 | 0.35 | 0.947 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "need_disp": true, "target_r": 2.0}` | -0.47 | -0.89 | -1.45 | -1.46 | 886 | 0.00 | 0.727 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "min_size_atr": 1.0, "mode": "touch", "target_r": 2.0}` | 0.90 | -0.30 | -1.75 | -1.74 | 1982 | 0.35 | 1.491 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "struct": "1h", "target_r": 2.0}` | 0.60 | -0.67 | -1.83 | -1.85 | 1671 | 0.24 | 1.245 |
| H3 | f2_fvg | 5m | `{"bias": "dayopen_trend", "gap_tf": "1h", "mode": "touch", "target_r": 2.0}` | 0.37 | -0.79 | -1.98 | -2.00 | 1591 | 0.16 | 1.335 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "target_r": 2.0, "vol_lo": 0.5}` | 0.36 | -0.89 | -2.02 | -2.02 | 1543 | 0.15 | 1.300 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "mode": "touch", "struct": "15m", "target_r": 2.0}` | 0.50 | -0.79 | -2.04 | -2.05 | 1618 | 0.19 | 1.352 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "max_age": 6, "mode": "touch", "target_r": 2.0}` | 0.61 | -0.80 | -2.17 | -2.18 | 1838 | 0.22 | 1.537 |
| H3 | f2_fvg | 5m | `{"first_touch_only": false, "gap_tf": "1h", "mode": "touch", "target_r": 2.0}` | 0.70 | -0.82 | -2.20 | -2.21 | 2150 | 0.24 | 1.694 |
| H3 | f2_fvg | 5m | `{"bias": "1h", "gap_tf": "1h", "target_r": 2.0}` | -1.24 | -1.79 | -2.23 | -2.23 | 1246 | 0.00 | 1.288 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "max_age": 96, "mode": "touch", "target_r": 2.0}` | 0.53 | -1.04 | -2.45 | -2.46 | 2298 | 0.17 | 1.935 |
| H3 | f2_fvg | 5m | `{"gap_tf": "1h", "struct": "1h", "target_r": 2.0}` | -1.37 | -1.92 | -2.49 | -2.49 | 1367 | 0.00 | 1.506 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "min_size_atr": 0.6, "target_r": 2.0}` | -0.56 | -2.57 | -3.93 | -3.93 | 3255 | 0.00 | 3.781 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "min_size_atr": 0.6, "mode": "touch", "target_r": 2.0}` | 1.06 | -1.40 | -4.15 | -4.15 | 4129 | 0.20 | 4.675 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "kz": "both", "mode": "touch", "target_r": 2.0}` | 0.89 | -1.60 | -4.24 | -4.24 | 3079 | 0.17 | 4.171 |
| H3 | f2_fvg | 5m | `{"bias": "1d", "gap_tf": "15m", "mode": "touch", "target_r": 2.0}` | 0.93 | -1.91 | -4.77 | -4.77 | 3275 | 0.16 | 4.890 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "need_disp": true, "target_r": 2.0}` | 0.68 | -2.03 | -4.77 | -4.77 | 3538 | 0.12 | 4.960 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "sig_session": "both", "target_r": 2.0}` | 0.59 | -1.97 | -4.78 | -4.78 | 3205 | 0.11 | 4.976 |
| H3 | f2_fvg | 5m | `{"bias": "4h", "gap_tf": "15m", "mode": "touch", "target_r": 2.0}` | 1.17 | -1.73 | -4.82 | -4.83 | 3463 | 0.19 | 5.188 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "kz": "both", "target_r": 2.0}` | -0.90 | -3.19 | -4.92 | -4.92 | 2701 | 0.00 | 4.543 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "need_disp": true, "target_r": 2.0}` | -1.66 | -3.99 | -5.26 | -5.26 | 3007 | 0.00 | 5.054 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "target_r": 2.0, "vol_lo": 0.5}` | 1.03 | -2.13 | -5.39 | -5.38 | 5033 | 0.16 | 6.838 |
| H3 | f2_fvg | 5m | `{"bias": "1h", "gap_tf": "15m", "mode": "touch", "target_r": 2.0}` | 0.66 | -2.21 | -5.38 | -5.39 | 3691 | 0.11 | 5.834 |
| H3 | f2_fvg | 5m | `{"bias": "dayopen_disc", "gap_tf": "15m", "mode": "touch", "target_r": 2.0}` | 0.36 | -2.48 | -5.39 | -5.39 | 2815 | 0.06 | 5.083 |
| H3 | f2_fvg | 5m | `{"bias": "4h", "gap_tf": "15m", "target_r": 2.0}` | -2.70 | -4.68 | -5.68 | -5.69 | 3014 | 0.00 | 5.584 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "struct": "1h", "target_r": 2.0}` | 0.45 | -2.68 | -6.02 | -6.02 | 4476 | 0.07 | 7.222 |
| H3 | f2_fvg | 5m | `{"bias": "dayopen_trend", "gap_tf": "15m", "mode": "touch", "target_r": 2.0}` | 0.71 | -2.71 | -6.36 | -6.36 | 4945 | 0.10 | 7.781 |
| H3 | f2_fvg | 5m | `{"bias": "1h", "gap_tf": "15m", "target_r": 2.0}` | -3.58 | -5.37 | -6.36 | -6.36 | 3242 | 0.00 | 6.311 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "mode": "touch", "struct": "15m", "target_r": 2.0}` | 0.88 | -2.79 | -6.70 | -6.69 | 5631 | 0.11 | 8.908 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "struct": "1h", "target_r": 2.0}` | -4.03 | -6.03 | -7.00 | -7.00 | 3914 | 0.00 | 7.701 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "max_age": 96, "mode": "touch", "target_r": 2.0}` | 0.96 | -3.35 | -7.61 | -7.61 | 7564 | 0.11 | 11.989 |
| H3 | f2_fvg | 5m | `{"gap_tf": "15m", "max_age": 6, "mode": "touch", "target_r": 2.0}` | 0.42 | -3.57 | -7.69 | -7.70 | 6318 | 0.05 | 10.678 |
| H3 | f2_fvg | 5m | `{"first_touch_only": false, "gap_tf": "15m", "mode": "touch", "target_r": 2.0}` | 0.61 | -3.61 | -7.86 | -7.86 | 7211 | 0.07 | 12.012 |
| H4 | f2_ob | 1h | `{"max_age": 48, "mode": "fail", "target_r": 2.0, "trend_align": false}` | -0.01 | -0.26 | -0.40 | -0.41 | 106 | 0.00 | 0.070 |
| H4 | f2_ob | 1h | `{"entry": "edge", "max_age": 48, "mode": "retest", "target_r": 2.0, "trend_align": true, "vol_lo": 0.5}` | -0.01 | -0.25 | -0.60 | -0.60 | 244 | 0.00 | 0.160 |
| H4 | f2_ob | 1h | `{"max_age": 48, "mode": "confirm", "target_r": 2.0, "trend_align": true, "vol_lo": 0.5}` | -0.12 | -0.39 | -0.61 | -0.61 | 186 | 0.00 | 0.139 |
| H4 | f2_ob | 15m | `{"max_age": 96, "mode": "fail", "target_r": 2.0, "trend_align": false}` | 0.29 | -0.23 | -0.70 | -0.70 | 372 | 0.29 | 0.294 |
| H4 | f2_ob | 1h | `{"bias": "4h", "max_age": 48, "mode": "confirm", "target_r": 2.0, "trend_align": true}` | -0.38 | -0.62 | -0.92 | -0.92 | 188 | 0.00 | 0.189 |
| H4 | f2_ob | 1h | `{"max_age": 48, "mode": "confirm", "sig_session": "both", "target_r": 2.0, "trend_align": true}` | -0.49 | -0.72 | -0.94 | -0.94 | 168 | 0.00 | 0.172 |
| H4 | f2_ob | 1h | `{"bias": "4h", "entry": "edge", "max_age": 48, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -0.62 | -0.72 | -0.95 | -0.96 | 353 | 0.00 | 0.357 |
| H4 | f2_ob | 1h | `{"max_age": 48, "min_size_atr": 0.5, "mode": "confirm", "target_r": 2.0, "trend_align": true}` | -0.32 | -0.69 | -0.98 | -0.98 | 340 | 0.00 | 0.251 |
| H4 | f2_ob | 1h | `{"disp_k": 2.5, "max_age": 48, "mode": "confirm", "target_r": 2.0, "trend_align": true}` | -0.76 | -0.95 | -1.13 | -1.13 | 137 | 0.00 | 0.182 |
| H4 | f2_ob | 1h | `{"max_age": 48, "mode": "confirm", "target_r": 2.0, "trend_align": true}` | -0.44 | -0.83 | -1.15 | -1.15 | 390 | 0.00 | 0.322 |
| H4 | f2_ob | 1h | `{"max_age": 48, "mode": "confirm", "struct": "1h", "target_r": 2.0, "trend_align": true}` | -0.44 | -0.83 | -1.15 | -1.15 | 390 | 0.00 | 0.322 |
| H4 | f2_ob | 1h | `{"max_age": 48, "mode": "confirm", "target_r": 2.0, "trend_align": false}` | -0.35 | -0.77 | -1.17 | -1.18 | 497 | 0.00 | 0.374 |
| H4 | f2_ob | 1h | `{"disp_k": 2.5, "entry": "edge", "max_age": 48, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -0.61 | -0.92 | -1.25 | -1.25 | 246 | 0.00 | 0.353 |
| H4 | f2_ob | 1h | `{"left": 8, "max_age": 48, "mode": "confirm", "right": 8, "target_r": 2.0, "trend_align": true}` | -0.77 | -1.01 | -1.25 | -1.26 | 224 | 0.00 | 0.269 |
| H4 | f2_ob | 1h | `{"entry": "edge", "max_age": 48, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -0.60 | -0.90 | -1.32 | -1.31 | 681 | 0.00 | 0.611 |
| H4 | f2_ob | 1h | `{"entry": "edge", "max_age": 48, "mode": "retest", "struct": "1h", "target_r": 2.0, "trend_align": true}` | -0.60 | -0.90 | -1.32 | -1.31 | 681 | 0.00 | 0.611 |
| H4 | f2_ob | 1h | `{"entry": "edge", "max_age": 48, "mode": "retest", "sig_session": "both", "target_r": 2.0, "trend_align": true}` | -0.80 | -0.98 | -1.31 | -1.32 | 247 | 0.00 | 0.360 |
| H4 | f2_ob | 1h | `{"entry": "edge", "max_age": 48, "mode": "retest", "target_r": 2.0, "trend_align": false}` | -0.53 | -0.81 | -1.32 | -1.32 | 659 | 0.00 | 0.611 |
| H4 | f2_ob | 1h | `{"entry": "edge", "max_age": 48, "min_size_atr": 0.5, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -0.69 | -0.97 | -1.34 | -1.33 | 620 | 0.00 | 0.591 |
| H4 | f2_ob | 15m | `{"disp_k": 2.5, "max_age": 96, "mode": "confirm", "target_r": 2.0, "trend_align": true}` | -0.38 | -0.93 | -1.41 | -1.41 | 357 | 0.00 | 0.470 |
| H4 | f2_ob | 1h | `{"left": 5, "max_age": 48, "mode": "retest", "right": 5, "target_r": 2.0, "trend_align": true}` | -0.79 | -0.99 | -1.44 | -1.44 | 523 | 0.00 | 0.582 |
| H4 | f2_ob | 1h | `{"left": 5, "max_age": 48, "mode": "confirm", "right": 5, "target_r": 2.0, "trend_align": true}` | -0.87 | -1.18 | -1.49 | -1.49 | 312 | 0.00 | 0.344 |
| H4 | f2_ob | 1h | `{"left": 8, "max_age": 48, "mode": "retest", "right": 8, "target_r": 2.0, "trend_align": true}` | -0.82 | -1.13 | -1.61 | -1.61 | 381 | 0.00 | 0.565 |
| H4 | f2_ob | 15m | `{"max_age": 96, "mode": "confirm", "target_r": 2.0, "trend_align": true, "vol_lo": 0.5}` | -0.62 | -1.24 | -1.89 | -1.89 | 753 | 0.00 | 0.849 |
| H4 | f2_ob | 15m | `{"max_age": 96, "mode": "confirm", "sig_session": "both", "target_r": 2.0, "trend_align": true}` | -0.60 | -1.26 | -2.03 | -2.04 | 752 | 0.00 | 0.936 |
| H4 | f2_ob | 15m | `{"max_age": 96, "mode": "confirm", "struct": "1h", "target_r": 2.0, "trend_align": true}` | -0.56 | -1.28 | -2.05 | -2.05 | 740 | 0.00 | 0.928 |
| H4 | f2_ob | 15m | `{"left": 8, "max_age": 96, "mode": "confirm", "right": 8, "target_r": 2.0, "trend_align": true}` | -0.51 | -1.25 | -2.08 | -2.08 | 883 | 0.00 | 1.071 |
| H4 | f2_ob | 15m | `{"left": 5, "max_age": 96, "mode": "confirm", "right": 5, "target_r": 2.0, "trend_align": true}` | -0.64 | -1.43 | -2.19 | -2.19 | 1047 | 0.00 | 1.203 |
| H4 | f2_ob | 15m | `{"max_age": 96, "mode": "confirm", "target_r": 2.0, "trend_align": false}` | -0.18 | -1.23 | -2.32 | -2.32 | 1696 | 0.00 | 1.659 |
| H4 | f2_ob | 5m | `{"max_age": 144, "mode": "fail", "target_r": 2.0, "trend_align": false}` | 0.43 | -0.92 | -2.31 | -2.32 | 979 | 0.16 | 1.328 |
| H4 | f2_ob | 15m | `{"max_age": 96, "min_size_atr": 0.5, "mode": "confirm", "target_r": 2.0, "trend_align": true}` | -0.67 | -1.44 | -2.31 | -2.32 | 1052 | 0.00 | 1.248 |
| H4 | f2_ob | 15m | `{"bias": "4h", "max_age": 96, "mode": "confirm", "target_r": 2.0, "trend_align": true}` | -1.14 | -1.82 | -2.45 | -2.46 | 565 | 0.00 | 0.950 |
| H4 | f2_ob | 1h | `{"entry": "mid", "max_age": 48, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -1.64 | -1.99 | -2.46 | -2.46 | 309 | 0.00 | 0.770 |
| H4 | f2_ob | 15m | `{"max_age": 96, "mode": "confirm", "target_r": 2.0, "trend_align": true}` | -0.68 | -1.55 | -2.53 | -2.53 | 1209 | 0.00 | 1.478 |
| H4 | f2_ob | 15m | `{"disp_k": 2.5, "entry": "edge", "max_age": 96, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -1.41 | -1.83 | -2.94 | -2.94 | 654 | 0.00 | 1.276 |
| H4 | f2_ob | 15m | `{"entry": "edge", "max_age": 96, "mode": "retest", "sig_session": "both", "target_r": 2.0, "trend_align": true}` | -2.50 | -3.03 | -3.60 | -3.60 | 1170 | 0.00 | 2.121 |
| H4 | f2_ob | 15m | `{"bias": "4h", "entry": "edge", "max_age": 96, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -2.87 | -3.35 | -3.89 | -3.90 | 1015 | 0.00 | 2.040 |
| H4 | f2_ob | 15m | `{"entry": "edge", "max_age": 96, "mode": "retest", "target_r": 2.0, "trend_align": true, "vol_lo": 0.5}` | -2.83 | -3.33 | -3.90 | -3.91 | 1245 | 0.00 | 2.286 |
| H4 | f2_ob | 15m | `{"left": 8, "max_age": 96, "mode": "retest", "right": 8, "target_r": 2.0, "trend_align": true}` | -2.66 | -3.17 | -3.92 | -3.92 | 1433 | 0.00 | 2.510 |
| H4 | f2_ob | 15m | `{"left": 5, "max_age": 96, "mode": "retest", "right": 5, "target_r": 2.0, "trend_align": true}` | -2.93 | -3.55 | -4.36 | -4.36 | 1759 | 0.00 | 3.112 |
| H4 | f2_ob | 15m | `{"entry": "edge", "max_age": 96, "mode": "retest", "struct": "1h", "target_r": 2.0, "trend_align": true}` | -3.35 | -3.81 | -4.59 | -4.59 | 1357 | 0.00 | 2.794 |
| H4 | f2_ob | 15m | `{"entry": "edge", "max_age": 96, "min_size_atr": 0.5, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -2.88 | -3.66 | -4.64 | -4.65 | 1902 | 0.00 | 3.414 |
| H4 | f2_ob | 15m | `{"entry": "edge", "max_age": 96, "mode": "retest", "target_r": 2.0, "trend_align": false}` | -3.60 | -4.20 | -4.91 | -4.91 | 2007 | 0.00 | 3.672 |
| H4 | f2_ob | 15m | `{"entry": "edge", "max_age": 96, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -3.46 | -4.21 | -5.25 | -5.25 | 2119 | 0.00 | 4.027 |
| H4 | f2_ob | 5m | `{"max_age": 144, "mode": "confirm", "target_r": 2.0, "trend_align": true}` | -0.34 | -2.92 | -5.63 | -5.63 | 2979 | 0.00 | 5.417 |
| H4 | f2_ob | 5m | `{"max_age": 144, "mode": "confirm", "target_r": 2.0, "trend_align": false}` | 0.18 | -2.90 | -6.04 | -6.04 | 4197 | 0.03 | 7.082 |
| H4 | f2_ob | 15m | `{"entry": "mid", "max_age": 96, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -3.29 | -3.70 | -6.68 | -6.69 | 962 | 0.00 | 3.490 |
| H4 | f2_ob | 5m | `{"entry": "edge", "max_age": 144, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -6.58 | -7.72 | -9.71 | -9.71 | 4655 | 0.00 | 11.837 |
| H4 | f2_ob | 5m | `{"entry": "edge", "max_age": 144, "mode": "retest", "target_r": 2.0, "trend_align": false}` | -7.61 | -8.06 | -9.79 | -9.79 | 4366 | 0.00 | 11.307 |
| H4 | f2_ob | 5m | `{"entry": "mid", "max_age": 144, "mode": "retest", "target_r": 2.0, "trend_align": true}` | -6.13 | -6.65 | -10.72 | -10.73 | 1993 | 0.00 | 7.686 |
| H5 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "right": 5, "target_r": 2.0}` | 1.17 | 0.86 | 0.49 | 0.49 | 597 | 1.72 | 0.088 |
| H5 | f2_bos | 1d | `{"flat_hour": null, "kind": "bos", "left": 5, "max_hold_bars": 10, "right": 5, "stop_mode": "swing", "target_r": 3.0}` | 0.26 | 0.24 | 0.21 | 0.23 | 15 | 4.91 | 0.007 |
| H5 | f2_bos | 1d | `{"flat_hour": null, "kind": "bos", "left": 3, "max_hold_bars": 10, "right": 3, "stop_mode": "swing", "target_r": 3.0}` | 0.32 | 0.28 | 0.25 | 0.22 | 27 | 4.26 | 0.018 |
| H5 | f2_bos | 4h | `{"flat_hour": null, "kind": "bos", "left": 2, "max_hold_bars": 12, "right": 2, "stop_mode": "swing", "target_r": 2.0}` | 0.49 | 0.35 | 0.21 | 0.17 | 369 | 1.72 | 0.096 |
| H5 | f2_bos | 1d | `{"flat_hour": null, "kind": "bos", "left": 2, "max_hold_bars": 10, "right": 2, "stop_mode": "swing", "target_r": 3.0}` | 0.31 | 0.27 | 0.16 | 0.12 | 39 | 2.07 | 0.021 |
| H5 | f2_bos | 15m | `{"kind": "bos", "left": 5, "right": 5, "stop_mode": "swing", "target_r": 2.0}` | 1.14 | 0.67 | 0.09 | 0.08 | 1218 | 1.08 | 0.270 |
| H5 | f2_bos | 4h | `{"flat_hour": null, "kind": "bos", "left": 3, "max_hold_bars": 12, "right": 3, "stop_mode": "swing", "target_r": 2.0}` | 0.30 | 0.17 | 0.05 | 0.03 | 258 | 1.20 | 0.079 |
| H5 | f2_bos | 4h | `{"flat_hour": null, "kind": "choch", "left": 3, "max_hold_bars": 12, "right": 3, "stop_mode": "swing", "target_r": 2.0}` | 0.22 | 0.08 | -0.05 | -0.04 | 301 | 0.82 | 0.102 |
| H5 | f2_bos | 4h | `{"flat_hour": null, "kind": "choch", "left": 2, "max_hold_bars": 12, "right": 2, "stop_mode": "swing", "target_r": 2.0}` | 0.21 | 0.07 | -0.08 | -0.06 | 388 | 0.73 | 0.111 |
| H5 | f2_bos | 1h | `{"kind": "bos", "left": 10, "right": 10, "stop_mode": "atr", "target_r": 2.0}` | 0.58 | 0.30 | -0.08 | -0.08 | 508 | 0.88 | 0.121 |
| H5 | f2_bos | 15m | `{"kind": "bos", "left": 10, "right": 10, "stop_mode": "swing", "target_r": 2.0}` | 0.29 | 0.06 | -0.11 | -0.11 | 294 | 0.72 | 0.113 |
| H5 | f2_bos | 1h | `{"kind": "bos", "left": 3, "right": 3, "stop_mode": "atr", "target_r": 2.0}` | 0.66 | 0.22 | -0.24 | -0.25 | 1063 | 0.74 | 0.280 |
| H5 | f2_bos | 1h | `{"bias": "4h", "kind": "choch", "left": 5, "right": 5, "target_r": 2.0}` | 0.01 | -0.14 | -0.28 | -0.28 | 150 | 0.03 | 0.107 |
| H5 | f2_bos | 1h | `{"kind": "bos", "left": 5, "right": 5, "stop_mode": "atr", "target_r": 2.0}` | 0.49 | 0.14 | -0.28 | -0.29 | 779 | 0.64 | 0.207 |
| H5 | f2_bos | 1h | `{"kind": "choch", "left": 10, "right": 10, "stop_mode": "atr", "target_r": 2.0}` | 0.31 | -0.05 | -0.32 | -0.32 | 427 | 0.50 | 0.130 |
| H5 | f2_bos | 1h | `{"kind": "choch", "left": 10, "right": 10, "stop_mode": "swing", "target_r": 2.0}` | -0.04 | -0.15 | -0.47 | -0.46 | 83 | 0.00 | 0.052 |
| H5 | f2_bos | 1h | `{"bias": "4h", "kind": "bos", "left": 5, "right": 5, "target_r": 2.0}` | -0.13 | -0.31 | -0.55 | -0.56 | 236 | 0.00 | 0.095 |
| H5 | f2_bos | 1h | `{"kind": "choch", "left": 5, "right": 5, "stop_mode": "swing", "target_r": 2.0}` | -0.07 | -0.33 | -0.58 | -0.58 | 500 | 0.00 | 0.197 |
| H5 | f2_bos | 1h | `{"kind": "bos", "left": 3, "right": 3, "stop_mode": "swing", "target_r": 2.0}` | 0.00 | -0.28 | -0.59 | -0.59 | 739 | 0.00 | 0.292 |
| H5 | f2_bos | 1h | `{"kind": "bos", "left": 10, "right": 10, "stop_mode": "swing", "target_r": 2.0}` | -0.47 | -0.55 | -0.62 | -0.62 | 56 | 0.00 | 0.064 |
| H5 | f2_bos | 1h | `{"kind": "bos", "left": 5, "right": 5, "stop_mode": "swing", "target_r": 2.0}` | -0.17 | -0.38 | -0.64 | -0.65 | 351 | 0.00 | 0.152 |
| H5 | f2_bos | 15m | `{"bias": "4h", "kind": "choch", "left": 5, "right": 5, "target_r": 2.0}` | 0.26 | -0.20 | -0.65 | -0.65 | 796 | 0.28 | 0.380 |
| H5 | f2_bos | 15m | `{"kind": "choch", "left": 10, "right": 10, "stop_mode": "swing", "target_r": 2.0}` | -0.10 | -0.45 | -0.77 | -0.76 | 639 | 0.00 | 0.338 |
| H5 | f2_bos | 1h | `{"kind": "choch", "left": 3, "right": 3, "stop_mode": "swing", "target_r": 2.0}` | -0.03 | -0.39 | -0.78 | -0.77 | 992 | 0.00 | 0.346 |
| H5 | f2_bos | 5m | `{"kind": "bos", "left": 10, "right": 10, "stop_mode": "swing", "target_r": 2.0}` | 0.22 | -0.34 | -0.83 | -0.83 | 804 | 0.21 | 0.556 |
| H5 | f2_bos | 5m | `{"kind": "choch", "left": 10, "right": 10, "stop_mode": "swing", "target_r": 2.0}` | 0.98 | 0.12 | -0.89 | -0.88 | 1445 | 0.52 | 0.697 |
| H5 | f2_bos | 1h | `{"entry": "retest", "entry_ttl": 12, "kind": "choch", "left": 3, "right": 3, "target_r": 2.0}` | -0.20 | -0.51 | -0.92 | -0.92 | 797 | 0.00 | 0.368 |
| H5 | f2_bos | 1h | `{"kind": "choch", "left": 5, "right": 5, "stop_mode": "atr", "target_r": 2.0}` | 0.10 | -0.38 | -0.92 | -0.93 | 811 | 0.10 | 0.459 |
| H5 | f2_bos | 1h | `{"entry": "retest", "entry_ttl": 12, "kind": "bos", "left": 3, "right": 3, "target_r": 2.0}` | -0.66 | -0.91 | -1.13 | -1.12 | 590 | 0.00 | 0.394 |
| H5 | f2_bos | 15m | `{"kind": "choch", "left": 5, "right": 5, "stop_mode": "swing", "target_r": 2.0}` | -0.06 | -0.72 | -1.39 | -1.39 | 1639 | 0.00 | 0.961 |
| H5 | f2_bos | 15m | `{"kind": "choch", "left": 3, "right": 3, "stop_mode": "swing", "target_r": 2.0}` | 0.34 | -0.64 | -1.56 | -1.56 | 2755 | 0.18 | 1.334 |
| H5 | f2_bos | 15m | `{"kind": "bos", "left": 3, "right": 3, "stop_mode": "swing", "target_r": 2.0}` | 0.17 | -0.70 | -1.57 | -1.57 | 2361 | 0.10 | 1.220 |
| H5 | f2_bos | 1h | `{"kind": "choch", "left": 3, "right": 3, "stop_mode": "atr", "target_r": 2.0}` | -0.66 | -1.23 | -1.82 | -1.83 | 1247 | 0.00 | 1.037 |
| H5 | f2_bos | 15m | `{"entry": "retest", "entry_ttl": 12, "kind": "choch", "left": 3, "right": 3, "target_r": 2.0}` | 0.04 | -0.97 | -1.88 | -1.89 | 2441 | 0.02 | 1.560 |
| H5 | f2_bos | 15m | `{"kind": "bos", "left": 10, "right": 10, "stop_mode": "atr", "target_r": 2.0}` | 0.14 | -0.82 | -2.05 | -2.06 | 1564 | 0.06 | 1.456 |
| H5 | f2_bos | 15m | `{"entry": "retest", "entry_ttl": 12, "kind": "bos", "left": 3, "right": 3, "target_r": 2.0}` | -0.16 | -1.06 | -2.20 | -2.21 | 2068 | 0.00 | 1.607 |
| H5 | f2_bos | 15m | `{"kind": "bos", "left": 5, "right": 5, "stop_mode": "atr", "target_r": 2.0}` | 0.29 | -1.12 | -2.56 | -2.57 | 2691 | 0.10 | 2.312 |
| H5 | f2_bos | 5m | `{"kind": "bos", "left": 5, "right": 5, "stop_mode": "swing", "target_r": 2.0}` | 0.36 | -1.13 | -2.64 | -2.65 | 3295 | 0.12 | 2.499 |
| H5 | f2_bos | 15m | `{"kind": "choch", "left": 10, "right": 10, "stop_mode": "atr", "target_r": 2.0}` | -0.18 | -1.43 | -2.73 | -2.73 | 1779 | 0.00 | 1.951 |
| H5 | f2_bos | 5m | `{"kind": "choch", "left": 5, "right": 5, "stop_mode": "swing", "target_r": 2.0}` | 0.21 | -1.39 | -3.15 | -3.15 | 4010 | 0.06 | 3.254 |
| H5 | f2_bos | 15m | `{"kind": "choch", "left": 5, "right": 5, "stop_mode": "atr", "target_r": 2.0}` | -0.06 | -1.53 | -3.25 | -3.25 | 2888 | 0.00 | 2.994 |
| H5 | f2_bos | 15m | `{"kind": "bos", "left": 3, "right": 3, "stop_mode": "atr", "target_r": 2.0}` | 0.03 | -1.73 | -3.53 | -3.54 | 3717 | 0.01 | 3.711 |
| H5 | f2_bos | 15m | `{"kind": "choch", "left": 3, "right": 3, "stop_mode": "atr", "target_r": 2.0}` | 0.06 | -1.86 | -3.71 | -3.71 | 4064 | 0.01 | 4.028 |
| H5 | f2_bos | 5m | `{"kind": "choch", "left": 3, "right": 3, "stop_mode": "swing", "target_r": 2.0}` | 0.46 | -1.69 | -3.85 | -3.86 | 6263 | 0.11 | 5.241 |
| H5 | f2_bos | 5m | `{"kind": "bos", "left": 3, "right": 3, "stop_mode": "swing", "target_r": 2.0}` | -0.14 | -2.19 | -4.30 | -4.31 | 5684 | 0.00 | 5.372 |
| H5 | f2_bos | 5m | `{"kind": "choch", "left": 10, "right": 10, "stop_mode": "atr", "target_r": 2.0}` | 0.27 | -3.06 | -6.18 | -6.19 | 4756 | 0.04 | 7.754 |
| H5 | f2_bos | 5m | `{"kind": "bos", "left": 10, "right": 10, "stop_mode": "atr", "target_r": 2.0}` | 0.08 | -3.10 | -6.46 | -6.47 | 4459 | 0.01 | 7.696 |
| H5 | f2_bos | 5m | `{"kind": "bos", "left": 5, "right": 5, "stop_mode": "atr", "target_r": 2.0}` | -0.26 | -4.51 | -8.61 | -8.62 | 7491 | 0.00 | 13.309 |
| H5 | f2_bos | 5m | `{"kind": "choch", "left": 5, "right": 5, "stop_mode": "atr", "target_r": 2.0}` | -0.54 | -4.91 | -8.94 | -8.94 | 8178 | 0.00 | 14.937 |
| H5 | f2_bos | 5m | `{"kind": "bos", "left": 3, "right": 3, "stop_mode": "atr", "target_r": 2.0}` | -0.70 | -5.62 | -10.30 | -10.30 | 10309 | 0.00 | 18.996 |
| H5 | f2_bos | 5m | `{"kind": "choch", "left": 3, "right": 3, "stop_mode": "atr", "target_r": 2.0}` | -0.59 | -5.65 | -10.33 | -10.32 | 11311 | 0.00 | 20.341 |
| H6 | f2_disp | 1h | `{"disp_k": 2.5, "flat_hour": null, "max_hold_bars": 24, "mode": "follow", "stop_atr": 2.0}` | 0.49 | 0.20 | -0.10 | -0.12 | 875 | 0.83 | 0.302 |
| H6 | f2_disp | 1h | `{"disp_k": 2.0, "flat_hour": null, "max_hold_bars": 24, "mode": "follow", "stop_atr": 2.0}` | 0.50 | 0.16 | -0.16 | -0.18 | 1267 | 0.76 | 0.287 |
| H6 | f2_disp | 1h | `{"disp_k": 2.5, "max_hold_bars": 4, "mode": "follow"}` | 0.65 | 0.18 | -0.27 | -0.28 | 981 | 0.71 | 0.224 |
| H6 | f2_disp | 1h | `{"disp_k": 2.5, "flat_hour": null, "max_hold_bars": 8, "mode": "follow", "stop_atr": 2.0}` | 0.34 | -0.08 | -0.49 | -0.51 | 1012 | 0.41 | 0.313 |
| H6 | f2_disp | 1h | `{"disp_k": 2.5, "max_hold_bars": 1, "mode": "follow"}` | 0.77 | 0.02 | -0.72 | -0.73 | 1028 | 0.51 | 0.182 |
| H6 | f2_disp | 1h | `{"disp_k": 2.0, "flat_hour": null, "max_hold_bars": 8, "mode": "follow", "stop_atr": 2.0}` | 0.24 | -0.27 | -0.77 | -0.78 | 1607 | 0.24 | 0.541 |
| H6 | f2_disp | 15m | `{"disp_k": 2.5, "max_hold_bars": 16, "mode": "follow"}` | 0.77 | -0.07 | -1.02 | -1.03 | 2171 | 0.44 | 1.083 |
| H6 | f2_disp | 1h | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "follow"}` | 0.46 | -0.40 | -1.22 | -1.23 | 2654 | 0.27 | 0.765 |
| H6 | f2_disp | 1h | `{"disp_k": 2.5, "max_hold_bars": 4, "mode": "fade"}` | -0.55 | -0.98 | -1.43 | -1.42 | 1016 | 0.00 | 0.534 |
| H6 | f2_disp | 15m | `{"disp_k": 2.5, "max_hold_bars": 16, "mode": "fade"}` | 0.25 | -0.65 | -1.59 | -1.57 | 2278 | 0.14 | 1.361 |
| H6 | f2_disp | 1h | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "fade"}` | -0.07 | -0.86 | -1.66 | -1.65 | 2705 | 0.00 | 1.029 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "follow", "sig_session": "nyam"}` | 0.20 | -0.80 | -1.84 | -1.84 | 2114 | 0.10 | 1.043 |
| H6 | f2_disp | 15m | `{"disp_k": 2.5, "max_hold_bars": 4, "mode": "follow"}` | 0.92 | -0.38 | -1.86 | -1.86 | 2259 | 0.35 | 1.217 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "follow", "vol_lo": 0.67}` | 0.57 | -0.75 | -1.97 | -1.97 | 3204 | 0.22 | 1.307 |
| H6 | f2_disp | 1h | `{"disp_k": 2.5, "max_hold_bars": 1, "mode": "fade"}` | -0.78 | -1.48 | -2.16 | -2.15 | 1045 | 0.00 | 0.550 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "follow", "sig_session": "nyam"}` | 0.38 | -1.02 | -2.42 | -2.42 | 3073 | 0.13 | 2.202 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "fade", "sig_session": "nyam"}` | -0.32 | -1.36 | -2.45 | -2.45 | 2213 | 0.00 | 1.351 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 16, "mode": "fade"}` | 0.81 | -0.87 | -2.56 | -2.55 | 6310 | 0.24 | 3.799 |
| H6 | f2_disp | 1h | `{"disp_k": 1.5, "max_hold_bars": 1, "mode": "follow"}` | 0.36 | -1.17 | -2.72 | -2.72 | 3221 | 0.12 | 1.045 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "fade", "vol_lo": 0.67}` | 0.01 | -1.32 | -2.75 | -2.75 | 3323 | 0.01 | 1.698 |
| H6 | f2_disp | 15m | `{"disp_k": 2.5, "max_hold_bars": 4, "mode": "fade"}` | -0.27 | -1.64 | -3.05 | -3.05 | 2372 | 0.00 | 1.869 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 16, "mode": "follow"}` | 0.34 | -1.33 | -3.06 | -3.06 | 6211 | 0.10 | 4.612 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 16, "mode": "follow", "stop_mode": "bar"}` | 0.24 | -1.46 | -3.23 | -3.23 | 6271 | 0.07 | 5.090 |
| H6 | f2_disp | 1h | `{"disp_k": 1.5, "max_hold_bars": 1, "mode": "fade"}` | -0.23 | -1.78 | -3.28 | -3.28 | 3266 | 0.00 | 1.275 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "fade", "sig_session": "nyam"}` | -0.47 | -1.90 | -3.37 | -3.37 | 3208 | 0.00 | 2.735 |
| H6 | f2_disp | 5m | `{"disp_k": 2.5, "max_hold_bars": 48, "mode": "follow"}` | 0.28 | -1.57 | -3.47 | -3.48 | 4549 | 0.08 | 5.998 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "follow", "sig_session": "ldn"}` | 0.20 | -1.63 | -3.50 | -3.50 | 2348 | 0.05 | 1.969 |
| H6 | f2_disp | 5m | `{"disp_k": 2.5, "max_hold_bars": 48, "mode": "fade"}` | 0.27 | -1.69 | -3.58 | -3.57 | 4666 | 0.07 | 5.875 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "fade", "sig_session": "ldn"}` | -0.17 | -2.07 | -3.95 | -3.94 | 2388 | 0.00 | 2.191 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "follow", "vol_hi": 0.33}` | 0.04 | -2.06 | -4.11 | -4.11 | 2452 | 0.01 | 2.580 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "follow", "sig_session": "ldn"}` | 0.64 | -2.01 | -4.48 | -4.48 | 3802 | 0.13 | 4.436 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "fade", "vol_hi": 0.33}` | -0.20 | -2.48 | -4.65 | -4.65 | 2463 | 0.00 | 2.780 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "fade", "vol_lo": 0.67}` | 0.73 | -2.14 | -4.86 | -4.86 | 8354 | 0.13 | 6.628 |
| H6 | f2_disp | 5m | `{"disp_k": 2.5, "max_hold_bars": 12, "mode": "follow"}` | 0.55 | -2.04 | -4.90 | -4.90 | 4916 | 0.11 | 6.112 |
| H6 | f2_disp | 5m | `{"disp_k": 2.5, "max_hold_bars": 12, "mode": "fade"}` | 0.43 | -2.54 | -5.54 | -5.54 | 5125 | 0.08 | 6.475 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "follow"}` | 0.28 | -2.69 | -5.58 | -5.58 | 7971 | 0.05 | 5.830 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "follow", "vol_lo": 0.67}` | -0.46 | -3.06 | -5.60 | -5.60 | 8046 | 0.00 | 7.735 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 4, "mode": "fade"}` | 0.23 | -2.78 | -5.65 | -5.64 | 8196 | 0.04 | 5.961 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 48, "mode": "follow"}` | 0.82 | -2.43 | -5.73 | -5.73 | 12901 | 0.12 | 17.155 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "fade", "sig_session": "ldn"}` | 0.23 | -2.88 | -5.76 | -5.76 | 3995 | 0.04 | 5.476 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 48, "mode": "fade"}` | 0.38 | -2.85 | -6.07 | -6.05 | 13032 | 0.06 | 17.952 |
| H6 | f2_disp | 15m | `{"disp_k": 1.5, "max_hold_bars": 16, "mode": "fade", "stop_mode": "bar"}` | 1.75 | -2.50 | -7.26 | -7.26 | 10185 | 0.20 | 29.802 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "follow", "vol_hi": 0.33}` | 0.55 | -3.90 | -8.23 | -8.23 | 5802 | 0.06 | 11.565 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "fade", "vol_hi": 0.33}` | 0.39 | -4.10 | -8.50 | -8.49 | 5926 | 0.04 | 11.737 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "fade"}` | 0.84 | -5.27 | -10.88 | -10.87 | 19548 | 0.07 | 25.520 |
| H6 | f2_disp | 5m | `{"disp_k": 1.5, "max_hold_bars": 12, "mode": "follow"}` | 0.10 | -5.65 | -11.16 | -11.16 | 18837 | 0.01 | 26.496 |
| H7 | f2_full | 5m | `{"sweep_ref": "pdhl"}` | 0.07 | -0.51 | -0.63 | -0.62 | 177 | 0.11 | 0.157 |
| H7 | f2_full | 5m | `{"bias": "4h", "gap_tf": "15m", "need_disp": true, "sig_session": "both", "sweep_ref": "any"}` | -0.00 | -0.57 | -0.84 | -0.84 | 312 | 0.00 | 0.283 |
| H7 | f2_full | 5m | `{"bias": "4h", "gap_tf": "15m", "mode": "touch", "need_disp": true, "sig_session": "both", "sweep_ref": "any"}` | 0.36 | -0.44 | -1.02 | -1.03 | 301 | 0.25 | 0.336 |
| H7 | f2_full | 5m | `{"bias": "4h", "gap_tf": "15m", "need_disp": true, "sig_session": null, "sweep_ref": "any"}` | 0.12 | -0.61 | -1.10 | -1.11 | 529 | 0.11 | 0.459 |
| H7 | f2_full | 5m | `{"target_r": 3.0}` | 0.16 | -0.87 | -1.25 | -1.25 | 608 | 0.13 | 0.665 |
| H7 | f2_full | 5m | `{"sweep_ref": "asia"}` | 0.12 | -0.79 | -1.25 | -1.26 | 537 | 0.10 | 0.536 |
| H7 | f2_full | 5m | `{"bias": "4h", "gap_tf": "15m", "mode": "touch", "need_disp": true, "sig_session": null, "sweep_ref": "any"}` | 0.47 | -0.46 | -1.29 | -1.30 | 530 | 0.26 | 0.580 |
| H7 | f2_full | 5m | `{"bias": "4h", "need_disp": true, "sig_session": "both", "sweep_ref": "any"}` | 0.20 | -0.84 | -1.31 | -1.31 | 621 | 0.14 | 0.606 |
| H7 | f2_full | 5m | `{"bias": null, "gap_tf": "15m", "need_disp": true, "sig_session": "both", "sweep_ref": "any"}` | -0.21 | -0.98 | -1.74 | -1.74 | 731 | 0.00 | 0.786 |
| H7 | f2_full | 5m | `{"bias": "4h", "mode": "touch", "need_disp": true, "sig_session": "both", "sweep_ref": "any"}` | 0.87 | -0.26 | -1.78 | -1.79 | 617 | 0.33 | 0.808 |
| H7 | f2_full | 5m | `{"entry": "mid"}` | -0.03 | -1.09 | -1.92 | -1.92 | 591 | 0.00 | 0.806 |
| H7 | f2_full | 5m | `{"bias": "4h", "need_disp": true, "sig_session": null, "sweep_ref": "any"}` | 0.07 | -1.11 | -2.02 | -2.03 | 1237 | 0.04 | 1.242 |
| H7 | f2_full | 5m | `{"bias": "4h", "gap_tf": "15m", "need_disp": false, "sig_session": "both", "sweep_ref": "any"}` | -0.44 | -1.30 | -2.04 | -2.04 | 637 | 0.00 | 0.873 |
| H7 | f2_full | 5m | `{"bias": null, "need_disp": true, "sig_session": "both", "sweep_ref": "any"}` | -0.05 | -1.27 | -2.17 | -2.16 | 1444 | 0.00 | 1.464 |
| H7 | f2_full | 5m | `{"target_r": 1.0}` | -0.38 | -1.50 | -2.20 | -2.20 | 643 | 0.00 | 0.744 |
| H7 | f2_full | 5m | `{"bias": "4h", "gap_tf": "15m", "mode": "touch", "need_disp": false, "sig_session": "both", "sweep_ref": "any"}` | 0.07 | -1.13 | -2.19 | -2.20 | 591 | 0.03 | 0.995 |
| H7 | f2_full | 5m | `{"bias": "4h", "gap_tf": "15m", "mode": "touch", "need_disp": true, "sig_session": "both", "sweep_ref": null}` | 0.62 | -0.78 | -2.38 | -2.39 | 1030 | 0.21 | 1.395 |
| H7 | f2_full | 5m | `{"bias": null, "gap_tf": "15m", "mode": "touch", "need_disp": true, "sig_session": "both", "sweep_ref": "any"}` | 0.07 | -1.32 | -2.46 | -2.46 | 784 | 0.03 | 1.244 |
| H7 | f2_full | 5m | `{"bias": "4h", "need_disp": false, "sig_session": "both", "sweep_ref": "any"}` | 0.10 | -1.33 | -2.60 | -2.61 | 1654 | 0.04 | 1.958 |
| H7 | f2_full | 5m | `{"bias": null, "mode": "touch", "need_disp": true, "sig_session": "both", "sweep_ref": "any"}` | 0.64 | -1.17 | -3.33 | -3.33 | 1533 | 0.16 | 2.389 |
| H7 | f2_full | 5m | `{"bias": null, "need_disp": true, "sig_session": null, "sweep_ref": "any"}` | -0.41 | -2.23 | -3.62 | -3.62 | 2811 | 0.00 | 3.249 |
| H7 | f2_full | 5m | `{"bias": null, "need_disp": false, "sig_session": "both", "sweep_ref": "any"}` | -0.38 | -2.41 | -3.82 | -3.82 | 3319 | 0.00 | 3.916 |
| H7 | f2_full | 5m | `{"bias": "4h", "mode": "touch", "need_disp": true, "sig_session": null, "sweep_ref": "any"}` | 0.49 | -1.69 | -3.89 | -3.90 | 1274 | 0.11 | 2.472 |
| H7 | f2_full | 5m | `{"bias": "4h", "need_disp": false, "sig_session": null, "sweep_ref": "any"}` | -0.20 | -2.33 | -4.00 | -4.01 | 3289 | 0.00 | 4.186 |
| H7 | f2_full | 5m | `{"stop_at": "gap"}` | -1.18 | -2.83 | -4.06 | -4.07 | 682 | 0.00 | 1.812 |
| H7 | f2_full | 5m | `{"bias": "4h", "mode": "touch", "need_disp": false, "sig_session": "both", "sweep_ref": "any"}` | 0.86 | -1.63 | -4.11 | -4.12 | 1539 | 0.17 | 2.952 |
| H7 | f2_full | 5m | `{"bias": "4h", "mode": "touch", "need_disp": true, "sig_session": "both", "sweep_ref": null}` | 0.67 | -1.50 | -4.13 | -4.15 | 1907 | 0.14 | 3.239 |
| H7 | f2_full | 5m | `{"bias": "4h", "gap_tf": "15m", "need_disp": true, "sig_session": "both", "sweep_ref": null}` | -2.10 | -3.44 | -4.54 | -4.55 | 1081 | 0.00 | 2.533 |
| H7 | f2_full | 5m | `{"bias": null, "need_disp": false, "sig_session": null, "sweep_ref": "any"}` | -0.92 | -3.79 | -5.87 | -5.87 | 6216 | 0.00 | 8.242 |
| H7 | f2_full | 5m | `{"bias": null, "mode": "touch", "need_disp": true, "sig_session": null, "sweep_ref": "any"}` | 0.28 | -3.04 | -6.25 | -6.24 | 3273 | 0.04 | 6.425 |
| H7 | f2_full | 5m | `{"bias": null, "mode": "touch", "need_disp": true, "sig_session": "both", "sweep_ref": null}` | 0.68 | -2.69 | -6.29 | -6.30 | 4156 | 0.10 | 7.298 |
| H7 | f2_full | 5m | `{"bias": null, "mode": "touch", "need_disp": false, "sig_session": "both", "sweep_ref": "any"}` | 0.71 | -2.94 | -6.64 | -6.64 | 3665 | 0.09 | 7.413 |
| H7 | f2_full | 5m | `{"bias": "4h", "mode": "touch", "need_disp": false, "sig_session": null, "sweep_ref": "any"}` | 0.70 | -3.56 | -6.99 | -7.00 | 3570 | 0.08 | 8.160 |
| H7 | f2_full | 5m | `{"bias": "4h", "need_disp": true, "sig_session": "both", "sweep_ref": null}` | -2.89 | -5.13 | -7.20 | -7.21 | 2038 | 0.00 | 5.430 |
| H7 | f2_full | 5m | `{"bias": "4h", "mode": "touch", "need_disp": false, "sig_session": "both", "sweep_ref": null}` | 1.08 | -3.36 | -7.53 | -7.54 | 4450 | 0.12 | 9.124 |
| H7 | f2_full | 5m | `{"bias": "4h", "mode": "touch", "need_disp": true, "sig_session": null, "sweep_ref": null}` | 0.60 | -3.84 | -8.42 | -8.43 | 4623 | 0.07 | 9.934 |
| H7 | f2_full | 5m | `{"bias": null, "need_disp": true, "sig_session": "both", "sweep_ref": null}` | -3.94 | -7.52 | -10.09 | -10.09 | 4184 | 0.00 | 10.924 |
| H7 | f2_full | 5m | `{"bias": null, "mode": "touch", "need_disp": false, "sig_session": "both", "sweep_ref": null}` | 0.94 | -5.17 | -10.72 | -10.72 | 8983 | 0.08 | 18.758 |
| H7 | f2_full | 5m | `{"bias": null, "mode": "touch", "need_disp": false, "sig_session": null, "sweep_ref": "any"}` | 0.87 | -5.61 | -10.99 | -10.99 | 8327 | 0.06 | 19.097 |
| H7 | f2_full | 5m | `{"bias": null, "mode": "touch", "need_disp": true, "sig_session": null, "sweep_ref": null}` | 0.71 | -5.82 | -11.82 | -11.82 | 10038 | 0.05 | 21.326 |
| H7 | f2_full | 5m | `{"bias": "4h", "need_disp": true, "sig_session": null, "sweep_ref": null}` | -4.21 | -8.90 | -12.64 | -12.65 | 5048 | 0.00 | 14.451 |
| H7 | f2_full | 5m | `{"bias": "4h", "mode": "touch", "need_disp": false, "sig_session": null, "sweep_ref": null}` | 1.21 | -7.27 | -14.50 | -14.49 | 12187 | 0.07 | 30.691 |
| H7 | f2_full | 5m | `{"bias": "4h", "need_disp": false, "sig_session": "both", "sweep_ref": null}` | -8.71 | -12.96 | -17.19 | -17.20 | 6578 | 0.00 | 22.147 |
| H7 | f2_full | 5m | `{"bias": null, "need_disp": true, "sig_session": null, "sweep_ref": null}` | -6.32 | -12.94 | -17.68 | -17.68 | 10393 | 0.00 | 29.542 |
| H7 | f2_full | 5m | `{"bias": null, "mode": "touch", "need_disp": false, "sig_session": null, "sweep_ref": null}` | 1.37 | -9.85 | -18.51 | -18.50 | 23501 | 0.06 | 58.176 |
| H7 | f2_full | 5m | `{"bias": null, "need_disp": false, "sig_session": "both", "sweep_ref": null}` | -11.83 | -16.58 | -20.35 | -20.35 | 10463 | 0.00 | 33.673 |
| H7 | f2_full | 5m | `{"bias": "4h", "need_disp": false, "sig_session": null, "sweep_ref": null}` | -14.82 | -21.98 | -27.53 | -27.54 | 17935 | 0.00 | 61.833 |
| H7 | f2_full | 5m | `{"bias": null, "need_disp": false, "sig_session": null, "sweep_ref": null}` | -20.83 | -29.73 | -34.91 | -34.91 | 27483 | 0.00 | 93.421 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "right": 5, "target_r": 4.0}` | 1.34 | 1.09 | 0.78 | 0.78 | 570 | 2.31 | 0.127 |
| R2 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "right": 5, "target_r": 4.0}` | 1.41 | 1.11 | 0.77 | 0.75 | 706 | 2.14 | 0.154 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "right": 5, "target_r": 3.0}` | 1.33 | 1.08 | 0.73 | 0.73 | 580 | 2.20 | 0.108 |
| R2 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "right": 5, "target_r": 3.0}` | 1.40 | 1.12 | 0.74 | 0.72 | 716 | 2.09 | 0.153 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 8, "right": 8, "target_r": 3.0}` | 1.00 | 0.86 | 0.71 | 0.71 | 236 | 3.41 | 0.063 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 8, "right": 8, "target_r": 4.0}` | 0.98 | 0.84 | 0.70 | 0.70 | 236 | 3.37 | 0.063 |
| R2 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 8, "right": 8, "target_r": 3.0}` | 0.99 | 0.83 | 0.67 | 0.67 | 300 | 3.06 | 0.058 |
| R2 | f2_bos | 15m | `{"bias": "1d", "kind": "bos", "left": 5, "right": 5, "target_r": 4.0}` | 1.27 | 0.96 | 0.64 | 0.64 | 506 | 1.97 | 0.112 |
| R2 | f2_bos | 15m | `{"bias": "1d", "kind": "bos", "left": 5, "right": 5, "target_r": 3.0}` | 1.28 | 0.99 | 0.61 | 0.61 | 517 | 1.89 | 0.144 |
| R2 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 8, "right": 8, "target_r": 4.0}` | 0.88 | 0.72 | 0.56 | 0.56 | 300 | 2.74 | 0.055 |
| R2 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "right": 5, "target_r": 2.0}` | 1.27 | 0.95 | 0.57 | 0.56 | 735 | 1.80 | 0.148 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 8, "right": 8, "target_r": 2.0}` | 0.86 | 0.70 | 0.54 | 0.54 | 237 | 2.63 | 0.040 |
| R2 | f2_bos | 15m | `{"bias": "1d", "kind": "bos", "left": 5, "right": 5, "target_r": 2.0}` | 1.25 | 0.93 | 0.52 | 0.51 | 525 | 1.70 | 0.126 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "right": 5, "side": "short", "target_r": 2.0}` | 0.79 | 0.57 | 0.34 | 0.45 | 284 | 1.75 | 0.091 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "right": 5, "target_r": 1.5}` | 1.22 | 0.89 | 0.46 | 0.45 | 609 | 1.59 | 0.125 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "right": 5, "side": "long", "target_r": 2.0}` | 0.85 | 0.65 | 0.36 | 0.26 | 313 | 1.70 | 0.066 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "max_stop_atr": 6.0, "right": 5, "target_r": 2.0}` | 0.94 | 0.61 | 0.21 | 0.21 | 898 | 1.28 | 0.143 |
| R2 | f2_bos | 15m | `{"bias": "1d", "kind": "bos", "left": 8, "right": 8, "target_r": 3.0}` | 0.53 | 0.32 | 0.19 | 0.20 | 189 | 1.54 | 0.081 |
| R2 | f2_bos | 15m | `{"bias": "4h", "bias_thr": 0.25, "kind": "bos", "left": 5, "right": 5, "target_r": 2.0}` | 0.81 | 0.53 | 0.18 | 0.18 | 498 | 1.29 | 0.108 |
| R2 | f2_bos | 15m | `{"bias": "1d", "kind": "bos", "left": 8, "right": 8, "target_r": 4.0}` | 0.53 | 0.30 | 0.17 | 0.18 | 189 | 1.45 | 0.083 |
| R2 | f2_bos | 4h | `{"bias": "1d", "flat_hour": null, "kind": "bos", "left": 2, "max_hold_bars": 12, "right": 2, "stop_mode": "swing", "target_r": 2.0}` | 0.38 | 0.28 | 0.19 | 0.16 | 184 | 1.96 | 0.044 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "max_stop_atr": 3.0, "right": 5, "target_r": 2.0}` | 0.46 | 0.23 | -0.02 | -0.02 | 266 | 0.97 | 0.132 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "placebo_seed": 1, "right": 5, "target_r": 2.0}` | 0.48 | 0.04 | -0.34 | -0.34 | 615 | 0.59 | 0.228 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "placebo_seed": 3, "right": 5, "target_r": 2.0}` | 0.27 | -0.04 | -0.40 | -0.41 | 639 | 0.41 | 0.239 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 3, "right": 3, "target_r": 2.0}` | 0.67 | 0.08 | -0.51 | -0.52 | 1141 | 0.57 | 0.351 |
| R2 | f2_bos | 1h | `{"bias": "4h", "kind": "bos", "left": 3, "right": 3, "target_r": 2.0}` | -0.13 | -0.35 | -0.60 | -0.60 | 441 | 0.00 | 0.179 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "placebo_seed": 2, "right": 5, "target_r": 2.0}` | 0.10 | -0.23 | -0.62 | -0.63 | 622 | 0.13 | 0.253 |
| R2 | f2_bos | 15m | `{"bias": "4h", "kind": "bos", "left": 5, "placebo_seed": 4, "right": 5, "target_r": 2.0}` | -0.35 | -0.69 | -0.99 | -1.00 | 644 | 0.00 | 0.437 |
| R2 | f2_bos | 5m | `{"bias": "4h", "kind": "bos", "left": 5, "right": 5, "target_r": 2.0}` | 0.39 | -0.57 | -1.59 | -1.61 | 1588 | 0.20 | 1.076 |
| R3 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "right": 5, "side": "short", "target_r": 4.0}` | 1.13 | 0.93 | 0.76 | 0.88 | 333 | 2.96 | 0.075 |
| R3 | f2_bos | 15m | `{"bias": "1h", "bias_slope": 8, "kind": "bos", "left": 5, "right": 5, "target_r": 4.0}` | 1.40 | 1.11 | 0.74 | 0.73 | 667 | 2.06 | 0.155 |
| R3 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "max_stop_atr": 6.0, "right": 5, "target_r": 4.0}` | 1.29 | 0.95 | 0.59 | 0.58 | 1043 | 1.83 | 0.180 |
| R3 | f2_bos | 15m | `{"bias": "1h", "bias_slope": 3, "kind": "bos", "left": 5, "right": 5, "target_r": 4.0}` | 1.25 | 0.95 | 0.55 | 0.53 | 683 | 1.73 | 0.136 |
| R3 | f2_bos | 30m | `{"bias": "1h", "kind": "bos", "left": 3, "right": 3, "target_r": 4.0}` | 0.93 | 0.64 | 0.39 | 0.38 | 816 | 1.72 | 0.139 |
| R3 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "max_stop_atr": 3.0, "right": 5, "target_r": 4.0}` | 0.81 | 0.57 | 0.35 | 0.34 | 304 | 1.73 | 0.106 |
| R3 | f2_bos | 30m | `{"bias": "1h", "kind": "bos", "left": 8, "right": 8, "target_r": 4.0}` | 0.68 | 0.46 | 0.33 | 0.34 | 241 | 1.94 | 0.043 |
| R3 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 6, "right": 6, "target_r": 4.0}` | 0.83 | 0.55 | 0.30 | 0.29 | 543 | 1.54 | 0.133 |
| R3 | f2_bos | 30m | `{"bias": "1h", "kind": "bos", "left": 5, "right": 5, "target_r": 4.0}` | 0.60 | 0.41 | 0.23 | 0.22 | 511 | 1.60 | 0.088 |
| R3 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 4, "right": 4, "target_r": 4.0}` | 1.02 | 0.65 | 0.23 | 0.22 | 968 | 1.30 | 0.252 |
| R3 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "right": 5, "side": "long", "target_r": 4.0}` | 0.86 | 0.64 | 0.32 | 0.22 | 373 | 1.57 | 0.103 |
| R3 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "placebo_seed": 2, "right": 5, "target_r": 4.0}` | 0.58 | 0.26 | -0.02 | -0.03 | 730 | 0.97 | 0.344 |
| R3 | f2_donch | 15m | `{"bias": "4h", "n": 20, "target_r": 4.0}` | 0.58 | 0.24 | -0.05 | -0.05 | 882 | 0.92 | 0.274 |
| R3 | f2_donch | 15m | `{"bias": "4h", "n": 10, "target_r": 4.0}` | 1.16 | 0.52 | -0.10 | -0.12 | 2333 | 0.92 | 0.569 |
| R3 | f2_bos | 1h | `{"bias": "1h", "kind": "bos", "left": 5, "right": 5, "target_r": 4.0}` | 0.21 | 0.04 | -0.19 | -0.19 | 268 | 0.53 | 0.052 |
| R3 | f2_donch | 15m | `{"bias": "1h", "n": 20, "target_r": 4.0}` | 0.50 | 0.09 | -0.18 | -0.20 | 841 | 0.73 | 0.296 |
| R3 | f2_bos | 1h | `{"bias": "1h", "kind": "bos", "left": 3, "right": 3, "target_r": 4.0}` | 0.23 | -0.01 | -0.28 | -0.28 | 592 | 0.46 | 0.189 |
| R3 | f2_donch | 15m | `{"bias": "4h", "n": 40, "target_r": 4.0}` | -0.08 | -0.21 | -0.33 | -0.33 | 188 | 0.00 | 0.149 |
| R3 | f2_donch | 15m | `{"bias": "1h", "n": 40, "target_r": 4.0}` | -0.42 | -0.56 | -0.69 | -0.70 | 176 | 0.00 | 0.151 |
| R3 | f2_donch | 15m | `{"bias": "1h", "n": 10, "target_r": 4.0}` | 0.52 | -0.05 | -0.69 | -0.71 | 2382 | 0.43 | 0.899 |
| R3 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "placebo_seed": 3, "right": 5, "target_r": 4.0}` | -0.04 | -0.49 | -0.83 | -0.84 | 756 | 0.00 | 0.531 |
| R3 | f2_bos | 15m | `{"bias": "1h", "kind": "bos", "left": 5, "placebo_seed": 1, "right": 5, "target_r": 4.0}` | -0.27 | -0.58 | -0.91 | -0.92 | 728 | 0.00 | 0.431 |
