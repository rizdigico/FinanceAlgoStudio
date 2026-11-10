"""Session / time-of-day / calendar strategies for mission m3-sessions.

Conventions
-----------
* Bars are 15m (5m for the ORB). ``ts`` is the bar OPEN time (UTC ns).
* A decision at the close of bar i is executed at the open of bar i+1, which is at the *nominal* time
  ``ts[i] + bar length``. All local-clock logic therefore uses that "next-open" time (``clock``), so a window
  [S, E) in local time means: position held from the open of the bar stamped S until the open of the bar stamped E.
* Local time comes from ``zoneinfo`` applied to the bar's own timestamp (causal, DST-aware, US and EU shifts
  handled separately because each market uses its own zone).
* Day-level statistics (trailing standard deviations) are computed on strictly earlier days (shift 1) and the
  day's own predictor uses only prices at or before the decision time.
* Sizing: ``vol_target_units`` (trailing 20 day vol, 10% annualised target), frozen at entry by hold_direction.
"""

from __future__ import annotations

from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from numba import njit

from rizalgo.core.types import FREQ_SECONDS, BarData, Signals
from rizalgo.features.rolling import zscore
from rizalgo.strategies.base import (
    Context,
    Strategy,
    hold_direction,
    positions_to_signals,
    vol_target_units,
)

TZ = {
    "US500": "America/New_York",
    "USTEC": "America/New_York",
    "UK100": "Europe/London",
    "JP225": "Asia/Tokyo",
    "XAUUSD": "Europe/London",
    "EURUSD": "Europe/London",
}
# (cash open, cash close) in local minutes. Gold and EURUSD have no cash session: London 08:00-16:00 is used
# only as the calendar reference of the turn-of-month rule.
SESSION = {
    "US500": (570, 960),
    "USTEC": (570, 960),
    "UK100": (480, 990),
    "JP225": (540, 900),
    "XAUUSD": (480, 960),
    "EURUSD": (480, 960),
}
EPOCH = pd.Timestamp("1970-01-01")


def clock(bars: BarData, tz: str, nominal: str = "next"):
    """Local minute-of-day, local date ordinal and weekday (0=Mon) of each bar's nominal NEXT open
    (``nominal='next'``, the time at which a decision taken at this bar's close takes effect) or of its own open."""
    step = FREQ_SECONDS[bars.freq] * 1_000_000_000 if nominal == "next" else 0
    t = pd.DatetimeIndex(pd.to_datetime(bars.ts + step, unit="ns", utc=True)).tz_convert(ZoneInfo(tz))
    mn = (t.hour * 60 + t.minute).to_numpy().astype(np.int64)
    dn = (t.normalize().tz_localize(None) - EPOCH).days.to_numpy().astype(np.int64)
    wd = t.dayofweek.to_numpy().astype(np.int64)
    return mn, dn, wd


def _sym(ctx: Context) -> str:
    return ctx.instrument.symbol


def _finish(d: np.ndarray, bars: BarData, ctx: Context, ann_vol: float) -> Signals:
    units = vol_target_units(bars, ctx, ann_vol)
    return positions_to_signals(hold_direction(d, units))


def price_at(c: np.ndarray, mn: np.ndarray, dn: np.ndarray, minute: int) -> pd.Series:
    """Close of the bar whose nominal next-open is exactly ``minute`` local time; index = local date ordinal.
    That close IS the price at ``minute`` (bar closes when the next opens)."""
    m = mn == minute
    return pd.Series(c[m], index=dn[m]).groupby(level=0).last()


def prev_value(s: pd.Series, dates: np.ndarray, max_age_days: int = 6) -> np.ndarray:
    """For each date, the last value of ``s`` on a strictly earlier date (NaN if older than max_age_days)."""
    idx = s.index.to_numpy()
    j = np.searchsorted(idx, dates, side="left") - 1
    ok = j >= 0
    jj = np.where(ok, j, 0)
    age = dates - idx[jj]
    return np.where(ok & (age <= max_age_days), s.to_numpy()[jj], np.nan)


def day_to_bars(by_date: pd.Series, dn: np.ndarray) -> np.ndarray:
    return by_date.reindex(dn).to_numpy(dtype=np.float64)


# ----------------------------------------------------------------------------- overnight / cash session


def inside_session(window: str, mn, wd, op: int, cl: int, days: tuple) -> np.ndarray:
    """Boolean per bar: is the position held from this bar's next open?

    cash      open <= t < close on weekdays in ``days``
    overnight t >= close or t < open, labelled by the weekday of the EVENING that started it (Sunday evening and
              the Monday pre-open belong to the Friday evening, i.e. the weekend hold)."""
    if window == "cash":
        return (mn >= op) & (mn < cl) & np.isin(wd, days)
    after = mn >= cl
    eve = np.where(after, np.where(wd >= 5, 4, wd), np.where((wd == 0) | (wd >= 5), 4, wd - 1))
    return (after | (mn < op)) & np.isin(eve, days)


class SessionHold(Strategy):
    """Idea (a): hold long overnight (cash close -> next cash open) or only through the cash session."""

    name = "session_hold"
    defaults = {"window": "overnight", "skip_weekend": 0, "ann_vol": 0.10}
    grid = {"window": ["overnight", "cash"], "skip_weekend": [0, 1]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        sym = _sym(ctx)
        op, cl = SESSION[sym]
        mn, dn, wd = clock(bars, TZ[sym])
        days = (0, 1, 2, 3) if params["skip_weekend"] else (0, 1, 2, 3, 4)
        d = inside_session(params["window"], mn, wd, op, cl, days).astype(np.float64)
        return _finish(d, bars, ctx, params["ann_vol"])


DAYSETS = {"mon": (0,), "tue": (1,), "mon_tue": (0, 1)}


class WeekdayOvernight(Strategy):
    """Idea (e), found by looking: long overnight only after selected weekday closes."""

    name = "weekday_overnight"
    defaults = {"days": "mon_tue", "ann_vol": 0.10}
    grid = {"days": ["mon", "tue", "mon_tue"]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        sym = _sym(ctx)
        op, cl = SESSION[sym]
        mn, dn, wd = clock(bars, TZ[sym])
        d = inside_session("overnight", mn, wd, op, cl, DAYSETS[params["days"]]).astype(np.float64)
        return _finish(d, bars, ctx, params["ann_vol"])


class TurnOfMonth(Strategy):
    """Idea (e): long the sessions of the last ``pre`` business days of a month and the first ``post`` business days of
    the next (Lakonishok-Smidt: pre=1, post=3). Business days are weekdays (the calendar is known in advance; local
    holidays are ignored, which can shift the rule by a day in a few months)."""

    name = "turn_of_month"
    defaults = {"pre": 1, "post": 3, "ann_vol": 0.10}
    grid = {"pre": [0, 1], "post": [2, 3, 4]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        sym = _sym(ctx)
        op, cl = SESSION[sym]
        mn, dn, wd = clock(bars, TZ[sym])
        # session this bar belongs to: the next cash session that ends at/after this time
        s = dn + (mn >= cl).astype(np.int64)
        sd = s.astype("datetime64[D]")
        sd = np.busday_offset(sd, 0, roll="forward")
        ms = sd.astype("datetime64[M]").astype("datetime64[D]")
        nms = (sd.astype("datetime64[M]") + 1).astype("datetime64[D]")
        from_start = np.busday_count(ms, sd)
        to_end = np.busday_count(sd, nms) - 1
        held = (to_end < int(params["pre"])) | (from_start < int(params["post"]))
        return _finish(held.astype(np.float64), bars, ctx, params["ann_vol"])


# ----------------------------------------------------------------------------- intraday momentum and gap fade


class IntradayMomentum(Strategy):
    """Idea (c), Gao-Han-Li-Zhou form: the sign of the first-half-hour return predicts the last half hour.

    pred 'first30'      = open -> open+30m (the pure first half hour)
    pred 'ovn_first30'  = previous cash close -> open+30m (the literature's definition includes the overnight move)
    The position is held from close-30m to the close. k is a threshold in trailing (60 day) standard deviations."""

    name = "intraday_momentum"
    defaults = {"pred": "ovn_first30", "k": 0.0, "ann_vol": 0.10}
    grid = {"pred": ["first30", "ovn_first30"], "k": [0.0, 0.5]}
    tunable = ["k"]

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        sym = _sym(ctx)
        op, cl = SESSION[sym]
        mn, dn, wd = clock(bars, TZ[sym])
        c = bars.mid_c
        p_open, p_o30, p_close = price_at(c, mn, dn, op), price_at(c, mn, dn, op + 30), price_at(c, mn, dn, cl)
        dates = p_o30.index.to_numpy()
        if params["pred"] == "first30":
            pred = np.log(p_o30 / p_open.reindex(p_o30.index))
        else:
            pred = pd.Series(np.log(p_o30.to_numpy() / prev_value(p_close, dates)), index=p_o30.index)
        sdv = pred.rolling(60, min_periods=20).std().shift(1)
        dirn = np.where(pred.abs() > float(params["k"]) * sdv, np.sign(pred), 0.0)
        dirn = pd.Series(np.where(sdv.notna() & pred.notna(), dirn, 0.0), index=pred.index)
        inside = (mn >= cl - 30) & (mn < cl)
        d = np.where(inside, np.nan_to_num(day_to_bars(dirn, dn)), 0.0)
        return _finish(d, bars, ctx, params["ann_vol"])


class GapFade(Strategy):
    """Idea (f): fade the overnight gap (previous close -> open) at the cash open when |gap| > k trailing sd; hold
    ``hold_min`` minutes (0 = to the cash close)."""

    name = "gap_fade"
    defaults = {"k": 1.0, "hold_min": 30, "ann_vol": 0.10}
    grid = {"k": [0.75, 1.0, 1.5], "hold_min": [30, 60, 0]}
    tunable = ["k"]

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        sym = _sym(ctx)
        op, cl = SESSION[sym]
        mn, dn, wd = clock(bars, TZ[sym])
        c = bars.mid_c
        p_open, p_close = price_at(c, mn, dn, op), price_at(c, mn, dn, cl)
        dates = p_open.index.to_numpy()
        gap = pd.Series(np.log(p_open.to_numpy() / prev_value(p_close, dates)), index=p_open.index)
        sdv = gap.rolling(60, min_periods=20).std().shift(1)
        dirn = np.where(gap.abs() > float(params["k"]) * sdv, -np.sign(gap), 0.0)
        dirn = pd.Series(np.where(sdv.notna() & gap.notna(), dirn, 0.0), index=gap.index)
        end = cl if int(params["hold_min"]) == 0 else op + int(params["hold_min"])
        inside = (mn >= op) & (mn < end)
        d = np.where(inside, np.nan_to_num(day_to_bars(dirn, dn)), 0.0)
        return _finish(d, bars, ctx, params["ann_vol"])


# ----------------------------------------------------------------------------- opening range breakout (local time)


class OrbLocal(Strategy):
    """Idea (c): opening-range breakout in local market time (the library's ORB uses fixed UTC hours, wrong for half
    of the year at least). Entry is a stop order at the range extreme nearer the market, protective stop at the other
    extreme, flat at the cash close, one trade per day. ``filter`` 1 trades only days whose opening range is no wider than the
    mean of the previous 20 days' opening ranges (compression before expansion)."""

    name = "orb_local"
    defaults = {"range_min": 30, "filter": 0, "ann_vol": 0.10}
    grid = {"range_min": [15, 30, 60], "filter": [0, 1]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        sym = _sym(ctx)
        op, cl = SESSION[sym]
        mn, dn, wd = clock(bars, TZ[sym], nominal="open")
        units = vol_target_units(bars, ctx, params["ann_vol"])
        target, stop, kind, px = _orb(
            mn.astype(np.float64), dn, bars.mid_h, bars.mid_l, bars.mid_c, bars.ask_h, bars.bid_l, units,
            float(op), float(op + int(params["range_min"])), float(cl), int(params["filter"]),
        )  # fmt: skip
        return Signals(target=target, stop=stop, entry_kind=kind, entry_px=px)


@njit(cache=True)
def _orb(tod, day, mid_h, mid_l, mid_c, ask_h, bid_l, units, o_m, r_end, x_m, use_filter):
    n = tod.shape[0]
    target = np.full(n, np.nan)
    stop = np.full(n, np.nan)
    kind = np.zeros(n, np.int8)
    px = np.full(n, np.nan)
    hi = np.nan
    lo = np.nan
    cur_day = -1
    state = 0  # 0 waiting, 1 long, -1 short, 2 done for the day
    hist = np.full(20, np.nan)
    nh = 0
    width_done = False
    for i in range(n):
        if day[i] != cur_day:
            if state == 1 or state == -1:
                target[i] = 0.0  # never carry an intraday position into a new day
            cur_day = day[i]
            hi = np.nan
            lo = np.nan
            state = 0
            width_done = False
        t = tod[i]
        if o_m <= t < r_end:
            hi = mid_h[i] if np.isnan(hi) else max(hi, mid_h[i])
            lo = mid_l[i] if np.isnan(lo) else min(lo, mid_l[i])
            continue
        if state == 0 and not width_done and t >= r_end and not np.isnan(hi):
            # range is complete: apply the compression filter using strictly earlier days only
            w = hi - lo
            skip = False
            if use_filter == 1:
                cnt = 0
                s = 0.0
                for j in range(20):
                    if not np.isnan(hist[j]):
                        s += hist[j]
                        cnt += 1
                if cnt < 10 or w > s / cnt:
                    skip = True
            hist[nh % 20] = w
            nh += 1
            width_done = True
            if skip:
                state = 2
        if state == 1 or state == -1:
            # a protective stop-out leaves us flat for the rest of the day
            if (state == 1 and bid_l[i] <= lo) or (state == -1 and ask_h[i] >= hi):
                state = 2
            elif t >= x_m:
                target[i] = 0.0
                state = 2
            continue
        if state == 0 and r_end <= t < x_m and not np.isnan(hi) and hi > lo:
            if i > 0 and kind[i - 1] == 1:
                if target[i - 1] > 0 and ask_h[i] >= hi:
                    state = 2 if bid_l[i] <= lo else 1
                    continue
                if target[i - 1] < 0 and bid_l[i] <= lo:
                    state = 2 if ask_h[i] >= hi else -1
                    continue
            c = mid_c[i]
            if hi - c <= c - lo:
                target[i] = units[i]
                kind[i] = 1
                px[i] = hi
                stop[i] = lo
            else:
                target[i] = -units[i]
                kind[i] = 1
                px[i] = lo
                stop[i] = hi
    return target, stop, kind, px


# ----------------------------------------------------------------------------- fixed local windows (gold, FX, pre-open)


class _Windows(Strategy):
    """Hold a fixed direction in fixed local-time windows; subclasses define the windows from parameters."""

    tz_override: str | None = None

    def windows(self, params: dict) -> list[tuple[int, int, int]]:  # (start_min, end_min, direction)
        raise NotImplementedError

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        sym = _sym(ctx)
        mn, dn, wd = clock(bars, self.tz_override or TZ[sym])
        d = np.zeros(len(mn))
        for s, e, dr in self.windows(params):
            inside = (mn >= s) & (mn < e) if s < e else (mn >= s) | (mn < e)
            d = np.where(inside, float(dr), d)
        return _finish(d, bars, ctx, params["ann_vol"])


class GoldFix(_Windows):
    """Idea (b): short the 30 minutes before the London AM (10:30) or PM (15:00) gold fix."""

    name = "gold_fix"
    defaults = {"fix": "pm", "ann_vol": 0.10}
    grid = {"fix": ["am", "pm"]}

    def windows(self, p):
        return [(600, 630, -1)] if p["fix"] == "am" else [(870, 900, -1)]


class GoldAsia(_Windows):
    """Idea (b): gold tends to rise in Asian hours (00:00-08:00 London) and fall in the London/NY morning."""

    name = "gold_asia"
    defaults = {"mode": "both", "ann_vol": 0.10}
    grid = {"mode": ["long", "short", "both"]}

    def windows(self, p):
        w = []
        if p["mode"] in ("long", "both"):
            w.append((0, 480, 1))
        if p["mode"] in ("short", "both"):
            w.append((480, 780, -1))
        return w


class FxIntradayDrift(_Windows):
    """Idea (d), Breedon-Ranaldo: the euro depreciates against the dollar during European hours (08:00 to eu_end London)
    and appreciates outside them."""

    name = "fx_intraday_drift"
    defaults = {"mode": "both", "eu_end": 16, "ann_vol": 0.10}
    grid = {"mode": ["short_eu", "long_off", "both"], "eu_end": [13, 16]}

    def windows(self, p):
        e = int(p["eu_end"]) * 60
        w = []
        if p["mode"] in ("short_eu", "both"):
            w.append((480, e, -1))
        if p["mode"] in ("long_off", "both"):
            w.append((e, 480, 1))
        return w


class PreEuDrift(_Windows):
    """Idea (found by looking): long 07:00-08:00 London (the hour before the European cash open)."""

    name = "pre_eu_drift"
    defaults = {"ann_vol": 0.10}
    grid = None
    tz_override = "Europe/London"

    def windows(self, p):
        return [(420, 480, 1)]


class PostFixLong(_Windows):
    """Idea (found by looking): long EURUSD 16:00-16:30 London (just after the 4pm WM/Reuters fix)."""

    name = "post_fix_long"
    defaults = {"ann_vol": 0.10}
    grid = None

    def windows(self, p):
        return [(960, 990, 1)]


# ----------------------------------------------------------------------------- quiet-hour mean reversion (EURUSD)


class QuietMeanRev(Strategy):
    """Idea (d): inside a quiet local window, fade moves beyond k sigma of a 24-bar z-score (6 hours of 15m bars); exit at
    |z| < 0.25, after 8 bars, or when the window closes."""

    name = "quiet_meanrev"
    defaults = {"window": "asia", "k": 2.0, "ann_vol": 0.10}
    grid = {"window": ["asia", "late"], "k": [1.5, 2.0, 2.5]}
    tunable = ["k"]
    WIN = {"asia": (0, 420), "late": (1080, 1260)}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        sym = _sym(ctx)
        mn, dn, wd = clock(bars, TZ[sym])
        s, e = self.WIN[params["window"]]
        inside = (mn >= s) & (mn < e)
        z = zscore(bars.mid_c, 24)
        d = _quiet_state(z, inside, float(params["k"]), 0.25, 8)
        return _finish(d, bars, ctx, params["ann_vol"])


@njit(cache=True)
def _quiet_state(z, inside, k_in, k_out, max_hold):
    n = z.shape[0]
    d = np.zeros(n)
    state = 0.0
    held = 0
    for i in range(n):
        zi = z[i]
        if np.isnan(zi) or not inside[i]:
            state = 0.0
            held = 0
        elif state == 0.0:
            if zi > k_in:
                state = -1.0
                held = 0
            elif zi < -k_in:
                state = 1.0
                held = 0
        else:
            held += 1
            if abs(zi) < k_out or held >= max_hold:
                state = 0.0
                held = 0
        d[i] = state
    return d


ALL = [
    SessionHold, WeekdayOvernight, TurnOfMonth, IntradayMomentum, GapFade, OrbLocal,
    GoldFix, GoldAsia, FxIntradayDrift, PreEuDrift, PostFixLong, QuietMeanRev,
]  # fmt: skip
REGISTRY = {cls.name: cls for cls in ALL}


def get(name: str) -> Strategy:
    return REGISTRY[name]()
