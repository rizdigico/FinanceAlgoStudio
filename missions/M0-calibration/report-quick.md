# RVS-1 calibration report (mission M0)

Run 2026-11-10 11:43 UTC. 360 cases, 0 errors, 0.6 minutes on 3 processes.

Market data: BTCUSDT, ETHUSDT, 15m bars, development period only (4.5 years). The last 20% of each synthetic world plays the lockbox; the real lockbox was not touched.

## Result

Thresholds chosen: grade A at deflated Sharpe 0.95, grade B at 0.80, grade C at 0.50; weak-but-promising candidates are parked when their undeflated probability of a positive Sharpe is at least 0.90.

### Strategies with no edge

| Test set | Cases | Accepted (false positive) | Reached Core | Parked | Rejected |
|---|---|---|---|---|---|
| Random entries, real costs | 48 | 2.1% | 0.0% | 22.9% | 75.0% |
| Random entries, zero costs | 48 | 0.0% | 0.0% | 35.4% | 64.6% |
| Tuned library strategies on no-edge markets, real costs | 24 | 0.0% | 0.0% | 0.0% | 100.0% |
| Tuned library strategies on no-edge markets, zero costs | 24 | 4.2% | 0.0% | 33.3% | 62.5% |
| Best of many random strategies, real costs | 4 | 0.0% | 0.0% | 75.0% | 25.0% |
| Best of many random strategies, zero costs | 4 | 0.0% | 0.0% | 75.0% | 25.0% |

### Planted look-ahead leaks

16 cases across 4 leak types: 100.0% caught by G1, 0.0% accepted.

### Strategies with a real, planted edge (power)

Share that reached Component or Core. "Assumed trials" is how many configurations the researcher is taken to have tried before this one.

| True net Sharpe | History (years) | Assumed trials | Cases | Accepted | Core | Parked | Rejected |
|---|---|---|---|---|---|---|---|
| 0.5 | 2.0 | 1 | 8 | 37.5% | 37.5% | 12.5% | 50.0% |
| 0.5 | 2.0 | 20 | 8 | 12.5% | 0.0% | 0.0% | 87.5% |
| 0.5 | 4.5 | 1 | 8 | 25.0% | 12.5% | 62.5% | 12.5% |
| 0.5 | 4.5 | 20 | 8 | 12.5% | 0.0% | 37.5% | 50.0% |
| 0.5 | 5.0 | 1 | 8 | 25.0% | 12.5% | 62.5% | 12.5% |
| 0.5 | 5.0 | 20 | 8 | 0.0% | 0.0% | 12.5% | 87.5% |
| 1.0 | 2.0 | 1 | 8 | 50.0% | 50.0% | 50.0% | 0.0% |
| 1.0 | 2.0 | 20 | 8 | 12.5% | 0.0% | 50.0% | 37.5% |
| 1.0 | 4.5 | 1 | 8 | 62.5% | 62.5% | 37.5% | 0.0% |
| 1.0 | 4.5 | 20 | 8 | 50.0% | 0.0% | 50.0% | 0.0% |
| 1.0 | 5.0 | 1 | 8 | 37.5% | 12.5% | 62.5% | 0.0% |
| 1.0 | 5.0 | 20 | 8 | 37.5% | 0.0% | 62.5% | 0.0% |
| 1.5 | 2.0 | 1 | 8 | 50.0% | 50.0% | 50.0% | 0.0% |
| 1.5 | 2.0 | 20 | 8 | 62.5% | 0.0% | 12.5% | 25.0% |
| 1.5 | 4.5 | 1 | 8 | 62.5% | 37.5% | 37.5% | 0.0% |
| 1.5 | 4.5 | 20 | 8 | 87.5% | 62.5% | 12.5% | 0.0% |
| 1.5 | 5.0 | 1 | 8 | 62.5% | 50.0% | 37.5% | 0.0% |
| 1.5 | 5.0 | 20 | 8 | 50.0% | 25.0% | 50.0% | 0.0% |
| 2.0 | 2.0 | 1 | 8 | 100.0% | 87.5% | 0.0% | 0.0% |
| 2.0 | 2.0 | 20 | 8 | 50.0% | 12.5% | 37.5% | 12.5% |
| 2.0 | 4.5 | 1 | 8 | 87.5% | 75.0% | 12.5% | 0.0% |
| 2.0 | 4.5 | 20 | 8 | 75.0% | 62.5% | 25.0% | 0.0% |
| 2.0 | 5.0 | 1 | 8 | 75.0% | 75.0% | 25.0% | 0.0% |
| 2.0 | 5.0 | 20 | 8 | 100.0% | 62.5% | 0.0% | 0.0% |

## Threshold sweep

| Grade C | Grade B | Park at | Worst false-accept rate | Worst false-Core rate | Mined accepted | Power (Sharpe ≥ 1.5, ≥ 5 years) | Meets targets |
|---|---|---|---|---|---|---|---|
| 0.50 | 0.80 | 0.90 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.50 | 0.80 | 0.95 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.50 | 0.90 | 0.90 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.50 | 0.90 | 0.95 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.60 | 0.80 | 0.90 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.60 | 0.80 | 0.95 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.60 | 0.90 | 0.90 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.60 | 0.90 | 0.95 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.70 | 0.80 | 0.90 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.70 | 0.80 | 0.95 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.70 | 0.90 | 0.90 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.70 | 0.90 | 0.95 | 4.2% | 0.0% | 0.0% | 71.9% | yes |
| 0.80 | 0.80 | 0.90 | 2.1% | 0.0% | 0.0% | 68.8% | yes |
| 0.80 | 0.80 | 0.95 | 2.1% | 0.0% | 0.0% | 68.8% | yes |
| 0.80 | 0.90 | 0.90 | 2.1% | 0.0% | 0.0% | 68.8% | yes |
| 0.80 | 0.90 | 0.95 | 2.1% | 0.0% | 0.0% | 68.8% | yes |
| 0.90 | 0.90 | 0.90 | 2.1% | 0.0% | 0.0% | 62.5% | yes |
| 0.90 | 0.90 | 0.95 | 2.1% | 0.0% | 0.0% | 62.5% | yes |

## Targets

- No-edge strategies accepted: at most 5.0%; reaching Core: at most 0.5%.
- Data-mined winners accepted: at most 10.0%.
- Planted leaks caught by G1: 100%.
- Planted Sharpe ≥ 1.5 with ≥ 5 years accepted: at least 70.0%.

## How to read this

- A planted edge is an external signal with a known average net Sharpe on this data. Individual cases draw a random window and random signal noise, so their realised Sharpe varies around the true value, as a real strategy's would.
- Low power for weak edges and short histories is a property of the data, not a defect of the gates: a Sharpe of 0.5 needs about 25 years to show itself at 80% power.
- Rejected and parked are different outcomes. Parked candidates are kept and can return when more history exists.
