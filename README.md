# FinanceAlgoStudio

A finance CPU/GPU-only quant research lab. It produces validated multi-strategy portfolios sized for
prop-firm evaluations.

| Part | Where | What it does |
|---|---|---|
| Engine | `src/rizalgo/engine` | Event-driven simulator with pessimistic fills and per-instrument costs |
| RVS-1 | `src/rizalgo/validation` | The fixed validation standard: gates, statistics, trial ledger, calibration |
| PropSim | `src/rizalgo/propsim` | Prop-firm rule engine, Monte Carlo, position-size optimiser |
| Portfolio | `src/rizalgo/portfolio` | Equal-risk construction with cluster caps and stressed correlations |
| Data | `src/rizalgo/data` | Vendor downloads, Parquet store, quality checks, sealed lockbox |

## Quick start

```bash
bash scripts/bootstrap.sh
```

```bash
.venv/bin/riz doctor
```

```bash
.venv/bin/riz mission new m1-demo --title "Trend on EURUSD"
```

```bash
.venv/bin/riz backtest m1-demo trend_ema --symbols EURUSD --freq 1h
```

```bash
.venv/bin/riz validate m1-demo trend_ema --symbols EURUSD --freq 1h
```

## Documents

- `docs/VALIDATION_STANDARD.md`: the standard as implemented (authoritative)
- `docs/CALIBRATION_REPORT.md`: its measured false-positive rate and power
- `docs/BUILD_PLAN.md`: design rationale and research behind it
- `docs/propsim/FIRMS.md`: prop-firm programmes, verification status, automation policy
- `docs/data/QA_REPORT.md`: data quality by instrument
- `CLAUDE.md`: rules every AI session in this repo follows

The container this runs in is ephemeral. Code, configs and the research record live in git;
market data lives in `data/` (not in git) and, when configured, in a private storage repo.
