**Does compression add information beyond volatility persistence? (log next-day range regression)**

Cells tested (largest |t| expected by chance alone, independent cells): K=2: E[max|t|]=1.13, 95th pct 2.24.

| term | coef | t_NW | note |
|---|---|---|---|
| const | 0.836 | 3.59 | dependent: log next-day range; n=1733; R2=0.237 |
| log range today | 0.110 | 2.49 | dependent: log next-day range; n=1733; R2=0.237 |
| log 20d avg range | 0.700 | 12.2 | dependent: log next-day range; n=1733; R2=0.237 |
| NR7 dummy | -0.003 | -0.107 | dependent: log next-day range; n=1733; R2=0.237 |
| range<=60% dummy | 0.096 | 2.62 | dependent: log next-day range; n=1733; R2=0.237 |
