"""London Strategic Edge (LSE) 1-minute candle downloader: FX, metals and energy history.

The service
-----------
Host ``https://download.londonstrategicedge.com``, every call a ``GET /v3/...``, the key in the
``X-API-Key`` header (the server also accepts ``?key=``; this module never puts the key in a
URL). The key is read from the environment variable ``LSE_API_KEY`` or, failing that, from the
gitignored ``.env`` file in the repo root, at run time only. It is never logged, printed or
stored anywhere else. Documentation: https://github.com/londonstrategicedge/lse-data
(``docs/api.md``, shipped inside ``pip download lse-data``) and
https://londonstrategicedge.com/llms.txt.

Limits of the free plan (as the live ``GET /v3/usage`` of our key reports them)
-------------------------------------------------------------------------------
* 60 calls a minute, counting every call; past it ``429 calls-exhausted`` with ``Retry-After``.
* 12,500,000 rows a day (``rows.per_day``, resets 00:00 UTC) and 2,500,000 rows per export
  (``rows.per_export``).
* A weekly download allowance of 12.5 GiB (``weekly.allowance_bytes``, resets Monday 00:00 UTC).
* ONE download at a time per key; bytes are paced at 50 Mbit/s.

The docs page and ``llms.txt`` quote other figures (200 calls a minute, 1-2 million rows per
export); the numbers above are what the server itself reports, and they are the ones used.

This module stays well inside them: calls are paced ``MIN_INTERVAL`` apart (30 a minute), only
``DAILY_FRACTION`` (85 %) of the daily row budget and of the weekly byte allowance is ever
planned, and one export (a calendar year or month) is always far below the per-export cap. When
a budget is reached the run STOPS with :class:`QuotaStop`, reports it and leaves the run
resumable; it does not retry against a quota. ``wait_for_reset`` is an explicit opt-in that
sleeps until the documented reset and then resumes.

Data
----
* Forex 1m from 2009-09, gold and silver from 2003, WTI from 2013, Brent from 2010-12, UTC.
* The candle is built from QUOTES and is the MID of bid and ask: checked against the
  Dukascopy bid/ask bars on disk (EURUSD, 2015-01-05..09), the median close difference to
  the Dukascopy mid is 0.0000 bps (to the bid +0.127 bps, to the ask -0.126 bps) and the
  1-minute return correlation at lag 0 is 0.990, at lags +-1 and +-2 about 0. So the bars are
  aligned (stamp = bar OPEN, UTC) and carry one price: instruments using it are ``bid_ask:
  false`` and the loader adds a synthetic spread symmetrically around it.
* Columns ``time, open, high, low, close, volume, trades``. ``volume`` is 0 for quote-priced
  instruments; ``trades`` is the number of ticks in the minute and is what we store in the
  store's ``volume`` column (activity proxy).
* US index CFD history at 1 minute is NOT available before 2023-02 (cash session only), and
  the ``futures`` market starts 2017-04 (see docs/data/QA_REPORT.md), so indices stay on
  HistData.

Licence: "Data retrieved with an LSE key may be used for your own research, trading and model
training, including for commercial purposes. It may not be redistributed, resold, or otherwise
made available to third parties" (README of lse-data; ``llms.txt``). ``data/`` is gitignored
and any Hugging Face sync repo must stay private.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import os
import time
from collections.abc import Callable
from pathlib import Path

import httpx
import polars as pl

from rizalgo.core import config as _cfg
from rizalgo.data import store
from rizalgo.data._http import USER_AGENT

BASE_URL = "https://download.londonstrategicedge.com"
KEY_HEADER = "X-API-Key"
KEY_ENV = "LSE_API_KEY"
MIN_INTERVAL = 2.0  # seconds between calls: 30 a minute against a limit of 60
DAILY_FRACTION = 0.85
MAX_TRANSIENT_TRIES = 4
JOB_POLL_SECONDS = 5.0
JOB_MAX_POLLS = 120

Log = Callable[[str], None]


class LseError(RuntimeError):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(f"HTTP {status} {code}: {message}")
        self.status = status
        self.code = code
        self.message = message


class QuotaStop(RuntimeError):
    """A documented limit (daily rows, weekly bytes, ...) is reached: stop, do not retry."""

    def __init__(self, reason: str, resets_in: float = 0.0) -> None:
        super().__init__(reason)
        self.reason = reason
        self.resets_in = float(resets_in)


# --------------------------------------------------------------------------- key


def api_key() -> str:
    """The API key from ``LSE_API_KEY`` or the repo-root ``.env``. Never log the result."""
    k = os.environ.get(KEY_ENV)
    if not k:
        env = _cfg.repo_root() / ".env"
        if env.exists():
            for line in env.read_text().splitlines():
                line = line.strip()
                if line.startswith(f"{KEY_ENV}="):
                    k = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if not k:
        raise RuntimeError(f"{KEY_ENV} is not set in the environment or in .env")
    return k


# --------------------------------------------------------------------------- pure helpers


def split_vendor_symbol(vendor_symbol: str) -> tuple[str, str]:
    """``"forex:EUR_USD"`` -> ``("forex", "EUR_USD")``."""
    market, sep, sym = vendor_symbol.partition(":")
    if not sep or not market or not sym:
        raise ValueError(f"LSE vendor_symbol must look like 'market:SYMBOL', got {vendor_symbol!r}")
    return market, sym


def ts_arg(d: dt.date | dt.datetime) -> str:
    """UTC timestamp argument ``YYYY-MM-DD HH:MM:SS`` (the upper bound of a window is excluded)."""
    if isinstance(d, dt.datetime):
        d = d.astimezone(dt.UTC) if d.tzinfo else d
        return d.strftime("%Y-%m-%d %H:%M:%S")
    return f"{d.isoformat()} 00:00:00"


def plan_chunks(
    start: dt.date, end: dt.date, today: dt.date
) -> list[tuple[dt.date, dt.date, bool]]:
    """Export windows ``[from, to)`` covering days ``start..end`` inclusive, oldest first.

    Whole past calendar years are one window each; the current year is split into months so a
    refresh only re-fetches the open month. The third element says whether the window is
    final (it ended at least two days before today): final windows are never re-fetched.
    """
    out: list[tuple[dt.date, dt.date, bool]] = []
    stop = end + dt.timedelta(days=1)  # exclusive
    y = start.year
    while dt.date(y, 1, 1) < stop:
        y0, y1 = dt.date(y, 1, 1), dt.date(y + 1, 1, 1)
        if y < today.year:
            a, b = max(y0, start), min(y1, stop)
            if a < b:
                out.append((a, b, b <= today - dt.timedelta(days=2)))
        else:
            m = 1
            while m <= 12:
                m0 = dt.date(y, m, 1)
                m1 = dt.date(y + (m == 12), m % 12 + 1, 1)
                a, b = max(m0, start), min(m1, stop)
                if a < b:
                    out.append((a, b, b <= today - dt.timedelta(days=2)))
                m += 1
        y += 1
    return out


def parse_candles(body: bytes, fmt: str = "parquet") -> pl.DataFrame:
    """Vendor export (parquet or csv) -> frame in the store schema.

    The single quote-derived price goes into both bid_* and ask_* columns; ``volume`` is the
    minute's tick count (``trades``) because the vendor's own volume is 0 for quotes. Rows with
    a null price, and duplicate stamps, are dropped.
    """
    df = pl.read_parquet(io.BytesIO(body)) if fmt == "parquet" else pl.read_csv(io.BytesIO(body))
    need = {"time", "open", "high", "low", "close"}
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"LSE export lacks columns {sorted(missing)}; has {df.columns}")
    t = df["time"]
    if t.dtype == pl.String:
        t = t.str.strptime(pl.Datetime("ns"), "%Y-%m-%d %H:%M:%S%.f", strict=False)
    df = df.with_columns(t.alias("time"))
    if df.schema["time"].time_zone is None:  # type: ignore[union-attr]
        ts = pl.col("time").dt.replace_time_zone("UTC")
    else:
        ts = pl.col("time").dt.convert_time_zone("UTC")
    ticks = pl.col("trades").cast(pl.Float64) if "trades" in df.columns else pl.lit(0.0)
    cols = {c: pl.col(c).cast(pl.Float64) for c in ("open", "high", "low", "close")}
    out = df.select(
        ts.dt.cast_time_unit("ns").alias("ts"),
        *[cols[c].alias(f"bid_{c}") for c in cols],
        *[cols[c].alias(f"ask_{c}") for c in cols],
        ticks.alias("volume"),
    ).drop_nulls(["ts", "bid_open", "bid_high", "bid_low", "bid_close"])
    return out.unique(subset="ts", keep="last", maintain_order=False).sort("ts")


# --------------------------------------------------------------------------- client


class LseClient:
    """Paced, key-safe access to the LSE data server. One request at a time."""

    def __init__(
        self,
        key: str | None = None,
        *,
        client: httpx.Client | None = None,
        min_interval: float = MIN_INTERVAL,
        sleep=time.sleep,
        clock=time.monotonic,
    ) -> None:
        self._own = client is None
        self._key = key if key is not None else api_key()
        self.http = client or httpx.Client(
            base_url=BASE_URL,
            headers={"User-Agent": USER_AGENT},
            timeout=httpx.Timeout(300.0, connect=30.0),
            follow_redirects=False,
        )
        self.min_interval = float(min_interval)
        self._sleep = sleep
        self._clock = clock
        self._last = -1e18
        self.calls = 0
        self.rows_exported = 0
        self.bytes_exported = 0

    def close(self) -> None:
        if self._own:
            self.http.close()

    def _pace(self) -> None:
        wait = self._last + self.min_interval - self._clock()
        if wait > 0:
            self._sleep(wait)
        self._last = self._clock()

    def get(self, path: str, params: dict | None = None, *, headers: dict | None = None):
        """GET ``path`` with the key header.

        * per-minute 429 (``calls-exhausted``): wait the server's ``Retry-After`` once, then stop;
        * our own previous download still open (``connections-exhausted`` / ``exports-busy``):
          wait 30 s, up to three times;
        * any other 429 or ``allowance-exhausted``: :class:`QuotaStop`, never retried;
        * transport errors and 502/503/504: back off 15, 30, 60 s (at most four tries);
        * everything else raises :class:`LseError`.
        """
        h = {KEY_HEADER: self._key, **(headers or {})}
        waited_calls = False
        busy = 0
        transient = 0
        while True:
            self._pace()
            self.calls += 1
            try:
                r = self.http.get(path, params=params, headers=h)
            except (httpx.TransportError, httpx.StreamError) as e:
                transient += 1
                if transient >= MAX_TRANSIENT_TRIES:
                    raise LseError(0, "transport", type(e).__name__) from None
                self._sleep(15.0 * 2 ** (transient - 1))
                continue
            if r.status_code < 400:
                return r
            code, msg, retry = "", "", 0.0
            try:
                j = r.json()
                code, msg = str(j.get("code", "")), str(j.get("message", ""))
                retry = float(j.get("retry_after") or r.headers.get("retry-after") or 0)
            except (ValueError, TypeError, AttributeError):
                msg = r.text[:200]
            if r.status_code == 429 and code == "calls-exhausted" and not waited_calls:
                waited_calls = True
                self._sleep(max(retry, 1.0) + 1.0)
                continue
            if r.status_code in (429, 503) and code in ("connections-exhausted", "exports-busy"):
                busy += 1
                if busy > 3:
                    raise LseError(r.status_code, code, msg)
                self._sleep(30.0)
                continue
            if r.status_code == 429 or code in ("allowance-exhausted", "calls-exhausted"):
                raise QuotaStop(f"{code or 'HTTP 429'}: {msg}", retry)
            if r.status_code in (502, 503, 504):
                transient += 1
                if transient >= MAX_TRANSIENT_TRIES:
                    raise LseError(r.status_code, code, msg)
                self._sleep(15.0 * 2 ** (transient - 1))
                continue
            raise LseError(r.status_code, code, msg)

    # ---- calls

    def usage(self) -> dict:
        return self.get("/v3/usage").json()

    def estimate(self, market: str, symbol: str, a: dt.date, b: dt.date, fmt: str) -> dict:
        return self.get(
            "/v3/estimate",
            {
                "market": market,
                "symbol": symbol,
                "timeframe": "1m",
                "from": ts_arg(a),
                "to": ts_arg(b),
                "format": fmt,
                "adjusted": 0,
            },
        ).json()

    def export(
        self, market: str, symbol: str, a: dt.date, b: dt.date, fmt: str = "parquet"
    ) -> tuple[bytes, dict]:
        """One export window ``[a, b)`` as file bytes, and its reported facts.

        Handles the 200 (bytes at once) and 202 (prepared job: poll, then fetch) answers and
        verifies the SHA-256 and row count the server states. A window with no stored rows
        (404 data-unavailable) returns ``(b"", {"rows": 0})``.
        """
        params = {
            "market": market,
            "symbol": symbol,
            "timeframe": "1m",
            "from": ts_arg(a),
            "to": ts_arg(b),
            "format": fmt,
            "adjusted": 0,
        }
        try:
            r = self.get("/v3/export", params)
        except LseError as e:
            if e.status == 404 and e.code == "data-unavailable":
                return b"", {"rows": 0}
            raise
        facts: dict = {}
        if r.status_code == 202:
            job = r.json()
            for _ in range(JOB_MAX_POLLS):
                if job.get("status") == "ready":
                    break
                if job.get("status") in ("failed", "expired"):
                    raise LseError(502, "export-failed", f"job {job.get('status')}")
                self._sleep(JOB_POLL_SECONDS)
                job = self.get(job["status_url"]).json()
            else:
                raise LseError(504, "timeout", "export job did not finish in time")
            r = self.get(job["download_url"])
            facts["sha256"] = job.get("checksum")
        body = r.content
        hdr = r.headers
        facts["sha256"] = hdr.get("x-checksum-sha256") or facts.get("sha256")
        if hdr.get("x-export-rows") is not None:
            facts["rows"] = int(hdr["x-export-rows"])
        if facts.get("sha256") and hashlib.sha256(body).hexdigest() != facts["sha256"]:
            raise LseError(502, "checksum", "downloaded bytes do not match x-checksum-sha256")
        self.bytes_exported += len(body)
        self.rows_exported += facts.get("rows", 0)
        return body, facts


# --------------------------------------------------------------------------- orchestration


def raw_root(symbol: str) -> Path:
    return Path(_cfg.data_dir()) / "raw" / "lse" / symbol


def _ledger_path(symbol: str) -> Path:
    return raw_root(symbol) / "ledger.json"


def _load_ledger(symbol: str) -> dict:
    p = _ledger_path(symbol)
    try:
        return json.loads(p.read_text()) if p.exists() else {}
    except (json.JSONDecodeError, OSError):
        return {}


def _save_ledger(symbol: str, ledger: dict) -> None:
    p = _ledger_path(symbol)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.tmp")
    tmp.write_text(json.dumps(ledger, indent=1, sort_keys=True))
    tmp.replace(p)


def check_budget(
    usage: dict, need_rows: int, need_bytes: int = 0, fraction: float = DAILY_FRACTION
):
    """Raise :class:`QuotaStop` if planning ``need_rows`` more would pass our own budget.

    ``usage`` is the ``/v3/usage`` answer. Own budget = ``fraction`` of the daily rows and of
    the weekly bytes the server reports.
    """
    rows = usage.get("rows") or {}
    per_day = rows.get("per_day")
    if per_day:
        used = rows.get("used_today", 0)
        if used + need_rows > fraction * per_day:
            raise QuotaStop(
                f"daily row budget: {used:,} used of {per_day:,}, next export needs about "
                f"{need_rows:,} (own cap {fraction:.0%})",
                rows.get("resets_in_seconds", 0),
            )
        cap = rows.get("per_export")
        if cap and need_rows > cap:
            raise QuotaStop(f"export of {need_rows:,} rows exceeds per-export cap {cap:,}")
    wk = usage.get("weekly") or {}
    allow = wk.get("allowance_bytes", -1)
    if allow and allow > 0 and wk.get("used_bytes", 0) + need_bytes > fraction * allow:
        raise QuotaStop(
            f"weekly byte allowance: {wk.get('used_bytes', 0):,} used of {allow:,}; resets Monday 00:00 UTC"
        )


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
    log: Log | None = None,
    client: LseClient | None = None,
    fraction: float = DAILY_FRACTION,
    fmt: str = "parquet",
) -> dict:
    """Download ``symbol`` from LSE for ``start``..``end`` (inclusive) into the bar store.

    ``end`` defaults to yesterday (UTC), clamped to it (today's bars are incomplete). Windows
    are fetched oldest first, each written to Parquet as it arrives; final windows already in
    the ledger are skipped. If a budget is reached ``stats["stopped"]`` says why and
    ``stats["resets_in"]`` gives seconds to the reset; rerunning resumes.
    """
    inst = _cfg.instrument(symbol)
    if inst.vendor != "lse":
        raise ValueError(f"{symbol} is not an LSE instrument (vendor={inst.vendor})")
    market, vsym = split_vendor_symbol(inst.vendor_symbol)
    say: Log = log or (lambda _m: None)
    today = dt.datetime.now(dt.UTC).date()
    d0 = _to_date(start)
    d1 = min(_to_date(end) or today, today - dt.timedelta(days=1))
    stats = {
        "symbol": symbol,
        "start": str(d0),
        "end": str(d1),
        "windows": 0,
        "fetched": 0,
        "cached": 0,
        "empty": 0,
        "failed": 0,
        "rows_written": 0,
        "bytes": 0,
        "calls": 0,
        "stopped": "",
        "resets_in": 0.0,
        "seconds": 0.0,
    }
    if d0 is None or d1 < d0:
        return stats
    t0 = time.monotonic()
    own = client is None
    c = client or LseClient()
    calls0 = c.calls
    ledger = _load_ledger(symbol)
    try:
        plan = plan_chunks(d0, d1, today)
        stats["windows"] = len(plan)
        for a, b, final in plan:
            key = f"{a}..{b}"
            if final and key in ledger:
                stats["cached"] += 1
                continue
            try:
                usage = c.usage()
                est = c.estimate(market, vsym, a, b, fmt)
                need = int(est.get("rows") or 0)
                if need == 0:
                    stats["empty"] += 1
                    say(f"{symbol} {key}: no stored rows at the vendor")
                    continue
                check_budget(
                    usage,
                    need,
                    int(est.get("ceiling_bytes") or est.get("estimated_bytes") or 0),
                    fraction,
                )
                body, facts = c.export(market, vsym, a, b, fmt)
            except QuotaStop as q:
                stats["stopped"] = q.reason
                stats["resets_in"] = q.resets_in
                say(f"{symbol}: STOP at {key}: {q.reason}")
                break
            except LseError as e:
                if e.status in (401, 403):  # key or plan problem: every window would fail
                    raise
                stats["failed"] += 1
                say(f"{symbol} {key}: FAILED {e}; continuing with the next window")
                continue
            if not body:
                stats["empty"] += 1
                continue
            frame = parse_candles(body, fmt)
            # x-export-rows is the server's estimate ("a month at either end in proportion"),
            # not an exact count; integrity is guaranteed by the SHA-256 check in export().
            if "rows" in facts and abs(frame.height - facts["rows"]) > max(
                500, 0.05 * frame.height
            ):
                say(
                    f"{symbol} {key}: note, server estimated {facts['rows']:,} rows, got {frame.height:,}"
                )
            written = store.replace_range(symbol, frame)
            ledger[key] = {
                "sha256": hashlib.sha256(body).hexdigest(),
                "rows": written,
                "fetched": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            _save_ledger(symbol, ledger)
            stats["fetched"] += 1
            stats["rows_written"] += written
            stats["bytes"] += len(body)
            say(
                f"{symbol} {key}: {written:,} bars ({len(body) / 1e6:.1f} MB); "
                f"calls so far {c.calls - calls0}, rows exported this run {c.rows_exported:,}"
            )
    finally:
        if own:
            c.close()
    stats["calls"] = c.calls - calls0
    stats["seconds"] = round(time.monotonic() - t0, 1)
    return stats
