"""Clocks, trading days, windows and session statistics: hand-built cases with known answers."""

import datetime as dt
import zoneinfo

import numpy as np
import pytest

from rizalgo.features import sessions as S
from tests.features.synth import bars_from_ohlc

NS = 10**9


def utc_ns(y, mo, d, h=0, mi=0):
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=dt.UTC).timestamp()) * NS


# ----------------------------------------------------------------------------- local clocks


@pytest.mark.parametrize("tz", ["America/New_York", "Europe/London", "Asia/Tokyo", "UTC"])
def test_local_clock_matches_zoneinfo(tz):
    rng = np.random.default_rng(7)
    ts = np.sort(rng.integers(946_684_800, 2_300_000_000, 4000)) * NS  # 2000 .. 2042
    hour, wd, day = S.local_clock(ts, tz)
    z = zoneinfo.ZoneInfo(tz)
    epoch = dt.date(1970, 1, 1)
    for k in range(0, len(ts), 5):
        t = dt.datetime.fromtimestamp(int(ts[k]) // NS, z)
        assert abs(hour[k] - (t.hour + t.minute / 60 + t.second / 3600)) < 1e-9
        assert wd[k] == t.weekday()
        assert day[k] == (t.date() - epoch).days


def test_local_clock_exactly_at_dst_transitions():
    # New York spring forward 2020-03-08 07:00 UTC (02:00 EST -> 03:00 EDT)
    ts = np.array([utc_ns(2020, 3, 8, 6, 59), utc_ns(2020, 3, 8, 7, 0), utc_ns(2020, 3, 8, 7, 1)])
    h, _, _ = S.local_clock(ts, "America/New_York")
    assert np.allclose(h, [1 + 59 / 60, 3.0, 3 + 1 / 60])
    # fall back 2020-11-01 06:00 UTC (02:00 EDT -> 01:00 EST)
    ts = np.array([utc_ns(2020, 11, 1, 5, 59), utc_ns(2020, 11, 1, 6, 0)])
    h, _, _ = S.local_clock(ts, "America/New_York")
    assert np.allclose(h, [1 + 59 / 60, 1.0])
    # London spring forward 2020-03-29 01:00 UTC
    ts = np.array([utc_ns(2020, 3, 29, 0, 59), utc_ns(2020, 3, 29, 1, 0)])
    h, _, _ = S.local_clock(ts, "Europe/London")
    assert np.allclose(h, [59 / 60, 2.0])


def test_local_clock_empty_and_single():
    h, w, d = S.local_clock(np.empty(0, np.int64), "America/New_York")
    assert len(h) == len(w) == len(d) == 0
    h, w, d = S.local_clock(np.array([utc_ns(2020, 3, 10, 12)]), "America/New_York")
    assert h[0] == 8.0 and w[0] == 1  # Tuesday 08:00 EDT


# ----------------------------------------------------------------------------- trading days


def _ref_trading_day(ts_ns):
    z = zoneinfo.ZoneInfo("America/New_York")
    out = []
    for t in ts_ns:
        ny = dt.datetime.fromtimestamp(int(t) // NS, z)
        d = ny.date() + dt.timedelta(days=1 if ny.hour >= 17 else 0)
        out.append((d - dt.date(1970, 1, 1)).days)
    return np.array(out)


def test_trading_day_rolls_at_1700_new_york_across_dst_and_weekend():
    # hourly instants from Fri 2020-03-06 12:00 UTC to Wed 2020-03-11 (DST starts Sun 03-08)
    ts = utc_ns(2020, 3, 6, 12) + np.arange(0, 24 * 5 + 12) * 3600 * NS
    td = S.trading_day(ts)
    assert np.array_equal(td, _ref_trading_day(ts))
    day = lambda y, m, d: (dt.date(y, m, d) - dt.date(1970, 1, 1)).days  # noqa: E731
    probes = {
        utc_ns(2020, 3, 6, 21): day(2020, 3, 6),  # Fri 16:00 EST
        utc_ns(2020, 3, 6, 22): day(2020, 3, 7),  # Fri 17:00 EST: next day (market closed)
        utc_ns(2020, 3, 8, 22): day(2020, 3, 9),  # Sun 18:00 EDT: the Monday trading day
        utc_ns(2020, 3, 9, 20, 59): day(2020, 3, 9),  # Mon 16:59 EDT
        utc_ns(2020, 3, 9, 21): day(2020, 3, 10),  # Mon 17:00 EDT (21:00 UTC after DST)
    }
    got = S.trading_day(np.array(list(probes)))
    assert got.tolist() == list(probes.values())
    # weekday of the Sunday-evening open is Monday
    assert S.weekday_of_day(S.trading_day(np.array([utc_ns(2020, 3, 8, 22)])))[0] == 0


def test_trading_week_and_month_ids():
    sun_open = utc_ns(2020, 3, 8, 22)  # Sun 18:00 EDT -> week of Mon 03-09
    fri_last = utc_ns(2020, 3, 13, 20, 55)  # Fri 16:55 EDT
    next_sun = utc_ns(2020, 3, 15, 22)
    w = S.trading_week(np.array([sun_open, fri_last, next_sun]))
    assert w[0] == w[1] and w[2] == w[1] + 1
    # month rolls with the trading day: Tue 03-31 16:59 EDT is March, 17:00 EDT is April
    m = S.trading_month(np.array([utc_ns(2020, 3, 31, 20, 59), utc_ns(2020, 3, 31, 21, 0)]))
    assert m[1] == m[0] + 1
    assert m[0] == (2020 - 1970) * 12 + 2  # March = month index 2


# ----------------------------------------------------------------------------- windows


def test_windows_when_us_and_uk_clocks_differ():
    # 2020-03-10: New York is on EDT (UTC-4) while London is still on GMT (UTC+0)
    t = lambda h, m: np.array([utc_ns(2020, 3, 10, h, m)])  # noqa: E731
    lon = lambda x: S.LONDON.mask(x)[0]  # noqa: E731
    ny = lambda x: S.NEW_YORK.mask(x)[0]  # noqa: E731
    assert not lon(t(7, 55)) and lon(t(8, 0)) and lon(t(16, 25)) and not lon(t(16, 30))
    assert not ny(t(11, 55)) and ny(t(12, 0)) and ny(t(20, 55)) and not ny(t(21, 0))
    # two weeks later both are on summer time: London 08:00 = 07:00 UTC, NY unchanged
    t2 = lambda h, m: np.array([utc_ns(2020, 3, 31, h, m)])  # noqa: E731
    assert not lon(t2(6, 55)) and lon(t2(7, 0)) and lon(t2(15, 25)) and not lon(t2(15, 30))
    assert not ny(t2(11, 55)) and ny(t2(12, 0))
    # US cash open 09:30 New York = 13:30 UTC on EDT, 14:30 UTC on EST
    cash = lambda x: S.US_CASH.mask(x)[0]  # noqa: E731
    assert cash(np.array([utc_ns(2020, 3, 10, 13, 30)])) and not cash(
        np.array([utc_ns(2020, 3, 10, 13, 25)])
    )
    assert cash(np.array([utc_ns(2020, 3, 5, 14, 30)])) and not cash(
        np.array([utc_ns(2020, 3, 5, 14, 25)])
    )
    # Tokyo has no DST: 09:00 JST = 00:00 UTC
    assert S.ASIA.mask(np.array([utc_ns(2020, 3, 10, 0, 0)]))[0]
    assert not S.ASIA.mask(np.array([utc_ns(2020, 3, 10, 6, 0)]))[0]  # 15:00 JST is excluded


def test_window_crossing_midnight_and_killzones():
    # Asia killzone 20:00-00:00 New York: 00:00 UTC on 2020-03-10 is 20:00 EDT
    ts = np.array(
        [utc_ns(2020, 3, 10, 0, 0), utc_ns(2020, 3, 10, 3, 55), utc_ns(2020, 3, 10, 4, 0)]
    )
    assert S.KZ_ASIA.mask(ts).tolist() == [True, True, False]
    # a window that really crosses midnight
    ts = np.array([utc_ns(2020, 3, 10, 21, 59), utc_ns(2020, 3, 10, 22), utc_ns(2020, 3, 11, 1, 59),
                   utc_ns(2020, 3, 11, 2)])  # fmt: skip
    assert S.in_window(ts, "UTC", 22, 2).tolist() == [False, True, True, False]
    # London killzone 02:00-05:00 New York = 06:00-09:00 UTC in March (EDT)
    ts = np.array([utc_ns(2020, 3, 10, 5, 55), utc_ns(2020, 3, 10, 6), utc_ns(2020, 3, 10, 8, 55),
                   utc_ns(2020, 3, 10, 9)])  # fmt: skip
    assert S.KZ_LONDON.mask(ts).tolist() == [False, True, True, False]
    with pytest.raises(ValueError):
        S.in_window(ts, "UTC", 5, 5)


def test_london_gold_fix_bar():
    ts = np.array(
        [utc_ns(2020, 3, 10, 14, 55), utc_ns(2020, 3, 10, 15, 0), utc_ns(2020, 3, 10, 15, 5)]
    )
    assert S.LBMA_PM_FIX.bar(ts, 300 * NS).tolist() == [False, True, False]
    ts = np.array([utc_ns(2020, 3, 10, 10, 25), utc_ns(2020, 3, 10, 10, 30)])  # AM fix 10:30 GMT
    assert S.LBMA_AM_FIX.bar(ts, 300 * NS).tolist() == [False, True]
    # in summer the PM fix is 14:00 UTC
    ts = np.array([utc_ns(2020, 7, 10, 14, 0), utc_ns(2020, 7, 10, 15, 0)])
    assert S.LBMA_PM_FIX.bar(ts, 300 * NS).tolist() == [True, False]


# ----------------------------------------------------------------------------- session stats


def _two_day_bars():
    # 5-minute bars, 07:00-11:00 UTC on two days; the window is 08:00-10:00 UTC
    rows, ts = [], []
    for d, base in ((10, 100.0), (11, 200.0)):
        for k in range(48):  # 07:00 .. 10:55
            t = utc_ns(2020, 3, d, 7) + k * 300 * NS
            px = base + k
            rows.append((px, px + 0.5, px - 0.5, px + 0.25))
            ts.append(t)
    return bars_from_ohlc(rows, ts=np.array(ts))


def test_session_stats_previous_and_developing():
    b = _two_day_bars()
    st = S.session_stats(b, "UTC", 8, 10)
    idx = lambda d, h, m: int(np.flatnonzero(b.ts == utc_ns(2020, 3, d, h, m))[0])  # noqa: E731
    # before the first completion nothing is known
    assert np.isnan(st.prev_high[: idx(10, 9, 55)]).all()
    done = idx(10, 9, 55)  # the 09:55 bar closes at 10:00 = window end
    assert st.completed[done] and st.completed.sum() == 2
    assert st.completed[idx(11, 9, 55)]
    # the completing bar already reports the finished occurrence
    k = 12 + 24 - 1  # bars 12..35 are 08:00..09:55, bar value = 100 + k
    assert st.prev_high[done] == 100 + k + 0.5 and st.prev_low[done] == 100 + 12 - 0.5
    assert st.prev_open[done] == 100 + 12 and st.prev_close[done] == 100 + k + 0.25
    assert st.bars_since[done] == 0 and st.bars_since[done + 1] == 1
    # developing values: NaN outside, running extremes inside
    assert np.isnan(st.dev_high[idx(10, 7, 55)]) and np.isnan(st.dev_high[idx(10, 10, 0)])
    mid = idx(10, 8, 25)
    assert (
        st.inside[mid] and st.dev_high[mid] == 100 + 17 + 0.5 and st.dev_low[mid] == 100 + 12 - 0.5
    )
    assert st.dev_open[mid] == 112.0
    # between occurrences prev_* keep the last completed one; day 2 starts to develop afresh
    assert st.prev_high[idx(11, 7, 0)] == st.prev_high[done]
    d2 = idx(11, 8, 5)
    assert st.dev_high[d2] == 200 + 13 + 0.5 and st.prev_high[d2] == st.prev_high[done]
    # after day 2 completes the previous values are day 2's
    assert st.prev_high[idx(11, 10, 0)] == 200 + 35 + 0.5


def test_session_stats_window_crossing_midnight_and_gap_close():
    # window 22:00-02:00 UTC, 1h bars; the occurrence belongs to the date it starts on
    ts = np.array(
        [utc_ns(2020, 3, 10, h) for h in (21, 22, 23)]
        + [utc_ns(2020, 3, 11, h) for h in (0, 1, 2, 3)]
    )
    rows = [(p, p + 1, p - 1, p) for p in (10.0, 11, 12, 13, 14, 15, 16)]
    b = bars_from_ohlc(rows, freq="1h", ts=ts)
    st = S.session_stats(b, "UTC", 22, 2)
    # bars 1..4 are inside (22,23,00,01); the 01:00 bar closes at 02:00 -> completes
    assert st.inside.tolist() == [False, True, True, True, True, False, False]
    assert st.completed.tolist() == [False] * 4 + [True, False, False]
    assert st.prev_high[4] == 15.0 and st.prev_low[4] == 10.0 and st.prev_open[4] == 11.0
    assert st.prev_occ[4] == (dt.date(2020, 3, 10) - dt.date(1970, 1, 1)).days
    # a data gap swallows the closing bar: completion shows on the first later bar
    ts2 = np.array([utc_ns(2020, 3, 10, h) for h in (22, 23)] + [utc_ns(2020, 3, 11, 5)])
    b2 = bars_from_ohlc([(1, 2, 0, 1), (1, 3, 1, 2), (5, 6, 4, 5)], freq="1h", ts=ts2)
    st2 = S.session_stats(b2, "UTC", 22, 2)
    assert st2.completed.tolist() == [False, False, True]
    assert st2.prev_high[2] == 3.0 and st2.prev_low[2] == 0.0 and st2.bars_since[2] == 1


def test_session_stats_dst_aware():
    # NY 09:30-16:00 across the DST change: 14:30 UTC before (EST) and 13:30 UTC after (EDT)
    def day_bars(d):
        t0 = utc_ns(2020, 3, d, 13)
        return t0 + np.arange(0, 4 * 12) * 300 * NS  # 13:00 .. 17:00 UTC

    ts = np.concatenate([day_bars(6), day_bars(9)])  # Fri 03-06 (EST), Mon 03-09 (EDT)
    rows = [(100.0 + k, 101.0 + k, 99.0 + k, 100.5 + k) for k in range(len(ts))]
    b = bars_from_ohlc(rows, ts=ts)
    st = S.session_stats(b, "America/New_York", 9.5, 16)
    first_in_fri = int(np.flatnonzero(st.inside)[0])
    assert b.ts[first_in_fri] == utc_ns(2020, 3, 6, 14, 30)
    mon_in = np.flatnonzero(st.inside & (b.ts >= utc_ns(2020, 3, 9)))
    assert b.ts[mon_in[0]] == utc_ns(2020, 3, 9, 13, 30)
