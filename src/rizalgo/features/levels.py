"""Reference levels: prior day/week/month, opening ranges, round numbers, pivots, interactions.

Every function is causal: the value at bar i is what a trader knows at the CLOSE of bar i.
Prices are mid prices unless an array is passed explicitly.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
from numba import njit

from rizalgo.features.rolling import rolling_max, rolling_min, shift
from rizalgo.features.sessions import (
    bar_ns_of,
    local_clock,
    session_stats_arrays,
    trading_day,
    trading_month,
    trading_week,
)

# --------------------------------------------------------------------------- period levels


class PeriodLevels(NamedTuple):
    """Previous COMPLETED period and the current (developing) period, per bar.

    prev_*      open/high/low/close of the last completed period that had bars (NaN before)
    cur_open    open of the current period (first bar's open)
    cur_high/low developing extremes of the current period up to and including bar i
    new_period  bar i is the first bar of a new period
    period      the period id of each bar
    """

    prev_open: np.ndarray
    prev_high: np.ndarray
    prev_low: np.ndarray
    prev_close: np.ndarray
    cur_open: np.ndarray
    cur_high: np.ndarray
    cur_low: np.ndarray
    new_period: np.ndarray
    period: np.ndarray


@njit(cache=True)
def _period_kernel(pid, o, h, l, c):
    n = pid.shape[0]
    p_o = np.full(n, np.nan)
    p_h = np.full(n, np.nan)
    p_l = np.full(n, np.nan)
    p_c = np.full(n, np.nan)
    c_o = np.full(n, np.nan)
    c_h = np.full(n, np.nan)
    c_l = np.full(n, np.nan)
    new = np.zeros(n, np.bool_)
    q_o = np.nan
    q_h = np.nan
    q_l = np.nan
    q_c = np.nan
    a_o = np.nan
    a_h = np.nan
    a_l = np.nan
    a_c = np.nan
    for i in range(n):
        if i == 0 or pid[i] != pid[i - 1]:
            if i > 0:
                q_o = a_o
                q_h = a_h
                q_l = a_l
                q_c = a_c
                new[i] = True
            else:
                new[i] = True
            a_o = o[i]
            a_h = h[i]
            a_l = l[i]
        else:
            if h[i] > a_h:
                a_h = h[i]
            if l[i] < a_l:
                a_l = l[i]
        a_c = c[i]
        p_o[i] = q_o
        p_h[i] = q_h
        p_l[i] = q_l
        p_c[i] = q_c
        c_o[i] = a_o
        c_h[i] = a_h
        c_l[i] = a_l
    return p_o, p_h, p_l, p_c, c_o, c_h, c_l, new


def period_levels(
    period: np.ndarray, o: np.ndarray, h: np.ndarray, l: np.ndarray, c: np.ndarray
) -> PeriodLevels:
    """Previous-completed and current-period levels for arbitrary period ids.

    ``period`` must be non-decreasing; a change of id starts a new period. The "previous"
    period is the previous id present in the data (weekends and holidays are skipped).
    Known at: the first bar of the new period for ``prev_*`` (which equals the completed
    period's final values); ``cur_high/low`` include bar i.
    """
    pid = np.ascontiguousarray(period, dtype=np.int64)
    f = lambda x: np.ascontiguousarray(x, dtype=np.float64)  # noqa: E731
    out = _period_kernel(pid, f(o), f(h), f(l), f(c))
    return PeriodLevels(*out, pid)


def prev_day_levels(bars) -> PeriodLevels:
    """Levels of the previous completed trading day (17:00 New York roll) and the current one.

    Example: ``pl = prev_day_levels(bars)``; ``pl.prev_high`` is the prior-day high (PDH).
    """
    return period_levels(trading_day(bars.ts), bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c)


def prev_week_levels(bars) -> PeriodLevels:
    """Levels of the previous completed trading week and the current one."""
    return period_levels(trading_week(bars.ts), bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c)


def prev_month_levels(bars) -> PeriodLevels:
    """Levels of the previous completed trading month and the current one."""
    return period_levels(trading_month(bars.ts), bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c)


# --------------------------------------------------------------------------- opening range


class OpeningRange(NamedTuple):
    """Opening range of a daily window, causal.

    or_high/or_low   high/low of the most recent COMPLETED opening range (NaN before the first)
    or_open          its opening price
    complete         this bar completes an opening range
    today            the range shown belongs to the current local date (use it to ignore a
                     stale range after a missing day)
    dev_high/dev_low developing high/low while the range is forming (NaN otherwise)
    """

    or_high: np.ndarray
    or_low: np.ndarray
    or_open: np.ndarray
    complete: np.ndarray
    today: np.ndarray
    dev_high: np.ndarray
    dev_low: np.ndarray


def opening_range(bars, tz: str, start_hour: float, minutes: int) -> OpeningRange:
    """Range of the first ``minutes`` minutes after local ``start_hour`` in ``tz``.

    Available only after it completes: it appears on the bar whose close reaches
    ``start_hour + minutes`` and then persists until the next day's range completes.
    Example: ``opening_range(bars, "America/New_York", 9.5, 30)`` is the US cash-open range.
    """
    end = start_hour + minutes / 60.0
    if end > 24.0:
        raise ValueError("opening range must end before local midnight")
    st = session_stats_arrays(
        bars.ts, bar_ns_of(bars), bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c,
        tz, start_hour, end,
    )  # fmt: skip
    _, _, day = local_clock(bars.ts, tz)
    return OpeningRange(
        or_high=st.prev_high,
        or_low=st.prev_low,
        or_open=st.prev_open,
        complete=st.completed,
        today=st.prev_occ == day,
        dev_high=st.dev_high,
        dev_low=st.dev_low,
    )


# --------------------------------------------------------------------------- round numbers


class RoundLevels(NamedTuple):
    """Nearest multiples of ``step``: level_below <= price < level_above."""

    level_below: np.ndarray
    level_above: np.ndarray
    dist_below: np.ndarray  # price - level_below, in [0, step)
    dist_above: np.ndarray  # level_above - price, in (0, step]


def round_number_distances(price: np.ndarray, step: float) -> RoundLevels:
    """Distance to the nearest multiples of ``step`` (price units, e.g. 5, 10, 50, 100 dollars).

    ``level_below`` is the largest multiple <= price (distance 0 when price is exactly on a
    multiple) and ``level_above`` the smallest multiple strictly greater. Known at: the price.
    """
    p = np.asarray(price, dtype=np.float64)
    k = np.floor(p / step + 1e-9)
    below = k * step
    above = below + step
    return RoundLevels(below, above, p - below, above - p)


# --------------------------------------------------------------------------- rolling extremes


def prior_high(high: np.ndarray, n: int) -> np.ndarray:
    """Highest high of the PREVIOUS n bars (excludes bar i). NaN for i < n."""
    return shift(rolling_max(np.ascontiguousarray(high, dtype=np.float64), n), 1)


def prior_low(low: np.ndarray, n: int) -> np.ndarray:
    """Lowest low of the PREVIOUS n bars (excludes bar i). NaN for i < n."""
    return shift(rolling_min(np.ascontiguousarray(low, dtype=np.float64), n), 1)


# --------------------------------------------------------------------------- pivot points


class Pivots(NamedTuple):
    pp: np.ndarray
    r1: np.ndarray
    r2: np.ndarray
    r3: np.ndarray
    s1: np.ndarray
    s2: np.ndarray
    s3: np.ndarray


def classic_pivots(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> Pivots:
    """Classic floor-trader pivots from a completed period's high/low/close (elementwise).

    PP = (H + L + C) / 3; R1 = 2PP - L; S1 = 2PP - H; R2 = PP + (H - L); S2 = PP - (H - L);
    R3 = H + 2 (PP - L); S3 = L - 2 (H - PP).
    """
    h, l, c = (np.asarray(x, dtype=np.float64) for x in (high, low, close))
    pp = (h + l + c) / 3.0
    return Pivots(
        pp=pp,
        r1=2 * pp - l,
        r2=pp + (h - l),
        r3=h + 2 * (pp - l),
        s1=2 * pp - h,
        s2=pp - (h - l),
        s3=l - 2 * (h - pp),
    )


def pivots_from_prev_day(bars) -> Pivots:
    """Classic pivots of the previous completed trading day, per bar (NaN on the first day)."""
    pl = prev_day_levels(bars)
    return classic_pivots(pl.prev_high, pl.prev_low, pl.prev_close)


# --------------------------------------------------------------------------- interactions

LI_NONE = 0
LI_TOUCH = 1  # range includes the level but price did not trade beyond it (or side unknown)
LI_BREAK_UP = 2  # came from below, traded above and CLOSED above
LI_BREAK_DOWN = 3  # came from above, traded below and CLOSED below
LI_SWEEP_HIGH = 4  # came from below, traded above, closed back at or below (rejection)
LI_SWEEP_LOW = 5  # came from above, traded below, closed back at or above (rejection)


class LevelInteraction(NamedTuple):
    """How each bar interacted with ``level`` (see :func:`level_interactions`)."""

    code: np.ndarray  # int8, LI_* constants
    touch: np.ndarray  # bool: low <= level <= high
    prior_touches: np.ndarray  # int32: earlier touching bars of this level in this period
    first_touch: np.ndarray  # bool: touch and prior_touches == 0


@njit(cache=True)
def _interaction_kernel(high, low, close, level, period):
    n = high.shape[0]
    code = np.zeros(n, np.int8)
    touch = np.zeros(n, np.bool_)
    prior = np.zeros(n, np.int32)
    first = np.zeros(n, np.bool_)
    count = 0
    last_level = np.nan
    last_period = period[0] if n > 0 else 0
    for i in range(n):
        lv = level[i]
        if period[i] != last_period or not (lv == last_level):
            count = 0  # new period, or a different level (NaN never equals itself)
        last_period = period[i]
        last_level = lv
        if np.isnan(lv):
            continue
        t = low[i] <= lv and lv <= high[i]
        touch[i] = t
        prior[i] = count
        pc = close[i - 1] if i > 0 else np.nan
        cd = 0
        if pc < lv:
            if high[i] > lv:
                cd = 2 if close[i] > lv else 4
        elif pc > lv:
            if low[i] < lv:
                cd = 3 if close[i] < lv else 5
        if cd == 0 and t:
            cd = 1
        code[i] = cd
        if t:
            first[i] = count == 0
            count += 1
    return code, touch, prior, first


def level_interactions(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    level: np.ndarray,
    period: np.ndarray | None = None,
) -> LevelInteraction:
    """Classify each bar against a per-bar ``level`` (which must itself be causal).

    The side the price comes from is the PREVIOUS close (strictly below = "from below",
    strictly above = "from above"; equal or NaN = unknown, only ``touch`` can fire):

    * from below: high > level and close > level -> ``LI_BREAK_UP``;
      high > level and close <= level -> ``LI_SWEEP_HIGH``
    * from above: low < level and close < level -> ``LI_BREAK_DOWN``;
      low < level and close >= level -> ``LI_SWEEP_LOW``
    * otherwise, ``LI_TOUCH`` if low <= level <= high, else ``LI_NONE``.

    ``prior_touches`` counts earlier bars with ``touch`` for this same level value within the
    current ``period`` (e.g. ``trading_day(ts)``; omit for a single period); it resets when the
    period or the level value changes. ``first_touch`` marks the first touching bar.
    Known at: the close of bar i.
    """
    f = lambda x: np.ascontiguousarray(x, dtype=np.float64)  # noqa: E731
    per = (
        np.zeros(len(high), np.int64)
        if period is None
        else np.ascontiguousarray(period, dtype=np.int64)
    )
    return LevelInteraction(*_interaction_kernel(f(high), f(low), f(close), f(level), per))
