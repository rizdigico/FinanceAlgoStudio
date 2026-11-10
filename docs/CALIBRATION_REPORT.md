# RVS-1 calibration report (mission M0)

Run 2026-11-10 14:22 UTC. 5376 cases, 0 errors, 17.1 minutes on 3 processes.

Market data: EURUSD, XAUUSD, US500, BTCUSDT, 15m bars, development period only (9.5 years). The last 20% of each synthetic world plays the lockbox; the real lockbox was not touched.

## Result

Thresholds chosen: grade A at deflated Sharpe 0.95, grade B at 0.80, grade C at 0.50; weak-but-promising candidates are parked when their undeflated probability of a positive Sharpe is at least 0.90.

### Strategies with no edge

| Test set | Cases | Accepted (false positive) | Reached Core | Parked | Rejected |
|---|---|---|---|---|---|
| Random entries, real costs | 600 | 0.3% | 0.0% | 9.7% | 90.0% |
| Random entries, zero costs | 600 | 4.2% | 0.5% | 49.0% | 46.8% |
| Tuned library strategies on no-edge markets, real costs | 300 | 0.0% | 0.0% | 0.3% | 99.7% |
| Tuned library strategies on no-edge markets, zero costs | 300 | 5.0% | 0.3% | 26.0% | 69.0% |
| Best of many random strategies, real costs | 60 | 0.0% | 0.0% | 48.3% | 51.7% |
| Best of many random strategies, zero costs | 60 | 1.7% | 0.0% | 91.7% | 6.7% |
| Holdout path: best of 100 on discovery, real costs | 240 | 0.0% | 0.0% | 1.7% | 98.3% |
| Holdout path: best of 100 on discovery, zero costs | 240 | 3.3% | 0.0% | 5.4% | 91.2% |

### Planted look-ahead leaks

96 cases across 4 leak types: 100.0% caught by G1, 0.0% accepted.

### Strategies with a real, planted edge (power)

Share that reached Component or Core. "Assumed trials" is how many configurations the researcher is taken to have tried before this one.

| True net Sharpe | History (years) | Assumed trials | Cases | Accepted | Core | Parked | Rejected |
|---|---|---|---|---|---|---|---|
| 0.5 | 2.0 | 1 | 100 | 30.0% | 6.0% | 36.0% | 34.0% |
| 0.5 | 2.0 | 20 | 100 | 3.0% | 0.0% | 32.0% | 65.0% |
| 0.5 | 5.0 | 1 | 100 | 18.0% | 4.0% | 47.0% | 35.0% |
| 0.5 | 5.0 | 20 | 100 | 8.0% | 0.0% | 25.0% | 67.0% |
| 0.5 | 9.5 | 1 | 100 | 41.0% | 20.0% | 37.0% | 22.0% |
| 0.5 | 9.5 | 20 | 100 | 18.0% | 0.0% | 32.0% | 50.0% |
| 1.0 | 2.0 | 1 | 100 | 52.0% | 28.0% | 28.0% | 20.0% |
| 1.0 | 2.0 | 20 | 100 | 23.0% | 1.0% | 29.0% | 48.0% |
| 1.0 | 5.0 | 1 | 100 | 62.0% | 37.0% | 24.0% | 14.0% |
| 1.0 | 5.0 | 20 | 100 | 28.0% | 5.0% | 40.0% | 32.0% |
| 1.0 | 9.5 | 1 | 100 | 77.0% | 67.0% | 20.0% | 3.0% |
| 1.0 | 9.5 | 20 | 100 | 57.0% | 17.0% | 29.0% | 14.0% |
| 1.5 | 2.0 | 1 | 100 | 76.0% | 52.0% | 20.0% | 4.0% |
| 1.5 | 2.0 | 20 | 100 | 34.0% | 4.0% | 36.0% | 30.0% |
| 1.5 | 5.0 | 1 | 100 | 82.0% | 64.0% | 17.0% | 1.0% |
| 1.5 | 5.0 | 20 | 100 | 75.0% | 37.0% | 23.0% | 2.0% |
| 1.5 | 9.5 | 1 | 100 | 88.0% | 84.0% | 12.0% | 0.0% |
| 1.5 | 9.5 | 20 | 100 | 88.0% | 65.0% | 11.0% | 1.0% |
| 2.0 | 2.0 | 1 | 100 | 79.0% | 69.0% | 19.0% | 2.0% |
| 2.0 | 2.0 | 20 | 100 | 75.0% | 21.0% | 17.0% | 8.0% |
| 2.0 | 5.0 | 1 | 100 | 91.0% | 83.0% | 9.0% | 0.0% |
| 2.0 | 5.0 | 20 | 100 | 96.0% | 60.0% | 4.0% | 0.0% |
| 2.0 | 9.5 | 1 | 100 | 98.0% | 97.0% | 2.0% | 0.0% |
| 2.0 | 9.5 | 20 | 100 | 99.0% | 90.0% | 1.0% | 0.0% |

### Holdout path, real planted edge (power)

Candidate chosen on the first 60% of history, judged on the next 20% with 8 confirmation looks charged, then on the lockbox.

| True net Sharpe | History (years) | Cases | Accepted | Core | Parked | Rejected |
|---|---|---|---|---|---|---|
| 0.5 | 9.5 | 120 | 12.5% | 0.0% | 11.7% | 75.8% |
| 1.0 | 9.5 | 120 | 37.5% | 4.2% | 5.0% | 57.5% |
| 1.5 | 9.5 | 120 | 66.7% | 11.7% | 5.0% | 28.3% |
| 2.0 | 9.5 | 120 | 81.7% | 39.2% | 4.2% | 14.2% |

## Threshold sweep

| Grade C | Grade B | Park at | Worst false-accept rate | Worst false-Core rate | Mined accepted | Power (Sharpe ≥ 1.5, ≥ 5 years) | Meets targets |
|---|---|---|---|---|---|---|---|
| 0.50 | 0.80 | 0.90 | 5.0% | 0.5% | 3.3% | 89.6% | yes |
| 0.50 | 0.80 | 0.95 | 5.0% | 0.5% | 3.3% | 89.6% | yes |
| 0.50 | 0.90 | 0.90 | 3.7% | 0.5% | 1.7% | 89.0% | yes |
| 0.50 | 0.90 | 0.95 | 3.7% | 0.5% | 1.7% | 89.0% | yes |
| 0.60 | 0.80 | 0.90 | 5.0% | 0.5% | 2.5% | 89.1% | yes |
| 0.60 | 0.80 | 0.95 | 5.0% | 0.5% | 2.5% | 89.1% | yes |
| 0.60 | 0.90 | 0.90 | 3.7% | 0.5% | 1.7% | 88.5% | yes |
| 0.60 | 0.90 | 0.95 | 3.7% | 0.5% | 1.7% | 88.5% | yes |
| 0.70 | 0.80 | 0.90 | 4.7% | 0.5% | 2.5% | 87.9% | yes |
| 0.70 | 0.80 | 0.95 | 4.7% | 0.5% | 2.5% | 87.9% | yes |
| 0.70 | 0.90 | 0.90 | 3.7% | 0.5% | 1.7% | 87.2% | yes |
| 0.70 | 0.90 | 0.95 | 3.7% | 0.5% | 1.7% | 87.2% | yes |
| 0.80 | 0.80 | 0.90 | 4.3% | 0.5% | 2.5% | 86.0% | yes |
| 0.80 | 0.80 | 0.95 | 4.3% | 0.5% | 2.5% | 86.0% | yes |
| 0.80 | 0.90 | 0.90 | 3.7% | 0.5% | 1.7% | 85.4% | yes |
| 0.80 | 0.90 | 0.95 | 3.7% | 0.5% | 1.7% | 85.4% | yes |
| 0.90 | 0.90 | 0.90 | 3.7% | 0.5% | 1.7% | 82.1% | yes |
| 0.90 | 0.90 | 0.95 | 3.7% | 0.5% | 1.7% | 82.1% | yes |

## Targets

- No-edge strategies accepted: at most 5.0%; reaching Core: at most 0.5%.
- Data-mined winners accepted: at most 10.0%.
- Planted leaks caught by G1: 100%.
- Planted Sharpe ≥ 1.5 with ≥ 5 years accepted: at least 70.0%.

## Scope

This calibration covers only the instruments and history length listed at the top. Re-run `riz calibrate` when other asset classes or longer histories are on disk. If the chosen thresholds change, that is a new version of the standard.

## How to read this

- A planted edge is an external signal with a known average net Sharpe on this data. Individual cases draw a random window and random signal noise, so their realised Sharpe varies around the true value, as a real strategy's would.
- Low power for weak edges and short histories is a property of the data, not a defect of the gates: a Sharpe of 0.5 needs about 25 years to show itself at 80% power.
- Rejected and parked are different outcomes. Parked candidates are kept and can return when more history exists.
