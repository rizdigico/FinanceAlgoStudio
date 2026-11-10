| idea | params | gross Sharpe | 0.25x Sharpe | 1x Sharpe | break-even x | break-even bps/side | trades (3y) |
|---|---|---|---|---|---|---|---|
| A carry XS | `{'k': 2, 'rebal': 18, 'smooth': 3}` | 1.655 | 1.593 | 1.408 | 6.69 | 46 | 737 |
| A carry XS | `{'k': 4, 'rebal': 2, 'smooth': 1}` | 1.62 | 1.163 | -0.208 | 0.89 | 6 | 6790 |
| A carry XS | `{'k': 2, 'rebal': 2, 'smooth': 3}` | 1.601 | 1.348 | 0.591 | 1.59 | 11 | 2646 |
| A carry XS | `{'k': 2, 'rebal': 2, 'smooth': 1}` | 1.235 | 0.791 | -0.539 | 0.7 | 5 | 4735 |
| A carry XS | `{'k': 2, 'rebal': 18, 'smooth': 1}` | 1.224 | 1.163 | 0.978 | 4.97 | 34 | 743 |
| A carry XS | `{'k': 2, 'rebal': 6, 'smooth': 3}` | 1.203 | 1.057 | 0.621 | 2.07 | 14 | 1753 |
| A carry XS | `{'k': 4, 'rebal': 18, 'smooth': 1}` | 1.175 | 1.119 | 0.951 | 5.24 | 36 | 1068 |
| A carry XS | `{'k': 4, 'rebal': 18, 'smooth': 3}` | 1.164 | 1.111 | 0.952 | 5.49 | 37 | 1010 |
| A carry XS | `{'k': 4, 'rebal': 2, 'smooth': 3}` | 1.095 | 0.839 | 0.072 | 1.07 | 7 | 3679 |
| A carry XS | `{'k': 4, 'rebal': 6, 'smooth': 3}` | 0.949 | 0.787 | 0.302 | 1.47 | 10 | 2477 |
| A carry XS | `{'k': 2, 'rebal': 6, 'smooth': 1}` | 0.792 | 0.636 | 0.168 | 1.27 | 9 | 1923 |
| A carry XS | `{'k': 4, 'rebal': 6, 'smooth': 1}` | 0.685 | 0.505 | -0.035 | 0.95 | 6 | 2773 |
| A2 relative-funding XS | `{'k': 2, 'rebal': 18}` | 2.086 | 2.009 | 1.779 | 6.78 | 46 | 843 |
| A2 relative-funding XS | `{'k': 4, 'rebal': 6}` | 1.539 | 1.348 | 0.775 | 2.01 | 14 | 2913 |
| A2 relative-funding XS | `{'k': 2, 'rebal': 6}` | 1.516 | 1.348 | 0.842 | 2.25 | 15 | 1971 |
| A2 relative-funding XS | `{'k': 4, 'rebal': 18}` | 1.323 | 1.253 | 1.045 | 4.75 | 32 | 1281 |
| B own-coin z | `{'sign': 1, 'thr': 1.5, 'window': 180}` | 0.262 | 0.225 | 0.114 | 1.76 | 12 | 1369 |
| B own-coin z | `{'sign': 1, 'thr': 1.5, 'window': 540}` | 0.2 | 0.171 | 0.085 | 1.73 | 12 | 1059 |
| B own-coin z | `{'sign': 1, 'thr': 2.5, 'window': 180}` | 0.167 | 0.138 | 0.05 | 1.43 | 10 | 799 |
| B own-coin z | `{'sign': 1, 'thr': 2.5, 'window': 540}` | 0.147 | 0.127 | 0.068 | 1.85 | 13 | 517 |
| B own-coin z | `{'sign': -1, 'thr': 2.5, 'window': 540}` | -0.147 | -0.167 | -0.227 | 0.0 | 0 (gross <= 0) | 517 |
| B own-coin z | `{'sign': -1, 'thr': 2.5, 'window': 180}` | -0.167 | -0.196 | -0.284 | 0.0 | 0 (gross <= 0) | 799 |
| B own-coin z | `{'sign': -1, 'thr': 1.5, 'window': 540}` | -0.2 | -0.229 | -0.316 | 0.0 | 0 (gross <= 0) | 1059 |
| B own-coin z | `{'sign': -1, 'thr': 1.5, 'window': 180}` | -0.262 | -0.3 | -0.411 | 0.0 | 0 (gross <= 0) | 1369 |
| C settlement drift | `{'hold': 1, 'thr_bps': 5.0}` | 2.118 | 1.733 | 0.503 | 1.29 | 9 | 4148 |
| C settlement drift | `{'hold': 1, 'thr_bps': 10.0}` | 2.03 | 1.826 | 1.145 | 2.09 | 14 | 1622 |
| C settlement drift | `{'hold': 4, 'thr_bps': 5.0}` | 0.92 | 0.697 | 0.012 | 1.01 | 7 | 4148 |
| C settlement drift | `{'hold': 4, 'thr_bps': 10.0}` | 0.85 | 0.715 | 0.294 | 1.5 | 10 | 1622 |
| D funding+momentum XS | `{'L': 42, 'w': 99.0}` | 2.398 | 2.271 | 1.889 | 4.72 | 32 | 1791 |
| D funding+momentum XS | `{'L': 42, 'w': 1.0}` | 2.154 | 1.962 | 1.385 | 2.8 | 19 | 2438 |
| D funding+momentum XS | `{'L': 180, 'w': 99.0}` | 1.965 | 1.903 | 1.719 | 7.99 | 54 | 841 |
| D funding+momentum XS | `{'L': 180, 'w': 1.0}` | 1.893 | 1.741 | 1.286 | 3.11 | 21 | 2051 |
| D funding+momentum XS | `{'L': 42, 'w': 0.5}` | 1.677 | 1.473 | 0.864 | 2.06 | 14 | 2597 |
| D funding+momentum XS | `{'L': 180, 'w': 0.5}` | 1.497 | 1.335 | 0.849 | 2.31 | 16 | 2370 |