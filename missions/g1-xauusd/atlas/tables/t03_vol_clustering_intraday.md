**Intraday volatility clustering: autocorrelation of seasonally adjusted |15-minute return|**

Cells tested (largest |t| expected by chance alone, independent cells): K=6: E[max|t|]=1.65, 95th pct 2.63; K=18: E[max|t|]=2.12, 95th pct 2.98.

Absolute return divided by its mean for the same New York 15-minute slot. Lag 92 is about one trading day. Lags that straddle a market closure pair with NaN-free neighbours only when the chain of bars is complete in the raw index (approximate).

| lag_15m_bars | approx_lag | n | rho | t | n_2015-17 | rho_2015-17 | t_2015-17 | n_2018-19 | rho_2018-19 | t_2018-19 | n_2020-21 | rho_2020-21 | t_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 15 min | 161,539 | 0.260 | 19.1 | 69,198 | 0.229 | 13.1 | 46,196 | 0.183 | 16.8 | 46,145 | 0.277 | 11.1 |
| 2 | 30 min | 161,536 | 0.223 | 22.9 | 69,196 | 0.193 | 11.3 | 46,194 | 0.158 | 16.8 | 46,144 | 0.235 | 15.8 |
| 4 | 60 min | 161,539 | 0.195 | 18.2 | 69,194 | 0.167 | 6.95 | 46,193 | 0.121 | 15.3 | 46,146 | 0.207 | 18.1 |
| 8 | 120 min | 161,532 | 0.162 | 20.0 | 69,191 | 0.133 | 8.92 | 46,186 | 0.097 | 13.7 | 46,141 | 0.171 | 14.4 |
| 16 | 240 min | 161,521 | 0.145 | 24.9 | 69,182 | 0.102 | 11.8 | 46,178 | 0.088 | 13.4 | 46,131 | 0.160 | 16.6 |
| 92 | 1380 min | 163,185 | 0.123 | 24.2 | 69,850 | 0.072 | 16.3 | 46,600 | 0.072 | 12.2 | 46,553 | 0.142 | 14.6 |
