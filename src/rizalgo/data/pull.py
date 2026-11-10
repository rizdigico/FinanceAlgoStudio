"""Pull vendor data into the store.

    .venv/bin/python -m rizalgo.data.pull --symbols EURUSD XAUUSD --start 2023-01-01
    .venv/bin/python -m rizalgo.data.pull --start 2015-01-01            # every instrument

Dispatches on ``instrument.vendor`` ("lse" | "histdata" | "dukascopy" | "binance_um") and
rewrites the manifest afterwards. Safe to interrupt and rerun: every downloader skips what has
already landed.

Order of work: Binance symbols first (fast bulk files), then the LSE and HistData symbols in
the order given (so ``--symbols EURUSD XAUUSD ...`` makes the first symbols complete first),
then Dukascopy.

* LSE (``rizalgo.data.lse``): paced, budget-aware (60 calls a minute, 12.5 M rows a day on the
  free plan, we plan 85 %). When a budget is reached the run stops and says so; with
  ``--lse-wait`` it sleeps until the documented reset and resumes (the way to run the full
  list unattended: about 2.5 symbols a day).
* HistData (``rizalgo.data.histdata``): one request at a time, >= 2.5 s apart, 5-minute
  back-off on a throttle signal, stop after three.
* Dukascopy runs in polite mode by default (one worker, >= 1.5 s between requests, minutes of
  back-off on the first 429/503, hard stop after sustained throttling); ``--fast`` restores
  the old multi-worker mode.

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
from rizalgo.data import binance, dukascopy, histdata, lse, manifest

VENDORS = ("lse", "histdata", "dukascopy", "binance_um")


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
    polite: bool = True,
    delay: float = 1.5,
    lse_wait: bool = False,
    lse_fraction: float = lse.DAILY_FRACTION,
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

    def refresh_manifest(label: str) -> None:
        if not update_manifest:
            return
        try:
            manifest.update()
            _log(f"manifest updated after {label}")
        except Exception as e:  # noqa: BLE001
            _log(f"manifest update failed: {type(e).__name__}: {e}")

    crypto = [s for s in symbols if insts[s].vendor == "binance_um"]
    duka = [s for s in symbols if insts[s].vendor == "dukascopy"]
    lse_syms = [s for s in symbols if insts[s].vendor == "lse"]
    hd_syms = [s for s in symbols if insts[s].vendor == "histdata"]
    _log(
        f"pull {len(symbols)} symbols {d0}..{d1}: {len(crypto)} binance_um, {len(lse_syms)} lse, "
        f"{len(hd_syms)} histdata, {len(duka)} dukascopy"
    )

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

    # ---- LSE and HistData: symbol by symbol in the order given
    lse_client = None
    lse_halted = False
    for sym in [x for x in symbols if x in lse_syms or x in hd_syms]:
        if sym in hd_syms:
            _log(f"[histdata] {sym} start")
            try:
                st = histdata.download(sym, d0, d1, log=_log)
                results.append(st)
                _log(
                    f"[histdata] {sym} done: {st['fetched']} fetched, {st['cached']} cached, "
                    f"{st['rows_written']} bars written, {st['failed']} failed, "
                    f"{st['requests']} requests, {st['seconds']}s"
                    + (f"; STOPPED: {st['stopped']}" if st["stopped"] else "")
                )
            except Exception as e:  # noqa: BLE001
                _log(f"[histdata] {sym} FAILED: {type(e).__name__}: {e}")
                traceback.print_exc(file=sys.stdout)
                results.append({"symbol": sym, "error": f"{type(e).__name__}: {e}"})
            refresh_manifest(sym)
            continue
        if lse_halted:
            _log(f"[lse] {sym} skipped: an LSE budget was reached earlier in this run")
            continue
        try:
            if lse_client is None:
                lse_client = lse.LseClient()
            while True:
                _log(f"[lse] {sym} start")
                st = lse.download(sym, d0, d1, log=_log, client=lse_client, fraction=lse_fraction)
                results.append(st)
                _log(
                    f"[lse] {sym}: {st['fetched']} windows fetched, {st['cached']} cached, "
                    f"{st['rows_written']} bars written, {st['calls']} calls, {st['seconds']}s"
                )
                refresh_manifest(sym)
                if not st["stopped"]:
                    break
                _log(f"[lse] budget reached: {st['stopped']}")
                if not lse_wait:
                    lse_halted = True
                    break
                nap = float(st["resets_in"] or 0) + 120.0 if st["resets_in"] else 3600.0
                _log(f"[lse] waiting {nap / 3600:.1f} h for the documented reset, then resuming")
                time.sleep(nap)
        except Exception as e:  # noqa: BLE001
            _log(f"[lse] {sym} FAILED: {type(e).__name__}: {e}")
            traceback.print_exc(file=sys.stdout)
            results.append({"symbol": sym, "error": f"{type(e).__name__}: {e}"})
    if lse_client is not None:
        lse_client.close()

    if order not in ("year", "symbol"):
        raise ValueError(f"order must be 'year' or 'symbol', not {order!r}")
    if order == "year":
        chunks = _year_chunks(d0, d1)
        if not newest_first:
            chunks = chunks[::-1]
        jobs = [
            (sym, a, b, f"{a.year} {i}/{len(duka)}")
            for a, b in chunks
            for i, sym in enumerate(duka, 1)
        ]
    else:
        jobs = [(sym, d0, d1, f"{i}/{len(duka)}") for i, sym in enumerate(duka, 1)]

    for k, (sym, a, b, tag) in enumerate(jobs):
        _log(f"[dukascopy {tag}] {sym} {a}..{b} start")
        try:
            st = dukascopy.download(
                sym,
                a,
                b,
                workers=workers,
                newest_first=newest_first,
                log=_log,
                polite=polite,
                delay=delay,
            )
            results.append(st)
            _log(
                f"[dukascopy {tag}] {sym} {a}..{b} done: fetched {st['fetched']} "
                f"files ({st['bytes'] / 1e6:.1f} MB), {st['empty']} empty, {st['failed']} "
                f"failed, {st['cached']} cached, {st['rows_written']} bars written, "
                f"{st['throttle_signals']} throttle signals, {st['seconds']}s, "
                f"{st['files_per_sec']} files/s"
                + (f"; STOPPED: {st['stopped']}" if st["stopped"] else "")
            )
            if st["stopped"]:
                _log("[dukascopy] throttled; stopping Dukascopy work (rerun later to resume)")
                refresh_manifest(sym)
                break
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
    ap.add_argument(
        "--end", default=None, help="last day, YYYY-MM-DD (inclusive); default yesterday"
    )
    ap.add_argument("--workers", type=int, default=4, help="Dukascopy threads (--fast mode only)")
    ap.add_argument("--fast", action="store_true", help="Dukascopy: multi-worker, no polite mode")
    ap.add_argument("--delay", type=float, default=1.5, help="Dukascopy polite delay, seconds")
    ap.add_argument(
        "--lse-wait",
        action="store_true",
        help="when an LSE daily/weekly budget is reached, sleep until its documented reset and resume",
    )
    ap.add_argument(
        "--lse-fraction",
        type=float,
        default=lse.DAILY_FRACTION,
        help="share of the LSE daily rows / weekly bytes this run may plan",
    )
    ap.add_argument("--no-manifest", action="store_true", help="do not rewrite the manifest")
    ap.add_argument(
        "--order",
        choices=("year", "symbol"),
        default="year",
        help="Dukascopy work order: year by year across symbols, or symbol by symbol",
    )
    ap.add_argument(
        "--oldest-first",
        action="store_true",
        help="fill from --start forward (default: newest first)",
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
        polite=not args.fast,
        delay=args.delay,
        lse_wait=args.lse_wait,
        lse_fraction=args.lse_fraction,
    )
    return 1 if any("error" in r for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
