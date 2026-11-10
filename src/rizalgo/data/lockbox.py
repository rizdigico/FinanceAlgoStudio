"""The lockbox: a sealed holdout that the loader refuses to hand out without a logged token.

The lockbox start is one global UTC date (``validation.yaml: lockbox.start``, default
2024-07-01). ``rizalgo.data.store.load_bars`` never returns a bar at or after it unless it is
given a token created by :func:`unlock`. Every unlock is appended to
``registry/lockbox_unlocks.jsonl`` with the time, the symbols, the config hash of the strategy
that asked and the reason, so the number of looks at the holdout is on the record.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import uuid
from pathlib import Path

from rizalgo.core import config as _cfg

DEFAULT_LOCKBOX_START = "2024-07-01"
LOG_NAME = "lockbox_unlocks.jsonl"


class LockboxError(PermissionError):
    """Raised when lockbox data is requested without a valid token."""


def lockbox_start() -> dt.datetime:
    """Lockbox start as a timezone-aware UTC datetime (midnight of the configured date)."""
    raw: object = DEFAULT_LOCKBOX_START
    try:
        cfg = _cfg.validation_config()
        raw = (cfg.get("lockbox") or {}).get("start") or DEFAULT_LOCKBOX_START
    except (FileNotFoundError, AttributeError, TypeError):
        raw = DEFAULT_LOCKBOX_START
    if isinstance(raw, dt.datetime):
        d = raw
    elif isinstance(raw, dt.date):
        d = dt.datetime(raw.year, raw.month, raw.day)
    else:
        d = dt.datetime.fromisoformat(str(raw).strip())
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.UTC)
    return d.astimezone(dt.UTC)


def lockbox_start_ns() -> int:
    """Lockbox start in nanoseconds since the Unix epoch (UTC)."""
    d = lockbox_start()
    epoch = dt.datetime(1970, 1, 1, tzinfo=dt.UTC)
    delta = d - epoch
    return (delta.days * 86_400 + delta.seconds) * 1_000_000_000 + delta.microseconds * 1_000


def _log_path() -> Path:
    return Path(_cfg.registry_dir()) / LOG_NAME


def unlock(symbols: list[str], config_hash: str, reason: str) -> str:
    """Record a look at the lockbox and return the token that authorises it.

    ``symbols`` are the instruments the token covers, ``config_hash`` identifies the frozen
    strategy configuration being scored, ``reason`` is free text for the audit trail.
    """
    if isinstance(symbols, str):
        symbols = [symbols]
    symbols = [str(s) for s in symbols]
    if not symbols:
        raise ValueError("unlock() needs at least one symbol")
    if not str(config_hash).strip():
        raise ValueError("unlock() needs the config hash of the strategy being scored")
    if not str(reason).strip():
        raise ValueError("unlock() needs a reason")
    token = uuid.uuid4().hex
    rec = {
        "utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "token": token,
        "symbols": symbols,
        "config_hash": str(config_hash),
        "reason": str(reason),
    }
    path = _log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    line = (json.dumps(rec, sort_keys=True) + "\n").encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(fd, line)
    finally:
        os.close(fd)
    return token


def unlock_log() -> list[dict]:
    """Every unlock ever recorded, oldest first."""
    path = _log_path()
    if not path.exists():
        return []
    out: list[dict] = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(rec, dict):
                out.append(rec)
    return out


def _find(token: object) -> dict:
    if not isinstance(token, str) or not token:
        raise LockboxError("lockbox token is missing or not a string")
    for rec in unlock_log():
        if rec.get("token") == token:
            return rec
    raise LockboxError("unknown lockbox token; create one with rizalgo.data.lockbox.unlock()")


def validate(token: str, symbol: str) -> dict:
    """Return the unlock record for ``token``; raise LockboxError if it does not cover ``symbol``."""
    rec = _find(token)
    if symbol not in (rec.get("symbols") or []):
        raise LockboxError(
            f"lockbox token does not cover {symbol!r} (it covers {rec.get('symbols')})"
        )
    return rec


def validate_any(token: str) -> dict:
    """Return the unlock record for ``token`` whatever symbols it covers.

    Used only for currency-conversion rates (``rizalgo.data.fx``): scoring a EUR-quoted
    instrument inside the lockbox needs EURUSD for the same dates, and that is not a look at
    a strategy's own data.
    """
    return _find(token)
