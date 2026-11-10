Top rows by `sharpe_timing_1x` (discovery, in-sample, 1x costs; superseded v1 rows excluded)

| # | hyp | strategy | bars | configuration | gross | 0.5x | 1x | timing 1x | 3x | trades | break-even |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "end_L": 36.0, "side": 1}` | 1.367 | 1.288 | 1.207 | 1.145 | 0.869 | 129 | 7.79 |
| 2 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}` | 1.218 | 1.154 | 1.089 | 1.027 | 0.822 | 129 | 8.76 |
| 3 | Q7 r3 | f4_release4 | 30m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}` | 1.215 | 1.152 | 1.087 | 1.025 | 0.821 | 129 | 8.77 |
| 4 | Q7 r3 | f4_release4 | 5m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}` | 1.205 | 1.141 | 1.076 | 1.014 | 0.807 | 129 | 8.65 |
| 5 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 24.0, "side": 1}` | 1.143 | 1.076 | 1.008 | 0.959 | 0.728 | 129 | 7.93 |
| 6 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi", "start_L": 19.0, "side": 1}` | 1.089 | 1.04 | 0.99 | 0.94 | 0.781 | 81 | 9.78 |
| 7 | Q2 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": true}` | 1.143 | 1.029 | 0.913 | 0.913 | 0.226 | 220 | 3.66 |
| 8 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "rho", "cls": "pos"}` | 0.951 | 0.917 | 0.883 | 0.884 |  | 52 | 11.64 |
| 9 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "end_L": 32.0, "side": 1}` | 1.243 | 1.105 | 0.963 | 0.883 | 0.367 | 129 | 4.19 |
| 10 | Q2 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": false}` | 1.223 | 1.053 | 0.881 | 0.87 | 0.175 | 253 | 3.49 |
| 11 | Q1 r0 | event | 15m | `reference f1_round_event2` | 1.094 | 0.981 | 0.867 | 0.867 |  | 219 | 4.52 |
| 12 | Q7 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "days": "not_t1"}` | 1.073 | 0.969 | 0.862 | 0.865 |  | 190 | 4.75 |
| 13 | Q2 r1 | f4_overlay | 15m | `{"base": "structure_break_1h_trend", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": false}` | 1.494 | 1.202 | 0.846 | 0.841 | -0.416 | 701 | 2.36 |
| 14 | Q2 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": true}` | 1.096 | 0.964 | 0.829 | 0.829 | 0.026 | 235 | 3.07 |
| 15 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "eur", "cls": "flat", "W": 1.0}` | 0.925 | 0.869 | 0.812 | 0.808 |  | 80 | 7.3 |
| 16 | Q2 r1 | f4_overlay | 15m | `{"base": "round20_first_break_weekly_bias", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": false}` | 1.051 | 0.929 | 0.805 | 0.806 | 0.071 | 218 | 3.2 |
| 17 | Q2 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": false}` | 1.1 | 0.957 | 0.813 | 0.805 | 0.226 | 253 | 3.76 |
| 18 | Q7 r3 | f4_release4 | 15m | `{"mode": "evday", "ev": "cpi_fomc", "start_L": 27.0, "side": 1}` | 0.971 | 0.903 | 0.833 | 0.792 | 0.548 | 129 | 6.7 |
| 19 | Q4 r1 | event | 5m | `{"base": "london_open_range_break", "cond": "evol", "cls": "lo"}` | 0.889 | 0.837 | 0.784 | 0.783 |  | 65 | 7.45 |
| 20 | Q2 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": true}` | 1.093 | 0.94 | 0.786 | 0.778 | 0.158 | 282 | 3.5 |
| 21 | Q7 r1 | f4_overlay | 15m | `{"base": "structure_break_1h_trend", "days": "not_t1"}` | 1.377 | 1.108 | 0.772 | 0.767 |  | 614 | 2.22 |
| 22 | Q7 r1 | f4_overlay | 1h | `{"base": "prevday_first_break_low_vol", "days": "not_t1"}` | 1.029 | 0.902 | 0.773 | 0.765 |  | 224 | 3.94 |
| 23 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "notconf", "W": 1.0}` | 1.23 | 1.031 | 0.772 | 0.765 |  | 412 | 2.62 |
| 24 | Q4 r1 | event | 15m | `{"base": "structure_break_1h_trend", "cond": "eur", "cls": "flat", "W": 1.0}` | 1.205 | 1.021 | 0.769 | 0.764 |  | 327 | 2.68 |
| 25 | Q1 r0 | event | 15m | `reference f2_bos` | 1.406 | 1.108 | 0.765 | 0.759 |  | 706 | 2.14 |
