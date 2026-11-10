"""Cross-checks between sources: price agreement, return correlation by lag, daily alignment."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from rizalgo.data import qa, xcheck

from .conftest import NS_MIN, make_frame, ns


def frame(px: np.ndarray, start: str = "2021-01-04T00:00:00", offset_min: int = 0) -> pl.DataFrame:
    ts = ns(start) + (np.arange(len(px), dtype=np.int64) + offset_min) * NS_MIN
    d = make_frame("", 0, ts=ts, vol=0.0, spread=0.0, price=1.0)
    from rizalgo.data import store

    d = d.with_columns(*[pl.Series(c, px) for c in store.PRICE_COLS])
    return d.with_columns(pl.col("ts").cast(pl.Datetime("ns")).dt.replace_time_zone("UTC"))


def walk(n: int, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return 1.1 * np.exp(np.cumsum(rng.normal(0, 3e-4, n)))


def test_compare_reports_bid_versus_mid_offset_and_lag_zero_alignment():
    mid = walk(3000)
    half = mid * 0.5e-4  # a 1 bp spread
    a = frame(mid)  # source A: mid
    b = frame(mid - half)  # source B: bid
    r = xcheck.compare(a, b, "mid", "bid")
    assert r["overlap"] == 3000
    assert r["median_diff_bps"] == pytest.approx(0.5, abs=1e-3)  # half the spread
    assert r["return_corr"]["0"] == pytest.approx(1.0, abs=1e-9)
    assert abs(r["return_corr"]["1"]) < 0.1 and abs(r["return_corr"]["-1"]) < 0.1


def test_compare_detects_a_one_minute_shift():
    px = walk(3000, seed=2)
    a = frame(px)
    b = frame(px, offset_min=1)  # the same series stamped one minute later
    r = xcheck.compare(a, b, "mid", "mid")
    c = r["return_corr"]
    assert max(c, key=c.get) in ("1", "-1") and max(c.values()) > 0.99 and c["0"] < 0.2


def test_compare_with_little_overlap_returns_only_counts():
    r = xcheck.compare(frame(walk(5)), frame(walk(5), start="2022-01-03T00:00:00"))
    assert r["overlap"] == 0 and "median_diff_bps" not in r


def test_daily_best_lag_finds_the_hour_a_source_is_off_by_and_when_it_changes():
    # five weekdays; the second source is 60 minutes late on the last two days
    n = 5 * 1440
    px = walk(n, seed=3)
    ref = frame(px)
    ts_b = ns("2021-01-04T00:00:00") + np.arange(n, dtype=np.int64) * NS_MIN
    late = np.arange(n) >= 3 * 1440
    ts_b = np.where(late, ts_b + 60 * NS_MIN, ts_b)  # stamps 60 min late from day four
    other = frame(px)
    other = other.with_columns(
        pl.Series("ts", ts_b, dtype=pl.Int64).cast(pl.Datetime("ns")).dt.replace_time_zone("UTC")
    )
    daily = xcheck.daily_best_lag(ref, other, min_obs=200)
    trans = xcheck.lag_transitions(daily)
    assert [lag for _d, lag in trans] == [0, -60]
    assert trans[1][0] == "2021-01-07"
    res = xcheck.alignment_result(daily)
    assert res["days"] == 5 and res["share_lag0"] == pytest.approx(0.6)


def test_results_are_recorded_and_rendered_into_the_report(data_env):
    xcheck.record("EURUSD A vs B", {"overlap": 10, "median_diff_bps": 0.1, "note": "n"})
    xcheck.record(
        "alignment X",
        {"days": 3, "transitions": [["2021-01-04", 0]], "median_corr": 0.9, "min_corr": 0.8},
    )
    assert set(xcheck.load_results()) == {"EURUSD A vs B", "alignment X"}
    md = qa.render([qa.QAReport(symbol="EURUSD", rows=0, first=None, last=None)])
    assert "## Source cross-checks" in md and "EURUSD A vs B" in md and "2021-01-04 -> +0" in md
    assert "## Sources and price labels" in md and "Dukascopy was closed" in md
