"""Binance USDT-M futures bulk files from data.binance.vision: 1-minute klines and funding.

* Monthly klines: ``/data/futures/um/monthly/klines/{SYM}/1m/{SYM}-1m-{YYYY}-{MM}.zip``
* Daily klines (for a month whose monthly file is not published yet):
  ``/data/futures/um/daily/klines/{SYM}/1m/{SYM}-1m-{YYYY}-{MM}-{DD}.zip``
* Funding: ``/data/futures/um/monthly/fundingRate/{SYM}/{SYM}-fundingRate-{YYYY}-{MM}.zip``

Each zip has a ``.CHECKSUM`` (sha256) next to it, verified when present. Files come with or
without a header row and with timestamps in milliseconds or microseconds; both are detected.

Klines are trade bars: the trade OHLC is stored in both the bid and the ask columns and the
synthetic spread from ``costs.yaml`` is applied on load (``rizalgo.data.store``). ``volume``
is base-asset volume. Funding goes to ``data_dir()/funding/{symbol}.parquet`` (ts, rate),
where ``ts`` is the funding time rounded to the minute and ``rate`` the rate paid by longs
to shorts for that interval (a fraction, e.g. 0.0001 = 1 bp).

The raw zips are not kept (they are large, quick to re-download and checksummed); a ledger
at ``data_dir()/raw/binance_um/{SYM}/ledger.json`` records each ingested file with its
sha256 and row count, which is what makes reruns skip finished files.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import time
import zipfile
from collections.abc import Callable
from pathlib import Path

import polars as pl

from rizalgo.core import config as _cfg
from rizalgo.data import store
from rizalgo.data._http import Backoff, fetch, make_client

BASE_URL = "https://data.binance.vision/data/futures/um"
KLINE_COLS = (
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time",
    "quote_volume",
    "count",
    "taker_buy_volume",
    "taker_buy_quote_volume",
    "ignore",
)
FUNDING_SCHEMA = {"ts": pl.Datetime("ns", "UTC"), "rate": pl.Float64}

Log = Callable[[str], None]


class ChecksumError(RuntimeError):
    pass


# --------------------------------------------------------------------------- pure parsing


def ts_unit_ns(value: int) -> int:
    """Nanoseconds per unit of an epoch timestamp, judged by magnitude (s, ms, us or ns)."""
    v = abs(int(value))
    if v < 100_000_000_000:  # < 1e11: seconds (until year 5138)
        return 1_000_000_000
    if v < 100_000_000_000_000:  # < 1e14: milliseconds
        return 1_000_000
    if v < 100_000_000_000_000_000:  # < 1e17: microseconds
        return 1_000
    return 1


def _has_header(text: bytes) -> bool:
    first = text.lstrip()[:64].split(b",", 1)[0].strip().strip(b'"')
    try:
        float(first)
    except ValueError:
        return True
    return False


def _read_csv(data: bytes, n_cols_min: int) -> pl.DataFrame:
    """Read a headerless-or-not CSV into string columns named column_1.. (header dropped)."""
    if not data.strip():
        return pl.DataFrame()
    try:
        df = pl.read_csv(
            io.BytesIO(data),
            has_header=False,
            skip_rows=1 if _has_header(data) else 0,
            infer_schema=False,
            truncate_ragged_lines=True,
        )
    except pl.exceptions.NoDataError:  # header only
        return pl.DataFrame()
    if df.is_empty():
        return df
    if df.width < n_cols_min:
        raise ValueError(f"expected at least {n_cols_min} columns, found {df.width}")
    return df


def _epoch_to_ts(col: pl.Expr, unit_ns: int) -> pl.Expr:
    return (col * unit_ns).cast(pl.Datetime("ns")).dt.replace_time_zone("UTC")


def parse_klines_csv(data: bytes) -> pl.DataFrame:
    """Parse a Binance kline CSV (with or without header, ms or us timestamps) to store schema."""
    raw = _read_csv(data, 6)
    if raw.is_empty():
        return pl.DataFrame(schema=store.SCHEMA)
    c = raw.columns
    df = raw.select(
        pl.col(c[0]).cast(pl.Float64).cast(pl.Int64).alias("t"),
        pl.col(c[1]).cast(pl.Float64).alias("o"),
        pl.col(c[2]).cast(pl.Float64).alias("h"),
        pl.col(c[3]).cast(pl.Float64).alias("l"),
        pl.col(c[4]).cast(pl.Float64).alias("c"),
        pl.col(c[5]).cast(pl.Float64).alias("volume"),
    ).drop_nulls("t")
    if df.is_empty():
        return pl.DataFrame(schema=store.SCHEMA)
    unit = ts_unit_ns(int(df["t"].max()))
    return df.select(
        _epoch_to_ts(pl.col("t"), unit).alias("ts"),
        pl.col("o").alias("bid_open"),
        pl.col("h").alias("bid_high"),
        pl.col("l").alias("bid_low"),
        pl.col("c").alias("bid_close"),
        pl.col("o").alias("ask_open"),
        pl.col("h").alias("ask_high"),
        pl.col("l").alias("ask_low"),
        pl.col("c").alias("ask_close"),
        pl.col("volume"),
    ).sort("ts")


def parse_funding_csv(data: bytes) -> pl.DataFrame:
    """Parse a fundingRate CSV: calc_time, funding_interval_hours, last_funding_rate."""
    raw = _read_csv(data, 2)
    if raw.is_empty():
        return pl.DataFrame(schema=FUNDING_SCHEMA)
    c = raw.columns
    df = raw.select(
        pl.col(c[0]).cast(pl.Float64).cast(pl.Int64).alias("t"),
        pl.col(c[-1] if raw.width >= 3 else c[1]).cast(pl.Float64).alias("rate"),
    ).drop_nulls()
    if df.is_empty():
        return pl.DataFrame(schema=FUNDING_SCHEMA)
    unit = ts_unit_ns(int(df["t"].max()))
    minute = 60_000_000_000
    ns = pl.col("t") * unit
    return df.select(
        (((ns + minute // 2) // minute) * minute)
        .cast(pl.Datetime("ns"))
        .dt.replace_time_zone("UTC")
        .alias("ts"),
        pl.col("rate"),
    ).sort("ts")


def unzip_single(body: bytes) -> bytes:
    """Return the bytes of the (single) CSV inside a Binance zip."""
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        if not names:
            return b""
        return z.read(names[0])


def verify_checksum(body: bytes, checksum_text: str) -> str:
    """Compare sha256(body) with the first token of a .CHECKSUM file. Returns the digest."""
    digest = hashlib.sha256(body).hexdigest()
    expected = checksum_text.strip().split()[0].lower() if checksum_text.strip() else ""
    if expected != digest:
        raise ChecksumError(f"sha256 mismatch: expected {expected}, got {digest}")
    return digest


# --------------------------------------------------------------------------- funding store


def funding_path(symbol: str) -> Path:
    return Path(_cfg.data_dir()) / "funding" / f"{symbol}.parquet"


def load_funding(symbol: str) -> pl.DataFrame:
    """Funding history for ``symbol``: ts (Datetime[ns, UTC]) and rate. Empty if none stored.

    NOTE: funding is not behind the lockbox gate; do not use rows at or after the lockbox
    start in research (``rizalgo.data.lockbox.lockbox_start_ns``)."""
    p = funding_path(symbol)
    if not p.exists():
        return pl.DataFrame(schema=FUNDING_SCHEMA)
    return pl.read_parquet(p).cast(FUNDING_SCHEMA).sort("ts")


def write_funding(symbol: str, df: pl.DataFrame) -> int:
    if df.is_empty():
        return 0
    merged = (
        pl.concat([load_funding(symbol), df.select("ts", "rate").cast(FUNDING_SCHEMA)])
        .unique(subset="ts", keep="last")
        .sort("ts")
    )
    p = funding_path(symbol)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.tmp")
    merged.write_parquet(tmp, compression="zstd")
    tmp.replace(p)
    return merged.height


# --------------------------------------------------------------------------- download


def kline_month_url(sym: str, year: int, month: int) -> str:
    return f"{BASE_URL}/monthly/klines/{sym}/1m/{sym}-1m-{year}-{month:02d}.zip"


def kline_day_url(sym: str, day: dt.date) -> str:
    return f"{BASE_URL}/daily/klines/{sym}/1m/{sym}-1m-{day.isoformat()}.zip"


def funding_month_url(sym: str, year: int, month: int) -> str:
    return f"{BASE_URL}/monthly/fundingRate/{sym}/{sym}-fundingRate-{year}-{month:02d}.zip"


def _ledger_path(sym: str) -> Path:
    return Path(_cfg.data_dir()) / "raw" / "binance_um" / sym / "ledger.json"


def _load_ledger(sym: str) -> dict:
    p = _ledger_path(sym)
    if p.exists():
        try:
            return json.loads(p.read_text())
        except json.JSONDecodeError:
            return {}
    return {}


def _save_ledger(sym: str, ledger: dict) -> None:
    p = _ledger_path(sym)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(".ledger.json.tmp")
    tmp.write_text(json.dumps(ledger, indent=0, sort_keys=True))
    tmp.replace(p)


def _get_zip(client, backoff: Backoff, url: str) -> tuple[bytes | None, str, bool]:
    """Fetch a zip and its checksum. Returns (body or None if 404, sha256, checksum_verified)."""
    res = fetch(client, url, backoff, max_tries=6)
    if res.missing:
        return None, "", False
    if not res.ok:
        raise RuntimeError(f"GET {url} failed: {res.error or res.status}")
    chk = fetch(client, url + ".CHECKSUM", backoff, max_tries=4)
    if chk.ok and chk.body.strip():
        digest = verify_checksum(res.body, chk.body.decode("utf-8", "replace"))
        return res.body, digest, True
    return res.body, hashlib.sha256(res.body).hexdigest(), False


def _to_date(x: str | dt.date | dt.datetime | None) -> dt.date | None:
    if x is None:
        return None
    if isinstance(x, dt.datetime):
        return x.astimezone(dt.UTC).date() if x.tzinfo else x.date()
    if isinstance(x, dt.date):
        return x
    return dt.datetime.fromisoformat(str(x).strip()).date()


def _month_list(d0: dt.date, d1: dt.date) -> list[tuple[int, int]]:
    out = []
    y, m = d0.year, d0.month
    while (y, m) <= (d1.year, d1.month):
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _month_end(year: int, month: int) -> dt.date:
    nxt = dt.date(year + 1, 1, 1) if month == 12 else dt.date(year, month + 1, 1)
    return nxt - dt.timedelta(days=1)


def download(
    symbol: str,
    start: str | dt.date,
    end: str | dt.date | None = None,
    *,
    log: Log | None = None,
) -> dict:
    """Download 1-minute klines and funding for ``symbol`` between two calendar dates.

    ``start`` and ``end`` are INCLUSIVE dates (``end`` defaults to yesterday UTC). Whole
    monthly files are used wherever they exist; a month without a monthly file is filled from
    daily files if it is one of the two most recent months (not published yet), otherwise it
    is taken to be before the listing date and skipped. Files already in the ledger are not
    fetched again. Months are ingested whole even when ``start`` falls mid-month.
    """
    inst = _cfg.instrument(symbol)
    if inst.vendor != "binance_um":
        raise ValueError(f"{symbol} is not a Binance USDT-M instrument (vendor={inst.vendor})")
    say: Log = log or (lambda _msg: None)
    sym = inst.vendor_symbol
    today = dt.datetime.now(dt.UTC).date()
    d0 = _to_date(start)
    d1 = min(_to_date(end) or today, today - dt.timedelta(days=1))
    stats = {
        "symbol": symbol,
        "start": str(d0),
        "end": str(d1),
        "files": 0,
        "skipped": 0,
        "missing": 0,
        "bytes": 0,
        "rows_written": 0,
        "funding_rows": 0,
        "checksum_verified": 0,
        "checksum_absent": 0,
        "seconds": 0.0,
    }
    if d0 is None or d1 < d0:
        return stats
    t0 = time.monotonic()
    ledger = _load_ledger(sym)
    backoff = Backoff(base=1.0, cap=60.0)
    client = make_client(max_connections=2, read_timeout=180.0)
    recent = set(_month_list(today - dt.timedelta(days=62), today))

    pending: list[tuple[str, pl.DataFrame, dict]] = []  # kline files parsed, not yet stored

    def flush() -> None:
        """Write the pending kline frames in one merge, then record them in the ledger."""
        if not pending:
            return
        frames = [df for _, df, _ in pending if df.height]
        if frames:
            store.write_bars(symbol, pl.concat(frames))
        for name, df, meta in pending:
            stats["rows_written"] += df.height
            ledger[name] = meta
        _save_ledger(sym, ledger)
        pending.clear()

    def ingest(name: str, url: str, kind: str) -> bool:
        """Fetch and parse one file. Returns False when the file does not exist."""
        if name in ledger:
            stats["skipped"] += 1
            return True
        body, digest, verified = _get_zip(client, backoff, url)
        if body is None:
            stats["missing"] += 1
            return False
        csv = unzip_single(body)
        stats["files"] += 1
        stats["bytes"] += len(body)
        stats["checksum_verified" if verified else "checksum_absent"] += 1
        meta = {"sha256": digest, "verified": verified}
        if kind == "klines":
            df = parse_klines_csv(csv)
            pending.append((name, df, {**meta, "rows": df.height}))
        else:
            df = parse_funding_csv(csv)
            write_funding(symbol, df)
            stats["funding_rows"] += df.height
            ledger[name] = {**meta, "rows": df.height}
            _save_ledger(sym, ledger)
        return True

    try:
        current_year = None
        for year, month in _month_list(d0, d1):
            if year != current_year:  # one store merge per calendar year
                flush()
                if current_year is not None:
                    say(f"{symbol} {current_year}: {stats['rows_written']} bars so far")
                current_year = year
            tag = f"{year}-{month:02d}"
            complete = _month_end(year, month) <= d1
            have_month = complete and ingest(
                f"{sym}-1m-{tag}.zip", kline_month_url(sym, year, month), "klines"
            )
            if not have_month and (year, month) in recent:
                day = max(dt.date(year, month, 1), d0)
                last = min(_month_end(year, month), d1)
                while day <= last:
                    ingest(f"{sym}-1m-{day.isoformat()}.zip", kline_day_url(sym, day), "klines")
                    day += dt.timedelta(days=1)
            if complete or (year, month) in recent:
                fname = f"{sym}-fundingRate-{tag}.zip"
                if (year, month) in recent:
                    ledger.pop(fname, None)  # the latest months' funding files still grow
                ingest(fname, funding_month_url(sym, year, month), "funding")
        flush()
        say(f"{symbol} {current_year}: {stats['rows_written']} bars so far")
    finally:
        client.close()
    stats["seconds"] = round(time.monotonic() - t0, 1)
    return stats
