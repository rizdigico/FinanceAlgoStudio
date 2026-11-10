# RizAlgoStudio: lab rules for AI sessions

This repo is a quant research lab. Its product is validated multi-strategy portfolios sized for
prop-firm evaluations. Read `docs/VALIDATION_STANDARD.md` before judging any strategy and
`docs/BUILD_PLAN.md` for the design rationale.

## Start of every session

```bash
bash scripts/bootstrap.sh   # rebuilds .venv from uv.lock, restores the data cache if storage is configured
.venv/bin/riz doctor        # must be all "ok" before any research
```

The container is ephemeral. Only what is committed and pushed survives; market data and model
artifacts live in the local `data/` cache (gitignored) and in external storage when configured.

## Rules that are never broken

1. **Lockbox.** Data from `configs/validation.yaml: lockbox.start` onward is sealed. Never load
   it except through `riz validate --open-lockbox` / `lab.validate(open_lockbox=True)`, which
   logs the unlock and allows one look per frozen configuration. Never pass `unlock=` yourself,
   never read the Parquet files directly to see that period, never tune anything on it.
2. **Ledger.** Every backtest of a new configuration goes through `rizalgo.lab.trial` or
   `rizalgo.lab.validate` (or the `riz backtest` / `riz validate` commands) so it is counted in
   `registry/trials.jsonl`. Do not call `engine.run_backtest` directly to evaluate ideas, and
   never delete or edit ledger lines.
3. **Mission card first (G0).** No runs under a mission until `missions/<id>/CARD.md` exists
   with the hypothesis, mechanism and search space written down (`riz mission new`).
4. **Thresholds are frozen.** `configs/validation.yaml` changes only with a version bump and a
   written reason in `docs/VALIDATION_STANDARD.md`, and never in the same change as a strategy
   that benefits from it.
5. **Causality.** A strategy's signal at bar i may use bars 0..i only. External inputs go
   through `ctx.aux` as point-in-time arrays. Gate G1 tests this; do not work around a failure.
6. **Report failures as plainly as successes.** A mission that finds no edge is a valid result.
   Never describe a Park or Reject as a pass, never drop failed variants from a write-up, and
   say which checks were not run.
7. **Costs come from `configs/costs.yaml`.** Do not lower them to rescue a strategy. They are
   corrected only from measured live fills (gate G8), with the evidence recorded. Exploration
   may use `lab.scan`, which runs configurations at reduced cost multiples (0 = gross) to map
   where a gross edge exists and how much cost it can bear (the owner's instruction). A scan
   result is never a verdict: nothing is an edge until `validate` passes it at full costs.
8. **Secrets** (API keys, broker logins) never go in git, mission notes or chat. Use the
   environment's credential form or a gitignored `.env`.
9. **Prop-firm rules** in `configs/propfirms/*.yaml` carry a `source.verified` flag and date.
   Re-check the firm's own page before relying on a file marked unverified or stale.

## Working conventions

- Python 3.12, `uv` for dependencies, `ruff` for lint and format, `pytest` for tests.
- Run `.venv/bin/python -m pytest -q` and `.venv/bin/ruff check src tests` before committing.
- New strategies subclass `rizalgo.strategies.base.Strategy`, size with `vol_target_units`, and
  are registered in `rizalgo/strategies/library.py` (or live in the mission folder while
  exploratory).
- One mission per idea family. Notes go in the mission card's log; verdicts are written by the
  gauntlet to `missions/<id>/verdicts/`.
- Knowledge cutoff caution: ideas an AI proposes may reflect knowledge of market history up to
  its training cutoff. The lockbox includes all data after mid-2026 for that reason.

## Data sources and keys

| Instruments | Source | Notes |
|---|---|---|
| FX, gold, silver, oil | London Strategic Edge (`LSE_API_KEY` in the gitignored `.env`) | Mid prices; 12.5M rows a day on the free plan, so a full backfill takes days. The downloader stops at 85% of the budget and resumes after 00:00 UTC |
| Index CFDs | HistData | Bid only; DE40 has a quarantined gap 2020-06 to 2023-12 |
| Crypto perpetuals | Binance bulk archive | Trade bars |
| US30 | Dukascopy, polite mode only | Above about one request every 3 seconds this machine gets blocked |

Mid-price and bid-only sources get a modelled spread from `configs/costs.yaml`. Read
`docs/data/QA_REPORT.md` before trusting an instrument. The `.env` file does not survive the
container: if `LSE_API_KEY` is missing, ask the owner to supply it through the credential form.

## Delegation

The main session orchestrates, reviews and does final fixes. Bulk building and research work
goes to subagents launched with `model: "sonnet"` and `effort: "high"` (the owner's standing
instruction, to keep usage down). Give each one a self-contained brief, a disjoint set of files,
and no git access; review and test what comes back before committing it.

## Map

| Path | What |
|---|---|
| `src/rizalgo/engine` | Event-driven simulator, pessimistic fills, costs |
| `src/rizalgo/validation` | RVS-1 gates, statistics, ledger, calibration |
| `src/rizalgo/propsim` | Prop-firm rule engine, Monte Carlo, sizing optimiser |
| `src/rizalgo/portfolio` | Equal-risk construction, clusters, stressed correlations |
| `src/rizalgo/data` | Vendors, Parquet store, QA, lockbox enforcement |
| `src/rizalgo/live` | Broker interface, paper broker, live-vs-backtest reconciliation |
| `configs/` | Instruments, costs, validation thresholds, prop-firm programmes |
| `missions/`, `registry/` | Research record and the trial ledger |
