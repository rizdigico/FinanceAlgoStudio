#!/usr/bin/env bash
# Reproduce the whole atlas (discovery data only). At most 2 worker processes at a time.
# Usage: bash missions/g1-xauusd/atlas/scripts/run_all.sh   (from the repo root; uses .venv)
set -euo pipefail
cd "$(dirname "$0")"
PY=../../../../.venv/bin/python
$PY a00_checks.py
( $PY a01_time.py > /dev/null ) & ( $PY a02_serial.py > /dev/null ) ; wait
( $PY a03_vol.py > /dev/null ) & ( $PY a04_levels.py > /dev/null ) ; wait
( $PY a05_fvg.py > /dev/null ) & ( $PY a06_news.py > /dev/null ) ; wait
( $PY a07_cross.py > /dev/null ) & ( $PY a08_days.py > /dev/null ) ; wait
$PY a09_sizes.py > /dev/null
$PY a10_multiple_testing.py > /dev/null
$PY build_atlas.py
