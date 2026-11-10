"""Baseline strategies. They are benchmarks and portfolio building blocks, not claims of edge:
each one has to earn its place through RVS-1 like anything else.
"""

from __future__ import annotations

import numpy as np
from numba import njit

from rizalgo.core.types import NS_PER_DAY, BarData, Signals
from rizalgo.features.rolling import atr, ema, rolling_max, rolling_min, shift, zscore
from rizalgo.strategies.base import (
    Context,
    Strategy,
    hold_direction,
    positions_to_signals,
    vol_target_units,
)

NS_PER_HOUR = 3600 * 1_000_000_000


class TrendEMA(Strategy):
    """Long when the fast EMA is above the slow EMA, short when below."""

    name = "trend_ema"
    defaults = {"fast": 20, "slow": 100, "ann_vol": 0.10}
    grid = {"fast": [10, 20, 40], "slow": [80, 160, 320]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        c = bars.mid_c
        f = ema(c, params["fast"])
        s = ema(c, params["slow"])
        d = np.sign(f - s)
        d[: int(params["slow"])] = 0.0
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


class DonchianBreakout(Strategy):
    """Enter on a close beyond the prior N-bar channel; exit on the opposite M-bar channel."""

    name = "donchian"
    defaults = {"entry": 55, "exit": 20, "ann_vol": 0.10}
    grid = {"entry": [20, 55, 100], "exit": [10, 20, 40]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        n_in, n_out = int(params["entry"]), int(params["exit"])
        c = bars.mid_c
        hi_in = shift(rolling_max(bars.mid_h, n_in), 1)
        lo_in = shift(rolling_min(bars.mid_l, n_in), 1)
        hi_out = shift(rolling_max(bars.mid_h, n_out), 1)
        lo_out = shift(rolling_min(bars.mid_l, n_out), 1)
        d = _channel_state(c, hi_in, lo_in, hi_out, lo_out)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


@njit(cache=True)
def _channel_state(c, hi_in, lo_in, hi_out, lo_out):
    n = len(c)
    d = np.zeros(n)
    state = 0.0
    for i in range(n):
        if np.isnan(hi_in[i]) or np.isnan(hi_out[i]):
            d[i] = 0.0
            continue
        if state == 0.0:
            if c[i] > hi_in[i]:
                state = 1.0
            elif c[i] < lo_in[i]:
                state = -1.0
        elif state > 0:
            if c[i] < lo_out[i]:
                state = -1.0 if c[i] < lo_in[i] else 0.0
        else:
            if c[i] > hi_out[i]:
                state = 1.0 if c[i] > hi_in[i] else 0.0
        d[i] = state
    return d


class MeanReversionZ(Strategy):
    """Fade stretched moves: short above +k sigma, long below -k sigma, flat near the mean."""

    name = "meanrev_z"
    defaults = {"window": 48, "enter": 2.0, "exit": 0.5, "max_hold": 96, "ann_vol": 0.10}
    grid = {"window": [24, 48, 96], "enter": [1.5, 2.0, 2.5]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        z = zscore(bars.mid_c, int(params["window"]))
        d = _meanrev_state(
            z, float(params["enter"]), float(params["exit"]), int(params["max_hold"])
        )
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


@njit(cache=True)
def _meanrev_state(z, k_in, k_out, max_hold):
    n = z.shape[0]
    d = np.zeros(n)
    state = 0.0
    held = 0
    for i in range(n):
        zi = z[i]
        if np.isnan(zi):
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
            if (
                abs(zi) < k_out
                or held >= max_hold
                or (state > 0 and zi > k_in)
                or (state < 0 and zi < -k_in)
            ):
                state = 0.0
                held = 0
        d[i] = state
    return d


class OpeningRangeBreakout(Strategy):
    """Break of the first ``range_min`` minutes after ``open_hour`` UTC, flat by ``exit_hour``.

    Entries are stop orders at the range extremes; the protective stop is the other side of
    the range. One trade per day. Use on intraday bars (1m to 15m).
    """

    name = "orb"
    defaults = {"open_hour": 13.5, "range_min": 30, "exit_hour": 20.0, "ann_vol": 0.10}
    grid = {"range_min": [15, 30, 60], "open_hour": [13.5, 14.5]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        tod = (bars.ts % NS_PER_DAY) / NS_PER_HOUR
        day = bars.ts // NS_PER_DAY
        o_h = float(params["open_hour"])
        units = vol_target_units(bars, ctx, params["ann_vol"])
        target, stop, kind, px = _orb(
            tod, day, bars.mid_h, bars.mid_l, bars.mid_c, bars.ask_h, bars.bid_l, units,
            o_h, o_h + params["range_min"] / 60.0, float(params["exit_hour"]),
        )  # fmt: skip
        return Signals(target=target, stop=stop, entry_kind=kind, entry_px=px)


@njit(cache=True)
def _orb(tod, day, mid_h, mid_l, mid_c, ask_h, bid_l, units, o_h, r_end, x_h):
    n = tod.shape[0]
    target = np.full(n, np.nan)
    stop = np.full(n, np.nan)
    kind = np.zeros(n, np.int8)
    px = np.full(n, np.nan)
    hi = np.nan
    lo = np.nan
    cur_day = -1
    state = 0  # 0 waiting, 1 long, -1 short, 2 done for the day
    for i in range(n):
        if day[i] != cur_day:
            if state == 1 or state == -1:
                target[i] = 0.0  # never carry an intraday position into a new day
            cur_day = day[i]
            hi = np.nan
            lo = np.nan
            state = 0
        t = tod[i]
        if o_h <= t < r_end:
            hi = mid_h[i] if np.isnan(hi) else max(hi, mid_h[i])
            lo = mid_l[i] if np.isnan(lo) else min(lo, mid_l[i])
            continue
        if state == 1 or state == -1:
            # a protective stop-out leaves us flat for the rest of the day
            if (state == 1 and bid_l[i] <= lo) or (state == -1 and ask_h[i] >= hi):
                state = 2
            elif t >= x_h:
                target[i] = 0.0
                state = 2
            continue
        if state == 0 and r_end <= t < x_h and not np.isnan(hi) and hi > lo:
            # did the order worked during this bar trigger?
            if i > 0 and kind[i - 1] == 1:
                if target[i - 1] > 0 and ask_h[i] >= hi:
                    state = 2 if bid_l[i] <= lo else 1
                    continue
                if target[i - 1] < 0 and bid_l[i] <= lo:
                    state = 2 if ask_h[i] >= hi else -1
                    continue
            # work a stop order on the side closer to the market, for the next bar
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


class TimeOfDay(Strategy):
    """Hold a fixed direction during a fixed UTC window every day (a seasonality probe)."""

    name = "time_of_day"
    defaults = {"start_hour": 0.0, "end_hour": 7.0, "direction": 1, "ann_vol": 0.10}
    grid = {"start_hour": [0.0, 7.0, 13.0, 20.0], "direction": [1, -1]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        tod = (bars.ts % NS_PER_DAY) / NS_PER_HOUR
        s, e = float(params["start_hour"]), float(params["end_hour"])
        inside = (tod >= s) & (tod < e) if s <= e else (tod >= s) | (tod < e)
        d = np.where(inside, float(params["direction"]), 0.0)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


class AtrTrend(Strategy):
    """Trend entry with an ATR protective stop (exercises the stop logic end to end)."""

    name = "atr_trend"
    defaults = {"fast": 20, "slow": 100, "atr": 20, "stop_atr": 3.0, "ann_vol": 0.10}
    grid = {"stop_atr": [2.0, 3.0, 4.0], "slow": [80, 160]}

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        c = bars.mid_c
        d = np.sign(ema(c, params["fast"]) - ema(c, params["slow"]))
        d[: int(params["slow"])] = 0.0
        units = vol_target_units(bars, ctx, params["ann_vol"])
        sig = positions_to_signals(hold_direction(d, units))
        a = atr(bars.mid_h, bars.mid_l, c, int(params["atr"]))
        stop = np.full(len(c), np.nan)
        entry = ~np.isnan(sig.target) & (sig.target != 0.0)
        stop[entry] = c[entry] - np.sign(sig.target[entry]) * params["stop_atr"] * a[entry]
        sig.stop = stop
        return sig


class BenchmarkLong(Strategy):
    """Always long at the volatility target, resized weekly. A benchmark, not a strategy: it
    is what "just holding the asset" earns, so that exposure is not mistaken for an edge."""

    name = "benchmark_long"
    defaults = {"ann_vol": 0.10, "rebalance_days": 7}
    tunable = []

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        units = vol_target_units(bars, ctx, params["ann_vol"])
        slot = bars.ts // (int(params["rebalance_days"]) * NS_PER_DAY)
        change = np.empty(len(bars), dtype=bool)
        change[0] = True
        change[1:] = slot[1:] != slot[:-1]
        idx = np.where(change, np.arange(len(bars)), 0)
        np.maximum.accumulate(idx, out=idx)
        return positions_to_signals(units[idx])


REGISTRY: dict[str, type[Strategy]] = {
    cls.name: cls
    for cls in (
        TrendEMA,
        DonchianBreakout,
        MeanReversionZ,
        OpeningRangeBreakout,
        TimeOfDay,
        AtrTrend,
        BenchmarkLong,
    )
}


def get(name: str) -> Strategy:
    try:
        return REGISTRY[name]()
    except KeyError:
        raise KeyError(f"Unknown strategy {name!r}. Known: {sorted(REGISTRY)}") from None
