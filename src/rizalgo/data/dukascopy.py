"""Dukascopy 1-minute candle downloader (BID and ASK sides) and bar builder.

Source files
------------
``https://datafeed.dukascopy.com/datafeed/{VENDOR_SYMBOL}/{YYYY}/{MM0}/{DD}/{SIDE}_candles_min_1.bi5``

* ``MM0`` is the ZERO-BASED month (January = 00); ``SIDE`` is ``BID`` or ``ASK``.
* The body is LZMA. Decompressed it is a run of 24-byte big-endian records ``>5if``:
  (seconds from 00:00 UTC of the day, open, CLOSE, LOW, HIGH, volume). Prices are integers,
  divided by ``instrument.price_scale``. A full day has 1440 records.

Raw cache (resumable)
---------------------
``data_dir()/raw/dukascopy/{VENDOR_SYMBOL}/{YYYY}/{MM}/{DD}_{SIDE}.bi5`` with ``MM`` the
calendar month (01-12). A day the server has nothing for (404 or an empty body) gets a
zero-byte ``{DD}_{SIDE}.empty`` marker so reruns skip it. Markers are only written for days
at least ``EMPTY_MARKER_MIN_AGE_DAYS`` old, so a day that is merely not published yet is
retried. The current (incomplete) UTC day is never downloaded.

Dead-minute rule
----------------
The vendor writes a record for every minute of the day, including when the market is shut.
Checked on real files (FX, metals, index and energy CFDs): a minute with no ticks has
volume exactly 0 on BOTH sides and a flat candle carrying the last price forward; no
zero-volume record had a moving price. A quiet-but-open minute has volume > 0 even when the
candle is flat. So a minute is kept iff ``bid_volume > 0 or ask_volume > 0``. That removes
weekends, holidays and closed sessions without touching real quiet minutes.

Stored ``volume`` is ``bid_volume + ask_volume`` in vendor units (quoted size, not traded
volume; CFD "volume" is not exchange volume).
"""

from __future__ import annotations

import datetime as dt
import json
import lzma
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl

from rizalgo.core import config as _cfg
from rizalgo.core.types import NS_PER_DAY, NS_PER_SEC
from rizalgo.data import store
from rizalgo.data._http import Backoff, PoliteGate, ThrottleStop, fetch, make_client

BASE_URL = "https://datafeed.dukascopy.com/datafeed"
SIDES = ("BID", "ASK")
RECORD = np.dtype(
    [
        ("t", ">i4"),
        ("open", ">i4"),
        ("close", ">i4"),
        ("low", ">i4"),
        ("high", ">i4"),
        ("vol", ">f4"),
    ]
)
EMPTY_MARKER_MIN_AGE_DAYS = 3
_EPOCH = dt.date(1970, 1, 1)

Log = Callable[[str], None]


# --------------------------------------------------------------------------- pure helpers


def candle_url(vendor_symbol: str, day: dt.date, side: str) -> str:
    """URL of one day's 1-minute candle file. The month in the path is zero-based."""
    return (
        f"{BASE_URL}/{vendor_symbol}/{day.year}/{day.month - 1:02d}/{day.day:02d}/"
        f"{side}_candles_min_1.bi5"
    )


def decode_bi5(body: bytes) -> np.ndarray:
    """Decompress one candle file into a structured array (fields t, open, close, low, high, vol).

    Integer prices are returned unscaled. Raises ValueError on a corrupt body.
    """
    if not body:
        return np.empty(0, dtype=RECORD)
    try:
        raw = lzma.decompress(body)
    except lzma.LZMAError as e:
        raise ValueError(f"bi5 body is not valid LZMA: {e}") from e
    if len(raw) % RECORD.itemsize:
        raise ValueError(f"bi5 payload of {len(raw)} bytes is not a multiple of {RECORD.itemsize}")
    return np.frombuffer(raw, dtype=RECORD)


def day_start_ns(day: dt.date) -> int:
    return (day - _EPOCH).days * NS_PER_DAY


def build_frame(
    days: list[tuple[dt.date, np.ndarray, np.ndarray]], price_scale: float
) -> tuple[pl.DataFrame, dict[str, int]]:
    """Join decoded BID and ASK records of several days into store-schema bars.

    ``days`` holds (day, bid_records, ask_records). Returns the frame and counters:
    ``raw_minutes`` (joined records), ``dead_minutes`` (dropped: zero volume on both sides),
    ``one_sided_days`` (a side missing; the day is dropped).
    """
    info = {"raw_minutes": 0, "dead_minutes": 0, "one_sided_days": 0}
    bid_parts: list[pl.DataFrame] = []
    ask_parts: list[pl.DataFrame] = []
    for day, bid, ask in days:
        if len(bid) == 0 and len(ask) == 0:
            continue
        if len(bid) == 0 or len(ask) == 0:
            info["one_sided_days"] += 1
            continue
        base = day_start_ns(day)
        for rec, prefix, parts in ((bid, "bid", bid_parts), (ask, "ask", ask_parts)):
            t = rec["t"].astype(np.int64)
            keep = (t >= 0) & (t < 86_400)
            r = rec[keep]
            parts.append(
                pl.DataFrame(
                    {
                        "ts": base + t[keep] * NS_PER_SEC,
                        f"{prefix}_open": r["open"].astype(np.float64) / price_scale,
                        f"{prefix}_high": r["high"].astype(np.float64) / price_scale,
                        f"{prefix}_low": r["low"].astype(np.float64) / price_scale,
                        f"{prefix}_close": r["close"].astype(np.float64) / price_scale,
                        f"{prefix}_vol": r["vol"].astype(np.float64),
                    }
                )
            )
    if not bid_parts:
        return pl.DataFrame(schema=store.SCHEMA), info
    bid_df = pl.concat(bid_parts).unique(subset="ts", keep="last")
    ask_df = pl.concat(ask_parts).unique(subset="ts", keep="last")
    joined = bid_df.join(ask_df, on="ts", how="inner")
    info["raw_minutes"] = joined.height
    live = joined.filter((pl.col("bid_vol") > 0) | (pl.col("ask_vol") > 0))
    info["dead_minutes"] = joined.height - live.height
    out = (
        live.with_columns(
            (pl.col("bid_vol") + pl.col("ask_vol")).alias("volume"),
            pl.col("ts").cast(pl.Datetime("ns")).dt.replace_time_zone("UTC"),
        )
        .select(store.COLUMNS)
        .sort("ts")
    )
    return out, info


# --------------------------------------------------------------------------- cache


def raw_root(vendor_symbol: str) -> Path:
    return Path(_cfg.data_dir()) / "raw" / "dukascopy" / vendor_symbol


def month_dir(vendor_symbol: str, year: int, month: int) -> Path:
    return raw_root(vendor_symbol) / f"{year}" / f"{month:02d}"


def cache_path(vendor_symbol: str, day: dt.date, side: str) -> Path:
    return month_dir(vendor_symbol, day.year, day.month) / f"{day.day:02d}_{side}.bi5"


def empty_marker(vendor_symbol: str, day: dt.date, side: str) -> Path:
    return month_dir(vendor_symbol, day.year, day.month) / f"{day.day:02d}_{side}.empty"


def _write_atomic(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_bytes(body)
    tmp.replace(path)


def _read_cached(vendor_symbol: str, day: dt.date, side: str) -> np.ndarray:
    p = cache_path(vendor_symbol, day, side)
    if not p.exists():
        return np.empty(0, dtype=RECORD)
    return decode_bi5(p.read_bytes())


# --------------------------------------------------------------------------- download


def _to_date(x: str | dt.date | dt.datetime | None) -> dt.date | None:
    if x is None:
        return None
    if isinstance(x, dt.datetime):
        return x.astimezone(dt.UTC).date() if x.tzinfo else x.date()
    if isinstance(x, dt.date):
        return x
    return dt.datetime.fromisoformat(str(x).strip()).date()


def _months(start: dt.date, end: dt.date, newest_first: bool) -> Iterator[tuple[int, int]]:
    out = []
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return iter(reversed(out) if newest_first else out)


def _month_days(
    year: int, month: int, start: dt.date, end: dt.date, skip_saturdays: bool = False
) -> list[dt.date]:
    d = max(dt.date(year, month, 1), start)
    nxt = dt.date(year + 1, 1, 1) if month == 12 else dt.date(year, month + 1, 1)
    last = min(nxt - dt.timedelta(days=1), end)
    out = []
    while d <= last:
        if not (skip_saturdays and d.weekday() == 5):
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def _fetch_day(
    client,
    backoff: Backoff | None,
    vendor_symbol: str,
    day: dt.date,
    side: str,
    today: dt.date,
    gate: PoliteGate | None = None,
):
    """Download one file into the cache. Returns (outcome, bytes, tries);

    outcome is 'data', 'empty' or 'failed'. With ``gate`` (polite mode) the request is paced
    and throttling raises ``ThrottleStop`` instead of being retried here."""
    url = candle_url(vendor_symbol, day, side)
    res = gate.request(client, url) if gate is not None else fetch(client, url, backoff)
    if res.ok and res.body:
        try:
            rec = decode_bi5(res.body)
        except ValueError:
            return "failed", 0, res.tries
        if len(rec):
            _write_atomic(cache_path(vendor_symbol, day, side), res.body)
            return "data", len(res.body), res.tries
    if res.missing or res.ok:  # 404, empty body, or a valid file with no records
        if (today - day).days >= EMPTY_MARKER_MIN_AGE_DAYS:
            _write_atomic(empty_marker(vendor_symbol, day, side), b"")
        return "empty", 0, res.tries
    return "failed", 0, res.tries


def build_month(symbol: str, year: int, month: int) -> dict[str, int]:
    """(Re)build one month of bars from the raw cache and merge it into the store."""
    inst = _cfg.instrument(symbol)
    vs = inst.vendor_symbol
    d = month_dir(vs, year, month)
    days: list[tuple[dt.date, np.ndarray, np.ndarray]] = []
    if d.is_dir():
        day_numbers = sorted({int(p.name[:2]) for p in d.glob("*.bi5")})
        for dn in day_numbers:
            day = dt.date(year, month, dn)
            bid = _read_cached(vs, day, "BID")
            ask = _read_cached(vs, day, "ASK")
            days.append((day, bid, ask))
    frame, info = build_frame(days, inst.price_scale)
    if frame.height:
        store.write_bars(symbol, frame)
    info["rows"] = frame.height
    info["n_files"] = len(list(d.glob("*.bi5"))) if d.is_dir() else 0
    if d.is_dir():
        (d / ".built").write_text(json.dumps(info))
    return info


def _built_marker_ok(vendor_symbol: str, year: int, month: int) -> bool:
    d = month_dir(vendor_symbol, year, month)
    marker = d / ".built"
    if not marker.exists():
        return False
    try:
        info = json.loads(marker.read_text())
    except (json.JSONDecodeError, OSError):
        return False
    return info.get("n_files") == len(list(d.glob("*.bi5")))


def download(
    symbol: str,
    start: str | dt.date,
    end: str | dt.date | None = None,
    workers: int = 4,
    *,
    newest_first: bool = True,
    skip_saturdays: bool = True,
    log: Log | None = None,
    polite: bool = False,
    delay: float = 1.5,
    penalty: float = 300.0,
    max_strikes: int = 3,
) -> dict:
    """Download BID and ASK 1-minute candles for ``symbol`` and build bars into the store.

    ``start`` and ``end`` are calendar dates, both INCLUSIVE; ``end`` defaults to yesterday
    (UTC) and is clamped to it, because the current day is incomplete. Work proceeds month by
    month (newest first by default): fetch what the cache lacks with ``workers`` threads, then
    build that month and merge it into the store, so an interrupted run loses at most one
    month of work and a rerun skips everything already done.

    Saturdays (UTC) are not requested when ``skip_saturdays`` is set: FX, metals and CFDs
    are shut from Friday evening to Sunday evening UTC and the vendor's Saturday file is 1440
    zero-volume records (checked on real files), so this saves a seventh of the requests.

    Throttling: 429/5xx/timeouts/resets pause ALL workers with exponential back-off (2 s
    doubling to 5 min); a file that still fails after 8 tries is left uncached and retried on
    the next run. If most of a month fails, the run sleeps 10 minutes before going on.

    Polite mode (``polite=True``, the mode to use after the server has rate-limited us): ONE
    worker, ``delay`` seconds (default 1.5, never below it) between requests, a ``penalty``
    sleep of minutes on the first throttle signal (no retry storm, escalating x2 per
    consecutive signal), and a hard stop after ``max_strikes`` consecutive signals. The stop is
    clean: files already fetched are built into the store, ``stats["stopped"]`` says why, and
    a rerun resumes from the cache.

    Returns counters: files fetched, bytes, empty days, failures, throttle signals, rows
    written, seconds, files per second.
    """
    inst = _cfg.instrument(symbol)
    if inst.vendor != "dukascopy":
        raise ValueError(f"{symbol} is not a Dukascopy instrument (vendor={inst.vendor})")
    say: Log = log or (lambda _msg: None)
    vs = inst.vendor_symbol
    today = dt.datetime.now(dt.UTC).date()
    d0 = _to_date(start)
    d1 = min(_to_date(end) or today, today - dt.timedelta(days=1))
    stats = {
        "symbol": symbol,
        "start": str(d0),
        "end": str(d1),
        "fetched": 0,
        "bytes": 0,
        "empty": 0,
        "failed": 0,
        "cached": 0,
        "throttle_signals": 0,
        "retries": 0,
        "rows_written": 0,
        "dead_minutes": 0,
        "one_sided_days": 0,
        "months_built": 0,
        "stopped": "",
        "seconds": 0.0,
        "files_per_sec": 0.0,
    }
    if d0 is None or d1 < d0:
        return stats
    t0 = time.monotonic()
    workers = 1 if polite else max(1, int(workers))
    backoff = Backoff()
    gate = PoliteGate(max(1.5, delay), penalty, max_strikes) if polite else None
    client = make_client(max_connections=workers)
    try:
        with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="duka") as pool:
            for year, month in _months(d0, d1, newest_first):
                todo: list[tuple[dt.date, str]] = []
                for day in _month_days(year, month, d0, d1, skip_saturdays):
                    for side in SIDES:
                        if (
                            cache_path(vs, day, side).exists()
                            or empty_marker(vs, day, side).exists()
                        ):
                            stats["cached"] += 1
                        else:
                            todo.append((day, side))
                m0 = time.monotonic()
                got = empty = failed = 0
                if todo:

                    def one(job):
                        return _fetch_day(client, backoff, vs, job[0], job[1], today, gate)

                    # polite mode: lazy, strictly sequential, stops at the first ThrottleStop
                    results = map(one, todo) if polite else pool.map(one, todo)
                    try:
                        for outcome, nbytes, tries in results:
                            stats["retries"] += tries - 1
                            if outcome == "data":
                                got += 1
                                stats["bytes"] += nbytes
                            elif outcome == "empty":
                                empty += 1
                            else:
                                failed += 1
                    except ThrottleStop as stop:
                        stats["stopped"] = str(stop)
                        say(f"{symbol}: STOP, {stop}")
                    stats["fetched"] += got
                    stats["empty"] += empty
                    stats["failed"] += failed
                if got or not _built_marker_ok(vs, year, month):
                    info = build_month(symbol, year, month)
                    stats["rows_written"] += info["rows"]
                    stats["dead_minutes"] += info["dead_minutes"]
                    stats["one_sided_days"] += info["one_sided_days"]
                    stats["months_built"] += 1
                    rows = info["rows"]
                else:
                    rows = 0
                if todo:
                    el = time.monotonic() - m0
                    say(
                        f"{symbol} {year}-{month:02d}: {got} files, {empty} empty, {failed} failed, "
                        f"{rows} bars, {el:.0f}s ({len(todo) / max(el, 1e-9):.2f} req/s, "
                        f"throttle signals so far {backoff.hits})"
                    )
                    if failed > max(4, len(todo) // 2) and not polite:
                        say(f"{symbol}: most of {year}-{month:02d} failed; sleeping 10 min")
                        time.sleep(600)
                if stats["stopped"]:
                    break
    finally:
        client.close()
    stats["throttle_signals"] = gate.hits if gate is not None else backoff.hits
    stats["seconds"] = round(time.monotonic() - t0, 1)
    done = stats["fetched"] + stats["empty"] + stats["failed"]
    stats["files_per_sec"] = round(done / stats["seconds"], 3) if stats["seconds"] > 0 else 0.0
    return stats


def rebuild(symbol: str, log: Log | None = None) -> int:
    """Rebuild every cached month of ``symbol`` from the raw files. Returns rows written."""
    vs = _cfg.instrument(symbol).vendor_symbol
    root = raw_root(vs)
    total = 0
    if not root.is_dir():
        return 0
    for ydir in sorted(p for p in root.iterdir() if p.is_dir() and p.name.isdigit()):
        for mdir in sorted(p for p in ydir.iterdir() if p.is_dir() and p.name.isdigit()):
            info = build_month(symbol, int(ydir.name), int(mdir.name))
            total += info["rows"]
            if log:
                log(f"{symbol} {ydir.name}-{mdir.name}: {info['rows']} bars rebuilt")
    return total
