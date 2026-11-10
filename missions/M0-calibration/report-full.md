# RVS-1 calibration report (mission M0)

Run 2026-11-10 13:59 UTC. 4416 cases, 0 errors, 8.6 minutes on 4 processes.

Market data: EURUSD, XAUUSD, US500, BTCUSDT, 15m bars, development period only (9.5 years). The last 20% of each synthetic world plays the lockbox; the real lockbox was not touched.

## Result

Thresholds chosen: grade A at deflated Sharpe 0.95, grade B at 0.80, grade C at 0.50; weak-but-promising candidates are parked when their undeflated probability of a positive Sharpe is at least 0.90.

### Strategies with no edge

| Test set | Cases | Accepted (false positive) | Reached Core | Parked | Rejected |
|---|---|---|---|---|---|
| Random entries, real costs | 600 | 0.2% | 0.0% | 7.0% | 92.8% |
| Random entries, zero costs | 600 | 3.7% | 0.2% | 48.8% | 47.5% |
| Tuned library strategies on no-edge markets, real costs | 300 | 0.0% | 0.0% | 0.0% | 100.0% |
| Tuned library strategies on no-edge markets, zero costs | 300 | 4.0% | 0.0% | 24.0% | 72.0% |
| Best of many random strategies, real costs | 60 | 0.0% | 0.0% | 43.3% | 56.7% |
| Best of many random strategies, zero costs | 60 | 1.7% | 0.0% | 86.7% | 11.7% |

### Planted look-ahead leaks

96 cases across 4 leak types: 100.0% caught by G1, 0.0% accepted.

### Strategies with a real, planted edge (power)

Share that reached Component or Core. "Assumed trials" is how many configurations the researcher is taken to have tried before this one.

| True net Sharpe | History (years) | Assumed trials | Cases | Accepted | Core | Parked | Rejected |
|---|---|---|---|---|---|---|---|
| 0.5 | 2.0 | 1 | 100 | 34.0% | 12.0% | 29.0% | 37.0% |
| 0.5 | 2.0 | 20 | 100 | 3.0% | 0.0% | 18.0% | 79.0% |
| 0.5 | 5.0 | 1 | 100 | 32.0% | 7.0% | 39.0% | 29.0% |
| 0.5 | 5.0 | 20 | 100 | 6.0% | 0.0% | 29.0% | 65.0% |
| 0.5 | 9.5 | 1 | 100 | 28.0% | 13.0% | 47.0% | 25.0% |
| 0.5 | 9.5 | 20 | 100 | 15.0% | 0.0% | 34.0% | 51.0% |
| 1.0 | 2.0 | 1 | 100 | 52.0% | 26.0% | 33.0% | 15.0% |
| 1.0 | 2.0 | 20 | 100 | 17.0% | 1.0% | 33.0% | 50.0% |
| 1.0 | 5.0 | 1 | 100 | 52.0% | 34.0% | 42.0% | 6.0% |
| 1.0 | 5.0 | 20 | 100 | 31.0% | 6.0% | 43.0% | 26.0% |
| 1.0 | 9.5 | 1 | 100 | 76.0% | 67.0% | 22.0% | 2.0% |
| 1.0 | 9.5 | 20 | 100 | 56.0% | 20.0% | 31.0% | 13.0% |
| 1.5 | 2.0 | 1 | 100 | 77.0% | 49.0% | 22.0% | 1.0% |
| 1.5 | 2.0 | 20 | 100 | 45.0% | 5.0% | 29.0% | 26.0% |
| 1.5 | 5.0 | 1 | 100 | 81.0% | 65.0% | 18.0% | 1.0% |
| 1.5 | 5.0 | 20 | 100 | 73.0% | 19.0% | 27.0% | 0.0% |
| 1.5 | 9.5 | 1 | 100 | 95.0% | 88.0% | 4.0% | 1.0% |
| 1.5 | 9.5 | 20 | 100 | 96.0% | 66.0% | 3.0% | 1.0% |
| 2.0 | 2.0 | 1 | 100 | 83.0% | 70.0% | 16.0% | 1.0% |
| 2.0 | 2.0 | 20 | 100 | 63.0% | 14.0% | 24.0% | 13.0% |
| 2.0 | 5.0 | 1 | 100 | 97.0% | 87.0% | 3.0% | 0.0% |
| 2.0 | 5.0 | 20 | 100 | 96.0% | 61.0% | 4.0% | 0.0% |
| 2.0 | 9.5 | 1 | 100 | 96.0% | 92.0% | 4.0% | 0.0% |
| 2.0 | 9.5 | 20 | 100 | 100.0% | 96.0% | 0.0% | 0.0% |

## Threshold sweep

| Grade C | Grade B | Park at | Worst false-accept rate | Worst false-Core rate | Mined accepted | Power (Sharpe ≥ 1.5, ≥ 5 years) | Meets targets |
|---|---|---|---|---|---|---|---|
| 0.50 | 0.80 | 0.90 | 4.0% | 0.2% | 1.7% | 91.8% | yes |
| 0.50 | 0.80 | 0.95 | 4.0% | 0.2% | 1.7% | 91.8% | yes |
| 0.50 | 0.90 | 0.90 | 3.2% | 0.2% | 1.7% | 89.9% | yes |
| 0.50 | 0.90 | 0.95 | 3.2% | 0.2% | 1.7% | 89.9% | yes |
| 0.60 | 0.80 | 0.90 | 4.0% | 0.2% | 1.7% | 91.0% | yes |
| 0.60 | 0.80 | 0.95 | 4.0% | 0.2% | 1.7% | 91.0% | yes |
| 0.60 | 0.90 | 0.90 | 3.2% | 0.2% | 1.7% | 89.1% | yes |
| 0.60 | 0.90 | 0.95 | 3.2% | 0.2% | 1.7% | 89.1% | yes |
| 0.70 | 0.80 | 0.90 | 3.7% | 0.2% | 1.7% | 89.9% | yes |
| 0.70 | 0.80 | 0.95 | 3.7% | 0.2% | 1.7% | 89.9% | yes |
| 0.70 | 0.90 | 0.90 | 3.2% | 0.2% | 1.7% | 88.0% | yes |
| 0.70 | 0.90 | 0.95 | 3.2% | 0.2% | 1.7% | 88.0% | yes |
| 0.80 | 0.80 | 0.90 | 3.7% | 0.2% | 1.7% | 88.5% | yes |
| 0.80 | 0.80 | 0.95 | 3.7% | 0.2% | 1.7% | 88.5% | yes |
| 0.80 | 0.90 | 0.90 | 3.2% | 0.2% | 1.7% | 86.6% | yes |
| 0.80 | 0.90 | 0.95 | 3.2% | 0.2% | 1.7% | 86.6% | yes |
| 0.90 | 0.90 | 0.90 | 3.2% | 0.2% | 1.7% | 82.8% | yes |
| 0.90 | 0.90 | 0.95 | 3.2% | 0.2% | 1.7% | 82.8% | yes |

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
