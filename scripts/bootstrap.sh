#!/usr/bin/env bash
# Rebuild the lab's environment in a fresh container. Safe to run repeatedly.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== toolchain"
uv sync --python 3.12 --extra full --quiet
.venv/bin/python -c "import torch, numba, polars; print('python env ok: torch', torch.__version__)"

echo "== data cache"
mkdir -p data/logs
if [ -n "${HF_DATASET_REPO:-}" ]; then
  .venv/bin/riz data sync pull || echo "data sync failed; continuing with whatever is on disk"
else
  echo "HF_DATASET_REPO not set: no durable data store configured."
fi
if [ -z "$(ls -A data/bars 2>/dev/null)" ]; then
  echo "No market data on disk. Pull a starter set with:"
  echo "  .venv/bin/riz data pull --symbols EURUSD,XAUUSD,US500,BTCUSDT --start 2015-01-01"
fi

if [ ! -f .env ] && [ -z "${LSE_API_KEY:-}" ]; then
  echo "No LSE_API_KEY: FX, metal and oil downloads will not run until the key is supplied."
fi

echo "== health"
.venv/bin/riz doctor || true
