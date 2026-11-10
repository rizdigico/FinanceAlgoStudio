from __future__ import annotations

import datetime as dt
import json

import pytest

from rizalgo.core import config as cfg
from rizalgo.data import lockbox
from rizalgo.data.lockbox import LockboxError

from .conftest import ns


def test_default_when_config_missing(data_env, monkeypatch):
    def boom():
        raise FileNotFoundError("validation.yaml")

    monkeypatch.setattr(cfg, "validation_config", boom)
    assert lockbox.lockbox_start_ns() == ns("2024-07-01T00:00:00")
    monkeypatch.setattr(cfg, "validation_config", lambda: {})
    assert lockbox.lockbox_start_ns() == ns("2024-07-01T00:00:00")


def test_start_from_config_string_or_date(data_env, monkeypatch):
    monkeypatch.setattr(cfg, "validation_config", lambda: {"lockbox": {"start": "2023-01-01"}})
    assert lockbox.lockbox_start_ns() == ns("2023-01-01T00:00:00")
    monkeypatch.setattr(
        cfg, "validation_config", lambda: {"lockbox": {"start": dt.date(2022, 6, 1)}}
    )
    assert lockbox.lockbox_start_ns() == ns("2022-06-01T00:00:00")


def test_repo_config_lockbox_is_2024_07_01():
    # the real configs/validation.yaml (or the default when it is absent)
    assert lockbox.lockbox_start_ns() == ns("2024-07-01T00:00:00")


def test_unlock_validate_log(data_env):
    assert lockbox.unlock_log() == []
    t1 = lockbox.unlock(["EURUSD"], "h1", "first")
    t2 = lockbox.unlock(["BTCUSDT", "ETHUSDT"], "h2", "second")
    assert t1 != t2 and len(t1) == 32 and int(t1, 16) >= 0
    assert lockbox.validate(t1, "EURUSD")["config_hash"] == "h1"
    assert lockbox.validate(t2, "ETHUSDT")["reason"] == "second"
    with pytest.raises(LockboxError):
        lockbox.validate(t1, "BTCUSDT")
    with pytest.raises(LockboxError):
        lockbox.validate("deadbeef", "EURUSD")
    with pytest.raises(LockboxError):
        lockbox.validate(None, "EURUSD")
    assert lockbox.validate_any(t2)["symbols"] == ["BTCUSDT", "ETHUSDT"]
    with pytest.raises(LockboxError):
        lockbox.validate_any("deadbeef")
    log = lockbox.unlock_log()
    assert [r["token"] for r in log] == [t1, t2]
    path = data_env.parent / "registry" / "lockbox_unlocks.jsonl"
    lines = path.read_text().strip().splitlines()
    assert len(lines) == 2
    assert set(json.loads(lines[0])) == {"utc", "token", "symbols", "config_hash", "reason"}


def test_unlock_requires_symbols_hash_reason(data_env):
    with pytest.raises(ValueError):
        lockbox.unlock([], "h", "r")
    with pytest.raises(ValueError):
        lockbox.unlock(["EURUSD"], "", "r")
    with pytest.raises(ValueError):
        lockbox.unlock(["EURUSD"], "h", " ")
    assert lockbox.unlock_log() == []
