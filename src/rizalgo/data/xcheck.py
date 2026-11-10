"""Cross-checks between two sources of the same instrument.

``compare`` aligns two bar frames (store schema) on their timestamps and reports how far apart
the 1-minute closes are and whether the bars are aligned in time. The standard set
(``python -m rizalgo.data.xcheck``) checks the LSE mid-price bars against

* the Dukascopy bid/ask bars of EURUSD that were pulled before the vendor closed the door
  (copy in ``data/xcheck/EURUSD_dukascopy_2015.parquet``): does LSE carry bid, mid or ask, and
  is the time stamp the bar open;
* HistData (bid only) for a full year of several symbols: median difference should be about
  the half spread (LSE mid above the HistData bid) and the 1-minute return correlation should
  peak at lag 0.

Results are appended to ``data/xcheck/results.json`` and rendered into the QA report by
``qa.report_all``.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import polars as pl

from rizalgo.core import config as _cfg
from rizalgo.data import histdata, store
from rizalgo.data._http import PoliteGate, make_client

NS_MIN = 60 * 10**9
LAGS = (-2, -1, 0, 1, 2)


def xcheck_dir() -> Path:
    return Path(_cfg.data_dir()) / "xcheck"


def results_path() -> Path:
    return xcheck_dir() / "results.json"


def load_results() -> dict:
    p = results_path()
    try:
        return json.loads(p.read_text()) if p.exists() else {}
    except (json.JSONDecodeError, OSError):
        return {}


def record(key: str, result: dict) -> None:
    res = load_results()
    res[key] = result
    p = results_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(".results.json.tmp")
    tmp.write_text(json.dumps(res, indent=1, sort_keys=True))
    tmp.replace(p)


def _price(df: pl.DataFrame, kind: str) -> pl.Expr:
    if kind == "bid":
        return pl.col("bid_close")
    if kind == "ask":
        return pl.col("ask_close")
    if kind == "mid":
        return (pl.col("bid_close") + pl.col("ask_close")) / 2
    raise ValueError(f"kind must be bid, mid or ask, not {kind!r}")


def _ns(df: pl.DataFrame) -> np.ndarray:
    return df["ts"].dt.epoch("ns").to_numpy().astype(np.int64)


def compare(a: pl.DataFrame, b: pl.DataFrame, a_kind: str = "mid", b_kind: str = "mid") -> dict:
    """Close-price agreement of ``a`` against ``b`` on common timestamps.

    ``diff`` is (a - b) / b in bps. ``return_corr`` is the correlation of 1-minute log returns
    of ``a`` at time t with those of ``b`` at t - lag minutes (returns use only consecutive
    minutes present in both): a peak at lag 0 means the bars are aligned, at +-1 a one-minute
    shift (e.g. bar close versus bar open stamps).
    """
    ns_ts = pl.col("ts").dt.cast_time_unit("ns")
    ja = a.select(ns_ts, _price(a, a_kind).alias("pa"))
    jb = b.select(ns_ts, _price(b, b_kind).alias("pb"))
    j = ja.join(jb, on="ts", how="inner").sort("ts")
    out: dict = {
        "a_rows": a.height,
        "b_rows": b.height,
        "overlap": j.height,
        "a_kind": a_kind,
        "b_kind": b_kind,
    }
    if j.height < 10:
        return out
    ts = _ns(j)
    pa = j["pa"].to_numpy()
    pb = j["pb"].to_numpy()
    d = (pa - pb) / pb * 1e4
    out.update(
        window=[str(j["ts"].min())[:16], str(j["ts"].max())[:16]],
        median_diff_bps=float(np.median(d)),
        mean_diff_bps=float(d.mean()),
        mean_abs_diff_bps=float(np.abs(d).mean()),
        p99_abs_diff_bps=float(np.quantile(np.abs(d), 0.99)),
        share_within_1bp=float((np.abs(d) <= 1.0).mean()),
    )
    ra = pl.DataFrame({"ts": ts, "r": np.log(pa)}).with_columns(pl.col("r").diff().alias("ra"))
    rb = pl.DataFrame({"ts": ts, "r": np.log(pb)}).with_columns(pl.col("r").diff().alias("rb"))
    gap = pl.Series(np.diff(ts, prepend=ts[0]) == NS_MIN)
    ra = ra.with_columns(gap.alias("g")).filter(pl.col("g")).select("ts", "ra")
    rb = rb.with_columns(gap.alias("g")).filter(pl.col("g")).select("ts", "rb")
    corr = {}
    for lag in LAGS:
        sh = rb.with_columns((pl.col("ts") + lag * NS_MIN).alias("ts"))
        jj = ra.join(sh, on="ts", how="inner")
        if jj.height > 30:
            corr[str(lag)] = float(np.corrcoef(jj["ra"].to_numpy(), jj["rb"].to_numpy())[0, 1])
    out["return_corr"] = corr
    out["return_corr_n"] = int(ra.height)
    return out


# --------------------------------------------------------------------------- standard set


def _slice(df: pl.DataFrame, start: str, end: str) -> pl.DataFrame:
    lo = dt.datetime.fromisoformat(start).replace(tzinfo=dt.UTC)
    hi = dt.datetime.fromisoformat(end).replace(tzinfo=dt.UTC)
    return df.filter((pl.col("ts") >= lo) & (pl.col("ts") < hi))


def histdata_year_frame(symbol: str, year: int, log=print) -> pl.DataFrame:
    """One year of HistData bars for ``symbol`` (UTC, bid in both sides), NOT written to the store.

    The zip is cached in ``data/xcheck/``. Politeness as in :mod:`histdata`.
    """
    inst = _cfg.instrument(symbol)
    pair = inst.vendor_symbol if inst.vendor == "histdata" else symbol
    cache = xcheck_dir() / f"histdata_{pair}_{year}.zip"
    if cache.exists():
        body = cache.read_bytes()
    else:
        client = make_client(max_connections=1)
        try:
            body = histdata.fetch_zip(client, PoliteGate(histdata.MIN_DELAY), pair, year, None)
        finally:
            client.close()
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(body)
        log(f"fetched HistData {pair} {year}: {len(body) / 1e6:.1f} MB")
    return histdata.parse_csv(histdata.read_zip_csv(body), histdata.stamp_rule(year))


def alignment_result(daily: list[tuple[str, int, float]]) -> dict:
    corr = [c for _d, _l, c in daily]
    return {
        "days": len(daily),
        "transitions": lag_transitions(daily),
        "median_corr": float(np.median(corr)) if corr else None,
        "min_corr": float(np.min(corr)) if corr else None,
        "share_lag0": float(np.mean([lag == 0 for _d, lag, _c in daily])) if daily else None,
    }


def run_standard(
    symbols: tuple[str, ...] = ("EURUSD", "GBPUSD", "XAUUSD"),
    year: int = 2019,
    log=print,
    align_years: tuple[int, ...] = (2016, 2019, 2022, 2025),
) -> dict:
    """Run the standard cross-checks that the data on disk allows and record them."""
    done: dict = {}
    duka = xcheck_dir() / "EURUSD_dukascopy_2015.parquet"
    if duka.exists():
        d = pl.read_parquet(duka)
        lse_bars = store.read_frame("EURUSD", store.to_ns("2015-01-01"), store.to_ns("2015-03-01"))
        d = _slice(d, "2015-01-01", "2015-03-01")
        for kind in ("mid", "bid", "ask"):
            r = compare(lse_bars, d, "mid", kind)
            r["note"] = f"LSE EURUSD (mid-price bars) against Dukascopy {kind} (true bid/ask bars)"
            key = f"EURUSD LSE vs Dukascopy {kind}"
            record(key, r)
            done[key] = r
            log(
                f"{key}: overlap {r['overlap']}, median {r.get('median_diff_bps')} bps, "
                f"corr lag0 {r.get('return_corr', {}).get('0')}"
            )
    for sym in symbols:
        try:
            hd = histdata_year_frame(sym, year, log)
        except Exception as e:  # noqa: BLE001
            log(f"{sym}: HistData {year} unavailable ({type(e).__name__}: {e})")
            continue
        mine = store.read_frame(sym, store.to_ns(f"{year}-01-01"), store.to_ns(f"{year + 1}-01-01"))
        if mine.is_empty():
            log(f"{sym}: nothing stored for {year}, skipped")
            continue
        r = compare(mine, hd, "mid", "bid")
        r["note"] = f"stored {sym} {year} (LSE mid-price bars) against HistData bid bars"
        key = f"{sym} LSE vs HistData bid {year}"
        record(key, r)
        done[key] = r
        log(
            f"{key}: overlap {r['overlap']}, median {r.get('median_diff_bps')} bps, "
            f"corr lag0 {r.get('return_corr', {}).get('0')}"
        )
    # time alignment of HistData after the stamp conversion, day by day, against LSE (true UTC)
    for y in align_years:
        try:
            hd = histdata_year_frame("EURUSD", y, log)
        except Exception as e:  # noqa: BLE001
            log(f"EURUSD HistData {y} unavailable ({type(e).__name__}: {e})")
            continue
        mine = store.read_frame("EURUSD", store.to_ns(f"{y}-01-01"), store.to_ns(f"{y + 1}-01-01"))
        if mine.is_empty():
            continue
        res = alignment_result(daily_best_lag(mine, hd))
        res["note"] = (
            f"day-by-day best shift (0, -60, +60 min) of HistData EURUSD {y} bars converted with "
            f"stamp_rule('{histdata.stamp_rule(y)}') against LSE; a single transition to lag 0 "
            "means every day is aligned"
        )
        record(f"alignment EURUSD HistData {y} vs LSE", res)
        done[f"alignment {y}"] = res
        log(f"alignment {y}: {res['transitions']} corr median {res['median_corr']:.3f}")
    return done


if __name__ == "__main__":
    run_standard()


# --------------------------------------------------------------------------- time alignment


def _returns(df: pl.DataFrame, kind: str = "bid") -> tuple[np.ndarray, np.ndarray]:
    """(ts ns, 1-minute log return) over consecutive minutes only."""
    d = df.select(
        pl.col("ts").dt.cast_time_unit("ns").dt.epoch("ns").alias("t"), _price(df, kind).alias("p")
    ).sort("t")
    t = d["t"].to_numpy()
    p = np.log(d["p"].to_numpy())
    ok = np.diff(t) == NS_MIN
    return t[1:][ok], np.diff(p)[ok]


def daily_best_lag(
    a: pl.DataFrame,
    b: pl.DataFrame,
    lags: tuple[int, ...] = (0, -60, 60),
    a_kind: str = "mid",
    b_kind: str = "bid",
    min_obs: int = 100,
) -> list[tuple[str, int, float]]:
    """For each UTC weekday of ``a``: the shift of ``b`` (minutes) that best aligns its returns.

    ``a`` is the reference (known UTC). For every day, the lag among ``lags`` at which the
    1-minute returns of ``b`` (shifted by ``lag`` minutes) correlate best with ``a``'s.
    Returns ``(date, best_lag, correlation)`` for days with at least ``min_obs`` pairs. A
    source whose clock follows a different daylight-saving rule shows up as a lag that changes
    on the dates its rule changes.
    """
    ta, ra = _returns(a, a_kind)
    tb, rb = _returns(b, b_kind)
    day = ta // (86_400 * 10**9)
    uniq = np.unique(day)
    best = {int(d): (None, -2.0) for d in uniq}
    for lag in lags:
        q = ta - lag * NS_MIN
        i = np.searchsorted(tb, q)
        i[i >= len(tb)] = len(tb) - 1
        hit = tb[i] == q
        for d in uniq:
            m = hit & (day == d)
            if m.sum() < min_obs:
                continue
            c = float(np.corrcoef(ra[m], rb[i[m]])[0, 1])
            if c > best[int(d)][1]:
                best[int(d)] = (lag, c)
    out = []
    for d in uniq:
        lag, c = best[int(d)]
        date = dt.date(1970, 1, 1) + dt.timedelta(days=int(d))
        if lag is not None and date.weekday() < 5:
            out.append((date.isoformat(), lag, c))
    return out


def lag_transitions(daily: list[tuple[str, int, float]]) -> list[tuple[str, int]]:
    """Dates on which the best lag changes (first date and every change)."""
    out: list[tuple[str, int]] = []
    for d, lag, _c in daily:
        if not out or out[-1][1] != lag:
            out.append((d, lag))
    return out


def index_alignment_vs_futures(
    symbol: str = "US500", futures_symbol: str = "SP500", year: int = 2019, log=print
) -> dict:
    """Day-by-day alignment of a HistData index against the LSE ``futures`` market (24 h).

    Uses about 350,000 rows of LSE quota for one year. Result is recorded in results.json.
    """
    import datetime as _dt

    from rizalgo.data import lse

    c = lse.LseClient()
    try:
        body, _facts = c.export(
            "futures", futures_symbol, _dt.date(year, 1, 1), _dt.date(year + 1, 1, 1), "parquet"
        )
    finally:
        c.close()
    fut = lse.parse_candles(body)
    mine = store.read_frame(symbol, store.to_ns(f"{year}-01-01"), store.to_ns(f"{year + 1}-01-01"))
    res = alignment_result(daily_best_lag(fut, mine))
    res["note"] = (
        f"day-by-day best shift of stored {symbol} {year} (HistData, stamp rule applied) against "
        f"the LSE {futures_symbol} futures 1-minute series (cash index CFD against futures, so "
        "return correlation is below FX-vs-FX levels)"
    )
    record(f"alignment {symbol} HistData {year} vs LSE {futures_symbol} futures", res)
    log(f"alignment {symbol} {year}: {res['transitions']}")
    return res
