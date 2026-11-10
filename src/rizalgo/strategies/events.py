"""Turn market-structure events into trades the same way every time.

A *setup* is a small function ``setup(bars, ctx, params) -> Setup`` that says, bar by bar, where
an idea fires (``long`` / ``short`` flags known at the bar's CLOSE) and optionally where its
stop and entry sit. :class:`EventStrategy` then applies one fixed exit/management template
(stop, take-profit in R, time stop, end-of-day flat, trade caps, cooldown, break-even) and
sizes each trade so that a stop-out loses ``risk_frac`` of capital.

Fill and timing rules the template depends on (see ``rizalgo.engine.kernel``):

* a decision at the CLOSE of bar i is executed in bar i+1 (market at the open);
* stop / limit entries live for ONE bar and are re-issued by the strategy while it still wants
  them (``entry_ttl`` bars); the strategy simulates the engine's pessimistic fill rules itself
  so it always knows whether its order filled, whether it was stopped, and when it is flat;
* protective stop and take-profit travel with the entry; a stop can hit in the entry bar, a
  take-profit only needs ``high > take`` (strict) and in the entry bar only for market entries.

Everything is causal: Signals at bar i depend on bars 0..i only.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
from numba import njit

from rizalgo.core.types import (
    ENTRY_LIMIT,
    ENTRY_MARKET,
    ENTRY_STOP,
    NS_PER_SEC,
    BarData,
    Signals,
)
from rizalgo.features.levels import (
    LI_BREAK_DOWN,
    LI_BREAK_UP,
    LI_SWEEP_HIGH,
    LI_SWEEP_LOW,
    level_interactions,
    opening_range,
    prev_day_levels,
    round_number_distances,
)
from rizalgo.features.rolling import atr, shift
from rizalgo.features.sessions import (
    ASIA,
    LONDON_TZ,
    NY,
    US_CASH,
    WINDOWS,
    Window,
    bar_ns_of,
    in_window,
    local_clock,
    trading_day,
)
from rizalgo.features.structure import (
    fair_value_gaps,
    liquidity_sweeps,
    market_structure,
    on_timeframe,
    order_blocks,
    trend_regime,
    vol_rank,
)
from rizalgo.strategies.base import Context, Strategy

__all__ = [
    "SETUPS",
    "EventStrategy",
    "Setup",
    "SimTrace",
    "filter_htf_bias",
    "filter_session",
    "filter_vol_regime",
    "htf_bias",
    "register_setup",
    "risk_units",
]

EV_ENTRY = 1  # a position was opened in this bar
EV_STOP = 2  # ... stopped out in this bar
EV_TAKE = 4  # ... took profit in this bar
EV_FLAT = 8  # ... flattened at this bar's open (time exit)


# --------------------------------------------------------------------------- sizing


def risk_units(capital, risk_frac, stop_distance, q2a):
    """Position size (units, always >= 0) so that a stop-out loses ``risk_frac`` of ``capital``.

    ``units = capital * risk_frac / (stop_distance * q2a)`` where ``stop_distance`` is the
    price distance from the entry to the stop and ``q2a`` converts quote-currency PnL to the
    account currency. Works on scalars or arrays; a non-positive distance gives 0 units.
    Spread, slippage and gaps through the stop make the realised loss differ from the target.
    """
    d = np.asarray(stop_distance, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        u = capital * risk_frac / (d * np.asarray(q2a, dtype=np.float64))
    u = np.where(np.isfinite(u) & (d > 0), u, 0.0)
    return float(u) if u.ndim == 0 else u


# --------------------------------------------------------------------------- setups


@dataclass
class Setup:
    """What a setup function returns (all arrays have one entry per bar).

    long/short     bool, the idea fires at the CLOSE of this bar (acted on in the next bar)
    stop_long/_short   protective stop price per bar, or None / NaN to use ``stop_atr * ATR``
    entry_long/_short  order price per bar for ``stop`` / ``limit`` entries (a buy order is
                   compared with the ASK, a sell order with the BID); ignored for ``market``
    entry_kind     "market" (default), "stop" or "limit" (or the ENTRY_* constants)
    """

    long: np.ndarray
    short: np.ndarray
    stop_long: np.ndarray | None = None
    stop_short: np.ndarray | None = None
    entry_long: np.ndarray | None = None
    entry_short: np.ndarray | None = None
    entry_kind: int | str = "market"


@dataclass(frozen=True)
class SetupSpec:
    name: str
    fn: Callable[[BarData, Context, dict], Setup]
    defaults: dict = field(default_factory=dict)
    doc: str = ""


SETUPS: dict[str, SetupSpec] = {}


def register_setup(name: str, defaults: dict | None = None):
    """Decorator registering ``fn(bars, ctx, params) -> Setup`` under ``name``.

    ``defaults`` are merged under the management defaults and under caller overrides, so a
    setup can also change management defaults (e.g. ``max_trades_per_day``).
    """

    def deco(fn):
        SETUPS[name] = SetupSpec(name, fn, dict(defaults or {}), (fn.__doc__ or "").strip())
        return fn

    return deco


_KINDS = {"market": ENTRY_MARKET, "stop": ENTRY_STOP, "limit": ENTRY_LIMIT}


def _kind_code(k: int | str) -> int:
    if isinstance(k, str):
        try:
            return _KINDS[k]
        except KeyError:
            raise ValueError(f"entry_kind must be one of {sorted(_KINDS)}") from None
    if int(k) not in (ENTRY_MARKET, ENTRY_STOP, ENTRY_LIMIT):
        raise ValueError(f"bad entry kind {k!r}")
    return int(k)


# --------------------------------------------------------------------------- filters


def filter_session(bars: BarData, window: Window | str | None = None) -> np.ndarray:
    """Mask of bars that OPEN inside a named window (``WINDOWS`` key or :class:`Window`);
    ``None`` = every bar."""
    if window is None:
        return np.ones(len(bars), dtype=bool)
    w = WINDOWS[window] if isinstance(window, str) else window
    return w.mask(bars.ts)


def filter_vol_regime(
    bars: BarData, atr_len: int = 14, window: int = 500, lo: float = 0.0, hi: float = 1.0
) -> np.ndarray:
    """Mask where the trailing percentile rank of ATR is in ``[lo, hi]`` (False in warm-up)."""
    a = atr(bars.mid_h, bars.mid_l, bars.mid_c, atr_len)
    r = vol_rank(a, window)
    with np.errstate(invalid="ignore"):
        return (r >= lo) & (r <= hi)


def htf_bias(
    bars: BarData,
    freq: str = "1h",
    ma_len: int = 20,
    slope_len: int = 5,
    thr: float = 0.1,
    atr_len: int = 14,
) -> np.ndarray:
    """Higher-timeframe trend regime aligned to ``bars`` (float: +1 up, -1 down, 0 flat, NaN
    before the first closed HTF bar). Uses only closed HTF bars (see ``on_timeframe``)."""

    def fn(b: BarData) -> np.ndarray:
        a = atr(b.mid_h, b.mid_l, b.mid_c, atr_len)
        return trend_regime(b.mid_c, a, ma_len, slope_len, thr)

    return on_timeframe(bars, freq, fn)


def filter_htf_bias(bias: np.ndarray, direction: int) -> np.ndarray:
    """Mask of bars whose higher-timeframe bias equals ``direction`` (+1 or -1)."""
    return np.asarray(bias) == direction


# --------------------------------------------------------------------------- reference setups


def _mid(bars: BarData):
    return bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c


def _atr(bars: BarData, p: dict) -> np.ndarray:
    return atr(bars.mid_h, bars.mid_l, bars.mid_c, int(p["atr_len"]))


@register_setup(
    "pdh_sweep_reversal",
    {
        "min_sweep_atr": 0.05,
        "stop_buffer_atr": 0.1,
        "session": None,
        "vol_lo": 0.0,
        "vol_hi": 1.0,
        "vol_window": 500,
        "max_trades_per_day": 2,
    },
)
def pdh_sweep_reversal(bars: BarData, ctx: Context, p: dict) -> Setup:
    """Prior-day high/low sweep reversal: trade through the previous trading day's high (low)
    and close back inside -> short (long) at the next open; stop beyond the sweep extreme."""
    _, h, l, c = _mid(bars)
    a = _atr(bars, p)
    pl = prev_day_levels(bars)
    sw = liquidity_sweeps(h, l, c, pl.prev_high, pl.prev_low, a)
    ok = filter_session(bars, p["session"]) & filter_vol_regime(
        bars, p["atr_len"], p["vol_window"], p["vol_lo"], p["vol_hi"]
    )
    with np.errstate(invalid="ignore"):
        short = sw.sweep_high & (sw.exc_high >= p["min_sweep_atr"]) & ok
        long = sw.sweep_low & (sw.exc_low >= p["min_sweep_atr"]) & ok
    buf = p["stop_buffer_atr"] * a
    return Setup(long, short, stop_long=l - buf, stop_short=h + buf)


@register_setup(
    "pdh_breakout",
    {"max_prior_touches": 2, "stop_beyond_atr": 1.0, "max_trades_per_day": 1},
)
def pdh_breakout(bars: BarData, ctx: Context, p: dict) -> Setup:
    """Prior-day high/low breakout continuation: first close beyond the level (coming from the
    other side, after at most ``max_prior_touches`` earlier touches that day) -> trade with
    the break; stop ``stop_beyond_atr`` ATR back inside the level."""
    _, h, l, c = _mid(bars)
    a = _atr(bars, p)
    pl = prev_day_levels(bars)
    day = trading_day(bars.ts)
    up = level_interactions(h, l, c, pl.prev_high, day)
    dn = level_interactions(h, l, c, pl.prev_low, day)
    long = (up.code == LI_BREAK_UP) & (up.prior_touches <= p["max_prior_touches"])
    short = (dn.code == LI_BREAK_DOWN) & (dn.prior_touches <= p["max_prior_touches"])
    k = p["stop_beyond_atr"] * a
    return Setup(long, short, stop_long=pl.prev_high - k, stop_short=pl.prev_low + k)


@register_setup(
    "asia_london_breakout",
    {
        "london_start": 8.0,
        "london_end": 11.0,
        "max_age_hours": 6.0,
        "min_range_atr": 0.5,
        "max_range_atr": 12.0,
        "max_trades_per_day": 1,
    },
)
def asia_london_breakout(bars: BarData, ctx: Context, p: dict) -> Setup:
    """Asian-range breakout at the London open: after the Tokyo session (09:00-15:00 Tokyo)
    completes, a close beyond its high (low) during the first London hours -> long (short),
    stop at the opposite side of the range."""
    _, h, l, c = _mid(bars)
    a = _atr(bars, p)
    st = ASIA.stats(bars)
    bar_hours = bar_ns_of(bars) / (3600.0 * NS_PER_SEC)
    fresh = (st.bars_since >= 0) & (st.bars_since * bar_hours <= p["max_age_hours"])
    lon = in_window(bars.ts, LONDON_TZ, p["london_start"], p["london_end"])
    rng = st.prev_high - st.prev_low
    with np.errstate(invalid="ignore"):
        ok = fresh & lon & (rng >= p["min_range_atr"] * a) & (rng <= p["max_range_atr"] * a)
        long = ok & (c > st.prev_high)
        short = ok & (c < st.prev_low)
    return Setup(long, short, stop_long=st.prev_low, stop_short=st.prev_high)


@register_setup(
    "fvg_retest_htf",
    {
        "htf": "1h",
        "ma_len": 20,
        "slope_len": 5,
        "bias_thr": 0.1,
        "min_gap_atr": 0.3,
        "max_gap_age": 60,
        "max_dist_atr": 3.0,
        "stop_buffer_atr": 0.1,
        "max_age": 500,
        "max_active": 16,
        "session": None,
        "max_trades_per_day": 3,
    },
)
def fvg_retest_htf(bars: BarData, ctx: Context, p: dict) -> Setup:
    """Fair-value-gap retest in the direction of a higher-timeframe trend: with a rising (falling)
    HTF regime, rest a LIMIT buy at the top of the nearest bullish gap below price (sell at the
    bottom of the nearest bearish gap above), stop just beyond the gap."""
    _, h, l, c = _mid(bars)
    a = _atr(bars, p)
    bias = htf_bias(bars, p["htf"], p["ma_len"], p["slope_len"], p["bias_thr"], p["atr_len"])
    fv = fair_value_gaps(h, l, c, 0.0, p["max_age"], a, p["min_gap_atr"], p["max_active"])
    ok = filter_session(bars, p["session"])
    with np.errstate(invalid="ignore"):
        long = (
            ok & filter_htf_bias(bias, 1) & (fv.bull_age >= 0) & (fv.bull_age <= p["max_gap_age"])
            & ((c - fv.bull_top) <= p["max_dist_atr"] * a)
        )  # fmt: skip
        short = (
            ok & filter_htf_bias(bias, -1) & (fv.bear_age >= 0) & (fv.bear_age <= p["max_gap_age"])
            & ((fv.bear_bottom - c) <= p["max_dist_atr"] * a)
        )  # fmt: skip
    buf = p["stop_buffer_atr"] * a
    return Setup(
        long, short,
        stop_long=fv.bull_bottom - buf, stop_short=fv.bear_top + buf,
        entry_long=fv.bull_top, entry_short=fv.bear_bottom, entry_kind="limit",
    )  # fmt: skip


@register_setup(
    "bos_ob_retest",
    {
        "left": 3,
        "right": 3,
        "disp_k": 1.2,
        "close_frac": 0.3,
        "ob_lookback": 10,
        "disp_lookback": 3,
        "max_age": 300,
        "max_dist_atr": 4.0,
        "stop_buffer_atr": 0.1,
        "max_trades_per_day": 2,
    },
)
def bos_ob_retest(bars: BarData, ctx: Context, p: dict) -> Setup:
    """Break of structure with order-block retest: after a displacement-driven break of structure
    in the trend direction, rest a LIMIT order at the order block's near edge (top of a bullish
    block / bottom of a bearish block); stop beyond the block."""
    o, h, l, c = _mid(bars)
    a = _atr(bars, p)
    ms = market_structure(h, l, c, int(p["left"]), int(p["right"]))
    ob = order_blocks(
        o, h, l, c, a, k=p["disp_k"], close_frac=p["close_frac"],
        ob_lookback=int(p["ob_lookback"]), disp_lookback=int(p["disp_lookback"]),
        max_age=int(p["max_age"]), ms=ms,
    )  # fmt: skip
    with np.errstate(invalid="ignore"):
        long = (ms.trend > 0) & (ob.bull_age >= 0) & ((c - ob.bull_top) <= p["max_dist_atr"] * a)
        short = (
            (ms.trend < 0) & (ob.bear_age >= 0) & ((ob.bear_bottom - c) <= p["max_dist_atr"] * a)
        )
    buf = p["stop_buffer_atr"] * a
    return Setup(
        long, short,
        stop_long=ob.bull_bottom - buf, stop_short=ob.bear_top + buf,
        entry_long=ob.bull_top, entry_short=ob.bear_bottom, entry_kind="limit",
    )  # fmt: skip


@register_setup(
    "orb_vol",
    {
        "tz": NY,
        "start_hour": US_CASH.start_hour,
        "minutes": 30,
        "trade_end_hour": 15.5,
        "min_range_atr": 0.5,
        "max_range_atr": 10.0,
        "vol_lo": 0.3,
        "vol_hi": 1.0,
        "vol_window": 500,
        "max_trades_per_day": 1,
    },
)
def orb_vol(bars: BarData, ctx: Context, p: dict) -> Setup:
    """Opening-range breakout with a volatility filter: once the first ``minutes`` of the session
    are done, work a buy STOP at the range high or a sell STOP at the range low (whichever is
    nearer the market), stop at the other side, only if the range is a sensible size and ATR
    rank is inside ``[vol_lo, vol_hi]``."""
    _, h, l, c = _mid(bars)
    a = _atr(bars, p)
    orr = opening_range(bars, p["tz"], p["start_hour"], int(p["minutes"]))
    end = p["start_hour"] + p["minutes"] / 60.0
    win = in_window(bars.ts, p["tz"], end, p["trade_end_hour"])
    rng = orr.or_high - orr.or_low
    with np.errstate(invalid="ignore"):
        ok = (
            orr.today & win & (rng >= p["min_range_atr"] * a) & (rng <= p["max_range_atr"] * a)
            & filter_vol_regime(bars, p["atr_len"], p["vol_window"], p["vol_lo"], p["vol_hi"])
        )  # fmt: skip
        d_up = orr.or_high - c
        d_dn = c - orr.or_low
        long = ok & (c < orr.or_high) & (d_up <= d_dn)
        short = ok & (c > orr.or_low) & (d_dn < d_up)
    return Setup(
        long, short, stop_long=orr.or_low, stop_short=orr.or_high,
        entry_long=orr.or_high, entry_short=orr.or_low, entry_kind="stop",
    )  # fmt: skip


@register_setup(
    "round_number_rejection",
    {"step": 10.0, "min_exc_atr": 0.05, "stop_buffer_atr": 0.1, "max_trades_per_day": 2},
)
def round_number_rejection(bars: BarData, ctx: Context, p: dict) -> Setup:
    """Round-number rejection: the bar trades through the nearest round number above (below) the
    PREVIOUS close and closes back on the near side -> short (long); stop beyond the bar."""
    _, h, l, c = _mid(bars)
    a = _atr(bars, p)
    rn = round_number_distances(shift(c, 1), p["step"])
    up = level_interactions(h, l, c, rn.level_above)
    dn = level_interactions(h, l, c, rn.level_below)
    with np.errstate(invalid="ignore"):
        short = (up.code == LI_SWEEP_HIGH) & ((h - rn.level_above) >= p["min_exc_atr"] * a)
        long = (dn.code == LI_SWEEP_LOW) & ((rn.level_below - l) >= p["min_exc_atr"] * a)
    buf = p["stop_buffer_atr"] * a
    return Setup(long, short, stop_long=l - buf, stop_short=h + buf)


# --------------------------------------------------------------------------- state machine


@njit(cache=True)
def _event_kernel(
    bid_o, bid_h, bid_l, bid_c, ask_o, ask_h, ask_l, ask_c,
    long_sig, short_sig, stop_long, stop_short, entry_long, entry_short, kind,
    atr_arr, q2a, day_open, day_next, lh_close, lday_close, flat_s,
    capital, risk_frac, stop_atr, target_r, max_hold, max_trades, cooldown, be_r, ttl, max_lev,
):  # fmt: skip
    n = bid_o.shape[0]
    target = np.full(n, np.nan)
    stop = np.full(n, np.nan)
    take = np.full(n, np.nan)
    ekind = np.zeros(n, np.int8)
    epx = np.full(n, np.nan)
    sim_pos = np.zeros(n)
    sim_ev = np.zeros(n, np.int8)
    sim_px = np.full(n, np.nan)

    pos = 0
    qty = 0.0
    cur_stop = np.nan
    cur_take = np.nan
    entry_px = np.nan
    entry_bar = -1
    risk_d = np.nan
    be_done = False
    entry_lday = 0
    # orders emitted at the previous bar's close: 0 none, 1 market entry, 2 stop entry,
    # 3 limit entry, 4 flatten, 5 stop modification
    ob = 0
    ob_side = 0
    ob_px = np.nan
    ob_stop = np.nan
    ob_take = np.nan
    ob_qty = 0.0
    ob_d = np.nan
    # working pending order, re-issued each bar until filled / expired
    w_on = False
    w_side = 0
    w_px = np.nan
    w_stop = np.nan
    w_take = np.nan
    w_qty = 0.0
    w_d = np.nan
    w_left = 0
    cnt = 0
    cnt_day = -(1 << 62)
    last_exit = -(1 << 40)

    for j in range(n):
        ev = 0
        # ------------------------------------------------------------------ resolve bar j
        if ob != 0:
            if ob == 1:  # market entry at the open
                pos = ob_side
                qty = ob_qty
                entry_px = ask_o[j] if pos > 0 else bid_o[j]
                entry_bar = j
                entry_lday = lday_close[j]
                cur_stop = ob_stop
                cur_take = ob_take
                risk_d = ob_d
                be_done = False
                if day_open[j] != cnt_day:
                    cnt = 0
                    cnt_day = day_open[j]
                cnt += 1
                ev |= 1
                sim_px[j] = entry_px
            elif ob == 4:  # time exit at the open
                sim_px[j] = bid_o[j] if pos > 0 else ask_o[j]
                pos = 0
                qty = 0.0
                cur_stop = np.nan
                cur_take = np.nan
                last_exit = j
                ev |= 8
            elif ob == 5 and pos != 0:  # stop moved at the last close
                cur_stop = ob_stop

        if pos != 0 and (not np.isnan(cur_stop) or not np.isnan(cur_take)):
            hit_stop = False
            hit_take = False
            if pos > 0:
                if not np.isnan(cur_stop) and bid_l[j] <= cur_stop:
                    hit_stop = True
                if not np.isnan(cur_take) and bid_h[j] > cur_take:
                    hit_take = True
            else:
                if not np.isnan(cur_stop) and ask_h[j] >= cur_stop:
                    hit_stop = True
                if not np.isnan(cur_take) and ask_l[j] < cur_take:
                    hit_take = True
            if hit_stop or hit_take:
                if hit_stop:  # pessimistic: the stop wins when both are reachable
                    sim_px[j] = min(cur_stop, bid_o[j]) if pos > 0 else max(cur_stop, ask_o[j])
                    ev |= 2
                else:
                    sim_px[j] = cur_take
                    ev |= 4
                pos = 0
                qty = 0.0
                cur_stop = np.nan
                cur_take = np.nan
                last_exit = j

        if (ob == 2 or ob == 3) and pos == 0:
            trig = False
            px = 0.0
            if ob == 2:
                if ob_side > 0:
                    if ask_h[j] >= ob_px:
                        trig = True
                        px = max(ob_px, ask_o[j])
                else:
                    if bid_l[j] <= ob_px:
                        trig = True
                        px = min(ob_px, bid_o[j])
            else:
                if ob_side > 0:
                    if ask_l[j] < ob_px:
                        trig = True
                        px = min(ob_px, ask_o[j])
                else:
                    if bid_h[j] > ob_px:
                        trig = True
                        px = max(ob_px, bid_o[j])
            if trig:
                pos = ob_side
                qty = ob_qty
                entry_px = px
                entry_bar = j
                entry_lday = lday_close[j]
                cur_stop = ob_stop
                cur_take = ob_take
                risk_d = ob_d
                be_done = False
                w_on = False
                if day_open[j] != cnt_day:
                    cnt = 0
                    cnt_day = day_open[j]
                cnt += 1
                ev |= 1
                sim_px[j] = px
                if not np.isnan(cur_stop):
                    if (pos > 0 and bid_l[j] <= cur_stop) or (pos < 0 and ask_h[j] >= cur_stop):
                        sim_px[j] = cur_stop  # same-bar stop-out; targets are not credited
                        ev |= 2
                        pos = 0
                        qty = 0.0
                        cur_stop = np.nan
                        cur_take = np.nan
                        last_exit = j
        sim_pos[j] = pos * qty
        sim_ev[j] = ev

        # ------------------------------------------------------------------ decide at close j
        ob = 0
        if pos != 0:
            w_on = False
            held = j - entry_bar + 1
            time_exit = flat_s >= 0 and (lh_close[j] >= flat_s or lday_close[j] != entry_lday)
            if (max_hold > 0 and held >= max_hold) or time_exit:
                target[j] = 0.0
                ob = 4
            elif be_r > 0.0 and (not be_done) and j > entry_bar:
                if pos > 0:
                    if bid_h[j] >= entry_px + be_r * risk_d and (
                        np.isnan(cur_stop) or entry_px > cur_stop
                    ):
                        stop[j] = entry_px
                        ob = 5
                        ob_stop = entry_px
                        be_done = True
                else:
                    if ask_l[j] <= entry_px - be_r * risk_d and (
                        np.isnan(cur_stop) or entry_px < cur_stop
                    ):
                        stop[j] = entry_px
                        ob = 5
                        ob_stop = entry_px
                        be_done = True
        else:
            allowed = True
            if cooldown > 0 and j - last_exit < cooldown:
                allowed = False
            if flat_s >= 0 and lh_close[j] >= flat_s:
                allowed = False
            if max_trades > 0:
                c_now = cnt if day_next[j] == cnt_day else 0
                if c_now >= max_trades:
                    allowed = False
            sig = 0
            if long_sig[j] and not short_sig[j]:
                sig = 1
            elif short_sig[j] and not long_sig[j]:
                sig = -1
            made = False
            if sig != 0 and allowed:
                if kind == 0:
                    ref = ask_c[j] if sig > 0 else bid_c[j]
                else:
                    ref = entry_long[j] if sig > 0 else entry_short[j]
                valid = not np.isnan(ref)
                sp = np.nan
                if valid:
                    sp = stop_long[j] if sig > 0 else stop_short[j]
                    if np.isnan(sp):
                        a = atr_arr[j]
                        if np.isnan(a) or a <= 0.0:
                            valid = False
                        else:
                            sp = ref - sig * stop_atr * a
                d = 0.0
                if valid:
                    d = (ref - sp) * sig
                    valid = d > 1e-12
                q = 0.0
                if valid:
                    q = capital * risk_frac / (d * q2a[j])
                    if max_lev > 0.0:
                        q = min(q, capital * max_lev / (ref * q2a[j]))
                    valid = q > 0.0 and q < 1e300
                if valid:
                    tp = np.nan
                    if target_r > 0.0:
                        tp = ref + sig * target_r * d
                    target[j] = sig * q
                    stop[j] = sp
                    take[j] = tp
                    ekind[j] = kind
                    if kind > 0:
                        epx[j] = ref
                    ob = kind + 1
                    ob_side = sig
                    ob_px = ref
                    ob_stop = sp
                    ob_take = tp
                    ob_qty = q
                    ob_d = d
                    made = True
                    if kind > 0:
                        w_on = True
                        w_side = sig
                        w_px = ref
                        w_stop = sp
                        w_take = tp
                        w_qty = q
                        w_d = d
                        w_left = ttl - 1
                    else:
                        w_on = False
            if not made and w_on:
                if allowed and w_left > 0:
                    w_left -= 1
                    target[j] = w_side * w_qty
                    stop[j] = w_stop
                    take[j] = w_take
                    ekind[j] = kind
                    epx[j] = w_px
                    ob = kind + 1
                    ob_side = w_side
                    ob_px = w_px
                    ob_stop = w_stop
                    ob_take = w_take
                    ob_qty = w_qty
                    ob_d = w_d
                else:
                    w_on = False
    return target, stop, take, ekind, epx, sim_pos, sim_ev, sim_px


@dataclass
class SimTrace:
    """The strategy's own record of what the engine will do (pessimistic fill rules).

    pos   signed units held at the CLOSE of each bar
    ev    bit flags per bar: 1 entry filled, 2 stopped out, 4 take-profit, 8 flattened at open
    px    entry price (entry bars) or exit price (exit bars), without slippage
    """

    pos: np.ndarray
    ev: np.ndarray
    px: np.ndarray


# --------------------------------------------------------------------------- strategy

MGMT_DEFAULTS: dict = {
    "setup": "pdh_sweep_reversal",
    "atr_len": 14,
    "stop_atr": 1.5,
    "target_r": 0.0,
    "max_hold_bars": 0,
    "flat_hour": None,
    "flat_tz": NY,
    "max_trades_per_day": 0,
    "risk_frac": 0.005,
    "cooldown_bars": 0,
    "breakeven_at_r": 0.0,
    "entry_ttl": 1,
    "max_leverage": 20.0,
}


class EventStrategy(Strategy):
    """Generic event-driven strategy: registered setup + one fixed management template.

    Parameters (``defaults`` = management defaults + the chosen setup's own defaults):

    setup                 registered setup name (``SETUPS``)
    stop_atr              stop distance in ATRs when the setup gives no stop
    target_r              take-profit at this multiple of the initial risk (0 = none)
    max_hold_bars         flatten after this many bars in the trade (0 = no limit)
    flat_hour, flat_tz    flatten at this local clock hour (``None`` = never). From that hour
                          until local midnight no new entries are taken
    max_trades_per_day    entries per trading day (17:00 New York roll; 0 = unlimited)
    risk_frac             fraction of ``ctx.capital`` lost if the stop is hit
    cooldown_bars         after an exit in bar x, only decisions at bars >= x + cooldown_bars
    breakeven_at_r        move the stop to the entry price once price is this many R in
                          profit, judged on bars after the entry bar (0 = off)
    entry_ttl             bars a stop/limit order stays working (it is re-issued each bar)
    max_leverage          cap on notional / capital (0 = no cap)
    atr_len               ATR length used for the default stop

    The sizing capital is the fixed ``ctx.capital`` (no compounding). Entry and exit tracking
    assume ``ExecConfig(pessimistic=True)``, ``delay_bars=0`` and ``skip_prob=0``.
    """

    name = "event"
    defaults = dict(MGMT_DEFAULTS)
    tunable = ["stop_atr", "target_r"]

    def __init__(self, setup: str | None = None, **overrides):
        d = dict(MGMT_DEFAULTS)
        if setup is not None:
            overrides["setup"] = setup
        name = overrides.get("setup", d["setup"])
        d.update(self._setup_defaults(name))
        d.update(overrides)
        self.defaults = d

    @staticmethod
    def _setup_defaults(name: str) -> dict:
        try:
            return SETUPS[name].defaults
        except KeyError:
            raise KeyError(f"unknown setup {name!r}; registered: {sorted(SETUPS)}") from None

    def params(self, overrides: dict | None = None) -> dict:
        ov = dict(overrides or {})
        name = ov.get("setup", self.defaults["setup"])
        if name == self.defaults["setup"]:
            p = dict(self.defaults)
        else:  # switching setup: management defaults + the new setup's defaults
            p = {**MGMT_DEFAULTS, **self._setup_defaults(name)}
        p.update(ov)
        return p

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        return self.simulate(bars, params, ctx)[0]

    def simulate(self, bars: BarData, params: dict, ctx: Context) -> tuple[Signals, SimTrace]:
        """Signals for the engine plus the strategy's own simulated trace of the trades."""
        name = params.get("setup", self.defaults["setup"])
        p = {**MGMT_DEFAULTS, **self._setup_defaults(name), **params, "setup": name}
        n = len(bars)
        if n == 0:
            return Signals(np.empty(0)), SimTrace(np.empty(0), np.empty(0, np.int8), np.empty(0))
        spec = SETUPS[name]
        su = spec.fn(bars, ctx, p)
        kind = _kind_code(su.entry_kind)
        nan = np.full(n, np.nan)

        def arr(x, name):
            if x is None:
                return nan
            a = np.ascontiguousarray(x, dtype=np.float64)
            if len(a) != n:
                raise ValueError(f"setup array {name} has length {len(a)}, expected {n}")
            return a

        for nm in ("long", "short"):
            if len(getattr(su, nm)) != n:
                raise ValueError(f"setup array {nm} has wrong length")
        if kind != ENTRY_MARKET and su.entry_long is None and su.entry_short is None:
            raise ValueError("stop/limit entries need entry_long and/or entry_short arrays")

        bar_ns = bar_ns_of(bars)
        ts = bars.ts
        flat_hour = p["flat_hour"]
        if flat_hour is None:
            flat_s = -1
            lh = np.zeros(n, dtype=np.int64)
            ld = np.zeros(n, dtype=np.int64)
        else:
            flat_s = int(round(float(flat_hour) * 3600))
            hour, _, ld = local_clock(ts + bar_ns, p["flat_tz"])
            lh = np.rint(hour * 3600.0).astype(np.int64)
        out = _event_kernel(
            bars.bid_o, bars.bid_h, bars.bid_l, bars.bid_c,
            bars.ask_o, bars.ask_h, bars.ask_l, bars.ask_c,
            np.ascontiguousarray(su.long, dtype=np.bool_),
            np.ascontiguousarray(su.short, dtype=np.bool_),
            arr(su.stop_long, "stop_long"), arr(su.stop_short, "stop_short"),
            arr(su.entry_long, "entry_long"), arr(su.entry_short, "entry_short"), kind,
            atr(bars.mid_h, bars.mid_l, bars.mid_c, int(p["atr_len"])),
            np.ascontiguousarray(ctx.q2a, dtype=np.float64),
            trading_day(ts), trading_day(ts + bar_ns), lh, ld, flat_s,
            float(ctx.capital), float(p["risk_frac"]), float(p["stop_atr"]),
            float(p["target_r"]), int(p["max_hold_bars"]), int(p["max_trades_per_day"]),
            int(p["cooldown_bars"]), float(p["breakeven_at_r"]), max(1, int(p["entry_ttl"])),
            float(p["max_leverage"]),
        )  # fmt: skip
        target, stop, take, ekind, epx, pos, ev, px = out
        return Signals(target, stop, take, ekind, epx), SimTrace(pos, ev, px)
