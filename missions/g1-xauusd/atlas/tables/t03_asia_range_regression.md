**log(rest-of-day range / ATR14) on log(Asian range / ATR14), with and without log ATR14 in bps**

Cells tested (largest |t| expected by chance alone, independent cells): K=1: E[max|t|]=0.80, 95th pct 1.96; K=4: E[max|t|]=1.46, 95th pct 2.49.

| period | n | corr(log asia range, log rest-of-day range) | slope_simple | t_simple | R2_simple | slope_controlling_ATR | t_controlling_ATR |
|---|---|---|---|---|---|---|---|
| all | 1,738 | 0.180 | 0.180 | 6.71 | 0.033 | 0.166 | 6.25 |
| 2015-17 | 738 | 0.139 | 0.134 | 3.30 | 0.019 | 0.131 | 3.22 |
| 2018-19 | 500 | 0.141 | 0.145 | 3.64 | 0.020 | 0.126 | 3.12 |
| 2020-21 | 500 | 0.271 | 0.277 | 5.14 | 0.074 | 0.239 | 4.54 |
