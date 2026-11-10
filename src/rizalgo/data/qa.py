"""Data quality checks on the stored 1-minute bars.

``check(symbol)`` reads the whole stored history (lockbox included: this is an integrity
check on files, it returns no prices) and reports:

HARD errors (``ok`` becomes False)
    * duplicate or non-increasing timestamps
    * missing (NaN/inf) or non-positive prices
    * crossed quotes (bid > ask at the open or close of a bar) on more than
      ``CROSSED_TOLERANCE`` of the bars
    * OHLC inconsistency (high < max(open, close), low > min(open, close), high < low) on
      more than ``OHLC_TOLERANCE`` of the bars
    * scale jumps: consecutive daily median prices differing by more than ``SCALE_JUMP``x
      (the known Dukascopy x10 price-scale error) that also contain a one-minute move of at least
      ``SCALE_JUMP_MINUTE_FACTOR``; a multi-fold daily move made of ordinary minutes is only a
      warning (DOGEUSDT, 2021-01-29)

    * weekly-open alignment (session instruments): within a calendar year the first bar after
      each weekend gap must sit at one constant local clock time of the instrument's market
      (New York 17:00 for FX, 18:00 for US index CFDs and gold; Berlin, London or Tokyo for
      their indices) whatever the daylight-saving regime. A shifting open means the vendor's
      stamps do not match UTC (this is how the HistData daylight-saving offset was found).
      Error if at least a third of the years (and at least two) have under
      ``OPEN_ALIGN_YEAR_MIN`` of their weeks at the modal time; a warning for a single year.

SOFT findings (listed, ``ok`` unaffected)
    * crossed quotes / OHLC inconsistencies within tolerance
    * extreme one-bar returns against a robust (MAD) scale, and how many revert at once
    * unexpected gaps: more than ``GAP_DAYS`` days for session instruments (weekends are
      expected), more than ``CRYPTO_GAP_MINUTES`` minutes for 24x7 instruments
    * years with thin intraday coverage compared with the instrument's other years

``stats`` carries spread statistics (median, mean, p99, max in bps of mid), per-year coverage
and the counters behind every finding. Issues are prefixed ``ERROR:`` (hard) or ``warn:``.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import polars as pl

from rizalgo.core import config as _cfg
from rizalgo.core.types import NS_PER_DAY, NS_PER_SEC
from rizalgo.data import store

CROSSED_TOLERANCE = 1e-4  # fraction of bars
OHLC_TOLERANCE = 1e-4  # fraction of bars
SCALE_JUMP = 3.0  # ratio of consecutive daily medians
SCALE_JUMP_MINUTE_FACTOR = 2.0  # ... and a single 1-minute move at least this large
EXTREME_SIGMAS = 30.0  # robust sigmas for a one-bar return to count as extreme
EXTREME_MIN_ABS = 0.003  # and at least 0.3 %
GAP_DAYS = 3.0
CRYPTO_GAP_MINUTES = 60.0
OPEN_ALIGN_YEAR_MIN = 0.7  # a year whose opens are at the modal local time less often is bad
OPEN_ALIGN_MIN_WEEKS = 20
THIN_YEAR_RATIO = 0.6  # a full year with < 60 % of the median bars-per-day is thin
NS_PER_MIN = 60 * NS_PER_SEC


@dataclass
class QAReport:
    symbol: str
    rows: int
    first: str | None
    last: str | None
    issues: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    ok: bool = True

    def error(self, msg: str) -> None:
        self.issues.append(f"ERROR: {msg}")
        self.ok = False

    def warn(self, msg: str) -> None:
        self.issues.append(f"warn: {msg}")


def _iso(ns: int) -> str:
    return str(np.datetime64(int(ns), "ns").astype("datetime64[s]")) + "Z"


def _pct(x: float) -> str:
    return f"{100 * x:.4f}%"


def _open_zones(symbol: str) -> list[str]:
    """Time zones in which the instrument's weekly open should be a constant clock time."""
    try:
        inst = _cfg.instrument(symbol)
    except KeyError:
        return ["America/New_York"]
    if inst.asset_class == "index":
        return {
            "EUR": ["Europe/Berlin", "America/New_York"],
            "GBP": ["Europe/London", "America/New_York"],
            "JPY": ["Asia/Tokyo", "America/New_York"],
        }.get(inst.quote_ccy, ["America/New_York"])
    return ["America/New_York"]


def check_frame(
    symbol: str, df: pl.DataFrame, *, is_crypto: bool | None = None, check_open: bool = True
) -> QAReport:
    """Run every check on a frame in the store schema (not necessarily sorted or clean)."""
    if is_crypto is None:
        try:
            is_crypto = _cfg.instrument(symbol).session == "24x7"
        except KeyError:
            is_crypto = False
    n = df.height
    rep = QAReport(symbol=symbol, rows=n, first=None, last=None)
    if n == 0:
        rep.warn("no data stored")
        return rep
    ts = df["ts"].dt.epoch("ns").to_numpy().astype(np.int64)
    px = {c: df[c].to_numpy().astype(np.float64) for c in store.PRICE_COLS}
    rep.first, rep.last = _iso(ts.min()), _iso(ts.max())
    st = rep.stats

    # 1. timestamps
    d = np.diff(ts)
    dup = int((d == 0).sum())
    back = int((d < 0).sum())
    st["duplicate_ts"] = dup
    st["non_increasing_ts"] = dup + back
    if dup:
        rep.error(f"{dup} duplicate timestamps")
    if back:
        rep.error(f"{back} timestamps go backwards (not sorted)")
    off_grid = int((ts % NS_PER_MIN != 0).sum())
    st["off_minute_grid"] = off_grid
    if off_grid:
        rep.warn(f"{off_grid} timestamps are not on a whole minute")
    if dup or back:  # the remaining checks need a clean, ordered series
        order = np.argsort(ts, kind="stable")
        ts = ts[order]
        px = {k: v[order] for k, v in px.items()}
        keep = np.concatenate(([True], np.diff(ts) > 0))
        ts = ts[keep]
        px = {k: v[keep] for k, v in px.items()}
        d = np.diff(ts)
    m = len(ts)

    # 2. missing / non-positive prices
    bad_val = np.zeros(m, dtype=bool)
    nonpos = np.zeros(m, dtype=bool)
    for v in px.values():
        bad_val |= ~np.isfinite(v)
        nonpos |= v <= 0
    st["non_finite_prices"] = int(bad_val.sum())
    st["non_positive_prices"] = int((nonpos & ~bad_val).sum())
    if bad_val.any():
        rep.error(f"{int(bad_val.sum())} bars with NaN/inf prices (first {_iso(ts[bad_val][0])})")
    if (nonpos & ~bad_val).any():
        k = nonpos & ~bad_val
        rep.error(f"{int(k.sum())} bars with non-positive prices (first {_iso(ts[k][0])})")
    good = ~(bad_val | nonpos)

    # 3. crossed quotes
    crossed = good & ((px["bid_close"] > px["ask_close"]) | (px["bid_open"] > px["ask_open"]))
    n_cross = int(crossed.sum())
    st["crossed_bars"] = n_cross
    st["crossed_frac"] = n_cross / m
    if n_cross:
        msg = f"{n_cross} bars with bid > ask ({_pct(n_cross / m)}, first {_iso(ts[crossed][0])})"
        if n_cross / m > CROSSED_TOLERANCE:
            rep.error(msg + f" exceeds tolerance {_pct(CROSSED_TOLERANCE)}")
        else:
            rep.warn(msg)

    # 4. OHLC consistency, each side
    incons = np.zeros(m, dtype=bool)
    for side in ("bid", "ask"):
        o, h, l, c = (px[f"{side}_{k}"] for k in ("open", "high", "low", "close"))
        incons |= (h < np.maximum(o, c)) | (l > np.minimum(o, c)) | (h < l)
    incons &= good
    n_inc = int(incons.sum())
    st["ohlc_inconsistent_bars"] = n_inc
    if n_inc:
        msg = (
            f"{n_inc} bars with inconsistent OHLC ({_pct(n_inc / m)}, first {_iso(ts[incons][0])})"
        )
        if n_inc / m > OHLC_TOLERANCE:
            rep.error(msg + f" exceeds tolerance {_pct(OHLC_TOLERANCE)}")
        else:
            rep.warn(msg)

    mid = 0.5 * (px["bid_close"] + px["ask_close"])
    mid_ok = np.where(good, mid, np.nan)

    # 5. spread statistics (bps of mid)
    with np.errstate(invalid="ignore", divide="ignore"):
        spread_bps = (px["ask_close"] - px["bid_close"]) / mid_ok * 1e4
    sp = spread_bps[np.isfinite(spread_bps)]
    if len(sp):
        st["spread_bps_median"] = float(np.median(sp))
        st["spread_bps_mean"] = float(sp.mean())
        st["spread_bps_p99"] = float(np.quantile(sp, 0.99))
        st["spread_bps_max"] = float(sp.max())

    # 6. extreme one-bar returns against a robust scale
    if m > 2:
        with np.errstate(invalid="ignore", divide="ignore"):
            r = np.diff(np.log(mid_ok))
        fin = np.isfinite(r)
        rr = r[fin]
        if len(rr) > 10:
            med = np.median(rr)
            scale = 1.4826 * np.median(np.abs(rr - med))
            if scale <= 0:
                q75, q25 = np.quantile(rr, [0.75, 0.25])
                scale = (q75 - q25) / 1.349
            if scale <= 0:
                scale = float(rr.std())
            st["ret_robust_sigma"] = float(scale)
            thr = max(EXTREME_SIGMAS * scale, EXTREME_MIN_ABS)
            consecutive = d <= 5 * NS_PER_MIN  # ignore the first bar after a session gap
            ext = fin & consecutive & (np.abs(r) > thr)
            n_ext = int(ext.sum())
            st["extreme_returns"] = n_ext
            st["extreme_threshold"] = float(thr)
            if n_ext:
                idx = np.flatnonzero(ext)
                nxt = idx[idx + 1 < len(r)]
                with np.errstate(invalid="ignore"):
                    revert = int((np.abs(r[nxt] + r[nxt + 1]) < 0.3 * np.abs(r[nxt])).sum())
                st["extreme_returns_reverting"] = revert
                top = idx[np.argsort(-np.abs(r[idx]))[:3]]
                tops = ", ".join(f"{100 * r[i]:+.2f}% at {_iso(ts[i + 1])}" for i in top)
                rep.warn(
                    f"{n_ext} one-bar returns beyond {100 * thr:.2f}% "
                    f"({EXTREME_SIGMAS:.0f} robust sigmas); {revert} revert on the next bar; "
                    f"largest: {tops}"
                )

    # 7. scale jumps between consecutive daily medians
    day = ts // NS_PER_DAY
    starts = np.concatenate(([0], np.flatnonzero(day[1:] != day[:-1]) + 1))
    day_ids = day[starts]
    daily = (
        pl.DataFrame({"day": day, "mid": mid_ok})
        .group_by("day", maintain_order=True)
        .agg(pl.col("mid").drop_nans().median())
    )
    dmed = daily["mid"].to_numpy().astype(np.float64)
    st["days_with_data"] = int(len(day_ids))
    if len(dmed) > 1:
        with np.errstate(invalid="ignore", divide="ignore"):
            ratio = dmed[1:] / dmed[:-1]
        jump = np.isfinite(ratio) & ((ratio > SCALE_JUMP) | (ratio < 1.0 / SCALE_JUMP))
        # A scale error is a DISCONTINUITY: one minute where the price jumps by a large factor.
        # A genuine multi-fold daily move (a meme-coin squeeze) is a run of ordinary minutes.
        hard = np.zeros(len(ratio), dtype=bool)
        if jump.any() and m > 2:
            dayr = day[1:]
            absr = np.abs(r)
            for i in np.flatnonzero(jump):
                sel = (dayr == day_ids[i]) | (dayr == day_ids[i + 1])
                if sel.any() and np.nanmax(absr[sel]) >= np.log(SCALE_JUMP_MINUTE_FACTOR):
                    hard[i] = True
        else:
            hard = jump
        st["scale_jumps"] = int(hard.sum())
        st["gradual_daily_jumps"] = int((jump & ~hard).sum())
        if (jump & ~hard).any():
            g = np.flatnonzero(jump & ~hard)
            ex = ", ".join(
                f"x{ratio[i]:.3g} on {_iso(day_ids[i + 1] * NS_PER_DAY)[:10]}" for i in g[:5]
            )
            rep.warn(
                f"{len(g)} multi-fold daily moves without a one-minute discontinuity "
                f"(genuine price run, not a scale error): {ex}"
            )
        if hard.any():
            j = np.flatnonzero(hard)
            ex = ", ".join(
                f"x{ratio[i]:.3g} on {_iso(day_ids[i + 1] * NS_PER_DAY)[:10]}" for i in j[:5]
            )
            rep.error(f"{len(j)} scale jumps between consecutive daily median prices: {ex}")
    else:
        st["scale_jumps"] = 0

    # 8. gaps
    if m > 1:
        gap_ns = (CRYPTO_GAP_MINUTES * 60 if is_crypto else GAP_DAYS * 86_400) * NS_PER_SEC
        g = np.flatnonzero(d > gap_ns)
        st["gaps"] = int(len(g))
        st["max_gap_hours"] = float(d.max() / NS_PER_SEC / 3600)
        if len(g):
            order = g[np.argsort(-d[g])[:5]]
            ex = ", ".join(
                f"{d[i] / NS_PER_SEC / 3600:.1f}h after {_iso(ts[i])}" for i in sorted(order)
            )
            label = f"{CRYPTO_GAP_MINUTES:.0f} min" if is_crypto else f"{GAP_DAYS:.0f} days"
            rep.warn(f"{len(g)} gaps longer than {label}; largest: {ex}")

    # 8b. weekly open at a constant local time of the instrument's market (clock / DST check)
    if check_open and not is_crypto and m > 1:
        zones = _open_zones(symbol)
        wk = np.flatnonzero(d > 40 * 3600 * NS_PER_SEC) + 1  # first bar after a weekend-sized gap
        opens = ts[wk]
        dow = (opens // NS_PER_DAY + 3) % 7  # 0 = Monday; a weekly open is Sunday or Monday UTC
        opens = opens[(dow == 6) | (dow == 0)]
        if len(opens) >= OPEN_ALIGN_MIN_WEEKS:
            best = None
            for zone in zones:
                local = (
                    pl.Series("t", opens, dtype=pl.Int64)
                    .cast(pl.Datetime("ns"))
                    .dt.replace_time_zone("UTC")
                    .dt.convert_time_zone(zone)
                )
                mins = (
                    local.dt.hour().cast(pl.Int32) * 60 + local.dt.minute().cast(pl.Int32)
                ).to_numpy()
                years = (opens // NS_PER_DAY // 365.2425 + 1970).astype(int)
                share_by_year = {}
                modes = {}
                for y in np.unique(years):
                    mm = mins[years == y]
                    if len(mm) < 30:
                        continue
                    vals, counts = np.unique(mm, return_counts=True)
                    mode = int(vals[np.argmax(counts)])
                    modes[int(y)] = mode
                    share_by_year[int(y)] = float((np.abs(mm - mode) <= 5).mean())
                if not share_by_year:
                    continue
                overall = float(np.mean(list(share_by_year.values())))
                if best is None or overall > best[0]:
                    best = (overall, zone, share_by_year, modes)
            if best is not None:
                overall, zone, by_year, modes = best
                last_mode = modes[max(modes)]
                st["open_align_share"] = overall
                st["open_zone"] = zone
                st["open_local_mode"] = f"{last_mode // 60:02d}:{last_mode % 60:02d}"
                st["open_weeks"] = int(len(opens))
                bad = sorted(y for y, v in by_year.items() if v < OPEN_ALIGN_YEAR_MIN)
                if bad:
                    detail = ", ".join(f"{y}: {_pct(by_year[y])}" for y in bad)
                    msg = (
                        f"weekly open is not at a constant {zone} time in {len(bad)} of "
                        f"{len(by_year)} years ({detail})"
                    )
                    if len(bad) >= max(2, -(-len(by_year) // 3)):
                        rep.error(msg + ": the stamps carry a time-zone / daylight-saving error")
                    else:
                        rep.warn(msg + " (vendor session change or clock-change weeks)")

    # 9. intraday coverage per year
    years = ts.astype("datetime64[ns]").astype("datetime64[Y]").astype(int) + 1970
    cov: dict[int, dict] = {}
    for y in np.unique(years):
        sel = years == y
        ndays = int(len(np.unique(day[sel])))
        rows_y = int(sel.sum())
        first_day = int(day[sel][0])
        last_day = int(day[sel][-1])
        span = last_day - first_day + 1
        cov[int(y)] = {
            "rows": rows_y,
            "days": ndays,
            "bars_per_day": round(rows_y / ndays, 1),
            "pct_of_24h": round(100.0 * rows_y / (ndays * 1440), 1),
            "span_days": span,
        }
    st["coverage_by_year"] = cov
    full = [y for y, c in cov.items() if c["span_days"] >= 330]
    if len(full) >= 2:
        med_bpd = float(np.median([cov[y]["bars_per_day"] for y in full]))
        for y in full:
            c = cov[y]
            if c["bars_per_day"] < THIN_YEAR_RATIO * med_bpd:
                rep.warn(
                    f"{y}: thin intraday coverage, {c['bars_per_day']:.0f} bars/day against a "
                    f"median of {med_bpd:.0f} in other full years"
                )
            expected_days = 350 if is_crypto else 240
            if c["days"] < expected_days:
                rep.warn(f"{y}: only {c['days']} days with data in a full year")
    return rep


def check(symbol: str) -> QAReport:
    """Run the QA checks on everything stored for ``symbol``."""
    return check_frame(symbol, store.read_frame(symbol))


# --------------------------------------------------------------------------- report


def _fmt(x: float | None, nd: int = 2) -> str:
    return "-" if x is None else f"{x:.{nd}f}"


_PRICE_LABEL = {
    "lse": "one price per bar: the MID of bid and ask (verified against Dukascopy bid/ask)",
    "histdata": "one price per bar: the BID only (HistData publishes no ask)",
    "binance_um": "one price per bar: trade price",
    "dukascopy": "true bid and ask bars",
}


def _sources_section(symbols: list[str]) -> list[str]:
    lines = [
        "## Sources and price labels",
        "",
        "Every symbol with `bid_ask: false` stores its single price in BOTH the bid and the ask",
        "columns and gets a synthetic, symmetric spread from `configs/costs.yaml` (`spread_bps`,",
        "full spread in bps of price) when loaded. Only Dukascopy bars carry a real spread.",
        "",
        "| Symbol | Vendor | Vendor symbol | Price | Synthetic spread bps |",
        "|---|---|---|---|---:|",
    ]
    for sym in symbols:
        try:
            inst = _cfg.instrument(sym)
        except KeyError:
            continue
        spread = "from bars" if inst.bid_ask else f"{_cfg.cost_model(sym).spread_bps:g}"
        lines.append(
            f"| {sym} | {inst.vendor} | {inst.vendor_symbol} | "
            f"{_PRICE_LABEL.get(inst.vendor, inst.vendor)} | {spread} |"
        )
    return lines + [""]


def _xcheck_section() -> list[str]:
    try:
        from rizalgo.data import xcheck

        res = xcheck.load_results()
    except Exception:  # noqa: BLE001 - the report must not fail on a missing side file
        res = {}
    if not res:
        return []
    lines = [
        "## Source cross-checks",
        "",
        "Close of source A against source B on common minutes. `diff` is (A - B) / B in bps.",
        "`corr lag k` is the correlation of 1-minute returns of A at t with B at t - k minutes",
        "(a peak at lag 0 means the bars are aligned; at +-1 they are shifted by a minute).",
        "",
        "| Check | Overlap (min) | Median diff bps | Mean abs diff bps | p99 abs diff bps | "
        "corr lag -1 | corr lag 0 | corr lag +1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    align = {k: v for k, v in res.items() if k.startswith("alignment")}
    res = {k: v for k, v in res.items() if k not in align}
    for key in sorted(res):
        r = res[key]
        c = r.get("return_corr", {})
        lines.append(
            f"| {key} | {r.get('overlap', 0):,} | {_fmt(r.get('median_diff_bps'), 3)} | "
            f"{_fmt(r.get('mean_abs_diff_bps'), 3)} | {_fmt(r.get('p99_abs_diff_bps'), 2)} | "
            f"{_fmt(c.get('-1'), 3)} | {_fmt(c.get('0'), 3)} | {_fmt(c.get('1'), 3)} |"
        )
    lines += [""]
    lines += [f"- {k}: {res[k]['note']}" for k in sorted(res) if res[k].get("note")]
    if align:
        lines += [
            "",
            "Time alignment, day by day (best shift of the second source among 0, -60, +60 minutes):",
            "",
            "| Check | Weekdays | Best-shift transitions (first day, shift) | Median corr | Min corr |",
            "|---|---:|---|---:|---:|",
        ]
        for key in sorted(align):
            a = align[key]
            tr = "; ".join(f"{d} -> {lag:+d}" for d, lag in a.get("transitions", []))
            lines.append(
                f"| {key.removeprefix('alignment ')} | {a.get('days', 0)} | {tr} | "
                f"{_fmt(a.get('median_corr'), 3)} | {_fmt(a.get('min_corr'), 3)} |"
            )
    return lines + [""]


VENDOR_NOTES = """## Vendor notes (read before trusting a series)

- **Dukascopy was closed to this machine, and only polite access works.** After 2 months of
  EURUSD (2015-01, 2015-02) the datafeed answered HTTP 503 (107-byte body), then
  `429 {"error": "Too Many Requests. For instructions, see:
  https://wiki.dukascopy.com/en/development/data-export/"}` to every request, including single
  polite ones, for about two hours. That page moves bulk access to a requester-pays AWS S3
  bucket that needs paid AWS credentials. From about 12:28 UTC on 2026-11-10 slow requests were
  answered again (12 requests 20 s apart: 11 x 200, the first 503; then a run at one request
  per 3 s over several hours, see `data/logs/dukascopy_us30.log`). It is used only for US30,
  which no free source covers at 1 minute, always in polite mode. The raw files of the two
  EURUSD months are kept in `data/raw/dukascopy/` and `data/xcheck/EURUSD_dukascopy_2015.parquet`
  (used for the cross-checks above); the stored EURUSD series itself is the LSE series.
- **LSE (London Strategic Edge)** supplies FX, metals and energy. Bars are the MID of bid and
  ask built from quotes, time-stamped with the bar open in true UTC (checked: median close
  difference to the Dukascopy mid 0.000 bps, return correlation 0.99 at lag 0 and about 0 at
  +-1 minute, weekly open at 17:00 New York in 97.6 % of weeks across 11 years, volatility
  spike at the 08:30 New York data release at 12:30 UTC in summer and 13:30 in winter).
  `volume` holds the tick count of the minute (the vendor volume is 0 for quotes).
- **HistData** supplies the index CFDs (SPXUSD, NSXUSD, GRXEUR, UKXGBP, JPXJPY). Bid prices
  only. Its F.A.Q. promises a fixed UTC-5 stamp; the data does not follow it: the stamps
  carry a daylight-saving shift that follows the US clock dates in 2015-2018 and the EUROPEAN
  clock dates from 2019 (Sunday open stamped 17:00 for FX and 18:00 for indices all year; in
  the three March weeks between the two clock changes it is 16:00 / 17:00 from 2019 on).
  Converting with a fixed +5 h would shift roughly seven months of every year by an hour (the
  1-minute return correlation with LSE is 0.98 at the right offset and 0.01 at +5 h).
  `histdata.stamp_rule` implements the measured rule; the weekly-open check above re-verifies
  it on every symbol.
- **Index history.** LSE has no 1-minute index CFD history before 2023-02 (cash session only),
  and its `futures` market (S&P 500, Nasdaq 100, Dow, Russell, 24 h) starts 2017-04, so the
  index CFDs stay on HistData. HistData has no Dow Jones: US30 comes from Dukascopy (true
  bid and ask).
"""


def render(reports: list[QAReport]) -> str:
    now = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M UTC")
    n_bad = sum(not r.ok for r in reports)
    lines = [
        "# Data QA report",
        "",
        f"Generated {now} by `rizalgo.data.qa.report_all()`. {len(reports)} symbols, "
        f"{n_bad} with hard errors.",
        "",
        "Checks cover the whole stored history, lockbox period included (integrity only).",
        "Spread columns are bps of mid at the bar close; single-price sources (crypto, LSE,",
        "HistData) store no spread (0.00): theirs is synthetic and applied on load.",
        "",
        "| Symbol | OK | Rows | First | Last | Spread med bps | Spread p99 bps | Crossed | "
        "OHLC bad | Extreme rets | Scale jumps | Gaps | Open align | Issues |",
        "|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in reports:
        s = r.stats
        oa = s.get("open_align_share")
        lines.append(
            f"| {r.symbol} | {'yes' if r.ok else '**NO**'} | {r.rows:,} | "
            f"{(r.first or '-')[:10]} | {(r.last or '-')[:10]} | "
            f"{_fmt(s.get('spread_bps_median'))} | {_fmt(s.get('spread_bps_p99'))} | "
            f"{s.get('crossed_bars', 0)} | {s.get('ohlc_inconsistent_bars', 0)} | "
            f"{s.get('extreme_returns', 0)} | {s.get('scale_jumps', 0)} | {s.get('gaps', 0)} | "
            f"{'-' if oa is None else f'{100 * oa:.0f}% @ {s.get("open_local_mode")}'} | "
            f"{len(r.issues)} |"
        )
    lines.append("")
    lines += _sources_section([r.symbol for r in reports])
    lines += _xcheck_section()
    lines += VENDOR_NOTES.split("\n") + [""]
    lines += ["## Per-symbol findings", ""]
    for r in reports:
        lines += [f"### {r.symbol}", ""]
        if not r.issues:
            lines += ["No findings.", ""]
        else:
            lines += [f"- {i}" for i in r.issues] + [""]
        cov = r.stats.get("coverage_by_year")
        if cov:
            lines += [
                "| Year | Rows | Days | Bars/day | % of 24h |",
                "|---|---:|---:|---:|---:|",
            ]
            for y in sorted(cov):
                c = cov[y]
                lines.append(
                    f"| {y} | {c['rows']:,} | {c['days']} | {c['bars_per_day']:.0f} | "
                    f"{c['pct_of_24h']:.1f} |"
                )
            lines.append("")
    return "\n".join(lines)


def report_path() -> Path:
    return _cfg.repo_root() / "docs" / "data" / "QA_REPORT.md"


def report_all(symbols: list[str] | None = None) -> str:
    """Run ``check`` on every stored symbol, write ``docs/data/QA_REPORT.md``, return the text."""
    syms = symbols if symbols is not None else store.stored_symbols()
    reports = [check(s) for s in syms]
    md = render(reports)
    path = report_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(md + "\n")
    return md
