from __future__ import annotations

import datetime as dt
import time

import numpy as np
import polars as pl
import pytest

from rizalgo.core.types import BarData
from rizalgo.data import lockbox, store
from rizalgo.data.lockbox import LockboxError

from .conftest import NS_MIN, make_frame, ns

H = 3600 * 10**9


def test_write_load_round_trip_splits_years(data_env):
    df = make_frame("2019-12-31T23:50:00", 20)  # 10 bars in 2019, 10 in 2020
    store.write_bars("EURUSD", df)
    files = sorted(p.name for p in (data_env / "bars" / "EURUSD" / "1m").glob("*.parquet"))
    assert files == ["2019.parquet", "2020.parquet"]
    on_disk = pl.read_parquet(data_env / "bars" / "EURUSD" / "1m" / "2019.parquet")
    assert on_disk.schema["ts"] == pl.Datetime("ns", "UTC")
    assert on_disk.columns == list(store.COLUMNS)
    assert all(on_disk.schema[c] == pl.Float64 for c in store.COLUMNS[1:])

    bars = store.load_bars("EURUSD")
    assert isinstance(bars, BarData)
    assert bars.symbol == "EURUSD" and bars.freq == "1m" and len(bars) == 20
    assert bars.ts.dtype == np.int64
    np.testing.assert_array_equal(bars.ts, df["ts"].to_numpy())
    np.testing.assert_array_equal(bars.bid_o, df["bid_open"].to_numpy())
    np.testing.assert_array_equal(bars.bid_h, df["bid_high"].to_numpy())
    np.testing.assert_array_equal(bars.bid_l, df["bid_low"].to_numpy())
    np.testing.assert_array_equal(bars.bid_c, df["bid_close"].to_numpy())
    np.testing.assert_array_equal(bars.ask_o, df["ask_open"].to_numpy())
    np.testing.assert_array_equal(bars.ask_h, df["ask_high"].to_numpy())
    np.testing.assert_array_equal(bars.ask_l, df["ask_low"].to_numpy())
    np.testing.assert_array_equal(bars.ask_c, df["ask_close"].to_numpy())
    np.testing.assert_array_equal(bars.volume, df["volume"].to_numpy())


def test_write_merges_dedupes_and_sorts(data_env):
    a = make_frame("2020-01-01T00:00:00", 10, seed=1)
    b = make_frame("2020-01-01T00:05:00", 10, seed=2, price=2.0)  # overlaps the last 5 bars of a
    store.write_bars("EURUSD", a)
    store.write_bars("EURUSD", b.sample(fraction=1.0, shuffle=True, seed=3))  # unsorted input
    bars = store.load_bars("EURUSD")
    assert len(bars) == 15
    assert np.all(np.diff(bars.ts) > 0)
    np.testing.assert_array_equal(bars.bid_c[:5], a["bid_close"].to_numpy()[:5])
    np.testing.assert_array_equal(bars.bid_c[5:], b["bid_close"].to_numpy())  # new rows win
    store.write_bars("EURUSD", a)  # idempotent re-write of old rows replaces the overlap again
    assert len(store.load_bars("EURUSD")) == 15


def test_write_accepts_datetime_ts_and_rejects_missing_columns(data_env):
    df = make_frame("2021-03-01T00:00:00", 5)
    as_dt = df.with_columns(pl.col("ts").cast(pl.Datetime("ns")).dt.replace_time_zone("UTC"))
    store.write_bars("EURUSD", as_dt)
    naive_ms = df.with_columns(pl.col("ts").cast(pl.Datetime("ns")).dt.cast_time_unit("ms"))
    store.write_bars("GBPUSD", naive_ms)
    np.testing.assert_array_equal(store.load_bars("EURUSD").ts, df["ts"].to_numpy())
    np.testing.assert_array_equal(store.load_bars("GBPUSD").ts, df["ts"].to_numpy())
    with pytest.raises(ValueError, match="missing columns"):
        store.write_bars("EURUSD", df.drop("volume"))


def test_load_range_is_half_open_and_accepts_str_date_datetime(data_env):
    store.write_bars("EURUSD", make_frame("2020-01-01T00:00:00", 3 * 1440))
    t = ns("2020-01-02T00:00:00")
    a = store.load_bars("EURUSD", start="2020-01-02", end="2020-01-03")
    assert len(a) == 1440 and a.ts[0] == t and a.ts[-1] == t + 1439 * NS_MIN
    b = store.load_bars("EURUSD", start=dt.date(2020, 1, 2), end=dt.date(2020, 1, 3))
    c = store.load_bars(
        "EURUSD",
        start=dt.datetime(2020, 1, 2),
        end=dt.datetime(2020, 1, 3, tzinfo=dt.UTC),
    )
    d = store.load_bars("EURUSD", start="2020-01-02T00:00:00Z", end="2020-01-03T00:00:00+00:00")
    for x in (b, c, d):
        np.testing.assert_array_equal(x.ts, a.ts)
    e = store.load_bars("EURUSD", start="2020-01-02T12:00:00", end="2020-01-02T12:03:00")
    assert len(e) == 3
    assert len(store.load_bars("EURUSD", start="2030-01-01")) == 0
    assert len(store.load_bars("USDJPY")) == 0  # nothing stored


def test_unknown_symbol_and_freq(data_env):
    with pytest.raises(KeyError):
        store.load_bars("NOPE")
    with pytest.raises(ValueError):
        store.load_bars("EURUSD", freq="7m")


def _bars(ts, bo, bh, bl, bc, ao, ah, al, ac, v):
    f = lambda x: np.array(x, dtype=np.float64)  # noqa: E731
    return BarData(
        "X",
        "1m",
        np.array(ts, dtype=np.int64),
        f(bo),
        f(bh),
        f(bl),
        f(bc),
        f(ao),
        f(ah),
        f(al),
        f(ac),
        f(v),
    )


def test_resample_hand_computed_5m():
    t0 = ns("2020-01-01T00:00:00")
    # minutes 0,1,2,4 -> bucket 00:00 ; minute 7 -> bucket 00:05 ; minutes 16,19 -> bucket 00:15
    mins = [0, 1, 2, 4, 7, 16, 19]
    ts = [t0 + m * NS_MIN for m in mins]
    bo = [10, 11, 12, 13, 20, 30, 31]
    bh = [15, 12, 19, 14, 22, 33, 35]
    bl = [9, 10, 8, 12, 19, 29, 28]
    bc = [11, 12, 13, 12.5, 21, 31, 32]
    ao = [10.5, 11.5, 12.5, 13.5, 20.5, 30.5, 31.5]
    ah = [15.5, 12.5, 19.5, 14.5, 22.5, 33.5, 36.5]  # ask high differs from bid high + 0.5 at end
    al = [9.5, 10.5, 8.25, 12.5, 19.5, 29.5, 28.5]
    ac = [11.5, 12.5, 13.5, 13.0, 21.5, 31.5, 32.5]
    v = [1, 2, 3, 4, 5, 6, 7]
    out = store.resample(_bars(ts, bo, bh, bl, bc, ao, ah, al, ac, v), "5m")
    assert out.freq == "5m" and out.symbol == "X"
    np.testing.assert_array_equal(out.ts, [t0, t0 + 5 * NS_MIN, t0 + 15 * NS_MIN])  # 00:10 omitted
    np.testing.assert_array_equal(out.bid_o, [10, 20, 30])
    np.testing.assert_array_equal(out.bid_h, [19, 22, 35])
    np.testing.assert_array_equal(out.bid_l, [8, 19, 28])
    np.testing.assert_array_equal(out.bid_c, [12.5, 21, 32])
    np.testing.assert_array_equal(out.ask_o, [10.5, 20.5, 30.5])
    np.testing.assert_array_equal(out.ask_h, [19.5, 22.5, 36.5])
    np.testing.assert_array_equal(out.ask_l, [8.25, 19.5, 28.5])
    np.testing.assert_array_equal(out.ask_c, [13.0, 21.5, 32.5])
    np.testing.assert_array_equal(out.volume, [10, 5, 13])


def test_resample_buckets_align_to_epoch_and_daily_rolls_at_22utc():
    t0 = ns("2020-01-01T00:00:00")
    # 21:59 and 22:00 on Jan 1, 03:30 on Jan 2, 22:00 on Jan 2
    ts = [t0 + 21 * H + 59 * NS_MIN, t0 + 22 * H, t0 + 27 * H + 30 * NS_MIN, t0 + 46 * H]
    p = [1.0, 2.0, 3.0, 4.0]
    b = _bars(ts, p, p, p, p, p, p, p, p, [1, 1, 1, 1])
    d = store.resample(b, "1d")
    np.testing.assert_array_equal(
        d.ts, [ns("2019-12-31T22:00:00"), ns("2020-01-01T22:00:00"), ns("2020-01-02T22:00:00")]
    )
    np.testing.assert_array_equal(d.bid_o, [1, 2, 4])
    np.testing.assert_array_equal(d.bid_c, [1, 3, 4])
    np.testing.assert_array_equal(d.bid_h, [1, 3, 4])
    np.testing.assert_array_equal(d.volume, [1, 2, 1])
    h4 = store.resample(b, "4h")
    np.testing.assert_array_equal(
        h4.ts, [ns("2020-01-01T20:00:00"), ns("2020-01-02T00:00:00"), ns("2020-01-02T20:00:00")]
    )
    h1 = store.resample(b, "1h")
    assert np.all(h1.ts % H == 0) and len(h1) == 4
    assert store.resample(b, "1m") is b
    with pytest.raises(ValueError):
        store.resample(h1, "15m")


def test_resample_matches_polars_reference_and_is_fast():
    n = 4_000_000
    rng = np.random.default_rng(0)
    ts = ns("2015-01-01T00:00:00") + np.cumsum(rng.integers(1, 3, n)).astype(np.int64) * NS_MIN
    c = 100 + np.cumsum(rng.normal(0, 0.01, n))
    o = c + rng.normal(0, 0.01, n)
    h = np.maximum(o, c) + 0.01
    l = np.minimum(o, c) - 0.01
    v = rng.uniform(0, 5, n)
    bars = BarData("X", "1m", ts, o, h, l, c, o + 0.1, h + 0.2, l + 0.1, c + 0.1, v)
    t0 = time.perf_counter()
    out = store.resample(bars, "1h")
    elapsed = time.perf_counter() - t0
    assert elapsed < 3.0, f"resample of 4M rows took {elapsed:.2f}s"
    ref = (
        pl.DataFrame({"ts": ts, "o": o, "h": h, "l": l, "c": c, "ah": h + 0.2, "v": v})
        .with_columns((pl.col("ts") // H * H).alias("b"))
        .group_by("b", maintain_order=True)
        .agg(
            pl.col("o").first(),
            pl.col("h").max(),
            pl.col("l").min(),
            pl.col("c").last(),
            pl.col("ah").max(),
            pl.col("v").sum(),
        )
    )
    np.testing.assert_array_equal(out.ts, ref["b"].to_numpy())
    np.testing.assert_array_equal(out.bid_o, ref["o"].to_numpy())
    np.testing.assert_array_equal(out.bid_h, ref["h"].to_numpy())
    np.testing.assert_array_equal(out.bid_l, ref["l"].to_numpy())
    np.testing.assert_array_equal(out.bid_c, ref["c"].to_numpy())
    np.testing.assert_array_equal(out.ask_h, ref["ah"].to_numpy())
    np.testing.assert_allclose(out.volume, ref["v"].to_numpy(), rtol=1e-12)
    assert len(store.resample(bars.slice(0, 0), "1h")) == 0


def test_load_resampled_equals_resample_of_1m(data_env):
    store.write_bars("EURUSD", make_frame("2020-01-01T00:00:00", 3000))
    one = store.load_bars("EURUSD")
    h1 = store.load_bars("EURUSD", "1h")
    ref = store.resample(one, "1h")
    assert h1.freq == "1h"
    np.testing.assert_array_equal(h1.ts, ref.ts)
    np.testing.assert_array_equal(h1.ask_h, ref.ask_h)


# ------------------------------------------------------------------ lockbox


def _straddle(data_env, symbol="EURUSD"):
    """Two days of bars either side of the lockbox start (2024-07-01)."""
    df = make_frame("2024-06-29T00:00:00", 4 * 1440)
    store.write_bars(symbol, df)
    return df


def test_lockbox_never_served_without_token(data_env):
    _straddle(data_env)
    lb = lockbox.lockbox_start_ns()
    assert lb == ns("2024-07-01T00:00:00")
    for kwargs in (
        {},
        {"end": "2030-01-01"},
        {"end": dt.datetime(2025, 1, 1, tzinfo=dt.UTC)},
        {"start": "2024-06-30", "end": "2024-07-02"},
        {"start": "2024-07-01"},
        {"start": "2024-07-01T12:00:00", "end": "2024-07-02"},
    ):
        for freq in ("1m", "5m", "1h", "4h", "1d"):
            bars = store.load_bars("EURUSD", freq, **kwargs)
            assert len(bars) == 0 or bars.ts.max() < lb, (kwargs, freq)
    full = store.load_bars("EURUSD")
    assert len(full) == 2 * 1440 and full.ts[-1] == lb - NS_MIN
    assert len(store.load_bars("EURUSD", start="2024-07-01")) == 0


def test_lockbox_resampled_bars_contain_no_lockbox_data(data_env):
    df = _straddle(data_env)
    pre = df.filter(pl.col("ts") < lockbox.lockbox_start_ns())
    d1 = store.load_bars("EURUSD", "1d")
    # the last daily bar opens 2024-06-30 22:00 and may only hold the two hours before the lockbox
    assert d1.ts[-1] == ns("2024-06-30T22:00:00")
    tail = pre.filter(pl.col("ts") >= ns("2024-06-30T22:00:00"))
    assert tail.height == 120
    assert d1.bid_c[-1] == tail["bid_close"][-1]
    assert d1.bid_h[-1] == tail["bid_high"].max()
    assert d1.volume[-1] == pytest.approx(tail["volume"].sum())


def test_lockbox_invalid_token_raises(data_env):
    _straddle(data_env)
    with pytest.raises(LockboxError):
        store.load_bars("EURUSD", unlock="not-a-token")
    with pytest.raises(LockboxError):
        store.load_bars("EURUSD", unlock="")
    other = lockbox.unlock(["GBPUSD"], "cfg123", "wrong symbol")
    with pytest.raises(LockboxError, match="does not cover"):
        store.load_bars("EURUSD", unlock=other)


def test_lockbox_valid_token_unlocks_and_is_logged(data_env):
    _straddle(data_env)
    assert lockbox.unlock_log() == []
    token = lockbox.unlock(["EURUSD", "XAUUSD"], "abc123", "final G6 run")
    bars = store.load_bars("EURUSD", unlock=token)
    assert len(bars) == 4 * 1440
    assert bars.ts.max() >= lockbox.lockbox_start_ns()
    capped = store.load_bars("EURUSD", end="2024-07-01T06:00:00", unlock=token)
    assert capped.ts[-1] == ns("2024-07-01T05:59:00")
    log = lockbox.unlock_log()
    assert len(log) == 1
    rec = log[0]
    assert rec["token"] == token and len(token) == 32
    assert rec["symbols"] == ["EURUSD", "XAUUSD"]
    assert rec["config_hash"] == "abc123" and rec["reason"] == "final G6 run"
    assert dt.datetime.fromisoformat(rec["utc"]).tzinfo is not None
    assert (data_env.parent / "registry" / "lockbox_unlocks.jsonl").exists()


# ------------------------------------------------------------------ synthetic spread, inventory


def test_synthetic_spread_for_trade_bar_instrument(data_env):
    from rizalgo.core.config import cost_model, instrument

    assert instrument("BTCUSDT").bid_ask is False
    spread_bps = cost_model("BTCUSDT").spread_bps
    assert spread_bps > 0
    df = make_frame("2021-01-01T00:00:00", 100, price=30000.0, spread=0.0, vol=1e-3)
    store.write_bars("BTCUSDT", df)
    bars = store.load_bars("BTCUSDT")
    k = spread_bps * 1e-4 / 2
    for f, col in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close")):
        p = df[f"bid_{col}"].to_numpy()
        np.testing.assert_allclose(getattr(bars, f"bid_{f}"), p - k * p, rtol=1e-15)
        np.testing.assert_allclose(getattr(bars, f"ask_{f}"), p + k * p, rtol=1e-15)
    np.testing.assert_allclose((bars.ask_c - bars.bid_c) / bars.mid_c * 1e4, spread_bps, rtol=1e-9)
    h1 = store.load_bars("BTCUSDT", "1h")
    np.testing.assert_allclose((h1.ask_c - h1.bid_c) / h1.mid_c * 1e4, spread_bps, rtol=1e-9)
    # bid/ask instruments are returned exactly as stored
    store.write_bars("EURUSD", make_frame("2021-01-01T00:00:00", 10))
    e = store.load_bars("EURUSD")
    np.testing.assert_allclose(e.ask_c - e.bid_c, 0.0002, atol=1e-12)


def test_available(data_env):
    assert store.available().height == 0
    store.write_bars("EURUSD", make_frame("2019-12-31T23:50:00", 20))
    store.write_bars("BTCUSDT", make_frame("2024-08-01T00:00:00", 7))
    av = store.available()
    assert av.columns == ["symbol", "first_ts", "last_ts", "rows"]
    rows = {r["symbol"]: r for r in av.iter_rows(named=True)}
    assert rows["EURUSD"]["rows"] == 20 and rows["BTCUSDT"]["rows"] == 7
    assert rows["EURUSD"]["first_ts"] == dt.datetime(2019, 12, 31, 23, 50, tzinfo=dt.UTC)
    assert rows["EURUSD"]["last_ts"] == dt.datetime(2020, 1, 1, 0, 9, tzinfo=dt.UTC)
