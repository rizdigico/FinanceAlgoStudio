from __future__ import annotations

import hashlib

import polars as pl
import yaml

from rizalgo.data import binance, manifest, store

from .conftest import make_frame


def test_update_writes_hashes_rows_and_ranges(data_env):
    store.write_bars("EURUSD", make_frame("2019-12-31T23:50:00", 20))
    store.write_bars("BTCUSDT", make_frame("2021-05-01T00:00:00", 7))
    binance.write_funding(
        "BTCUSDT",
        pl.DataFrame({"ts": [1_600_000_000_000_000_000], "rate": [0.0001]}).with_columns(
            pl.col("ts").cast(pl.Datetime("ns")).dt.replace_time_zone("UTC")
        ),
    )
    doc = manifest.update()
    path = data_env / "manifest.yaml"
    assert path.exists() and yaml.safe_load(path.read_text()) == doc
    files = doc["files"]
    assert set(files) == {
        "bars/EURUSD/1m/2019.parquet",
        "bars/EURUSD/1m/2020.parquet",
        "bars/BTCUSDT/1m/2021.parquet",
        "funding/BTCUSDT.parquet",
    }
    e = files["bars/EURUSD/1m/2019.parquet"]
    p = data_env / "bars" / "EURUSD" / "1m" / "2019.parquet"
    assert e["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
    assert e["rows"] == 10
    assert e["first_ts"] == "2019-12-31T23:50:00Z" and e["last_ts"] == "2019-12-31T23:59:00Z"
    assert e["bytes"] == p.stat().st_size
    assert doc["symbols"]["EURUSD"] == {
        "rows": 20,
        "first_ts": "2019-12-31T23:50:00Z",
        "last_ts": "2020-01-01T00:09:00Z",
        "bytes": sum(files[f"bars/EURUSD/1m/{y}.parquet"]["bytes"] for y in (2019, 2020)),
        "files": 2,
    }
    assert manifest.update()["files"] == files  # stable when nothing changed


def test_data_hash_is_stable_order_free_and_tracks_changes(data_env):
    store.write_bars("EURUSD", make_frame("2020-01-01T00:00:00", 50, seed=1))
    store.write_bars("GBPUSD", make_frame("2020-01-01T00:00:00", 50, seed=2))
    h = manifest.data_hash(["EURUSD", "GBPUSD"])
    assert len(h) == 16 and int(h, 16) >= 0
    assert manifest.data_hash(["GBPUSD", "EURUSD"]) == h
    assert manifest.data_hash(["EURUSD"]) != h
    manifest.update()
    assert manifest.data_hash(["EURUSD", "GBPUSD"]) == h  # same with or without a manifest
    store.write_bars("GBPUSD", make_frame("2020-01-02T00:00:00", 5, seed=3))
    h2 = manifest.data_hash(["EURUSD", "GBPUSD"])
    assert h2 != h  # stale manifest entries are not trusted once the file changed
    assert manifest.data_hash(["EURUSD"]) == manifest.data_hash(["EURUSD"])
