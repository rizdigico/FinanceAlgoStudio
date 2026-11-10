configurations in all_runs.jsonl: 355

| hyp | n | max timing 1x | median timing 1x | max gross | n gross>=0.75 | n timing>0 | n timing>0 & trades>=150 |
|---|---|---|---|---|---|---|---|
| H1 | 47 | 0.55 | -0.18 | 1.04 | 15 | 13 | 12 |
| H2 | 84 | 0.31 | -2.29 | 1.29 | 3 | 3 | 3 |
| H3 | 37 | 0.14 | -1.88 | 0.64 | 0 | 3 | 3 |
| H4 | 71 | 0.57 | -0.95 | 1.19 | 9 | 15 | 10 |
| H5 | 55 | 0.87 | -0.74 | 1.09 | 11 | 16 | 14 |
| H6 | 26 | -0.53 | -2.56 | 0.98 | 2 | 0 | 0 |
| H7 | 16 | 0.54 | -0.21 | 0.92 | 8 | 2 | 2 |
| H8 | 19 | 0.69 | -0.14 | 1.11 | 12 | 5 | 5 |
| ALL | 355 | 0.87 | -0.95 | 1.29 | 60 | 57 | 49 |

matched WITH vs AGAINST pairs (same events, same exits): 68
  mean gross Sharpe with=0.51 against=-0.19; mean net timing with=-1.14 against=-1.99; with better gross in 56/68 pairs
  event=break: pairs=46 mean gross with=0.52 against=-0.20
  event=sweep: pairs=18 mean gross with=0.47 against=-0.13
  time exit <= 2h, WITH-direction configs: n=49 mean gross=0.42 mean timing 1x=-1.77
  held to 16:30 NY, WITH-direction configs: n=139 mean gross=0.48 mean timing 1x=-0.45
