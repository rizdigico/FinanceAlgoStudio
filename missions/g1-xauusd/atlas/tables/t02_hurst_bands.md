**Local scaling exponent H between scales (0.5 = random walk, >0.5 trending, <0.5 mean-reverting); 95% month-block bootstrap CI**

Cells tested (largest |t| expected by chance alone, independent cells): K=6: E[max|t|]=1.65, 95th pct 2.63; K=18: E[max|t|]=2.12, 95th pct 2.98.

H = 0.5 * d log E[r^2(q)] / d log q on non-overlapping q-minute returns in trading time. 2,000 bootstrap draws over calendar months (84 blocks; 24-36 per sub-period). Intraday volatility seasonality inflates H between scales that straddle session changes (e.g. 1h-4h), so H>0.5 there is partly a clock effect, not trending.

| band | H_all | ci_lo_all | ci_hi_all | H_2015-17 | ci_lo_2015-17 | ci_hi_2015-17 | H_2018-19 | ci_lo_2018-19 | ci_hi_2018-19 | H_2020-21 | ci_lo_2020-21 | ci_hi_2020-21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1m-5m | 0.483 | 0.478 | 0.488 | 0.489 | 0.482 | 0.495 | 0.484 | 0.480 | 0.489 | 0.478 | 0.471 | 0.486 |
| 5m-15m | 0.483 | 0.473 | 0.493 | 0.485 | 0.477 | 0.493 | 0.486 | 0.476 | 0.497 | 0.480 | 0.461 | 0.503 |
| 15m-1h | 0.498 | 0.491 | 0.505 | 0.504 | 0.495 | 0.514 | 0.494 | 0.480 | 0.506 | 0.494 | 0.482 | 0.506 |
| 1h-4h | 0.501 | 0.485 | 0.520 | 0.504 | 0.478 | 0.536 | 0.528 | 0.506 | 0.546 | 0.486 | 0.465 | 0.507 |
| 4h-1d | 0.494 | 0.467 | 0.520 | 0.486 | 0.438 | 0.524 | 0.491 | 0.466 | 0.516 | 0.503 | 0.462 | 0.543 |
| 1d-1w | 0.538 | 0.476 | 0.591 | 0.555 | 0.489 | 0.610 | 0.429 | 0.295 | 0.529 | 0.556 | 0.432 | 0.642 |
