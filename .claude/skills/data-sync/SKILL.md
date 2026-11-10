---
name: data-sync
description: Pull, check, and persist market data for RizAlgoStudio. Use at session start when data is missing, when adding instruments or history, or before ending a session that downloaded new data.
---

# Market data

- What is on disk: `.venv/bin/riz data status`
- Download or extend (resumable; sources and their limits are in `CLAUDE.md` and `data/README.md`;
  the FX source has a daily row limit, so add `--lse-wait` to a detached run to let it resume itself):
  ```bash
  .venv/bin/riz data pull --symbols EURUSD,XAUUSD --start 2015-01-01
  ```
  For long backfills run it detached and check the log:
  ```bash
  setsid nohup .venv/bin/python -m rizalgo.data.pull --start 2015-01-01 --lse-wait > data/logs/backfill.log 2>&1 &
  ```
- Quality checks after every pull: `.venv/bin/riz data qa` (writes `docs/data/QA_REPORT.md`).
  Do not research on an instrument whose QA has hard errors.
- New instruments: add to `configs/instruments.yaml` and costs to `configs/costs.yaml` first.
  Check the vendor's price scale against a known price level.
- Persist the cache (needs `HF_DATASET_REPO` set and a Hugging Face token configured):
  `.venv/bin/riz data sync push` before the session ends, `.venv/bin/riz data sync pull` in a
  new one. Vendor data is licensed for own use only: the storage repo must be private.

The lockbox period is downloaded and stored like any other data, but the loader will not serve
it without a logged unlock. Do not read those Parquet files directly.
