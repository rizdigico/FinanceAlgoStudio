"""Reference levels: previous-period levels, opening ranges, round numbers, pivots, interactions."""

import datetime as dt
import zoneinfo

import numpy as np

from rizalgo.features import levels as L
from rizalgo.features import sessions as S
from tests.features.synth import bars_from_ohlc, make_bars

NS = 10**9


def utc_ns(y, mo, d, h=0, mi=0):
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=dt.UTC).timestamp()) * NS


def _market_hours_ts(start_utc, n_hours):
    """Hourly bar opens with a gold-like clock in New York: closed 17:00-18:00 daily, from Friday
    17:00 to Sunday 18:00. Uses zoneinfo so the daylight-saving change is respected."""
    z = zoneinfo.ZoneInfo("America/New_York")
    out = []
    for k in range(n_hours):
        t = start_utc + k * 3600 * NS
        ny = dt.datetime.fromtimestamp(t // NS, z)
        wd, hr = ny.weekday(), ny.hour
        closed = hr == 17 or (wd == 4 and hr >= 17) or wd == 5 or (wd == 6 and hr < 18)
        if not closed:
            out.append(t)
    return np.array(out, dtype=np.int64)


def test_prev_day_levels_across_roll_dst_week_and_weekend():
    ts = _market_hours_ts(utc_ns(2020, 3, 4, 12), 24 * 9)  # Wed 03-04 .. Fri 03-13 (DST on 03-08)
    rng = np.random.default_rng(3)
    mid = 1500 + np.cumsum(rng.normal(0, 3, len(ts)))
    o = mid
    c = mid + rng.normal(0, 1, len(ts))
    h = np.maximum(o, c) + rng.random(len(ts)) * 2
    l = np.minimum(o, c) - rng.random(len(ts)) * 2
    b = bars_from_ohlc(np.c_[o, h, l, c], freq="1h", ts=ts)
    pl = L.prev_day_levels(b)

    # reference: group by the New York trading date with an independent zoneinfo computation
    z = zoneinfo.ZoneInfo("America/New_York")
    lab = []
    for t in ts:
        ny = dt.datetime.fromtimestamp(int(t) // NS, z)
        lab.append(ny.date() + dt.timedelta(days=1 if ny.hour >= 17 else 0))
    lab = np.array(lab)
    days = sorted(set(lab))
    ref = {d: (o[lab == d][0], h[lab == d].max(), l[lab == d].min(), c[lab == d][-1]) for d in days}
    for i in range(len(ts)):
        k = days.index(lab[i])
        if k == 0:
            assert np.isnan(pl.prev_high[i])
            continue
        po, ph, pl_, pc = ref[days[k - 1]]
        assert (pl.prev_open[i], pl.prev_high[i], pl.prev_low[i], pl.prev_close[i]) == (
            po,
            ph,
            pl_,
            pc,
        )
        # developing current-day values include bar i and nothing later
        sel = lab == lab[i]
        upto = np.flatnonzero(sel & (np.arange(len(ts)) <= i))
        assert pl.cur_high[i] == h[upto].max() and pl.cur_low[i] == l[upto].min()
        assert pl.cur_open[i] == o[upto[0]]
    # the Sunday-evening open belongs to the Monday trading day, whose "previous day" is Friday
    sun = int(np.flatnonzero(ts == utc_ns(2020, 3, 8, 22))[0])
    fri = lab == dt.date(2020, 3, 6)
    assert pl.prev_high[sun] == h[fri].max() and pl.new_period[sun]
    # the first bar after the Monday 17:00 EDT roll (18:00 EDT = 22:00 UTC, bar at 21:00 is closed)
    mon_close = [
        i for i in range(1, len(ts)) if lab[i] != lab[i - 1] and lab[i] == dt.date(2020, 3, 10)
    ][0]
    assert ts[mon_close] == utc_ns(2020, 3, 9, 22)
    mon = lab == dt.date(2020, 3, 9)
    assert pl.prev_high[mon_close] == h[mon].max()


def test_week_and_month_levels():
    b = make_bars(6000, seed=11, freq="1h", price0=1500.0)
    pw = L.prev_week_levels(b)
    wk = S.trading_week(b.ts)
    for w in np.unique(wk)[2:5]:
        prev = wk == w - 1
        first = int(np.flatnonzero(wk == w)[0])
        assert pw.prev_high[first] == b.mid_h[prev].max()
        assert pw.prev_low[first] == b.mid_l[prev].min()
        assert pw.prev_close[first] == b.mid_c[prev][-1]
    pm = L.prev_month_levels(b)
    mo = S.trading_month(b.ts)
    u = np.unique(mo)
    first = int(np.flatnonzero(mo == u[1])[0])
    assert pm.prev_high[first] == b.mid_h[mo == u[0]].max()
    # weeks and months only change at a trading-day boundary
    td = S.trading_day(b.ts)
    assert np.all(np.diff(td)[np.diff(wk) != 0] > 0)


def test_opening_range_only_after_it_completes():
    # 1-minute bars 13:25..14:10 UTC; range = 13:30 + 30 minutes
    t0 = utc_ns(2020, 3, 10, 13, 25)
    ts = t0 + np.arange(46) * 60 * NS
    px = 100 + np.arange(46) * 0.1
    rows = np.c_[px, px + 0.2, px - 0.2, px + 0.1]
    b = bars_from_ohlc(rows, freq="1m", ts=ts)
    orr = L.opening_range(b, "UTC", 13.5, 30)
    first = 5  # 13:30
    last_in = first + 29  # 13:59 closes at 14:00 -> completes here
    assert np.isnan(orr.or_high[:last_in]).all()
    assert orr.complete[last_in] and orr.complete.sum() == 1
    assert orr.or_high[last_in] == px[last_in] + 0.2 and orr.or_low[last_in] == px[first] - 0.2
    assert orr.or_open[last_in] == px[first]
    assert orr.today[last_in] and orr.today[-1]
    assert (orr.or_high[last_in:] == orr.or_high[last_in]).all()
    # developing values exist only while the range forms
    assert np.isnan(orr.dev_high[first - 1]) and orr.dev_high[first + 3] == px[first + 3] + 0.2
    assert np.isnan(orr.dev_high[last_in + 1])


def test_opening_range_today_flag_goes_stale_on_the_next_day():
    ts = np.concatenate(
        [
            utc_ns(2020, 3, 10, 13, 25) + np.arange(40) * 60 * NS,
            utc_ns(2020, 3, 11, 9, 0) + np.arange(10) * 60 * NS,
        ]
    )
    px = np.linspace(100, 101, len(ts))
    b = bars_from_ohlc(np.c_[px, px + 0.1, px - 0.1, px], freq="1m", ts=ts)
    orr = L.opening_range(b, "UTC", 13.5, 15)
    assert orr.complete[19] and orr.today[19]  # 13:30 + 15 min completes at the 13:44 bar
    day2 = len(ts) - 1
    assert not orr.today[day2] and not np.isnan(orr.or_high[day2])


def test_round_number_distances():
    r = L.round_number_distances(np.array([1987.3, 1990.0, 1999.99, 2000.0, 0.4]), 5.0)
    assert np.allclose(r.level_below, [1985, 1990, 1995, 2000, 0])
    assert np.allclose(r.level_above, [1990, 1995, 2000, 2005, 5])
    assert np.allclose(r.dist_below, [2.3, 0.0, 4.99, 0.0, 0.4])
    assert np.allclose(r.dist_above, [2.7, 5.0, 0.01, 5.0, 4.6])
    r = L.round_number_distances(np.array([1987.3, 2050.0, 2049.9]), 100.0)
    assert np.allclose(r.level_below, [1900, 2000, 2000])
    assert np.allclose(r.level_above, [2000, 2100, 2100])
    assert np.allclose(r.dist_above, [12.7, 50.0, 50.1])
    r = L.round_number_distances(np.array([0.30000000000000004]), 0.1)  # float noise at a multiple
    assert np.isclose(r.level_below[0], 0.3) and r.dist_below[0] < 1e-9


def test_prior_high_low_exclude_current_bar():
    h = np.array([1.0, 5.0, 2.0, 3.0, 9.0, 1.0])
    l = -h
    assert np.isnan(L.prior_high(h, 3)[:3]).all()
    assert L.prior_high(h, 3).tolist()[3:] == [5.0, 5.0, 9.0]
    assert L.prior_low(l, 3).tolist()[3:] == [-5.0, -5.0, -9.0]
    # a spike on the current bar never shows up in its own prior high
    assert L.prior_high(h, 3)[4] == 5.0 and h[4] == 9.0


def test_classic_pivots_known_values():
    p = L.classic_pivots(np.array([110.0]), np.array([90.0]), np.array([100.0]))
    assert (p.pp[0], p.r1[0], p.r2[0], p.r3[0]) == (100.0, 110.0, 120.0, 130.0)
    assert (p.s1[0], p.s2[0], p.s3[0]) == (90.0, 80.0, 70.0)
    # from the previous day: NaN on the first day, then built from the prior day's H/L/C
    b = make_bars(3000, seed=5, freq="15m")
    pv = L.pivots_from_prev_day(b)
    pl = L.prev_day_levels(b)
    assert np.isnan(pv.pp[0])
    i = len(b) - 1
    assert np.isclose(pv.pp[i], (pl.prev_high[i] + pl.prev_low[i] + pl.prev_close[i]) / 3)


def test_level_interactions_codes_and_touch_counts():
    #            prev-close  bar: high  low  close
    rows = [
        (99.0, 99.5, 98.5, 99.0),  # 0: nothing (far below)
        (99.0, 101.0, 98.8, 100.5),  # 1: from below, high>100, close>100 -> break up
        (100.5, 101.2, 99.5, 99.7),  # 2: from above (prev 100.5), low<100, close<100 -> break down
        (99.7, 100.4, 99.6, 99.9),  # 3: from below, high>100 but close<=100 -> sweep high
        (99.9, 100.0, 99.0, 99.5),  # 4: from below, high == level -> touch only
        (99.5, 100.3, 99.2, 100.2),  # 5: from below, closes above -> break up (a clean break)
        (100.2, 100.6, 99.8, 100.1),  # 6: from above, low<100, close>=100 -> sweep low
        (100.1, 100.9, 100.3, 100.7),  # 7: entirely above the level -> nothing
    ]
    o, h, l, c = (np.array([r[k] for r in rows]) for k in range(4))
    level = np.full(len(rows), 100.0)
    li = L.level_interactions(h, l, c, level)
    assert li.code.tolist() == [
        L.LI_NONE, L.LI_BREAK_UP, L.LI_BREAK_DOWN, L.LI_SWEEP_HIGH, L.LI_TOUCH,
        L.LI_BREAK_UP, L.LI_SWEEP_LOW, L.LI_NONE,
    ]  # fmt: skip
    assert li.touch.tolist() == [False, True, True, True, True, True, True, False]
    assert li.prior_touches.tolist() == [0, 0, 1, 2, 3, 4, 5, 6]
    assert li.first_touch.tolist() == [False, True, False, False, False, False, False, False]
    # the count restarts with a new period and when the level changes
    period = np.array([0, 0, 0, 1, 1, 1, 1, 1])
    li2 = L.level_interactions(h, l, c, level, period)
    assert li2.prior_touches.tolist() == [0, 0, 1, 0, 1, 2, 3, 4]
    assert li2.first_touch[3] and not li2.first_touch[4]
    lv = level.copy()
    lv[4:] = 100.05
    li3 = L.level_interactions(h, l, c, lv)
    assert li3.prior_touches[4] == 0
    # a NaN level means no interaction at all
    lv[2] = np.nan
    assert L.level_interactions(h, l, c, lv).code[2] == L.LI_NONE


def test_level_interaction_sweep_versus_break_matches_sweep_function():
    from rizalgo.features.structure import liquidity_sweeps

    b = make_bars(4000, seed=21)
    h, l, c = b.mid_h, b.mid_l, b.mid_c
    ref = L.prior_high(h, 50)
    li = L.level_interactions(h, l, c, ref)
    sw = liquidity_sweeps(h, l, c, ref, np.full(len(h), np.nan))
    # every interaction-sweep of the high is also a sweep by the simple definition
    assert not np.any((li.code == L.LI_SWEEP_HIGH) & ~sw.sweep_high)
    # and a close beyond the level is never a sweep
    assert not np.any(sw.sweep_high & (c > ref))
