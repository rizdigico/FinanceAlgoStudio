# RVS-1 calibration report (mission M0)

Run 2026-11-10 11:54 UTC. 4416 cases, 0 errors, 8.3 minutes on 3 processes.

Market data: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, 15m bars, development period only (4.5 years). The last 20% of each synthetic world plays the lockbox; the real lockbox was not touched.

## Result

Thresholds chosen: grade A at deflated Sharpe 0.95, grade B at 0.80, grade C at 0.50; weak-but-promising candidates are parked when their undeflated probability of a positive Sharpe is at least 0.90.

### Strategies with no edge

| Test set | Cases | Accepted (false positive) | Reached Core | Parked | Rejected |
|---|---|---|---|---|---|
| Random entries, real costs | 600 | 1.7% | 0.0% | 19.5% | 78.8% |
| Random entries, zero costs | 600 | 3.8% | 0.2% | 46.2% | 50.0% |
| Tuned library strategies on no-edge markets, real costs | 300 | 0.3% | 0.0% | 2.7% | 97.0% |
| Tuned library strategies on no-edge markets, zero costs | 300 | 3.3% | 0.0% | 23.7% | 73.0% |
| Best of many random strategies, real costs | 60 | 0.0% | 0.0% | 100.0% | 0.0% |
| Best of many random strategies, zero costs | 60 | 1.7% | 0.0% | 86.7% | 11.7% |

### Planted look-ahead leaks

96 cases across 4 leak types: 100.0% caught by G1, 0.0% accepted.

### Strategies with a real, planted edge (power)

Share that reached Component or Core. "Assumed trials" is how many configurations the researcher is taken to have tried before this one.

| True net Sharpe | History (years) | Assumed trials | Cases | Accepted | Core | Parked | Rejected |
|---|---|---|---|---|---|---|---|
| 0.5 | 2.0 | 1 | 100 | 31.0% | 14.0% | 34.0% | 35.0% |
| 0.5 | 2.0 | 20 | 100 | 6.0% | 0.0% | 15.0% | 79.0% |
| 0.5 | 3.0 | 1 | 100 | 22.0% | 11.0% | 44.0% | 34.0% |
| 0.5 | 3.0 | 20 | 100 | 9.0% | 0.0% | 27.0% | 64.0% |
| 0.5 | 4.5 | 1 | 100 | 42.0% | 18.0% | 36.0% | 22.0% |
| 0.5 | 4.5 | 20 | 100 | 14.0% | 2.0% | 19.0% | 67.0% |
| 1.0 | 2.0 | 1 | 100 | 44.0% | 24.0% | 35.0% | 21.0% |
| 1.0 | 2.0 | 20 | 100 | 16.0% | 2.0% | 34.0% | 50.0% |
| 1.0 | 3.0 | 1 | 100 | 55.0% | 29.0% | 34.0% | 11.0% |
| 1.0 | 3.0 | 20 | 100 | 24.0% | 1.0% | 29.0% | 47.0% |
| 1.0 | 4.5 | 1 | 100 | 54.0% | 27.0% | 41.0% | 5.0% |
| 1.0 | 4.5 | 20 | 100 | 32.0% | 2.0% | 42.0% | 26.0% |
| 1.5 | 2.0 | 1 | 100 | 76.0% | 46.0% | 21.0% | 3.0% |
| 1.5 | 2.0 | 20 | 100 | 43.0% | 4.0% | 29.0% | 28.0% |
| 1.5 | 3.0 | 1 | 100 | 83.0% | 64.0% | 16.0% | 1.0% |
| 1.5 | 3.0 | 20 | 100 | 55.0% | 7.0% | 27.0% | 18.0% |
| 1.5 | 4.5 | 1 | 100 | 86.0% | 67.0% | 14.0% | 0.0% |
| 1.5 | 4.5 | 20 | 100 | 72.0% | 21.0% | 23.0% | 5.0% |
| 2.0 | 2.0 | 1 | 100 | 88.0% | 75.0% | 10.0% | 2.0% |
| 2.0 | 2.0 | 20 | 100 | 64.0% | 14.0% | 26.0% | 10.0% |
| 2.0 | 3.0 | 1 | 100 | 94.0% | 88.0% | 6.0% | 0.0% |
| 2.0 | 3.0 | 20 | 100 | 79.0% | 20.0% | 17.0% | 4.0% |
| 2.0 | 4.5 | 1 | 100 | 92.0% | 87.0% | 8.0% | 0.0% |
| 2.0 | 4.5 | 20 | 100 | 86.0% | 52.0% | 14.0% | 0.0% |

## Threshold sweep

| Grade C | Grade B | Park at | Worst false-accept rate | Worst false-Core rate | Mined accepted | Power (Sharpe ≥ 1.5, ≥ 4.5 years) | Meets targets |
|---|---|---|---|---|---|---|---|
| 0.50 | 0.80 | 0.90 | 3.8% | 0.2% | 1.7% | 84.0% | yes |
| 0.50 | 0.80 | 0.95 | 3.8% | 0.2% | 1.7% | 84.0% | yes |
| 0.50 | 0.90 | 0.90 | 3.3% | 0.2% | 1.7% | 82.5% | yes |
| 0.50 | 0.90 | 0.95 | 3.3% | 0.2% | 1.7% | 82.5% | yes |
| 0.60 | 0.80 | 0.90 | 3.8% | 0.2% | 1.7% | 82.2% | yes |
| 0.60 | 0.80 | 0.95 | 3.8% | 0.2% | 1.7% | 82.2% | yes |
| 0.60 | 0.90 | 0.90 | 3.3% | 0.2% | 1.7% | 80.8% | yes |
| 0.60 | 0.90 | 0.95 | 3.3% | 0.2% | 1.7% | 80.8% | yes |
| 0.70 | 0.80 | 0.90 | 3.8% | 0.2% | 1.7% | 79.2% | yes |
| 0.70 | 0.80 | 0.95 | 3.8% | 0.2% | 1.7% | 79.2% | yes |
| 0.70 | 0.90 | 0.90 | 3.3% | 0.2% | 1.7% | 77.8% | yes |
| 0.70 | 0.90 | 0.95 | 3.3% | 0.2% | 1.7% | 77.8% | yes |
| 0.80 | 0.80 | 0.90 | 3.8% | 0.2% | 0.0% | 76.8% | yes |
| 0.80 | 0.80 | 0.95 | 3.8% | 0.2% | 0.0% | 76.8% | yes |
| 0.80 | 0.90 | 0.90 | 3.3% | 0.2% | 0.0% | 75.2% | yes |
| 0.80 | 0.90 | 0.95 | 3.3% | 0.2% | 0.0% | 75.2% | yes |
| 0.90 | 0.90 | 0.90 | 3.3% | 0.2% | 0.0% | 69.8% | yes |
| 0.90 | 0.90 | 0.95 | 3.3% | 0.2% | 0.0% | 69.8% | yes |

## Targets

- No-edge strategies accepted: at most 5.0%; reaching Core: at most 0.5%.
- Data-mined winners accepted: at most 10.0%.
- Planted leaks caught by G1: 100%.
- Planted Sharpe ≥ 1.5 with ≥ 4.5 years accepted: at least 70.0%.

## Scope

This calibration covers only the instruments and history length listed at the top. Re-run `riz calibrate` when other asset classes or longer histories are on disk. If the chosen thresholds change, that is a new version of the standard.

## How to read this

- A planted edge is an external signal with a known average net Sharpe on this data. Individual cases draw a random window and random signal noise, so their realised Sharpe varies around the true value, as a real strategy's would.
- Low power for weak edges and short histories is a property of the data, not a defect of the gates: a Sharpe of 0.5 needs about 25 years to show itself at 80% power.
- Rejected and parked are different outcomes. Parked candidates are kept and can return when more history exists.
