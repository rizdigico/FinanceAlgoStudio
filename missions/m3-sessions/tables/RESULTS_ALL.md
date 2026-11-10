| idea | strategy | params | symbols | bars | disc gross | disc 0.25x | disc 1x | break-even x | trades/yr | confirm gross / 0.25x / 1x | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| (a) overnight/cash | session_hold | {'skip_weekend': 1, 'window': 'overnight'} | US500,USTEC,UK100,JP225 | 15m | 0.998 | 0.576 | -0.691 | 0.59 | 796.1 | not run | scan only |
| (a) overnight/cash | session_hold | {'skip_weekend': 0, 'window': 'overnight'} | US500,USTEC,UK100,JP225 | 15m | 0.934 | 0.535 | -0.66 | 0.59 | 986.0 | not run | scan only |
| (a) overnight/cash | session_hold | {'skip_weekend': 1, 'window': 'cash'} | US500,USTEC,UK100,JP225 | 15m | 0.248 | 0.018 | -0.672 | 0.27 | 791.4 | not run | scan only |
| (a) overnight/cash | session_hold | {'skip_weekend': 0, 'window': 'cash'} | US500,USTEC,UK100,JP225 | 15m | 0.015 | -0.243 | -1.017 | 0.01 | 985.7 | not run | scan only |
| (a) overnight/cash | session_hold | {'window': 'overnight', 'skip_weekend': 0} | US500 | 15m | 0.875 | 0.505 | -0.605 | 0.59 | 248.3 | not run | scan only |
| (a) overnight/cash | session_hold | {'window': 'overnight', 'skip_weekend': 0} | USTEC | 15m | 1.167 | 0.858 | -0.068 | 0.95 | 248.3 | not run | scan only |
| (a) overnight/cash | session_hold | {'window': 'overnight', 'skip_weekend': 0} | UK100 | 15m | 0.293 | -0.043 | -1.05 | 0.22 | 245.4 | not run | scan only |
| (a) overnight/cash | session_hold | {'window': 'overnight', 'skip_weekend': 0} | JP225 | 15m | 0.701 | 0.404 | -0.485 | 0.59 | 248.4 | not run | scan only |
| (e) weekday [L] | weekday_overnight | {'days': 'mon_tue'} | US500,USTEC,UK100,JP225 | 15m | 1.359 | 1.082 | 0.246 | 1.22 | 398.2 | 0.321 / 0.066 / -0.692 | failed confirmation |
| (e) weekday [L] | weekday_overnight | {'days': 'tue'} | US500,USTEC,UK100,JP225 | 15m | 1.064 | 0.846 | 0.191 | 1.22 | 199.7 | not run | scan only |
| (e) weekday [L] | weekday_overnight | {'days': 'mon'} | US500,USTEC,UK100,JP225 | 15m | 0.919 | 0.731 | 0.167 | 1.22 | 199.2 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 2, 'pre': 0} | US500,USTEC,UK100,JP225 | 15m | 0.613 | 0.559 | 0.397 | 2.83 | 46.5 | 1.02 / 0.967 / 0.805 | PARK (G3 fail) |
| (e) turn of month | turn_of_month | {'post': 4, 'pre': 0} | US500,USTEC,UK100,JP225 | 15m | 0.364 | 0.312 | 0.155 | 1.74 | 46.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 3, 'pre': 0} | US500,USTEC,UK100,JP225 | 15m | 0.288 | 0.237 | 0.086 | 1.43 | 46.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 2, 'pre': 1} | US500,USTEC,UK100,JP225 | 15m | 0.107 | 0.048 | -0.129 | 0.45 | 46.3 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 4, 'pre': 1} | US500,USTEC,UK100,JP225 | 15m | 0.076 | 0.019 | -0.152 | 0.33 | 46.3 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 3, 'pre': 1} | US500,USTEC,UK100,JP225 | 15m | -0.045 | -0.101 | -0.267 | 0.0 | 46.3 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 4, 'pre': 0} | US500,USTEC | 15m | 0.612 | 0.565 | 0.421 | 3.2 | 23.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 2, 'pre': 0} | US500,USTEC | 15m | 0.555 | 0.508 | 0.367 | 2.94 | 23.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 4, 'pre': 1} | US500,USTEC | 15m | 0.47 | 0.417 | 0.259 | 2.23 | 23.1 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 2, 'pre': 1} | US500,USTEC | 15m | 0.326 | 0.273 | 0.113 | 1.53 | 23.1 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 3, 'pre': 0} | US500,USTEC | 15m | 0.222 | 0.179 | 0.05 | 1.29 | 23.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 3, 'pre': 1} | US500,USTEC | 15m | 0.107 | 0.059 | -0.086 | 0.55 | 23.1 | not run | scan only |
| (e) TOM gold [L] | turn_of_month | {'pre': 1, 'post': 3} | XAUUSD | 15m | 0.694 | 0.644 | 0.493 | 3.45 | 11.6 | 0.18 / 0.136 / 0.003 | failed confirmation |
| (c) 1st->last 30m | intraday_momentum | {'k': 0.0, 'pred': 'first30'} | US500,USTEC,UK100,JP225 | 15m | 0.063 | -0.921 | -3.86 | 0.02 | 947.9 | not run | scan only |
| (c) 1st->last 30m | intraday_momentum | {'k': 0.0, 'pred': 'ovn_first30'} | US500,USTEC,UK100,JP225 | 15m | -0.053 | -0.982 | -3.75 | 0.0 | 960.7 | not run | scan only |
| (c) 1st->last 30m | intraday_momentum | {'k': 0.5, 'pred': 'first30'} | US500,USTEC,UK100,JP225 | 15m | -0.194 | -0.881 | -2.925 | 0.0 | 562.2 | not run | scan only |
| (c) 1st->last 30m | intraday_momentum | {'k': 0.5, 'pred': 'ovn_first30'} | US500,USTEC,UK100,JP225 | 15m | -0.216 | -0.814 | -2.594 | 0.0 | 533.5 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 30, 'k': 1.5} | US500,USTEC,UK100,JP225 | 15m | 0.562 | 0.373 | -0.197 | 0.74 | 122.6 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 60, 'k': 1.5} | US500,USTEC,UK100,JP225 | 15m | 0.142 | -0.012 | -0.474 | 0.23 | 122.6 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 30, 'k': 1.0} | US500,USTEC,UK100,JP225 | 15m | 0.103 | -0.205 | -1.125 | 0.08 | 256.7 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 30, 'k': 0.75} | US500,USTEC,UK100,JP225 | 15m | -0.228 | -0.61 | -1.749 | 0.0 | 372.0 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 60, 'k': 1.0} | US500,USTEC,UK100,JP225 | 15m | -0.252 | -0.496 | -1.226 | 0.0 | 256.7 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 0, 'k': 1.5} | US500,USTEC,UK100,JP225 | 15m | -0.32 | -0.391 | -0.603 | 0.0 | 122.6 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 0, 'k': 1.0} | US500,USTEC,UK100,JP225 | 15m | -0.419 | -0.53 | -0.865 | 0.0 | 256.7 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 60, 'k': 0.75} | US500,USTEC,UK100,JP225 | 15m | -0.601 | -0.903 | -1.801 | 0.0 | 372.0 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 0, 'k': 0.75} | US500,USTEC,UK100,JP225 | 15m | -0.657 | -0.802 | -1.235 | 0.0 | 372.0 | not run | scan only |
| (c) ORB | orb_local | {'filter': 0, 'range_min': 60} | US500,USTEC,UK100,JP225 | 5m | 0.568 | 0.239 | -0.767 | 0.42 | 959.9 | not run | scan only |
| (c) ORB | orb_local | {'filter': 1, 'range_min': 15} | US500,USTEC,UK100,JP225 | 5m | 0.499 | 0.213 | -0.775 | 0.39 | 569.7 | not run | scan only |
| (c) ORB | orb_local | {'filter': 0, 'range_min': 15} | US500,USTEC,UK100,JP225 | 5m | 0.39 | 0.129 | -0.921 | 0.29 | 981.8 | not run | scan only |
| (c) ORB | orb_local | {'filter': 0, 'range_min': 30} | US500,USTEC,UK100,JP225 | 5m | 0.332 | -0.009 | -1.106 | 0.23 | 979.0 | not run | scan only |
| (c) ORB | orb_local | {'filter': 1, 'range_min': 30} | US500,USTEC,UK100,JP225 | 5m | -0.044 | -0.419 | -1.519 | 0.0 | 573.3 | not run | scan only |
| (c) ORB | orb_local | {'filter': 1, 'range_min': 60} | US500,USTEC,UK100,JP225 | 5m | -0.155 | -0.531 | -1.593 | 0.0 | 568.5 | not run | scan only |
| (b) gold fix | gold_fix | {'fix': 'pm'} | XAUUSD | 15m | 0.998 | 0.09 | -2.629 | 0.27 | 248.6 | not run | scan only |
| (b) gold fix | gold_fix | {'fix': 'am'} | XAUUSD | 15m | 0.755 | -1.285 | -7.257 | 0.09 | 248.6 | not run | scan only |
| (b) gold Asia | gold_asia | {'mode': 'long'} | XAUUSD | 15m | 0.386 | -0.12 | -1.639 | 0.19 | 248.6 | not run | scan only |
| (b) gold Asia | gold_asia | {'mode': 'both'} | XAUUSD | 15m | 0.159 | -0.593 | -2.84 | 0.05 | 497.2 | not run | scan only |
| (b) gold Asia | gold_asia | {'mode': 'short'} | XAUUSD | 15m | -0.192 | -0.758 | -2.452 | 0.0 | 248.6 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 13, 'mode': 'both'} | EURUSD | 15m | 1.558 | 1.135 | -0.136 | 0.92 | 439.3 | 0.201 / -0.243 / -1.573 | failed confirmation |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 13, 'mode': 'short_eu'} | EURUSD | 15m | 1.246 | 0.897 | -0.15 | 0.89 | 219.7 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 13, 'mode': 'long_off'} | EURUSD | 15m | 1.079 | 0.792 | -0.07 | 0.94 | 219.7 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 16, 'mode': 'both'} | EURUSD | 15m | 1.077 | 0.66 | -0.589 | 0.65 | 439.2 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 16, 'mode': 'long_off'} | EURUSD | 15m | 1.067 | 0.688 | -0.449 | 0.7 | 219.5 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 16, 'mode': 'short_eu'} | EURUSD | 15m | 0.528 | 0.295 | -0.402 | 0.57 | 219.7 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 1.5, 'window': 'asia'} | EURUSD | 15m | 1.175 | -0.324 | -4.774 | 0.2 | 463.3 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 2.5, 'window': 'asia'} | EURUSD | 15m | 1.027 | 0.215 | -2.199 | 0.32 | 155.5 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 2.0, 'window': 'asia'} | EURUSD | 15m | 0.921 | -0.199 | -3.548 | 0.21 | 286.1 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 2.5, 'window': 'late'} | EURUSD | 15m | 0.024 | -0.109 | -0.504 | 0.05 | 26.4 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 2.0, 'window': 'late'} | EURUSD | 15m | -0.085 | -0.349 | -1.13 | 0.0 | 59.9 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 1.5, 'window': 'late'} | EURUSD | 15m | -0.152 | -0.624 | -2.015 | 0.0 | 136.9 | not run | scan only |
| (L) pre-EU drift | pre_eu_drift | {} | US500,USTEC,UK100 | 15m | 1.454 | 0.535 | -2.196 | 0.4 | 736.3 | not run | scan only |
| (L) post-4pm-fix long | post_fix_long | {} | EURUSD | 15m | 1.169 | 0.141 | -2.927 | 0.28 | 219.2 | not run | scan only |

62 distinct configurations scanned on discovery; 4 confirmed.
