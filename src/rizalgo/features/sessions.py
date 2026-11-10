"""Time and sessions: daylight-saving aware clocks, trading days and session statistics.

Conventions used throughout the toolkit:

* ``ts`` is the bar OPEN time in nanoseconds since the Unix epoch (UTC). A bar covers
  ``[ts, ts + bar_ns)`` and is known at its close, ``ts + bar_ns``.
* A feature value stored at index ``i`` is what a trader knows at the CLOSE of bar ``i``.
* Clock-hour tests (windows, sessions) classify a bar by its OPEN time.
* Local time is computed from exact UTC offsets (transition instants found with ``zoneinfo``),
  so a bar is always placed on the right side of a daylight-saving change.

Everything here is causal: a value at bar i uses timestamps and prices up to bar i only.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass
from datetime import datetime
from typing import NamedTuple
from zoneinfo import ZoneInfo

import numpy as np
from numba import njit

from rizalgo.core.types import FREQ_SECONDS, NS_PER_SEC, BarData

NY = "America/New_York"
LONDON_TZ = "Europe/London"
TOKYO_TZ = "Asia/Tokyo"

_NONE = np.iinfo(np.int64).min  # "no occurrence" sentinel


# --------------------------------------------------------------------------- local clocks


def _offset_at(tz: ZoneInfo, sec: int) -> int:
    off = datetime.fromtimestamp(sec, tz).utcoffset()
    assert off is not None
    return int(off.total_seconds())


@functools.lru_cache(maxsize=64)
def _transition_table(tz_name: str, day_lo: int, day_hi: int) -> tuple[np.ndarray, np.ndarray]:
    """Exact UTC-offset transitions of ``tz_name`` over UTC days ``[day_lo, day_hi]``.

    Returns ``(trans_sec, offsets)`` where ``offsets[k]`` is the UTC offset (seconds) in force
    from ``trans_sec[k-1]`` (inclusive) to ``trans_sec[k]`` (exclusive); ``offsets`` has one
    more element than ``trans_sec``. Offsets are sampled once per UTC day and every change is
    located to the second by bisection, so cost is O(days), not O(bars).
    """
    tz = ZoneInfo(tz_name)
    days = np.arange(day_lo - 1, day_hi + 2, dtype=np.int64)
    offs = [_offset_at(tz, int(d) * 86400) for d in days]
    trans: list[int] = []
    vals: list[int] = [offs[0]]
    for k in range(1, len(days)):
        if offs[k] != offs[k - 1]:
            lo, hi = int(days[k - 1]) * 86400, int(days[k]) * 86400
            while hi - lo > 1:  # invariant: offset(lo) == offs[k-1], offset(hi) == offs[k]
                mid = (lo + hi) // 2
                if _offset_at(tz, mid) == offs[k - 1]:
                    lo = mid
                else:
                    hi = mid
            trans.append(hi)
            vals.append(offs[k])
    return np.asarray(trans, dtype=np.int64), np.asarray(vals, dtype=np.int64)


def _local_seconds(ts_ns: np.ndarray, tz: str) -> np.ndarray:
    """Seconds since the epoch on the local wall clock of ``tz`` (int64)."""
    sec = np.asarray(ts_ns, dtype=np.int64) // NS_PER_SEC
    if sec.size == 0 or tz in ("UTC", "Etc/UTC", "GMT"):
        return sec
    trans, offs = _transition_table(tz, int(sec.min() // 86400), int(sec.max() // 86400))
    return sec + offs[np.searchsorted(trans, sec, side="right")]


def _local_sod_day(ts_ns: np.ndarray, tz: str) -> tuple[np.ndarray, np.ndarray]:
    ls = _local_seconds(ts_ns, tz)
    day = ls // 86400
    return ls - day * 86400, day


def local_clock(ts_ns: np.ndarray, tz: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Wall-clock view of UTC timestamps in IANA zone ``tz``.

    Returns ``(hour, weekday, local_day)``:

    * ``hour``: float64 local hour of day in ``[0, 24)`` (``9.5`` is 09:30)
    * ``weekday``: int8, Monday = 0 ... Sunday = 6, of the local calendar date
    * ``local_day``: int64 days since 1970-01-01 of the local calendar date

    Known at: the bar's open (depends on the timestamp only).
    """
    sod, day = _local_sod_day(ts_ns, tz)
    return sod / 3600.0, ((day + 3) % 7).astype(np.int8), day


def weekday_of_day(day: np.ndarray) -> np.ndarray:
    """Weekday (Monday = 0) of an int64 day number (days since 1970-01-01)."""
    return ((np.asarray(day, dtype=np.int64) + 3) % 7).astype(np.int8)


# --------------------------------------------------------------------------- trading days

ROLL_TZ = NY
ROLL_HOUR = 17  # the FX / gold trading day rolls at 17:00 New York


def trading_day(ts_ns: np.ndarray) -> np.ndarray:
    """Gold/FX trading-day id (int64), rolling at 17:00 America/New_York (DST aware).

    The id is the New York calendar date (days since epoch) on which the trading day CLOSES:
    the "Monday" trading day runs from Sunday 17:00 to Monday 17:00 New York, so the Sunday
    evening open already belongs to Monday and weekends never split a day. Use
    ``weekday_of_day(id)`` for its weekday.
    """
    return (_local_seconds(ts_ns, ROLL_TZ) + (24 - ROLL_HOUR) * 3600) // 86400


def trading_week(ts_ns: np.ndarray) -> np.ndarray:
    """Trading-week id (int64): Monday-based week of the trading-day id.

    A week therefore runs from Sunday 17:00 New York to the following Friday 17:00.
    """
    return (trading_day(ts_ns) + 3) // 7


def trading_month(ts_ns: np.ndarray) -> np.ndarray:
    """Trading-month id (int64, months since 1970-01) of the trading-day id's calendar month.

    The month's first trading day therefore starts on the last evening of the previous
    calendar month (17:00 New York).
    """
    days = trading_day(ts_ns)
    return days.astype("datetime64[D]").astype("datetime64[M]").astype(np.int64)


# --------------------------------------------------------------------------- windows


def _window_seconds(start_hour: float, end_hour: float) -> tuple[int, int]:
    s = int(round(start_hour * 3600))
    e = int(round(end_hour * 3600))
    if e == 0 and s > 0:
        e = 86400  # "20:00-00:00" means until midnight
    if s == e:
        raise ValueError(f"empty window {start_hour}-{end_hour}")
    return s, e


def _in_window_sod(sod: np.ndarray, s: int, e: int) -> np.ndarray:
    if s < e:
        return (sod >= s) & (sod < e)
    return (sod >= s) | (sod < e)  # crosses midnight


def in_window(ts_ns: np.ndarray, tz: str, start_hour: float, end_hour: float) -> np.ndarray:
    """True where the bar OPENS inside the local window ``[start_hour, end_hour)`` of ``tz``.

    Windows that cross midnight (``start_hour > end_hour``) are handled; ``end_hour`` of 0 means
    24. Known at: the bar's open.
    """
    s, e = _window_seconds(start_hour, end_hour)
    sod, _ = _local_sod_day(ts_ns, tz)
    return _in_window_sod(sod, s, e)


def at_clock_time(ts_ns: np.ndarray, bar_ns: int, tz: str, hour: float) -> np.ndarray:
    """True for the bar that CONTAINS local clock time ``hour`` (``open <= hour < close``)."""
    sod, _ = _local_sod_day(ts_ns, tz)
    d = int(round(hour * 3600)) - sod
    return (d >= 0) & (d < bar_ns // NS_PER_SEC)


@dataclass(frozen=True)
class Window:
    """A named local-time window. ``end_hour`` of 0.0 means midnight."""

    name: str
    tz: str
    start_hour: float
    end_hour: float

    def mask(self, ts_ns: np.ndarray) -> np.ndarray:
        return in_window(ts_ns, self.tz, self.start_hour, self.end_hour)

    def stats(self, bars: BarData) -> SessionStats:
        return session_stats(bars, self.tz, self.start_hour, self.end_hour)


@dataclass(frozen=True)
class Fix:
    """A named clock time (a price fixing)."""

    name: str
    tz: str
    hour: float

    def bar(self, ts_ns: np.ndarray, bar_ns: int) -> np.ndarray:
        return at_clock_time(ts_ns, bar_ns, self.tz, self.hour)


ASIA = Window("asia", TOKYO_TZ, 9.0, 15.0)
LONDON = Window("london", LONDON_TZ, 8.0, 16.5)
NEW_YORK = Window("new_york", NY, 8.0, 17.0)
US_CASH = Window("us_cash", NY, 9.5, 16.0)
KZ_ASIA = Window("kz_asia", NY, 20.0, 0.0)
KZ_LONDON = Window("kz_london", NY, 2.0, 5.0)
KZ_NY_AM = Window("kz_ny_am", NY, 8.5, 11.0)
KZ_NY_LUNCH = Window("kz_ny_lunch", NY, 12.0, 13.5)
KZ_NY_PM = Window("kz_ny_pm", NY, 13.5, 16.0)
LBMA_AM_FIX = Fix("lbma_am", LONDON_TZ, 10.5)
LBMA_PM_FIX = Fix("lbma_pm", LONDON_TZ, 15.0)

WINDOWS: dict[str, Window] = {
    w.name: w
    for w in (
        ASIA, LONDON, NEW_YORK, US_CASH, KZ_ASIA, KZ_LONDON, KZ_NY_AM, KZ_NY_LUNCH, KZ_NY_PM
    )
}  # fmt: skip
FIXES: dict[str, Fix] = {f.name: f for f in (LBMA_AM_FIX, LBMA_PM_FIX)}


def bar_ns_of(bars: BarData) -> int:
    """Bar length in nanoseconds from ``bars.freq`` (never inferred from the data)."""
    try:
        return FREQ_SECONDS[bars.freq] * NS_PER_SEC
    except KeyError:
        raise ValueError(f"unknown bar frequency {bars.freq!r}") from None


# --------------------------------------------------------------------------- session stats


class SessionStats(NamedTuple):
    """Per-bar statistics of a recurring local-time window (all causal, mid prices).

    prev_*       open/high/low/close of the most recent COMPLETED occurrence (NaN before the
                 first one completes). On the bar that completes an occurrence they already
                 include it.
    prev_occ     occurrence id (local start-day number) of that occurrence
    bars_since   bars since the last bar of that occurrence (0 on the completing bar, -1 none)
    dev_*        developing open/high/low of the CURRENT occurrence up to and including bar i
                 (NaN outside the window)
    inside       bar opens inside the window
    completed    this bar completes an occurrence (its close reaches the window end), or is the
                 first bar seen after an occurrence that ended in a data gap
    """

    prev_open: np.ndarray
    prev_high: np.ndarray
    prev_low: np.ndarray
    prev_close: np.ndarray
    prev_occ: np.ndarray
    bars_since: np.ndarray
    dev_open: np.ndarray
    dev_high: np.ndarray
    dev_low: np.ndarray
    inside: np.ndarray
    completed: np.ndarray


@njit(cache=True)
def _session_kernel(occ, end_reached, o, h, l, c, none):
    n = occ.shape[0]
    p_o = np.full(n, np.nan)
    p_h = np.full(n, np.nan)
    p_l = np.full(n, np.nan)
    p_c = np.full(n, np.nan)
    p_occ = np.full(n, none, np.int64)
    since = np.full(n, -1, np.int64)
    d_o = np.full(n, np.nan)
    d_h = np.full(n, np.nan)
    d_l = np.full(n, np.nan)
    inside = np.zeros(n, np.bool_)
    done = np.zeros(n, np.bool_)

    cur = none
    finished = none  # occurrence already finalised on its last bar
    a_o = np.nan
    a_h = np.nan
    a_l = np.nan
    a_c = np.nan
    last_in = -1  # last bar index inside the accumulating occurrence
    q_o = np.nan
    q_h = np.nan
    q_l = np.nan
    q_c = np.nan
    q_occ = none
    q_i = -1
    for i in range(n):
        oc = occ[i]
        if cur != none and oc != cur:
            # the occurrence ended without a bar reaching its end (data gap): close it now
            q_o = a_o
            q_h = a_h
            q_l = a_l
            q_c = a_c
            q_occ = cur
            q_i = last_in
            done[i] = True
            cur = none
        if oc != none and oc != finished:
            if cur == none:
                cur = oc
                a_o = o[i]
                a_h = h[i]
                a_l = l[i]
            else:
                if h[i] > a_h:
                    a_h = h[i]
                if l[i] < a_l:
                    a_l = l[i]
            a_c = c[i]
            last_in = i
            inside[i] = True
            d_o[i] = a_o
            d_h[i] = a_h
            d_l[i] = a_l
            if end_reached[i]:
                q_o = a_o
                q_h = a_h
                q_l = a_l
                q_c = a_c
                q_occ = cur
                q_i = i
                done[i] = True
                finished = cur
                cur = none
        p_o[i] = q_o
        p_h[i] = q_h
        p_l[i] = q_l
        p_c[i] = q_c
        p_occ[i] = q_occ
        if q_i >= 0:
            since[i] = i - q_i
    return p_o, p_h, p_l, p_c, p_occ, since, d_o, d_h, d_l, inside, done


def session_stats_arrays(
    ts_ns: np.ndarray,
    bar_ns: int,
    o: np.ndarray,
    h: np.ndarray,
    l: np.ndarray,
    c: np.ndarray,
    tz: str,
    start_hour: float,
    end_hour: float,
) -> SessionStats:
    """Array form of :func:`session_stats` (prices already chosen by the caller)."""
    s, e = _window_seconds(start_hour, end_hour)
    sod, day = _local_sod_day(ts_ns, tz)
    inside = _in_window_sod(sod, s, e)
    bar_s = bar_ns // NS_PER_SEC
    if s < e:
        occ = day
        end_reached = sod + bar_s >= e
    else:
        occ = np.where(sod >= s, day, day - 1)
        end_reached = (sod < e) & (sod + bar_s >= e)
    occ = np.where(inside, occ, _NONE).astype(np.int64)
    out = _session_kernel(
        occ,
        np.ascontiguousarray(end_reached & inside),
        np.ascontiguousarray(o, dtype=np.float64),
        np.ascontiguousarray(h, dtype=np.float64),
        np.ascontiguousarray(l, dtype=np.float64),
        np.ascontiguousarray(c, dtype=np.float64),
        _NONE,
    )
    return SessionStats(*out)


def session_stats(bars: BarData, tz: str, start_hour: float, end_hour: float) -> SessionStats:
    """Previous-completed and developing statistics of the local window ``start..end`` of ``tz``.

    Definition: an occurrence of the window is the set of bars that OPEN inside it on one local
    date (a window crossing midnight belongs to the date it starts on). It completes at the
    first bar whose close reaches the window end. ``prev_*`` is the latest completed occurrence;
    ``dev_*`` accumulates the current one including bar i. Mid prices are used.

    Known at: the close of bar i (``prev_*`` change on the completing bar itself).

    Example: ``st = session_stats(bars, "Asia/Tokyo", 9, 15)``; in London hours ``st.prev_high``
    is the Tokyo-session high of the same morning.
    """
    return session_stats_arrays(
        bars.ts, bar_ns_of(bars), bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c,
        tz, start_hour, end_hour,
    )  # fmt: skip
