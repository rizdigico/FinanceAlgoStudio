"""Data manifest: a hash for every stored parquet file, and a short hash to stamp backtests.

``update()`` writes ``data_dir()/manifest.yaml`` (``data/manifest.yaml`` in the repo, the one
file under ``data/`` besides the README that is tracked by git). ``data_hash(symbols)``
returns a short stable digest of those symbols' bar files as they are on disk right now.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import os
from pathlib import Path

import polars as pl
import yaml

from rizalgo.core import config as _cfg
from rizalgo.data import store

MANIFEST_NAME = "manifest.yaml"


def manifest_path() -> Path:
    return Path(_cfg.data_dir()) / MANIFEST_NAME


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _iso(ts) -> str | None:
    return None if ts is None else ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def load() -> dict:
    p = manifest_path()
    if not p.exists():
        return {}
    with open(p) as f:
        return yaml.safe_load(f) or {}


def _entry(path: Path, rel: str, cache: dict) -> dict:
    """Manifest entry for one parquet file; the sha is reused when size and mtime are unchanged."""
    st = path.stat()
    old = cache.get(rel)
    if old and old.get("bytes") == st.st_size and old.get("mtime_ns") == st.st_mtime_ns:
        return old
    stats = (
        pl.scan_parquet(path)
        .select(
            pl.col("ts").min().alias("first"), pl.col("ts").max().alias("last"), pl.len().alias("n")
        )
        .collect()
    )
    return {
        "sha256": _sha256(path),
        "rows": int(stats["n"][0]),
        "first_ts": _iso(stats["first"][0]),
        "last_ts": _iso(stats["last"][0]),
        "bytes": st.st_size,
        "mtime_ns": st.st_mtime_ns,
    }


def _bar_entries(symbol: str, cache: dict) -> dict[str, dict]:
    root = Path(_cfg.data_dir())
    out = {}
    for p in store.year_files(symbol):
        rel = p.relative_to(root).as_posix()
        out[rel] = _entry(p, rel, cache)
    return out


def update() -> dict:
    """Rescan the store and rewrite the manifest. Returns the manifest as a dict."""
    root = Path(_cfg.data_dir())
    cache = (load().get("files")) or {}
    files: dict[str, dict] = {}
    symbols: dict[str, dict] = {}
    for sym in store.stored_symbols():
        entries = _bar_entries(sym, cache)
        files.update(entries)
        vals = list(entries.values())
        symbols[sym] = {
            "rows": sum(e["rows"] for e in vals),
            "first_ts": min(e["first_ts"] for e in vals),
            "last_ts": max(e["last_ts"] for e in vals),
            "bytes": sum(e["bytes"] for e in vals),
            "files": len(vals),
        }
    funding_dir = root / "funding"
    if funding_dir.is_dir():
        for p in sorted(funding_dir.glob("*.parquet")):
            rel = p.relative_to(root).as_posix()
            files[rel] = _entry(p, rel, cache)
    doc = {
        "generated_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": "sha256 of every stored parquet file; vendor data itself is not in git",
        "symbols": symbols,
        "files": files,
    }
    path = manifest_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with open(tmp, "w") as f:
        yaml.safe_dump(doc, f, sort_keys=True, default_flow_style=False)
    tmp.replace(path)
    return doc


def data_hash(symbols: list[str]) -> str:
    """Short stable hash (16 hex chars) over the bar files of ``symbols`` as they are on disk.

    Order of ``symbols`` does not matter. The digest covers each file's relative path and
    sha256, so any change to the data a backtest read changes the stamp.
    """
    if isinstance(symbols, str):
        symbols = [symbols]
    cache = (load().get("files")) or {}
    h = hashlib.sha256()
    for sym in sorted(set(symbols)):
        entries = _bar_entries(sym, cache)
        h.update(f"{sym}\n".encode())
        for rel in sorted(entries):
            h.update(f"{rel}:{entries[rel]['sha256']}\n".encode())
    return h.hexdigest()[:16]
