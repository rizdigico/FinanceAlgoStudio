"""Bar store: 1-minute bid/ask bars in Parquet, loading, resampling, and the lockbox gate.

Layout: ``data_dir()/bars/{symbol}/1m/{year}.parquet`` (zstd). Columns:

    ts                                            Datetime[ns, UTC], bar OPEN time
    bid_open bid_high bid_low bid_close           float64
    ask_open ask_high ask_low ask_close           float64
    volume                                        float64

Trade-bar sources (``instrument.bid_ask`` False) store the trade OHLC in both the bid and the
ask columns; the synthetic spread from ``costs.yaml`` is applied when the bars are loaded, so
changing the spread assumption never needs a re-download.

Time ranges are half-open: ``start <= ts < end``. Without an unlock token ``end`` is clamped
to the lockbox start, whatever the caller asked for.
"""

from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

import numpy as np
import polars as pl

from rizalgo.core import config as _cfg
from rizalgo.core.types import FREQ_SECONDS, NS_PER_DAY, NS_PER_SEC, BarData
from rizalgo.data import lockbox

BASE_FREQ = "1m"
DAY_ROLL_HOUR_UTC = 22  # daily bars run 22:00 UTC to 22:00 UTC (about 17:00 New York)

PRICE_COLS = (
    "bid_open",
    "bid_high",
    "bid_low",
    "bid_close",
    "ask_open",
    "ask_high",
    "ask_low",
    "ask_close",
)
COLUMNS = ("ts", *PRICE_COLS, "volume")
TS_DTYPE = pl.Datetime("ns", "UTC")
SCHEMA = {"ts": TS_DTYPE, **{c: pl.Float64 for c in PRICE_COLS}, "volume": pl.Float64}

_FIELD = {  # parquet column -> BarData field
    "bid_open": "bid_o",
    "bid_high": "bid_h",
    "bid_low": "bid_l",
    "bid_close": "bid_c",
    "ask_open": "ask_o",
    "ask_high": "ask_h",
    "ask_low": "ask_l",
    "ask_close": "ask_c",
}

TimeLike = str | dt.date | dt.datetime | int | np.integer | None


# --------------------------------------------------------------------------- paths and time


def bars_root() -> Path:
    return Path(_cfg.data_dir()) / "bars"


def symbol_dir(symbol: str) -> Path:
    return bars_root() / symbol / BASE_FREQ


def year_files(symbol: str) -> list[Path]:
    """Yearly parquet files for a symbol, oldest first."""
    d = symbol_dir(symbol)
    if not d.is_dir():
        return []
    return sorted(p for p in d.glob("*.parquet") if p.stem.isdigit())


def to_ns(t: TimeLike) -> int | None:
    """Convert a str / date / datetime / int-ns to nanoseconds since the epoch (UTC).

    Naive values are taken as UTC. A date (or a date-only string) means midnight UTC.
    """
    if t is None:
        return None
    if isinstance(t, int | np.integer):
        return int(t)
    if isinstance(t, str):
        s = t.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        t = dt.datetime.fromisoformat(s)
    if isinstance(t, dt.datetime):
        d = t if t.tzinfo is not None else t.replace(tzinfo=dt.UTC)
    elif isinstance(t, dt.date):
        d = dt.datetime(t.year, t.month, t.day, tzinfo=dt.UTC)
    else:
        raise TypeError(f"cannot interpret {t!r} as a time")
    delta = d - dt.datetime(1970, 1, 1, tzinfo=dt.UTC)
    return (delta.days * 86_400 + delta.seconds) * NS_PER_SEC + delta.microseconds * 1_000


def _year_of_ns(ns: int) -> int:
    return int(np.datetime64(int(ns), "ns").astype("datetime64[Y]").astype(int)) + 1970


# --------------------------------------------------------------------------- write


def normalise_frame(df: pl.DataFrame) -> pl.DataFrame:
    """Coerce a frame to the store schema: column set, dtypes, sorted, unique on ts."""
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"bar frame is missing columns {missing}")
    ts = df.schema["ts"]
    if ts.is_integer():
        ts_expr = pl.col("ts").cast(pl.Int64).cast(pl.Datetime("ns")).dt.replace_time_zone("UTC")
    elif isinstance(ts, pl.Datetime):
        ts_expr = pl.col("ts")
        if ts.time_zone is None:
            ts_expr = ts_expr.dt.replace_time_zone("UTC")
        else:
            ts_expr = ts_expr.dt.convert_time_zone("UTC")
        ts_expr = ts_expr.dt.cast_time_unit("ns")
    else:
        raise TypeError(f"ts must be an integer (ns) or datetime column, got {ts}")
    out = df.select(ts_expr.alias("ts"), *[pl.col(c).cast(pl.Float64) for c in COLUMNS[1:]])
    if out["ts"].null_count():
        raise ValueError("bar frame has null timestamps")
    return out.unique(subset="ts", keep="last", maintain_order=False).sort("ts")


def _atomic_write(df: pl.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    df.write_parquet(tmp, compression="zstd", compression_level=9, statistics=True)
    os.replace(tmp, path)


def write_bars(symbol: str, df: pl.DataFrame) -> int:
    """Merge 1-minute bars into the store. Returns the number of rows in the touched files.

    New rows replace stored rows with the same ``ts``. Files stay sorted, one per calendar
    year (UTC). ``ts`` may be Datetime (any unit; naive = UTC) or int64 nanoseconds.
    """
    df = normalise_frame(df)
    if df.is_empty():
        return 0
    total = 0
    for (year,), part in df.group_by(pl.col("ts").dt.year(), maintain_order=True):
        path = symbol_dir(symbol) / f"{int(year)}.parquet"
        if path.exists():
            old = pl.read_parquet(path).select(COLUMNS).cast(SCHEMA)
            part = (
                pl.concat([old, part.select(COLUMNS)], how="vertical")
                .unique(subset="ts", keep="last", maintain_order=True)
                .sort("ts")
            )
        _atomic_write(part.select(COLUMNS), path)
        total += part.height
    return total


def replace_range(symbol: str, frame: pl.DataFrame) -> int:
    """Write ``frame`` into the store, first deleting every stored row inside its [min, max] ts.

    Unlike ``store.write_bars`` (which only replaces equal timestamps) this makes a period
    authoritative: rows of another vendor inside the same time range cannot linger beside it.
    Returns the number of rows written for ``frame``.
    """
    frame = normalise_frame(frame)
    if frame.is_empty():
        return 0
    lo, hi = frame["ts"].min(), frame["ts"].max()
    for (year,), part in frame.group_by(pl.col("ts").dt.year(), maintain_order=True):
        path = symbol_dir(symbol) / f"{int(year)}.parquet"
        if path.exists():
            old = pl.read_parquet(path).select(COLUMNS).cast(SCHEMA)
            old = old.filter((pl.col("ts") < lo) | (pl.col("ts") > hi))
            part = pl.concat([old, part.select(COLUMNS)]).sort("ts")
        _atomic_write(part.select(COLUMNS), path)
    return frame.height


# --------------------------------------------------------------------------- read


def read_frame(symbol: str, start_ns: int | None = None, end_ns: int | None = None) -> pl.DataFrame:
    """Raw stored 1-minute rows in [start_ns, end_ns). NO lockbox gate: internal use only

    (QA, manifests, ingestion). Research code must go through :func:`load_bars`.
    """
    files = year_files(symbol)
    if start_ns is not None:
        y0 = _year_of_ns(start_ns)
        files = [f for f in files if int(f.stem) >= y0]
    if end_ns is not None:
        y1 = _year_of_ns(end_ns)
        files = [f for f in files if int(f.stem) <= y1]
    if not files:
        return pl.DataFrame(schema=SCHEMA)
    lf = pl.scan_parquet(files).select(COLUMNS)
    if start_ns is not None:
        lf = lf.filter(pl.col("ts") >= pl.lit(start_ns, dtype=pl.Int64).cast(TS_DTYPE))
    if end_ns is not None:
        lf = lf.filter(pl.col("ts") < pl.lit(end_ns, dtype=pl.Int64).cast(TS_DTYPE))
    return lf.collect().sort("ts")


def frame_to_bars(symbol: str, df: pl.DataFrame, freq: str = BASE_FREQ) -> BarData:
    cols = {
        field: np.ascontiguousarray(df[col].to_numpy(), dtype=np.float64)
        for col, field in _FIELD.items()
    }
    ts = np.ascontiguousarray(df["ts"].dt.epoch("ns").to_numpy(), dtype=np.int64)
    vol = np.ascontiguousarray(df["volume"].to_numpy(), dtype=np.float64)
    return BarData(symbol=symbol, freq=freq, ts=ts, volume=vol, **cols)


def bars_to_frame(bars: BarData) -> pl.DataFrame:
    data = {"ts": pl.Series("ts", bars.ts, dtype=pl.Int64).cast(pl.Datetime("ns"))}
    out = pl.DataFrame(data).with_columns(pl.col("ts").dt.replace_time_zone("UTC"))
    return out.with_columns(
        *[pl.Series(col, getattr(bars, field)) for col, field in _FIELD.items()],
        pl.Series("volume", bars.volume),
    )


def _apply_synthetic_spread(bars: BarData, spread_bps: float, spread_abs: float = 0.0) -> BarData:
    """bid = p - half, ask = p + half with half = (spread_bps * 1e-4 * p + spread_abs) / 2."""
    if spread_bps == 0.0 and spread_abs == 0.0:
        return bars
    k = spread_bps * 1e-4 / 2.0
    h = spread_abs / 2.0
    out = {}
    for f in ("o", "h", "l", "c"):
        b = getattr(bars, f"bid_{f}")
        a = getattr(bars, f"ask_{f}")
        out[f"bid_{f}"] = b - k * b - h
        out[f"ask_{f}"] = a + k * a + h
    return BarData(symbol=bars.symbol, freq=bars.freq, ts=bars.ts, volume=bars.volume, **out)


def _load(
    symbol: str,
    freq: str,
    start: TimeLike,
    end: TimeLike,
    *,
    cap_ns: int | None,
) -> BarData:
    """Load without token handling. ``cap_ns`` is an exclusive upper bound on ts (or None)."""
    if freq not in FREQ_SECONDS:
        raise ValueError(f"unknown freq {freq!r}; choose from {sorted(FREQ_SECONDS)}")
    inst = _cfg.instrument(symbol)
    start_ns = to_ns(start)
    end_ns = to_ns(end)
    if cap_ns is not None:
        end_ns = cap_ns if end_ns is None else min(end_ns, cap_ns)
    df = read_frame(symbol, start_ns, end_ns)
    bars = frame_to_bars(symbol, df, BASE_FREQ)
    if cap_ns is not None and len(bars) and int(bars.ts[-1]) >= cap_ns:  # belt and braces
        bars = bars.slice(0, int(np.searchsorted(bars.ts, cap_ns, side="left")))
    if not inst.bid_ask:
        _cm = _cfg.cost_model(symbol)
        bars = _apply_synthetic_spread(bars, _cm.spread_bps, _cm.spread_abs)
    if freq != BASE_FREQ:
        bars = resample(bars, freq)
    return bars


def load_bars(
    symbol: str,
    freq: str = "1m",
    start: TimeLike = None,
    end: TimeLike = None,
    *,
    unlock: str | None = None,
) -> BarData:
    """Load bars for ``symbol`` at ``freq`` with ``start <= ts < end`` (UTC).

    ``start`` / ``end`` accept ISO strings, ``date``, ``datetime`` (naive = UTC) or int ns.
    ``end`` is exclusive: ``end="2024-01-01"`` returns nothing from 2024.

    LOCKBOX: without ``unlock`` no bar with ``ts >= lockbox start`` is ever returned, whatever
    ``end`` says. Higher timeframes are built from the already-truncated 1-minute bars, so the
    last bar before the lockbox may be partial but contains no lockbox data. With
    ``unlock=<token>`` the token is checked against ``registry/lockbox_unlocks.jsonl``
    (``rizalgo.data.lockbox.validate``) and must cover ``symbol``.

    Trade-bar instruments (``bid_ask`` False) get the synthetic spread from ``costs.yaml``.
    """
    if unlock is None:
        cap: int | None = lockbox.lockbox_start_ns()
    else:
        lockbox.validate(unlock, symbol)  # raises LockboxError
        cap = None
    return _load(symbol, freq, start, end, cap_ns=cap)


# --------------------------------------------------------------------------- resample


def bucket_start_ns(ts: np.ndarray, freq: str) -> np.ndarray:
    """Open time of the ``freq`` bucket that each timestamp falls in."""
    if freq not in FREQ_SECONDS:
        raise ValueError(f"unknown freq {freq!r}; choose from {sorted(FREQ_SECONDS)}")
    step = FREQ_SECONDS[freq] * NS_PER_SEC
    if freq == "1d":
        off = DAY_ROLL_HOUR_UTC * 3600 * NS_PER_SEC - NS_PER_DAY  # 22:00 of the previous day
        return (ts - off) // step * step + off
    return ts // step * step


def resample(bars: BarData, freq: str) -> BarData:
    """Aggregate bars to a coarser ``freq``.

    Bid and ask are aggregated separately: open = first, high = max, low = min, close = last,
    volume = sum. Buckets are aligned to UTC epoch multiples of the bar length; "1d" buckets
    start at 22:00 UTC and are stamped with that open time (the Monday session opens Sunday
    22:00). Buckets with no source bars are omitted.
    """
    if freq not in FREQ_SECONDS:
        raise ValueError(f"unknown freq {freq!r}; choose from {sorted(FREQ_SECONDS)}")
    if freq == bars.freq:
        return bars
    if bars.freq in FREQ_SECONDS and FREQ_SECONDS[freq] % FREQ_SECONDS[bars.freq] != 0:
        raise ValueError(f"cannot resample {bars.freq} bars to {freq}")
    if bars.freq in FREQ_SECONDS and FREQ_SECONDS[freq] < FREQ_SECONDS[bars.freq]:
        raise ValueError(f"cannot resample {bars.freq} bars down to {freq}")
    n = len(bars)
    if n == 0:
        return BarData(
            symbol=bars.symbol,
            freq=freq,
            ts=bars.ts,
            bid_o=bars.bid_o,
            bid_h=bars.bid_h,
            bid_l=bars.bid_l,
            bid_c=bars.bid_c,
            ask_o=bars.ask_o,
            ask_h=bars.ask_h,
            ask_l=bars.ask_l,
            ask_c=bars.ask_c,
            volume=bars.volume,
        )
    bucket = bucket_start_ns(bars.ts, freq)
    starts = np.concatenate(([0], np.flatnonzero(bucket[1:] != bucket[:-1]) + 1))
    last = np.concatenate((starts[1:] - 1, [n - 1]))
    return BarData(
        symbol=bars.symbol,
        freq=freq,
        ts=np.ascontiguousarray(bucket[starts], dtype=np.int64),
        bid_o=np.ascontiguousarray(bars.bid_o[starts]),
        bid_h=np.maximum.reduceat(bars.bid_h, starts),
        bid_l=np.minimum.reduceat(bars.bid_l, starts),
        bid_c=np.ascontiguousarray(bars.bid_c[last]),
        ask_o=np.ascontiguousarray(bars.ask_o[starts]),
        ask_h=np.maximum.reduceat(bars.ask_h, starts),
        ask_l=np.minimum.reduceat(bars.ask_l, starts),
        ask_c=np.ascontiguousarray(bars.ask_c[last]),
        volume=np.add.reduceat(bars.volume, starts),
    )


# --------------------------------------------------------------------------- inventory


def stored_symbols() -> list[str]:
    root = bars_root()
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if p.is_dir() and year_files(p.name))


def available() -> pl.DataFrame:
    """One row per stored symbol: symbol, first_ts, last_ts, rows (whole store, lockbox included;

    this is an inventory of what is on disk, not a way to read prices)."""
    rows = []
    for sym in stored_symbols():
        stats = (
            pl.scan_parquet(year_files(sym))
            .select(
                pl.col("ts").min().alias("first_ts"),
                pl.col("ts").max().alias("last_ts"),
                pl.len().alias("rows"),
            )
            .collect()
        )
        rows.append(
            {
                "symbol": sym,
                "first_ts": stats["first_ts"][0],
                "last_ts": stats["last_ts"][0],
                "rows": int(stats["rows"][0]),
            }
        )
    schema = {"symbol": pl.String, "first_ts": TS_DTYPE, "last_ts": TS_DTYPE, "rows": pl.Int64}
    return pl.DataFrame(rows, schema=schema)
