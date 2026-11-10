from __future__ import annotations

import datetime as dt

import numpy as np
import polars as pl
import pytest

from rizalgo.data import qa, store

from .conftest import NS_MIN, make_frame, ns, weekday_minutes

PRICE = list(store.PRICE_COLS)


@pytest.fixture(scope="module")
def clean() -> pl.DataFrame:
    """Six weeks of weekday-only minute bars, tight spread, no defects."""
    ts = weekday_minutes("2021-01-04T00:00:00", 42)
    return make_frame("", 0, ts=ts, price=1.2, spread=0.0001, seed=7, vol=5e-5)


def as_store(df: pl.DataFrame) -> pl.DataFrame:
    return df.with_columns(pl.col("ts").cast(pl.Datetime("ns")).dt.replace_time_zone("UTC"))


def run(df: pl.DataFrame, **kw) -> qa.QAReport:
    return qa.check_frame("EURUSD", as_store(df), **kw)


def set_rows(df: pl.DataFrame, idx, **cols) -> pl.DataFrame:
    """Return df with the given columns overwritten at row positions ``idx``."""
    idx = np.atleast_1d(idx)
    out = {}
    for name, value in cols.items():
        a = df[name].to_numpy().copy()
        a[idx] = value
        out[name] = a
    return df.with_columns(**{k: pl.Series(k, v) for k, v in out.items()})


def errors(rep: qa.QAReport) -> list[str]:
    return [i for i in rep.issues if i.startswith("ERROR")]


def test_clean_data_is_quiet(clean):
    rep = run(clean)
    assert rep.ok and rep.issues == []
    assert rep.rows == clean.height
    assert rep.first == "2021-01-04T00:00:00Z" and rep.last == "2021-02-12T23:59:00Z"
    s = rep.stats
    assert s["duplicate_ts"] == 0 and s["non_increasing_ts"] == 0
    assert s["non_positive_prices"] == 0 and s["crossed_bars"] == 0
    assert s["ohlc_inconsistent_bars"] == 0 and s["extreme_returns"] == 0
    assert s["scale_jumps"] == 0 and s["gaps"] == 0
    assert s["days_with_data"] == 30


def test_spread_statistics(clean):
    rep = run(clean)
    mid = 0.5 * (clean["bid_close"] + clean["ask_close"]).to_numpy()
    expect = 0.0001 / mid * 1e4
    assert rep.stats["spread_bps_median"] == pytest.approx(np.median(expect), rel=1e-9)
    assert rep.stats["spread_bps_p99"] == pytest.approx(np.quantile(expect, 0.99), rel=1e-9)
    assert 0.7 < rep.stats["spread_bps_median"] < 0.9


def test_duplicate_timestamps_are_hard_errors(clean):
    bad = pl.concat([clean, clean[100:103]]).sort("ts")
    rep = run(bad)
    assert not rep.ok and rep.stats["duplicate_ts"] == 3
    assert any("3 duplicate timestamps" in e for e in errors(rep))


def test_non_increasing_timestamps_are_hard_errors(clean):
    idx = np.arange(clean.height)
    idx[[500, 501]] = [501, 500]  # swap two rows: time goes backwards once
    rep = run(clean[idx])
    assert not rep.ok and rep.stats["non_increasing_ts"] == 1
    assert any("backwards" in e for e in errors(rep))


def test_non_positive_and_missing_prices_are_hard_errors(clean):
    rep = run(set_rows(clean, 10, bid_low=0.0))
    assert not rep.ok and rep.stats["non_positive_prices"] == 1
    assert any("non-positive" in e for e in errors(rep))
    rep = run(set_rows(clean, [10, 11], ask_close=-1.0))
    assert not rep.ok and rep.stats["non_positive_prices"] == 2
    rep = run(set_rows(clean, 10, ask_open=np.nan))
    assert not rep.ok and rep.stats["non_finite_prices"] == 1


def test_crossed_quotes_within_tolerance_warn_beyond_fail(clean):
    # one crossed bar in 43,200 is under the 0.01 % tolerance: soft
    one = set_rows(
        clean,
        50,
        bid_close=clean["ask_close"][50] + 0.0005,
        bid_high=clean["ask_close"][50] + 0.001,
    )
    rep = run(one)
    assert rep.ok and rep.stats["crossed_bars"] == 1
    assert any(i.startswith("warn") and "bid > ask" in i for i in rep.issues)
    # 1 % of bars crossed: hard
    idx = np.arange(0, clean.height, 100)
    many = set_rows(
        clean,
        idx,
        bid_close=clean["ask_close"].to_numpy()[idx] + 0.0005,
        bid_high=clean["ask_close"].to_numpy()[idx] + 0.001,
    )
    rep = run(many)
    assert not rep.ok and rep.stats["crossed_bars"] == len(idx)
    assert any("bid > ask" in e and "tolerance" in e for e in errors(rep))


def test_ohlc_inconsistency(clean):
    # high below the close on one bar: reported, within tolerance
    one = set_rows(clean, 77, bid_high=clean["bid_close"][77] - 0.0002)
    rep = run(one)
    assert rep.stats["ohlc_inconsistent_bars"] == 1 and rep.ok
    assert any("inconsistent OHLC" in i for i in rep.issues)
    # low above the open on 2 % of bars: hard
    idx = np.arange(0, clean.height, 50)
    many = set_rows(
        clean,
        idx,
        ask_low=clean["ask_open"].to_numpy()[idx] + 0.0003,
        ask_high=clean["ask_open"].to_numpy()[idx] + 0.01,
    )
    rep = run(many)
    assert not rep.ok and rep.stats["ohlc_inconsistent_bars"] == len(idx)
    assert any("inconsistent OHLC" in e for e in errors(rep))


def test_extreme_return_spike_is_reported_soft(clean):
    i = 2000
    spike = {c: clean[c][i] * 1.02 for c in PRICE}  # +2 % for one bar, then back
    rep = run(set_rows(clean, i, **spike))
    assert rep.ok  # soft finding
    assert rep.stats["extreme_returns"] == 2
    assert rep.stats["extreme_returns_reverting"] >= 1
    assert any("one-bar returns beyond" in i for i in rep.issues)
    assert rep.stats["scale_jumps"] == 0


def test_scale_jump_x10_is_hard_error(clean):
    cut = ns("2021-01-20T00:00:00")
    bad = clean.with_columns(
        [
            pl.when(pl.col("ts") >= cut).then(pl.col(c) * 10).otherwise(pl.col(c)).alias(c)
            for c in PRICE
        ]
    )
    rep = run(bad)
    assert not rep.ok and rep.stats["scale_jumps"] == 1
    assert any("scale jumps" in e and "2021-01-20" in e for e in errors(rep))
    # a two-day block at 1/10 scale gives a jump down and a jump back up
    lo, hi = ns("2021-01-12T00:00:00"), ns("2021-01-14T00:00:00")
    bad2 = clean.with_columns(
        [
            pl.when((pl.col("ts") >= lo) & (pl.col("ts") < hi))
            .then(pl.col(c) / 10)
            .otherwise(pl.col(c))
            .alias(c)
            for c in PRICE
        ]
    )
    assert run(bad2).stats["scale_jumps"] == 2


def test_gap_longer_than_three_days_is_reported_but_weekends_are_not(clean):
    assert run(clean).stats["gaps"] == 0  # weekends (48 h) are expected
    lo, hi = ns("2021-01-12T00:00:00"), ns("2021-01-15T12:00:00")  # 3.5 days missing
    holed = clean.filter((pl.col("ts") < lo) | (pl.col("ts") >= hi))
    rep = run(holed)
    assert rep.ok and rep.stats["gaps"] == 1
    assert rep.stats["max_gap_hours"] == pytest.approx(84.0, abs=0.1)
    assert any("gaps longer than 3 days" in i for i in rep.issues)


def test_crypto_gap_threshold_is_minutes():
    df = make_frame("2021-01-01T00:00:00", 3 * 1440, price=30000.0, spread=0.0, vol=3e-4)
    assert qa.check_frame("BTCUSDT", as_store(df)).issues == []
    lo = ns("2021-01-02T00:00:00")
    holed = df.filter((pl.col("ts") < lo) | (pl.col("ts") >= lo + 90 * NS_MIN))
    rep = qa.check_frame("BTCUSDT", as_store(holed))
    assert rep.ok and rep.stats["gaps"] == 1
    assert any("gaps longer than 60 min" in i for i in rep.issues)


def test_thin_year_coverage_is_reported():
    # three full years of weekday data at 1 bar per 10 minutes; the middle year has 1 per hour
    parts = []
    for year, step in ((2019, 10), (2020, 60), (2021, 10), (2022, 10)):
        ts = weekday_minutes(f"{year}-01-01T00:00:00", 365)
        parts.append(ts[(ts // NS_MIN) % step == 0])
    ts = np.concatenate(parts)
    df = make_frame("", 0, ts=ts, vol=5e-5, spread=0.0001)
    rep = run(df, check_open=False)  # synthetic weeks open at Monday 00:00 UTC, not a real session
    assert rep.ok
    assert any(i.startswith("warn: 2020: thin intraday coverage") for i in rep.issues)
    cov = rep.stats["coverage_by_year"]
    assert cov[2020]["bars_per_day"] == 24 and cov[2019]["bars_per_day"] == 144
    assert not any("2019" in i or "2021" in i for i in rep.issues)


def test_empty_symbol(data_env):
    rep = qa.check("EURUSD")
    assert rep.rows == 0 and rep.ok and rep.first is None
    assert rep.issues == ["warn: no data stored"]


def test_check_reads_store_and_report_all_writes_markdown(data_env, clean, tmp_path, monkeypatch):
    store.write_bars("EURUSD", clean)
    bad = set_rows(clean, [10, 11], ask_close=-1.0)
    store.write_bars("GBPUSD", bad)
    assert qa.check("EURUSD").ok
    assert not qa.check("GBPUSD").ok
    out = tmp_path / "docs" / "data" / "QA_REPORT.md"
    monkeypatch.setattr(qa, "report_path", lambda: out)
    md = qa.report_all()
    assert out.read_text() == md + "\n"
    assert "| EURUSD | yes |" in md and "| GBPUSD | **NO** |" in md
    assert "non-positive prices" in md and "## EURUSD" in md


def _weeks(n_weeks: int, start: str, open_utc_hour_fn) -> np.ndarray:
    """Minute stamps for ``n_weeks`` weeks of 3 hours after each Sunday open."""
    out = []
    d0 = dt.datetime.fromisoformat(start).replace(tzinfo=dt.UTC)  # a Sunday
    for w in range(n_weeks):
        day = d0 + dt.timedelta(days=7 * w)
        h = open_utc_hour_fn(day)
        t0 = int((day.replace(hour=h) - dt.datetime(1970, 1, 1, tzinfo=dt.UTC)).total_seconds())
        out.append((t0 + np.arange(180) * 60) * 10**9)
        out.append(out[-1] + 5 * 86_400 * 10**9)  # and Friday-ish bars so each week has a close
    return np.sort(np.concatenate(out).astype(np.int64))


def _ny_open_hour_utc(day: dt.datetime) -> int:
    """UTC hour of 17:00 America/New_York on that Sunday (daylight saving aware)."""
    from zoneinfo import ZoneInfo

    local = dt.datetime(day.year, day.month, day.day, 17, tzinfo=ZoneInfo("America/New_York"))
    return local.astimezone(dt.UTC).hour


def test_weekly_open_at_constant_new_york_time_passes():
    ts = _weeks(120, "2019-01-06", _ny_open_hour_utc)
    rep = run(make_frame("", 0, ts=ts, vol=5e-5, spread=0.0001))
    assert rep.stats["open_align_share"] > 0.95 and rep.stats["open_local_mode"] == "17:00"
    assert not any("weekly open" in i for i in rep.issues)


def test_weekly_open_at_constant_utc_hour_is_a_timezone_error():
    # a vendor whose stamps use a fixed offset while the market follows New York daylight saving
    ts = _weeks(120, "2019-01-06", lambda day: 22)
    rep = run(make_frame("", 0, ts=ts, vol=5e-5, spread=0.0001))
    assert not rep.ok
    assert any("weekly open is not at a constant America/New_York time" in i for i in rep.issues)
    assert "stamps carry a time-zone / daylight-saving error" in " ".join(rep.issues)


def test_gradual_multifold_daily_move_is_a_warning_but_a_discontinuity_is_an_error():
    n = 3 * 1440
    ts = ns("2021-01-04T00:00:00") + np.arange(n, dtype=np.int64) * NS_MIN
    base = np.full(n, 100.0)
    ramp = base.copy()
    ramp[1440:] = 100.0 * np.exp(
        np.minimum(np.arange(n - 1440) * 0.004, np.log(4.5))
    )  # x4.5 in ~6 h

    def frame(px: np.ndarray) -> pl.DataFrame:
        d = make_frame("", 0, ts=ts, vol=0.0, spread=0.0, price=1.0)
        return as_store(d.with_columns(*[pl.Series(c, px) for c in store.PRICE_COLS]))

    gradual = qa.check_frame("BTCUSDT", frame(ramp))
    assert gradual.ok and gradual.stats["scale_jumps"] == 0
    assert gradual.stats["gradual_daily_jumps"] >= 1
    assert any("without a one-minute discontinuity" in i for i in gradual.issues)
    step = base.copy()
    step[1440 + 600 :] = 450.0  # one minute: x4.5
    hard = qa.check_frame("BTCUSDT", frame(step))
    assert not hard.ok and hard.stats["scale_jumps"] >= 1
