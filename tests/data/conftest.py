"""Fixtures for the data-layer tests: an isolated data dir, registry dir and lockbox date."""

from __future__ import annotations

import datetime as dt

import numpy as np
import polars as pl
import pytest

from rizalgo.core import config as cfg

LOCKBOX = "2024-07-01"
NS_MIN = 60 * 10**9


def ns(s: str) -> int:
    d = dt.datetime.fromisoformat(s).replace(tzinfo=dt.UTC)
    return int((d - dt.datetime(1970, 1, 1, tzinfo=dt.UTC)).total_seconds()) * 10**9


def make_frame(
    start: str,
    n: int,
    *,
    step_min: int = 1,
    price: float = 1.1,
    spread: float = 0.0002,
    seed: int = 0,
    vol: float = 1e-4,
    ts: np.ndarray | None = None,
) -> pl.DataFrame:
    """A clean random-walk bid/ask frame in the store schema (ts as int64 ns)."""
    rng = np.random.default_rng(seed)
    if ts is None:
        ts = ns(start) + np.arange(n, dtype=np.int64) * step_min * NS_MIN
    n = len(ts)
    c = price * np.exp(np.cumsum(rng.normal(0, vol, n)))
    o = np.concatenate(([price], c[:-1]))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, vol / 2, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, vol / 2, n)))
    half = spread / 2
    return pl.DataFrame(
        {
            "ts": ts,
            "bid_open": o - half,
            "bid_high": h - half,
            "bid_low": l - half,
            "bid_close": c - half,
            "ask_open": o + half,
            "ask_high": h + half,
            "ask_low": l + half,
            "ask_close": c + half,
            "volume": rng.uniform(1, 10, n),
        }
    )


def weekday_minutes(start: str, days: int) -> np.ndarray:
    """Minute timestamps for Monday-Friday only, ``days`` calendar days from ``start``."""
    t0 = ns(start)
    ts = t0 + np.arange(days * 1440, dtype=np.int64) * NS_MIN
    dow = (ts // (86_400 * 10**9) + 3) % 7  # 0 = Monday
    return ts[dow < 5]


@pytest.fixture
def data_env(tmp_path, monkeypatch):
    """Point data_dir() and registry_dir() at tmp dirs and pin the lockbox date."""
    data = tmp_path / "data"
    reg = tmp_path / "registry"
    data.mkdir()
    reg.mkdir()
    monkeypatch.setenv("RIZ_DATA", str(data))
    monkeypatch.setattr(cfg, "registry_dir", lambda: reg)
    monkeypatch.setattr(cfg, "validation_config", lambda: {"lockbox": {"start": LOCKBOX}})
    return data
