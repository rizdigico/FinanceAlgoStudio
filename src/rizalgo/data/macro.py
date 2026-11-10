"""Macro series from FRED.

WARNING: ``fred()`` returns the LATEST REVISION of a series as published today, not
point-in-time vintages. Revised series (GDP, payrolls, CPI, ...) therefore contain values
that were not known on their observation dates. Use it for unrevised market series (yields,
rates, indices) or with an explicit publication lag; anything else needs ALFRED vintages.
"""

from __future__ import annotations

import io
from pathlib import Path

import polars as pl

from rizalgo.core import config as _cfg
from rizalgo.data._http import Backoff, fetch, make_client

FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"


def macro_dir() -> Path:
    return Path(_cfg.data_dir()) / "macro"


def parse_fred_csv(data: bytes, series_id: str) -> pl.DataFrame:
    """Parse FRED's two-column CSV into (date: Date, value: Float64); '.' means missing."""
    raw = pl.read_csv(io.BytesIO(data), infer_schema=False)
    if raw.width < 2:
        raise ValueError(f"unexpected FRED csv for {series_id}: columns {raw.columns}")
    d, v = raw.columns[0], raw.columns[1]
    return raw.select(
        pl.col(d).str.to_date("%Y-%m-%d").alias("date"),
        pl.col(v)
        .str.strip_chars()
        .replace(".", None)
        .cast(pl.Float64, strict=False)
        .alias("value"),
    ).sort("date")


def fred(series_id: str, refresh: bool = False) -> pl.DataFrame:
    """Daily/weekly/monthly FRED series as (date, value), cached in ``data_dir()/macro/``.

    Latest revision only, NOT point-in-time (see the module docstring). ``refresh=True``
    re-downloads; otherwise the cached CSV is used when present.
    """
    series_id = series_id.strip().upper()
    if not series_id.replace("_", "").isalnum():
        raise ValueError(f"bad FRED series id {series_id!r}")
    path = macro_dir() / f"{series_id}.csv"
    if refresh or not path.exists():
        client = make_client(max_connections=1, read_timeout=60.0)
        try:
            res = fetch(
                client, FRED_CSV.format(series_id=series_id), Backoff(base=1.0, cap=30.0), 4
            )
        finally:
            client.close()
        if not res.ok or not res.body.strip():
            raise RuntimeError(f"FRED download failed for {series_id}: {res.error or res.status}")
        parse_fred_csv(res.body, series_id)  # validate before caching
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.tmp")
        tmp.write_bytes(res.body)
        tmp.replace(path)
    return parse_fred_csv(path.read_bytes(), series_id)
