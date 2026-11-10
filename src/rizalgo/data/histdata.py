"""HistData.com 1-minute ASCII downloader (FX, metals, index and commodity CFD quotes).

Why this source exists
----------------------
Dukascopy (true bid AND ask) closed its anonymous HTTP feed to this machine: every request
now gets ``429 {"error": "Too Many Requests. For instructions, see:
https://wiki.dukascopy.com/en/development/data-export/"}`` and that page moves bulk access to a
requester-pays AWS S3 bucket that needs paid AWS credentials. HistData.com is free and
reachable, so it is the fallback. It is BID-ONLY, so the instruments that use it carry
``bid_ask: false`` and a synthetic ``spread_bps`` (see ``configs/costs.yaml``).

Terms. HistData publishes no formal terms-of-use page (``/terms-of-use/`` is a 404); the
relevant statements are on its F.A.Q. and About pages:

* "Why Free? ... We are developers and traders too and, since we need also this information,
  why not sharing it with you?" (https://www.histdata.com/f-a-q/)
* "These data is then shared for free to help you out testing your own/bought strategies and
  expert advisors." (https://www.histdata.com/about-us/)
* "Since it's free data, you'll not get from us any kind of warranty or certification. Use
  the data at your own will and risk."

Personal backtesting research is the stated purpose. Nothing here redistributes the data
(``data/`` is gitignored, the Hugging Face sync repo must stay private).

Format
------
Page: ``https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/
{pair}/{year}[/{month}]``. It carries a hidden form (``POST /get.php``) whose ``tk`` token
changes per page, so the token is scraped from the page of the period being fetched and the
POST carries that page as Referer. Past years are one zip each; the current year is one zip
per month (form ``date=YYYY``, ``datemonth=YYYYMM``). The zip holds ``DAT_ASCII_{PAIR}_M1_
{period}.csv`` with rows ``YYYYMMDD HHMMSS;open;high;low;close;volume`` (volume is always 0,
HistData removed it) and a status ``.txt``.

Timestamps. HistData's F.A.Q. says "Eastern Standard Time (EST) time-zone WITHOUT Day Light
Savings adjustments" (a fixed UTC-5). The data does NOT behave that way; this was measured
against the LSE mid-price bars (true UTC, itself checked against Dukascopy and against the
8:30 New York data-release volatility spike) and against the weekly open:

* In winter the stamps are UTC-5. In summer they are UTC-4: the stamps carry a daylight-saving
  shift, so a fixed +5 h conversion lands 60 minutes late for roughly seven months of every year
  (1-minute return correlation with the reference: 0.98 at the right offset, 0.01 at +5 h; the
  weekly Sunday open is stamped 17:00 for FX and 18:00 for the index CFDs all year round).
* The rule that moves the offset changed between 2018 and 2019 (checked on EURUSD for every
  year 2015-2025 by the stamp of the Sunday open in the three weeks between the US and EU clock
  changes, and by the lag of best return correlation per day):
  2015-2018 the stamps are America/New_York local time (offset changes on the US dates);
  2019 onward the offset changes on the EUROPEAN dates (last Sunday of March / October), i.e.
  stamp = Europe/Helsinki local time minus 7 h. In the three weeks between the two changes in
  March the 2019+ Sunday open is stamped 16:00 instead of 17:00.
* ``stamp_rule(year)`` encodes this; :func:`parse_csv` converts with it. The rule is a property
  of the vendor's files, not of the instrument (EURUSD and SPXUSD show the same pattern), and
  ``rizalgo.data.qa`` re-checks it on whatever is stored: the Sunday open must sit at a constant
  New York local time.

Bars are stamped with their OPEN minute (alignment to Dukascopy verified by lagged correlation).

Storage. Bid OHLC is written to BOTH ``bid_*`` and ``ask_*`` columns (the loader then applies
the synthetic spread around that price, so the series acts as the mid proxy; the half-spread
bias this introduces is inside the conservative spread assumption). A period replaces every
stored row inside its own time range, so a symbol never mixes two vendors inside one period.

Politeness. One request at a time, ``delay`` >= 2.5 s apart (two requests per period: page,
then POST), a 5-minute sleep on the first throttle signal and a hard stop after three in a
row (:class:`rizalgo.data._http.PoliteGate`). Raw zips are cached under
``data/raw/histdata/{PAIR}/`` and a ledger of ingested zip hashes makes reruns free.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import re
import time
import zipfile
from collections.abc import Callable
from pathlib import Path

import polars as pl

from rizalgo.core import config as _cfg
from rizalgo.data import store
from rizalgo.data._http import PoliteGate, ThrottleStop, make_client

BASE = "https://www.histdata.com"
POST_URL = f"{BASE}/get.php"
RULE_CUTOVER_YEAR = 2019  # first year whose stamps follow the European clock change dates
RULE_VERSION = "tz2.q1"  # bump when stamp conversion or quarantine changes: re-ingests from cache

# Known vendor defects: rows of a pair inside [start, end) UTC are dropped at ingestion (and the
# gap is reported by the QA gap check) instead of being stored as if they were that instrument.
QUARANTINE: dict[str, list[tuple[str, str, str]]] = {
    "GRXEUR": [
        (
            "2020-06-15 06:00:00",
            "2023-12-03 23:03:00",
            "GRXEUR (DAX 30) carries Euro Stoxx 50 level prices (about 3,000-4,400 instead of "
            "11,000-17,000; jumps x0.256 on 2020-06-15 06:00 UTC and x3.71 on 2023-12-03 23:03 UTC)",
        )
    ],
}
MIN_DELAY = 2.5
FINAL_MARGIN_DAYS = 2  # a period fetched fewer than this many days after it ended is re-fetched
MAX_CONSECUTIVE_FAILURES = 5

Log = Callable[[str], None]


class HistDataError(RuntimeError):
    """A page, token or zip did not look the way the vendor normally serves it."""


# --------------------------------------------------------------------------- pure helpers


def page_url(pair: str, year: int | None = None, month: int | None = None) -> str:
    """Download page of one pair, optionally one year, or one month of the current year."""
    url = f"{BASE}/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{pair.lower()}"
    if year is not None:
        url += f"/{year}"
        if month is not None:
            url += f"/{month}"
    return url


_FORM_RE = re.compile(r'<form[^>]*id="file_down"[^>]*>(.*?)</form>', re.S)
_INPUT_RE = re.compile(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', re.S)


def parse_form(html: str) -> dict[str, str]:
    """The hidden ``file_down`` form of a download page as a dict (tk, date, datemonth, ...)."""
    m = _FORM_RE.search(html)
    if not m:
        raise HistDataError("download form not found on the page (no data for this period?)")
    form = dict(_INPUT_RE.findall(m.group(1)))
    need = ("tk", "date", "datemonth", "platform", "timeframe", "fxpair")
    missing = [k for k in need if k not in form]
    if missing:
        raise HistDataError(f"download form lacks fields {missing}")
    if not form["tk"]:
        raise HistDataError("download form carries an empty token")
    return form


def parse_periods(html: str, pair: str) -> tuple[list[int], dict[int, list[int]]]:
    """Years offered as whole-year zips, and months offered per (current) year, from a pair page."""
    pat = re.compile(rf"1-minute-bar-quotes/{re.escape(pair.lower())}/(\d{{4}})(?:/(\d{{1,2}}))?\"")
    years: set[int] = set()
    months: dict[int, set[int]] = {}
    for y, m in pat.findall(html):
        if m:
            months.setdefault(int(y), set()).add(int(m))
        else:
            years.add(int(y))
    return sorted(years), {y: sorted(v) for y, v in sorted(months.items())}


def read_zip_csv(body: bytes) -> bytes:
    """The M1 csv inside a vendor zip. Raises HistDataError if it is not the expected archive."""
    if body[:2] != b"PK":
        raise HistDataError(f"response is not a zip (starts {body[:40]!r})")
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".csv")]
            if len(names) != 1:
                raise HistDataError(f"expected one csv in the zip, found {z.namelist()}")
            return z.read(names[0])
    except zipfile.BadZipFile as e:
        raise HistDataError(f"corrupt zip: {e}") from e


def stamp_rule(year: int) -> str:
    """Which clock the vendor's stamps follow in the file of ``year``: "ny" or "eu".

    "ny": America/New_York local time (UTC-5 / UTC-4 on the US clock-change dates), 2015-2018.
    "eu": Europe/Helsinki local time minus 7 h (UTC-5 / UTC-4 on the EUROPEAN clock-change
    dates), 2019 onward. Neither is the documented fixed UTC-5; see the module docstring.
    """
    return "ny" if year < RULE_CUTOVER_YEAR else "eu"


def stamps_to_utc(stamp: pl.Expr, rule: str) -> pl.Expr:
    """Naive vendor stamps -> UTC datetimes under ``rule`` ("ny" or "eu").

    Stamps that do not exist on a clock-change night (the market is shut) become null; an
    ambiguous one takes the earlier reading.
    """
    if rule == "ny":
        local = stamp.dt.replace_time_zone(
            "America/New_York", ambiguous="earliest", non_existent="null"
        )
    elif rule == "eu":
        local = (stamp + pl.duration(hours=7)).dt.replace_time_zone(
            "Europe/Helsinki", ambiguous="earliest", non_existent="null"
        )
    else:
        raise ValueError(f"rule must be 'ny' or 'eu', not {rule!r}")
    return local.dt.convert_time_zone("UTC").dt.cast_time_unit("ns")


def parse_csv(csv: bytes, rule: str = "eu") -> pl.DataFrame:
    """Vendor csv -> frame in the store schema, stamps converted to UTC with ``rule``.

    Bid OHLC goes into the bid_* AND ask_* columns; volume is 0. Rows that do not parse, and
    duplicate stamps, are dropped (keep last). Sorted by ts.
    """
    if not csv.strip():
        return pl.DataFrame(schema=store.SCHEMA)
    df = pl.read_csv(
        io.BytesIO(csv),
        has_header=False,
        separator=";",
        new_columns=["stamp", "o", "h", "l", "c", "v"],
        schema_overrides={
            "stamp": pl.String,
            "o": pl.Float64,
            "h": pl.Float64,
            "l": pl.Float64,
            "c": pl.Float64,
            "v": pl.Float64,
        },
        truncate_ragged_lines=True,
        ignore_errors=True,
    )
    df = df.with_columns(
        pl.col("stamp")
        .str.strip_chars()
        .str.strptime(pl.Datetime("ns"), "%Y%m%d %H%M%S", strict=False)
    ).drop_nulls(["stamp", "o", "h", "l", "c"])
    ts = stamps_to_utc(pl.col("stamp"), rule)
    out = df.select(
        ts.alias("ts"),
        pl.col("o").alias("bid_open"),
        pl.col("h").alias("bid_high"),
        pl.col("l").alias("bid_low"),
        pl.col("c").alias("bid_close"),
        pl.col("o").alias("ask_open"),
        pl.col("h").alias("ask_high"),
        pl.col("l").alias("ask_low"),
        pl.col("c").alias("ask_close"),
        pl.lit(0.0).alias("volume"),
    ).drop_nulls("ts")
    return out.unique(subset="ts", keep="last", maintain_order=False).sort("ts")


def _period_end(year: int, month: int | None) -> dt.date:
    """Last calendar day a period can contain (vendor stamp dates)."""
    if month is None:
        return dt.date(year, 12, 31)
    nxt = dt.date(year + (month == 12), month % 12 + 1, 1)
    return nxt - dt.timedelta(days=1)


def plan_periods(
    years: list[int],
    months: dict[int, list[int]],
    start: dt.date,
    end: dt.date,
) -> list[tuple[int, int | None]]:
    """Periods to fetch for [start, end], oldest first: (year, None) or (year, month)."""
    out: list[tuple[int, int | None]] = []
    seen_years = set()
    for y in years:
        if start.year <= y <= end.year:
            out.append((y, None))
            seen_years.add(y)
    for y, ms in months.items():
        if y in seen_years:
            continue
        for m in ms:
            first = dt.date(y, m, 1)
            if first <= end and _period_end(y, m) >= start:
                out.append((y, m))
    return sorted(out, key=lambda p: (p[0], p[1] or 0))


# --------------------------------------------------------------------------- cache + store


def raw_root(pair: str) -> Path:
    return Path(_cfg.data_dir()) / "raw" / "histdata" / pair


def _tag(year: int, month: int | None) -> str:
    return f"{year}" if month is None else f"{year}_{month:02d}"


def zip_path(pair: str, year: int, month: int | None) -> Path:
    return raw_root(pair) / f"{_tag(year, month)}.zip"


def _ledger_path(pair: str) -> Path:
    return raw_root(pair) / "ledger.json"


def _load_ledger(pair: str) -> dict:
    p = _ledger_path(pair)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except (json.JSONDecodeError, OSError):
        return {}


def _save_ledger(pair: str, ledger: dict) -> None:
    p = _ledger_path(pair)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.tmp")
    tmp.write_text(json.dumps(ledger, indent=1, sort_keys=True))
    tmp.replace(p)


def _is_final(path: Path, year: int, month: int | None) -> bool:
    """A cached zip is final if it was fetched well after its period ended."""
    meta = path.with_suffix(".fetched")
    if not (path.exists() and meta.exists()):
        return False
    try:
        fetched = dt.date.fromisoformat(meta.read_text().strip())
    except ValueError:
        return False
    return fetched >= _period_end(year, month) + dt.timedelta(days=FINAL_MARGIN_DAYS)


# --------------------------------------------------------------------------- network


def fetch_zip(client, gate: PoliteGate, pair: str, year: int, month: int | None) -> bytes:
    """Scrape the token from the period's page, POST the form, return the zip bytes."""
    url = page_url(pair, year, month)
    page = gate.request(client, url)
    if page.status != 200:
        raise HistDataError(f"page {url} answered HTTP {page.status}")
    form = parse_form(page.body.decode("utf-8", "replace"))
    if form["fxpair"].upper() != pair.upper():
        raise HistDataError(f"form is for {form['fxpair']}, expected {pair}")
    want_dm = f"{year}{month:02d}" if month else f"{year}"
    if form["datemonth"] != want_dm:
        raise HistDataError(f"form is for {form['datemonth']}, expected {want_dm}")
    res = gate.request(client, POST_URL, method="POST", data=form, headers={"Referer": url})
    if res.status != 200 or res.body[:2] != b"PK":
        raise HistDataError(
            f"download for {pair} {_tag(year, month)} returned HTTP {res.status}, "
            f"{len(res.body)} bytes starting {res.body[:40]!r}"
        )
    return res.body


def discover(client, gate: PoliteGate, pair: str) -> tuple[list[int], dict[int, list[int]]]:
    """Years and months the vendor offers for ``pair`` (one request)."""
    url = page_url(pair)
    page = gate.request(client, url)
    if page.status != 200:
        raise HistDataError(f"page {url} answered HTTP {page.status}")
    return parse_periods(page.body.decode("utf-8", "replace"), pair)


# --------------------------------------------------------------------------- orchestration


def ingest_zip(symbol: str, body: bytes, start: dt.date, end: dt.date, year: int) -> int:
    """Parse one vendor zip and replace its time range in the store, clipped to [start, end].

    ``end`` is inclusive; ``year`` is the vendor file's year (it selects the stamp rule).
    Returns rows written.
    """
    frame = parse_csv(read_zip_csv(body), stamp_rule(year))
    lo = dt.datetime(start.year, start.month, start.day, tzinfo=dt.UTC)
    hi = dt.datetime(end.year, end.month, end.day, tzinfo=dt.UTC) + dt.timedelta(days=1)
    frame = frame.filter((pl.col("ts") >= lo) & (pl.col("ts") < hi))
    pair = _cfg.instrument(symbol).vendor_symbol
    for q0, q1, _why in QUARANTINE.get(pair, []):
        a = dt.datetime.fromisoformat(q0).replace(tzinfo=dt.UTC)
        b = dt.datetime.fromisoformat(q1).replace(tzinfo=dt.UTC)
        frame = frame.filter((pl.col("ts") < a) | (pl.col("ts") >= b))
    return store.replace_range(symbol, frame)


def _to_date(x) -> dt.date | None:
    if x is None:
        return None
    if isinstance(x, dt.datetime):
        return x.date()
    if isinstance(x, dt.date):
        return x
    return dt.date.fromisoformat(str(x)[:10])


def download(
    symbol: str,
    start: str | dt.date,
    end: str | dt.date | None = None,
    *,
    delay: float = MIN_DELAY,
    penalty: float = 300.0,
    max_strikes: int = 3,
    log: Log | None = None,
    client=None,
    gate: PoliteGate | None = None,
) -> dict:
    """Download ``symbol`` from HistData for ``start``..``end`` (inclusive) into the bar store.

    ``end`` defaults to yesterday (UTC) and is clamped to it. Periods are fetched oldest first
    and written to Parquet as each arrives. Cached final periods are skipped; a zip already
    ingested (ledger hash) is not re-ingested. Throttling stops the run cleanly
    (``stats["stopped"]``); a rerun resumes. Returns counters.
    """
    inst = _cfg.instrument(symbol)
    if inst.vendor != "histdata":
        raise ValueError(f"{symbol} is not a HistData instrument (vendor={inst.vendor})")
    say: Log = log or (lambda _m: None)
    pair = inst.vendor_symbol
    today = dt.datetime.now(dt.UTC).date()
    d0 = _to_date(start)
    d1 = min(_to_date(end) or today, today - dt.timedelta(days=1))
    stats = {
        "symbol": symbol,
        "start": str(d0),
        "end": str(d1),
        "periods": 0,
        "fetched": 0,
        "cached": 0,
        "ingested": 0,
        "failed": 0,
        "rows_written": 0,
        "bytes": 0,
        "requests": 0,
        "throttle_signals": 0,
        "stopped": "",
        "seconds": 0.0,
    }
    if d0 is None or d1 < d0:
        return stats
    t0 = time.monotonic()
    gate = gate or PoliteGate(max(MIN_DELAY, delay), penalty, max_strikes)
    own_client = client is None
    client = client or make_client(max_connections=1)
    ledger = _load_ledger(pair)
    consecutive_failures = 0
    try:
        try:
            years, months = discover(client, gate, pair)
            plan = plan_periods(years, months, d0, d1)
            stats["periods"] = len(plan)
            if not plan:
                say(f"{symbol} ({pair}): the vendor offers nothing for {d0}..{d1}")
            for year, month in plan:
                tag = _tag(year, month)
                path = zip_path(pair, year, month)
                body: bytes | None = None
                if _is_final(path, year, month):
                    body = path.read_bytes()
                    stats["cached"] += 1
                else:
                    try:
                        body = fetch_zip(client, gate, pair, year, month)
                    except HistDataError as e:
                        stats["failed"] += 1
                        consecutive_failures += 1
                        say(f"{symbol} {tag}: FAILED {e}")
                        if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                            raise ThrottleStop(
                                f"{consecutive_failures} periods in a row failed; stopping"
                            ) from e
                        continue
                    consecutive_failures = 0
                    path.parent.mkdir(parents=True, exist_ok=True)
                    tmp = path.with_name(f".{path.name}.tmp")
                    tmp.write_bytes(body)
                    tmp.replace(path)
                    path.with_suffix(".fetched").write_text(today.isoformat())
                    stats["fetched"] += 1
                    stats["bytes"] += len(body)
                sha = hashlib.sha256(body).hexdigest()
                key = f"{tag}:{d0}:{d1}:{RULE_VERSION}"
                if ledger.get(key) == sha:
                    continue
                try:
                    rows = ingest_zip(symbol, body, d0, d1, year)
                except HistDataError as e:
                    stats["failed"] += 1
                    say(f"{symbol} {tag}: cannot ingest, {e}")
                    path.unlink(missing_ok=True)
                    continue
                ledger[key] = sha
                _save_ledger(pair, ledger)
                stats["ingested"] += 1
                stats["rows_written"] += rows
                say(f"{symbol} {tag}: {rows} bars ({len(body) / 1e6:.1f} MB zip)")
        except ThrottleStop as stop:
            stats["stopped"] = str(stop)
            say(f"{symbol}: STOP, {stop}")
    finally:
        if own_client:
            client.close()
    stats["requests"] = gate.requests
    stats["throttle_signals"] = gate.hits
    stats["seconds"] = round(time.monotonic() - t0, 1)
    return stats
