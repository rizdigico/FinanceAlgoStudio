**Out-of-sample forecast of a session's log realised variance, information set = start of that session**

Cells tested (largest |t| expected by chance alone, independent cells): K=12: E[max|t|]=1.96, 95th pct 2.86; K=36: E[max|t|]=2.39, 95th pct 3.19.

Benchmark: expanding mean of that session's log RV (a pure seasonal constant). 'preceding session' = the session just before on the same day (roll->asia, asia->london, london->overlap, overlap->nypm). Origins 2017-2021.

| session | model | n | R2_oos | n_2017 | R2_oos_2017 | n_2018-19 | R2_oos_2018-19 | n_2020-21 | R2_oos_2020-21 | t_DM | t_DM_2017 | t_DM_2018-19 | t_DM_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| asia | seasonal_mean | 1,246 | 0.000 | 248 | 0.000 | 499 | 0.000 | 499 | 0.000 | - | - | - | - |
| asia | same_session_yesterday | 1,246 | 0.449 | 248 | 0.425 | 499 | 0.341 | 499 | 0.515 | 3.78 | 3.55 | 3.08 | 2.43 |
| asia | same_session_5d_mean | 1,246 | 0.549 | 248 | 0.587 | 499 | 0.475 | 499 | 0.574 | 4.70 | 5.34 | 4.47 | 2.73 |
| asia | OLS(prev day, same session 5d, preceding session) | 1,246 | 0.682 | 248 | 0.614 | 499 | 0.604 | 499 | 0.749 | 5.62 | 5.98 | 5.67 | 3.45 |
| london | seasonal_mean | 1,250 | 0.000 | 250 | 0.000 | 500 | 0.000 | 500 | 0.000 | - | - | - | - |
| london | same_session_yesterday | 1,250 | 0.370 | 250 | 0.410 | 500 | 0.071 | 500 | 0.492 | 3.62 | 2.79 | 0.738 | 2.93 |
| london | same_session_5d_mean | 1,250 | 0.494 | 250 | 0.522 | 500 | 0.324 | 500 | 0.560 | 4.89 | 3.48 | 3.93 | 3.35 |
| london | OLS(prev day, same session 5d, preceding session) | 1,250 | 0.655 | 250 | 0.626 | 500 | 0.503 | 500 | 0.735 | 6.02 | 5.16 | 6.08 | 4.02 |
| overlap | seasonal_mean | 1,246 | 0.000 | 250 | 0.000 | 500 | 0.000 | 496 | 0.000 | - | - | - | - |
| overlap | same_session_yesterday | 1,246 | 0.106 | 250 | -0.053 | 500 | -0.103 | 496 | 0.325 | 1.11 | -0.429 | -1.16 | 1.79 |
| overlap | same_session_5d_mean | 1,246 | 0.401 | 250 | 0.418 | 500 | 0.230 | 496 | 0.517 | 4.50 | 4.90 | 3.09 | 2.95 |
| overlap | OLS(prev day, same session 5d, preceding session) | 1,246 | 0.498 | 250 | 0.449 | 500 | 0.368 | 496 | 0.613 | 5.79 | 5.89 | 6.16 | 3.55 |
| nypm | seasonal_mean | 1,248 | 0.000 | 250 | 0.000 | 500 | 0.000 | 498 | 0.000 | - | - | - | - |
| nypm | same_session_yesterday | 1,248 | 0.095 | 250 | -0.260 | 500 | -0.074 | 498 | 0.332 | 0.848 | -1.96 | -0.861 | 1.56 |
| nypm | same_session_5d_mean | 1,248 | 0.237 | 250 | -0.021 | 500 | 0.081 | 498 | 0.432 | 2.19 | -0.191 | 1.01 | 2.10 |
| nypm | OLS(prev day, same session 5d, preceding session) | 1,248 | 0.434 | 250 | 0.293 | 500 | 0.336 | 498 | 0.549 | 4.29 | 3.23 | 6.23 | 2.77 |
