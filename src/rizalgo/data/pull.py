"""Pull vendor data into the store.

    .venv/bin/python -m rizalgo.data.pull --symbols EURUSD XAUUSD --start 2023-01-01
    .venv/bin/python -m rizalgo.data.pull --start 2015-01-01            # every instrument

Dispatches on ``instrument.vendor`` ("dukascopy" | "binance_um") and rewrites the manifest
afterwards. Safe to interrupt and rerun: both downloaders skip what has already landed.

Order of work: Binance symbols first (fast bulk files), then Dukascopy.

* ``--order year`` (default): one calendar year at a time, newest year first, each year
  looping over the symbols in the order given, so an interrupted backfill leaves every symbol
  with its recent history.
* ``--order symbol``: one symbol at a time over the whole range, in the order given, so the
  first symbols are complete as early as possible. ``--oldest-first`` makes each symbol fill
  from ``--start`` forward instead of from ``--end`` backward.

Bars are merged into the Parquet store month by month as they arrive, never only at the end.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
import time
import traceback

from rizalgo.core import config as _cfg
from rizalgo.data import binance, dukascopy, manifest

VENDORS = ("dukascopy", "binance_um")


def _log(msg: str) -> None:
    stamp = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{stamp}Z] {msg}", flush=True)


def _year_chunks(start: dt.date, end: dt.date) -> list[tuple[dt.date, dt.date]]:
    """Calendar-year slices of [start, end], newest first."""
    out = []
    for year in range(end.year, start.year - 1, -1):
        a = max(start, dt.date(year, 1, 1))
        b = min(end, dt.date(year, 12, 31))
        if a <= b:
            out.append((a, b))
    return out


def pull(
    symbols: list[str] | None,
    start: str,
    end: str | None = None,
    *,
    workers: int = 4,
    update_manifest: bool = True,
    order: str = "year",
    newest_first: bool = True,
) -> list[dict]:
    """Download ``symbols`` (None = every configured instrument) for ``start``..``end``.

    ``start`` and ``end`` are inclusive calendar dates; ``end`` defaults to yesterday (UTC).
    ``order`` ("year" | "symbol") and ``newest_first`` set the Dukascopy work order (see the
    module docstring). Returns the per-call stats dicts of the downloaders. A failure on one symbol is logged
    and does not stop the others.
    """
    insts = _cfg.instruments()
    if symbols is None:
        symbols = list(insts)
    unknown = [s for s in symbols if s not in insts]
    if unknown:
        raise KeyError(f"unknown instruments {unknown}; see configs/instruments.yaml")
    bad = [s for s in symbols if insts[s].vendor not in VENDORS]
    if bad:
        raise ValueError(f"no downloader for the vendor of {bad}")
    today = dt.datetime.now(dt.UTC).date()
    d0 = dt.date.fromisoformat(str(start)[:10])
    d1 = min(dt.date.fromisoformat(str(end)[:10]) if end else today, today - dt.timedelta(days=1))
    results: list[dict] = []
    t0 = time.monotonic()

    crypto = [s for s in symbols if insts[s].vendor == "binance_um"]
    duka = [s for s in symbols if insts[s].vendor == "dukascopy"]
    _log(f"pull {len(symbols)} symbols {d0}..{d1}: {len(crypto)} binance_um, {len(duka)} dukascopy")

    for i, sym in enumerate(crypto, 1):
        _log(f"[binance {i}/{len(crypto)}] {sym} start")
        try:
            st = binance.download(sym, d0, d1, log=_log)
            results.append(st)
            _log(
                f"[binance {i}/{len(crypto)}] {sym} done: {st['rows_written']} bars, "
                f"{st['funding_rows']} funding rows, {st['files']} files "
                f"({st['checksum_verified']} checksum-verified, {st['skipped']} already had), "
                f"{st['seconds']}s"
            )
        except Exception as e:  # noqa: BLE001 - keep the batch going
            _log(f"[binance] {sym} FAILED: {type(e).__name__}: {e}")
            traceback.print_exc(file=sys.stdout)
            results.append({"symbol": sym, "error": f"{type(e).__name__}: {e}"})
    if crypto and update_manifest:
        manifest.update()

    if order not in ("year", "symbol"):
        raise ValueError(f"order must be 'year' or 'symbol', not {order!r}")
    if order == "year":
        chunks = _year_chunks(d0, d1)
        if not newest_first:
            chunks = chunks[::-1]
        jobs = [(sym, a, b, f"{a.year} {i}/{len(duka)}") for a, b in chunks
                for i, sym in enumerate(duka, 1)]
    else:
        jobs = [(sym, d0, d1, f"{i}/{len(duka)}") for i, sym in enumerate(duka, 1)]

    def refresh_manifest(label: str) -> None:
        if not update_manifest:
            return
        try:
            manifest.update()
            _log(f"manifest updated after {label}")
        except Exception as e:  # noqa: BLE001
            _log(f"manifest update failed: {type(e).__name__}: {e}")

    for k, (sym, a, b, tag) in enumerate(jobs):
        _log(f"[dukascopy {tag}] {sym} {a}..{b} start")
        try:
            st = dukascopy.download(
                sym, a, b, workers=workers, newest_first=newest_first, log=_log
            )
            results.append(st)
            _log(
                f"[dukascopy {tag}] {sym} {a}..{b} done: fetched {st['fetched']} "
                f"files ({st['bytes'] / 1e6:.1f} MB), {st['empty']} empty, {st['failed']} "
                f"failed, {st['cached']} cached, {st['rows_written']} bars written, "
                f"{st['throttle_signals']} throttle signals, {st['seconds']}s, "
                f"{st['files_per_sec']} files/s"
            )
        except Exception as e:  # noqa: BLE001 - keep the batch going
            _log(f"[dukascopy] {sym} {a.year} FAILED: {type(e).__name__}: {e}")
            traceback.print_exc(file=sys.stdout)
            results.append({"symbol": sym, "error": f"{type(e).__name__}: {e}"})
        last_of_group = k + 1 == len(jobs) or (order == "year" and jobs[k + 1][1] != a)
        if order == "symbol" or last_of_group:
            refresh_manifest(sym if order == "symbol" else str(a.year))
    _log(f"pull finished in {time.monotonic() - t0:.0f}s")
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m rizalgo.data.pull", description="Pull vendor data into the bar store."
    )
    ap.add_argument("--symbols", nargs="*", default=None, help="default: every instrument")
    ap.add_argument("--start", required=True, help="first day, YYYY-MM-DD (inclusive)")
    ap.add_argument("--end", default=None, help="last day, YYYY-MM-DD (inclusive); default yesterday")
    ap.add_argument("--workers", type=int, default=4, help="Dukascopy download threads")
    ap.add_argument("--no-manifest", action="store_true", help="do not rewrite the manifest")
    ap.add_argument(
        "--order",
        choices=("year", "symbol"),
        default="year",
        help="Dukascopy work order: year by year across symbols, or symbol by symbol",
    )
    ap.add_argument(
        "--oldest-first", action="store_true", help="fill from --start forward (default: newest first)"
    )
    args = ap.parse_args(argv)
    symbols = args.symbols or None
    results = pull(
        symbols,
        args.start,
        args.end,
        workers=args.workers,
        update_manifest=not args.no_manifest,
        order=args.order,
        newest_first=not args.oldest_first,
    )
    return 1 if any("error" in r for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
