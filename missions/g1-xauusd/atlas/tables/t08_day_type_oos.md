**Out-of-sample forecast of trend / range days from information known at 03:00 NY (expanding-window logistic regression, refit each year)**

Cells tested (largest |t| expected by chance alone, independent cells): K=8: E[max|t|]=1.78, 95th pct 2.73; K=8: E[max|t|]=1.78, 95th pct 2.73.

Features: Asian range and overnight range (log, ATR units), |Asian move|, Asian efficiency, prior-day efficiency and range, volatility regime rank, opening gap, weekday dummies. AUC 0.5 = no skill. 95% interval from 400 day-resampling bootstraps (ignores serial dependence).

| target | OOS sample | n_days | base rate | AUC | AUC_ci_lo | AUC_ci_hi | Brier skill vs base rate | P(event \| top-20% forecast) | P(event \| bottom-20% forecast) |
|---|---|---|---|---|---|---|---|---|---|
| trend day | 2017-21 (all OOS) | 1,250 | 0.436 | 0.539 | 0.506 | 0.572 | -0.003 | 0.504 | 0.412 |
| trend day | 2017 | 250 | 0.492 | 0.615 | 0.543 | 0.680 | 0.041 | 0.720 | 0.460 |
| trend day | 2018-19 | 500 | 0.436 | 0.511 | 0.456 | 0.559 | -0.032 | 0.450 | 0.430 |
| trend day | 2020-21 | 500 | 0.408 | 0.537 | 0.488 | 0.596 | 0.002 | 0.480 | 0.390 |
| range day | 2017-21 (all OOS) | 1,250 | 0.272 | 0.530 | 0.496 | 0.562 | -0.010 | 0.316 | 0.244 |
| range day | 2017 | 250 | 0.240 | 0.567 | 0.489 | 0.647 | 0.008 | 0.320 | 0.220 |
| range day | 2018-19 | 500 | 0.276 | 0.502 | 0.443 | 0.557 | -0.026 | 0.340 | 0.300 |
| range day | 2020-21 | 500 | 0.284 | 0.530 | 0.478 | 0.590 | -0.002 | 0.310 | 0.210 |
