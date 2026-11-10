"""Price-action market structure, causal and fast (numba kernels, no Python loops over bars).

Contract shared by every function: the value at index i depends only on bars 0..i. A "known at"
note in each docstring says when a value first appears. Anything built on a pattern that needs
later bars to be recognised (a swing) is only exposed once those bars have CLOSED.

Zones and gaps use inclusive/exclusive edges as documented per function; prices are whatever
arrays the caller passes (usually mid prices from ``BarData.mid_*``).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

import numpy as np
from numba import njit

from rizalgo.core.types import FREQ_SECONDS, NS_PER_SEC
from rizalgo.data.store import resample
from rizalgo.features.rolling import atr, rolling_max, rolling_mean, rolling_min, shift

__all__ = [
    "EqualLevels",
    "FVGResult",
    "MarketStructure",
    "OrderBlocks",
    "Sweeps",
    "Swings",
    "atr",
    "displacement",
    "equal_levels",
    "fair_value_gaps",
    "htf_align",
    "htf_align_events",
    "htf_index",
    "liquidity_sweeps",
    "market_structure",
    "on_timeframe",
    "order_blocks",
    "range_compression",
    "swings",
    "true_range",
    "trend_regime",
    "vol_rank",
]


def _f(x) -> np.ndarray:
    return np.ascontiguousarray(x, dtype=np.float64)


# --------------------------------------------------------------------------- volatility


def true_range(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
    """True range; bar 0 uses its own high-low. Known at: the close of bar i."""
    h, l, c = _f(high), _f(low), _f(close)
    pc = shift(c, 1)
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    if len(tr):
        tr[0] = h[0] - l[0]
    return tr


@njit(cache=True)
def _rank_kernel(x, w):
    n = x.shape[0]
    out = np.full(n, np.nan)
    last_nan = -1
    for i in range(n):
        xi = x[i]
        if xi != xi:
            last_nan = i
            continue
        lo = i - w + 1
        if lo < 0 or last_nan >= lo:
            continue
        cnt = 0
        for k in range(lo, i + 1):
            if x[k] <= xi:
                cnt += 1
        out[i] = cnt / w
    return out


def vol_rank(vol: np.ndarray, window: int) -> np.ndarray:
    """Trailing percentile rank of ``vol`` (e.g. an ATR): share of the last ``window`` values,
    including the current one, that are <= the current value. In (0, 1]; NaN until a full
    NaN-free window exists. Known at: the close of bar i.
    """
    return _rank_kernel(_f(vol), int(window))


def range_compression(high: np.ndarray, low: np.ndarray, n: int, m: int) -> np.ndarray:
    """True when the current ``n``-bar high-low range is the narrowest of the last ``m`` such
    ranges (ties count). NaN-free windows only; False during warm-up. Known at: bar i's close.
    """
    h, l = _f(high), _f(low)
    rng = rolling_max(h, n) - rolling_min(l, n)
    filled = np.where(np.isnan(rng), np.inf, rng)
    lowest = rolling_min(filled, m)
    ok = ~np.isnan(rng) & ~np.isnan(lowest) & np.isfinite(lowest)
    out = np.zeros(len(h), dtype=bool)
    out[ok] = rng[ok] <= lowest[ok]
    # the m-window must contain only real ranges
    first_valid = n - 1 + m - 1
    out[:first_valid] = False
    return out


def trend_regime(
    close: np.ndarray, atr_arr: np.ndarray, ma_len: int = 50, slope_len: int = 10, thr: float = 0.25
) -> np.ndarray:
    """Trend regime from the slope of a simple moving average (int8: +1 up, -1 down, 0 flat).

    ``slope = (MA[i] - MA[i - slope_len]) / ATR[i]`` is the MA's change over ``slope_len`` bars
    in ATR units; the regime is +1 above ``thr``, -1 below ``-thr``, else 0 (also 0 during
    warm-up). Known at: the close of bar i.
    """
    ma = rolling_mean(_f(close), ma_len)
    with np.errstate(divide="ignore", invalid="ignore"):
        slope = (ma - shift(ma, slope_len)) / _f(atr_arr)
    out = np.zeros(len(ma), dtype=np.int8)
    out[slope > thr] = 1
    out[slope < -thr] = -1
    return out


# --------------------------------------------------------------------------- swings


class Swings(NamedTuple):
    """Confirmed fractal swings. A swing at bar j is exposed only from bar j + right.

    sh_price/sh_idx  price and bar index (j) of the last CONFIRMED swing high (NaN / -1 none)
    sl_price/sl_idx  same for swing lows
    sh_new/sl_new    True on the bar where a new swing high/low is confirmed (bar j + right)
    """

    sh_price: np.ndarray
    sh_idx: np.ndarray
    sl_price: np.ndarray
    sl_idx: np.ndarray
    sh_new: np.ndarray
    sl_new: np.ndarray


@njit(cache=True)
def _swing_kernel(high, low, left, right):
    n = high.shape[0]
    sh_p = np.full(n, np.nan)
    sh_i = np.full(n, -1, np.int64)
    sl_p = np.full(n, np.nan)
    sl_i = np.full(n, -1, np.int64)
    sh_new = np.zeros(n, np.bool_)
    sl_new = np.zeros(n, np.bool_)
    cp_h = np.nan
    ci_h = -1
    cp_l = np.nan
    ci_l = -1
    for i in range(n):
        j = i - right
        if j >= left:
            hj = high[j]
            ok = True
            for k in range(j - left, j):
                if high[k] >= hj:
                    ok = False
                    break
            if ok:
                for k in range(j + 1, i + 1):
                    if high[k] > hj:
                        ok = False
                        break
            if ok:
                cp_h = hj
                ci_h = j
                sh_new[i] = True
            lj = low[j]
            ok = True
            for k in range(j - left, j):
                if low[k] <= lj:
                    ok = False
                    break
            if ok:
                for k in range(j + 1, i + 1):
                    if low[k] < lj:
                        ok = False
                        break
            if ok:
                cp_l = lj
                ci_l = j
                sl_new[i] = True
        sh_p[i] = cp_h
        sh_i[i] = ci_h
        sl_p[i] = cp_l
        sl_i[i] = ci_l
    return sh_p, sh_i, sl_p, sl_i, sh_new, sl_new


def swings(high: np.ndarray, low: np.ndarray, left: int, right: int) -> Swings:
    """Fractal swing highs/lows, confirmed ``right`` bars after the swing bar.

    Definition (tie convention): bar j is a swing HIGH if ``high[j]`` is strictly greater than
    the ``left`` highs before it and greater than or equal to the ``right`` highs after it, so
    among equal highs the FIRST one is the swing. Swing LOWS mirror this. Needs ``j >= left``.

    Known at: bar ``j + right`` (the swing is never exposed earlier). On that bar ``sh_new`` is
    True and ``sh_idx`` equals ``i - right``.

    Example: ``sw = swings(h, l, 3, 3)``; ``sw.sh_price[i]`` is the last confirmed swing high.
    """
    if left < 1 or right < 1:
        raise ValueError("left and right must be >= 1")
    return Swings(*_swing_kernel(_f(high), _f(low), int(left), int(right)))


# --------------------------------------------------------------------------- structure


class MarketStructure(NamedTuple):
    """Break-of-structure state machine on confirmed swings.

    trend            int8: sign of the latest structure break (+1 up, -1 down, 0 undefined)
    bos/choch        int8 events: +1 / -1 = direction of the break, 0 = none. A BOS continues
                     the prevailing trend (or establishes the first one); a CHoCH is the first
                     break against it, and flips ``trend`` on the same bar.
    break_level      price of the swing that was broken (NaN none)
    break_swing_idx  bar index of that swing (-1 none)
    seq_trend        int8, swing-sequence view: +1 when the last two swing highs AND the last two
                     swing lows are rising, -1 when both are falling, else 0
    sw               the underlying :class:`Swings`
    """

    trend: np.ndarray
    bos: np.ndarray
    choch: np.ndarray
    break_level: np.ndarray
    break_swing_idx: np.ndarray
    seq_trend: np.ndarray
    sw: Swings


@njit(cache=True)
def _structure_kernel(close, sh_p, sh_i, sh_new, sl_p, sl_i, sl_new):
    n = close.shape[0]
    trend = np.zeros(n, np.int8)
    bos = np.zeros(n, np.int8)
    choch = np.zeros(n, np.int8)
    brk_px = np.full(n, np.nan)
    brk_i = np.full(n, -1, np.int64)
    seq = np.zeros(n, np.int8)
    cur = 0
    last_h = np.nan
    last_h_i = -1
    h_open = False  # an unbroken confirmed swing high exists
    last_l = np.nan
    last_l_i = -1
    l_open = False
    prev_h = np.nan
    prev_l = np.nan
    h_dir = 0
    l_dir = 0
    for i in range(n):
        c = close[i]
        up = h_open and c > last_h
        dn = l_open and c < last_l
        if up and dn:
            up = False
            dn = False
        if up:
            h_open = False
            brk_px[i] = last_h
            brk_i[i] = last_h_i
            if cur == -1:
                choch[i] = 1
            else:
                bos[i] = 1
            cur = 1
        elif dn:
            l_open = False
            brk_px[i] = last_l
            brk_i[i] = last_l_i
            if cur == 1:
                choch[i] = -1
            else:
                bos[i] = -1
            cur = -1
        if sh_new[i]:
            prev_h = last_h
            last_h = sh_p[i]
            last_h_i = sh_i[i]
            h_open = True
            if not np.isnan(prev_h):
                if last_h > prev_h:
                    h_dir = 1
                elif last_h < prev_h:
                    h_dir = -1
        if sl_new[i]:
            prev_l = last_l
            last_l = sl_p[i]
            last_l_i = sl_i[i]
            l_open = True
            if not np.isnan(prev_l):
                if last_l > prev_l:
                    l_dir = 1
                elif last_l < prev_l:
                    l_dir = -1
        trend[i] = cur
        if h_dir > 0 and l_dir > 0:
            seq[i] = 1
        elif h_dir < 0 and l_dir < 0:
            seq[i] = -1
    return trend, bos, choch, brk_px, brk_i, seq


def market_structure(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    left: int = 3,
    right: int = 3,
    sw: Swings | None = None,
) -> MarketStructure:
    """Trend, break-of-structure (BOS) and change-of-character (CHoCH) from confirmed swings.

    A bullish break is the first CLOSE above the last confirmed swing high (each swing can be
    broken once; a newly confirmed swing replaces it); bearish mirrors it on swing lows. With
    trend +1 an up-break is a BOS and a down-break a CHoCH (trend becomes -1 immediately);
    symmetrically for trend -1. With trend 0 the first break is a BOS and sets the trend.

    Known at: the close of the breaking bar (swings are already confirmed ones).
    """
    sw = swings(high, low, left, right) if sw is None else sw
    out = _structure_kernel(
        _f(close), sw.sh_price, sw.sh_idx, sw.sh_new, sw.sl_price, sw.sl_idx, sw.sl_new
    )
    return MarketStructure(*out, sw)


def displacement(
    open_: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    atr_arr: np.ndarray,
    k: float = 1.5,
    close_frac: float = 0.25,
) -> np.ndarray:
    """Displacement bars (int8: +1 bullish, -1 bearish, 0 none).

    A bar qualifies when its range is at least ``k`` times the ATR of the PREVIOUS bar (so a
    bar cannot inflate its own yardstick), its body points the same way and its close is within
    ``close_frac`` of the range from the extreme (bullish: close near the high). Known at: the
    close of bar i.
    """
    o, h, l, c = _f(open_), _f(high), _f(low), _f(close)
    rng = h - l
    ref = shift(_f(atr_arr), 1)
    with np.errstate(invalid="ignore"):
        wide = rng >= k * ref
        bull = wide & (c > o) & ((h - c) <= close_frac * rng)
        bear = wide & (c < o) & ((c - l) <= close_frac * rng)
    out = np.zeros(len(c), dtype=np.int8)
    out[bull] = 1
    out[bear] = -1
    return out


# --------------------------------------------------------------------------- fair value gaps


class FVGResult(NamedTuple):
    """Fair-value-gap tracking. A bullish gap is the zone [high[i-2], low[i]] (support); a
    bearish gap is [high[i], low[i-2]] (resistance); both are known at the close of bar i.

    new_bull/new_bear        a gap was created on this bar
    bull_top/bull_bottom     nearest unfilled bullish gap BELOW price (zone top <= close); NaN none
    bull_age                 bars since its creation (-1 none); bull_size_atr its size / ATR
    bear_top/bear_bottom     nearest unfilled bearish gap ABOVE price (zone bottom >= close)
    bear_age, bear_size_atr  likewise
    in_bull/in_bear          close is inside an unfilled gap (bull: bottom <= close < top;
                             bear: bottom < close <= top)
    mit_bull/mit_bear        first return into a gap this bar (bull: low <= top; bear:
                             high >= bottom); mit_*_top/bottom give the zone (the one closest
                             to price when several)
    fill_bull/fill_bear      a gap was fully filled this bar (bull: low <= bottom; bear:
                             high >= top) and is dropped
    n_bull/n_bear            unfilled gaps currently tracked
    """

    new_bull: np.ndarray
    new_bear: np.ndarray
    bull_top: np.ndarray
    bull_bottom: np.ndarray
    bull_age: np.ndarray
    bull_size_atr: np.ndarray
    bear_top: np.ndarray
    bear_bottom: np.ndarray
    bear_age: np.ndarray
    bear_size_atr: np.ndarray
    in_bull: np.ndarray
    in_bear: np.ndarray
    mit_bull: np.ndarray
    mit_bear: np.ndarray
    mit_bull_top: np.ndarray
    mit_bull_bottom: np.ndarray
    mit_bear_top: np.ndarray
    mit_bear_bottom: np.ndarray
    fill_bull: np.ndarray
    fill_bear: np.ndarray
    n_bull: np.ndarray
    n_bear: np.ndarray


@njit(cache=True)
def _fvg_kernel(high, low, close, atr_arr, min_size, min_atr, max_age, max_active):
    n = high.shape[0]
    new_bull = np.zeros(n, np.bool_)
    new_bear = np.zeros(n, np.bool_)
    bull_top = np.full(n, np.nan)
    bull_bot = np.full(n, np.nan)
    bull_age = np.full(n, -1, np.int64)
    bull_sz = np.full(n, np.nan)
    bear_top = np.full(n, np.nan)
    bear_bot = np.full(n, np.nan)
    bear_age = np.full(n, -1, np.int64)
    bear_sz = np.full(n, np.nan)
    in_bull = np.zeros(n, np.bool_)
    in_bear = np.zeros(n, np.bool_)
    mit_bull = np.zeros(n, np.bool_)
    mit_bear = np.zeros(n, np.bool_)
    mbt = np.full(n, np.nan)
    mbb = np.full(n, np.nan)
    mst = np.full(n, np.nan)
    msb = np.full(n, np.nan)
    fill_bull = np.zeros(n, np.bool_)
    fill_bear = np.zeros(n, np.bool_)
    n_bull = np.zeros(n, np.int32)
    n_bear = np.zeros(n, np.int32)

    g_dir = np.zeros(max_active, np.int8)
    g_top = np.zeros(max_active)
    g_bot = np.zeros(max_active)
    g_i = np.zeros(max_active, np.int64)
    g_sz = np.zeros(max_active)
    g_mit = np.zeros(max_active, np.bool_)
    m = 0
    for i in range(n):
        k = 0
        for g in range(m):
            keep = True
            if i - g_i[g] > max_age:
                keep = False
            elif g_dir[g] > 0:
                if (not g_mit[g]) and low[i] <= g_top[g]:
                    g_mit[g] = True
                    mit_bull[i] = True
                    if np.isnan(mbt[i]) or g_top[g] > mbt[i]:
                        mbt[i] = g_top[g]
                        mbb[i] = g_bot[g]
                if low[i] <= g_bot[g]:
                    fill_bull[i] = True
                    keep = False
            else:
                if (not g_mit[g]) and high[i] >= g_bot[g]:
                    g_mit[g] = True
                    mit_bear[i] = True
                    if np.isnan(msb[i]) or g_bot[g] < msb[i]:
                        mst[i] = g_top[g]
                        msb[i] = g_bot[g]
                if high[i] >= g_top[g]:
                    fill_bear[i] = True
                    keep = False
            if keep:
                if k != g:
                    g_dir[k] = g_dir[g]
                    g_top[k] = g_top[g]
                    g_bot[k] = g_bot[g]
                    g_i[k] = g_i[g]
                    g_sz[k] = g_sz[g]
                    g_mit[k] = g_mit[g]
                k += 1
        m = k

        if i >= 2:
            d = 0
            top = 0.0
            bot = 0.0
            if low[i] > high[i - 2]:
                d = 1
                bot = high[i - 2]
                top = low[i]
            elif high[i] < low[i - 2]:
                d = -1
                bot = high[i]
                top = low[i - 2]
            if d != 0:
                size = top - bot
                ok = size >= min_size
                a = atr_arr[i]
                if min_atr > 0.0 and (np.isnan(a) or size < min_atr * a):
                    ok = False
                if ok:
                    if m == max_active:  # bounded stack: drop the oldest
                        for g in range(1, m):
                            g_dir[g - 1] = g_dir[g]
                            g_top[g - 1] = g_top[g]
                            g_bot[g - 1] = g_bot[g]
                            g_i[g - 1] = g_i[g]
                            g_sz[g - 1] = g_sz[g]
                            g_mit[g - 1] = g_mit[g]
                        m -= 1
                    g_dir[m] = d
                    g_top[m] = top
                    g_bot[m] = bot
                    g_i[m] = i
                    g_sz[m] = size / a if (not np.isnan(a) and a > 0.0) else np.nan
                    g_mit[m] = False
                    m += 1
                    if d > 0:
                        new_bull[i] = True
                    else:
                        new_bear[i] = True

        c = close[i]
        bb = -1
        sb = -1
        for g in range(m):
            if g_dir[g] > 0:
                n_bull[i] += 1
                if g_top[g] <= c:
                    if bb < 0 or g_top[g] > g_top[bb]:
                        bb = g
                elif g_bot[g] <= c:
                    in_bull[i] = True
            else:
                n_bear[i] += 1
                if g_bot[g] >= c:
                    if sb < 0 or g_bot[g] < g_bot[sb]:
                        sb = g
                elif g_top[g] >= c:
                    in_bear[i] = True
        if bb >= 0:
            bull_top[i] = g_top[bb]
            bull_bot[i] = g_bot[bb]
            bull_age[i] = i - g_i[bb]
            bull_sz[i] = g_sz[bb]
        if sb >= 0:
            bear_top[i] = g_top[sb]
            bear_bot[i] = g_bot[sb]
            bear_age[i] = i - g_i[sb]
            bear_sz[i] = g_sz[sb]
    return (
        new_bull, new_bear, bull_top, bull_bot, bull_age, bull_sz,
        bear_top, bear_bot, bear_age, bear_sz, in_bull, in_bear,
        mit_bull, mit_bear, mbt, mbb, mst, msb, fill_bull, fill_bear, n_bull, n_bear,
    )  # fmt: skip


def fair_value_gaps(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    min_size: float = 0.0,
    max_age: int = 500,
    atr_arr: np.ndarray | None = None,
    min_atr: float = 0.0,
    max_active: int = 16,
) -> FVGResult:
    """Three-candle fair value gaps with a bounded stack of unfilled gaps.

    Bullish when ``low[i] > high[i-2]`` (zone [high[i-2], low[i]]); bearish when
    ``high[i] < low[i-2]`` (zone [high[i], low[i-2]]); kept only if the size is at least
    ``min_size`` (price units) and, when ``min_atr > 0``, at least ``min_atr * atr_arr[i]``.
    Gaps live until fully filled, until ``max_age`` bars have passed, or until pushed out by
    newer gaps (at most ``max_active`` tracked, oldest dropped first). A gap is only evaluated
    against bars AFTER its creation bar.

    Known at: the close of bar i for creation; mitigation and fill events at the bar that trades
    into / through the zone. ``atr_arr`` only feeds ``*_size_atr`` and ``min_atr``.
    """
    n = len(high)
    a = np.full(n, np.nan) if atr_arr is None else _f(atr_arr)
    return FVGResult(
        *_fvg_kernel(
            _f(high),
            _f(low),
            _f(close),
            a,
            float(min_size),
            float(min_atr),
            int(max_age),
            int(max_active),
        )  # fmt: skip
    )


# --------------------------------------------------------------------------- order blocks


class OrderBlocks(NamedTuple):
    """Order blocks: the last opposite-direction candle before a displacement move that broke
    structure. Known at the close of the breaking bar. Zones live until first retest,
    invalidation (close through the far edge) or ``max_age``.

    new_bull/new_bear        an order block was created on this bar
    bull_top/bull_bottom     nearest un-retested bullish block BELOW price (top <= close)
    bull_age/bull_idx        bars since creation / bar index of the block candle
    bear_*                   nearest un-retested bearish block ABOVE price (bottom >= close)
    in_bull/in_bear          close is inside an active block (bull: bottom <= close < top)
    retest_bull/retest_bear  first return into a block this bar (bull: low <= top; bear:
                             high >= bottom); rt_* give the retested zone
    inval_bull/inval_bear    a block was invalidated this bar (bull: close < bottom)
    n_bull/n_bear            active blocks tracked
    """

    new_bull: np.ndarray
    new_bear: np.ndarray
    bull_top: np.ndarray
    bull_bottom: np.ndarray
    bull_age: np.ndarray
    bull_idx: np.ndarray
    bear_top: np.ndarray
    bear_bottom: np.ndarray
    bear_age: np.ndarray
    bear_idx: np.ndarray
    in_bull: np.ndarray
    in_bear: np.ndarray
    retest_bull: np.ndarray
    retest_bear: np.ndarray
    rt_bull_top: np.ndarray
    rt_bull_bottom: np.ndarray
    rt_bear_top: np.ndarray
    rt_bear_bottom: np.ndarray
    inval_bull: np.ndarray
    inval_bear: np.ndarray
    n_bull: np.ndarray
    n_bear: np.ndarray


@njit(cache=True)
def _ob_kernel(o, h, l, c, bos, choch, disp, ob_lookback, disp_lookback, max_age, max_active, body):
    n = c.shape[0]
    new_bull = np.zeros(n, np.bool_)
    new_bear = np.zeros(n, np.bool_)
    bull_top = np.full(n, np.nan)
    bull_bot = np.full(n, np.nan)
    bull_age = np.full(n, -1, np.int64)
    bull_idx = np.full(n, -1, np.int64)
    bear_top = np.full(n, np.nan)
    bear_bot = np.full(n, np.nan)
    bear_age = np.full(n, -1, np.int64)
    bear_idx = np.full(n, -1, np.int64)
    in_bull = np.zeros(n, np.bool_)
    in_bear = np.zeros(n, np.bool_)
    rt_bull = np.zeros(n, np.bool_)
    rt_bear = np.zeros(n, np.bool_)
    rbt = np.full(n, np.nan)
    rbb = np.full(n, np.nan)
    rst = np.full(n, np.nan)
    rsb = np.full(n, np.nan)
    inv_bull = np.zeros(n, np.bool_)
    inv_bear = np.zeros(n, np.bool_)
    n_bull = np.zeros(n, np.int32)
    n_bear = np.zeros(n, np.int32)

    s_dir = np.zeros(max_active, np.int8)
    s_top = np.zeros(max_active)
    s_bot = np.zeros(max_active)
    s_cand = np.zeros(max_active, np.int64)
    s_i = np.zeros(max_active, np.int64)
    m = 0
    last_cand_bull = -1
    last_cand_bear = -1
    for i in range(n):
        k = 0
        for g in range(m):
            keep = True
            if i - s_i[g] > max_age:
                keep = False
            elif s_dir[g] > 0:
                if l[i] <= s_top[g]:
                    rt_bull[i] = True
                    if np.isnan(rbt[i]) or s_top[g] > rbt[i]:
                        rbt[i] = s_top[g]
                        rbb[i] = s_bot[g]
                    keep = False
                if c[i] < s_bot[g]:
                    inv_bull[i] = True
                    keep = False
            else:
                if h[i] >= s_bot[g]:
                    rt_bear[i] = True
                    if np.isnan(rsb[i]) or s_bot[g] < rsb[i]:
                        rst[i] = s_top[g]
                        rsb[i] = s_bot[g]
                    keep = False
                if c[i] > s_top[g]:
                    inv_bear[i] = True
                    keep = False
            if keep:
                if k != g:
                    s_dir[k] = s_dir[g]
                    s_top[k] = s_top[g]
                    s_bot[k] = s_bot[g]
                    s_cand[k] = s_cand[g]
                    s_i[k] = s_i[g]
                k += 1
        m = k

        d = int(bos[i]) + int(choch[i])
        if d != 0:
            md = -1
            lo = max(i - disp_lookback, 0)
            for q in range(i, lo - 1, -1):
                if disp[q] == d:
                    md = q
                    break
            if md > 0:
                cand = -1
                lo2 = max(md - ob_lookback, 0)
                for q in range(md - 1, lo2 - 1, -1):
                    if (d > 0 and c[q] < o[q]) or (d < 0 and c[q] > o[q]):
                        cand = q
                        break
                dup = (d > 0 and cand == last_cand_bull) or (d < 0 and cand == last_cand_bear)
                if cand >= 0 and not dup:
                    if body:
                        top = max(o[cand], c[cand])
                        bot = min(o[cand], c[cand])
                    else:
                        top = h[cand]
                        bot = l[cand]
                    if m == max_active:
                        for g in range(1, m):
                            s_dir[g - 1] = s_dir[g]
                            s_top[g - 1] = s_top[g]
                            s_bot[g - 1] = s_bot[g]
                            s_cand[g - 1] = s_cand[g]
                            s_i[g - 1] = s_i[g]
                        m -= 1
                    s_dir[m] = d
                    s_top[m] = top
                    s_bot[m] = bot
                    s_cand[m] = cand
                    s_i[m] = i
                    m += 1
                    if d > 0:
                        new_bull[i] = True
                        last_cand_bull = cand
                    else:
                        new_bear[i] = True
                        last_cand_bear = cand

        cl = c[i]
        bb = -1
        sb = -1
        for g in range(m):
            if s_dir[g] > 0:
                n_bull[i] += 1
                if s_top[g] <= cl:
                    if bb < 0 or s_top[g] > s_top[bb]:
                        bb = g
                elif s_bot[g] <= cl:
                    in_bull[i] = True
            else:
                n_bear[i] += 1
                if s_bot[g] >= cl:
                    if sb < 0 or s_bot[g] < s_bot[sb]:
                        sb = g
                elif s_top[g] >= cl:
                    in_bear[i] = True
        if bb >= 0:
            bull_top[i] = s_top[bb]
            bull_bot[i] = s_bot[bb]
            bull_age[i] = i - s_i[bb]
            bull_idx[i] = s_cand[bb]
        if sb >= 0:
            bear_top[i] = s_top[sb]
            bear_bot[i] = s_bot[sb]
            bear_age[i] = i - s_i[sb]
            bear_idx[i] = s_cand[sb]
    return (
        new_bull, new_bear, bull_top, bull_bot, bull_age, bull_idx,
        bear_top, bear_bot, bear_age, bear_idx, in_bull, in_bear,
        rt_bull, rt_bear, rbt, rbb, rst, rsb, inv_bull, inv_bear, n_bull, n_bear,
    )  # fmt: skip


def order_blocks(
    open_: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    atr_arr: np.ndarray,
    left: int = 3,
    right: int = 3,
    k: float = 1.5,
    close_frac: float = 0.25,
    ob_lookback: int = 10,
    disp_lookback: int = 3,
    max_age: int = 500,
    max_active: int = 8,
    use_body: bool = False,
    ms: MarketStructure | None = None,
    disp: np.ndarray | None = None,
) -> OrderBlocks:
    """Order blocks behind displacement-driven breaks of structure (BOS or CHoCH).

    On a break of direction d at bar i, take the most recent displacement bar of direction d
    within ``disp_lookback`` bars (none: no block); the block is the last opposite-direction
    candle before it within ``ob_lookback`` bars (a bearish candle for a bullish break).
    Zone = that candle's high-low (or body when ``use_body``). A candle becomes a block once.

    Lifecycle: the block is dropped at its first retest (bull: ``low <= top``), when invalidated
    by a close beyond the far edge, or after ``max_age`` bars; ``max_active`` bounds the stack.
    ``ms`` / ``disp`` may be passed in to reuse earlier results. Known at: the close of the
    breaking bar for creation, the retesting bar for the retest event.
    """
    ms = market_structure(high, low, close, left, right) if ms is None else ms
    if disp is None:
        disp = displacement(open_, high, low, close, atr_arr, k, close_frac)
    return OrderBlocks(
        *_ob_kernel(
            _f(open_),
            _f(high),
            _f(low),
            _f(close),
            ms.bos,
            ms.choch,
            np.ascontiguousarray(disp, dtype=np.int8),
            int(ob_lookback),
            int(disp_lookback),
            int(max_age),
            int(max_active),
            bool(use_body),
        )  # fmt: skip
    )


# --------------------------------------------------------------------------- sweeps


class Sweeps(NamedTuple):
    """Liquidity sweeps against reference levels.

    sweep_high/sweep_low  traded through the reference high/low and closed back inside
    side                  int8 implied-trade direction: +1 a LOW was swept (bullish), -1 a HIGH
                          was swept (bearish), 0 none or both
    exc_high/exc_low      excursion beyond the level, in ATR units (price units without ATR);
                          NaN where there is no sweep of that kind
    excursion             excursion of the swept side (the larger when both)
    """

    sweep_high: np.ndarray
    sweep_low: np.ndarray
    side: np.ndarray
    exc_high: np.ndarray
    exc_low: np.ndarray
    excursion: np.ndarray


def liquidity_sweeps(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    ref_high: np.ndarray,
    ref_low: np.ndarray,
    atr_arr: np.ndarray | None = None,
) -> Sweeps:
    """Bars that take out a reference high/low and close back inside.

    ``sweep_high``: ``high > ref_high`` and ``close <= ref_high``; ``sweep_low``:
    ``low < ref_low`` and ``close >= ref_low``. ``ref_*`` must be causal levels known BEFORE the
    bar (prior day/week/session high, last swing, equal-high pool shifted by one bar...); NaN
    references never sweep. A close beyond the level is a break, not a sweep.
    Known at: the close of bar i.
    """
    h, l, c = _f(high), _f(low), _f(close)
    rh, rl = _f(ref_high), _f(ref_low)
    with np.errstate(invalid="ignore", divide="ignore"):
        sh = (h > rh) & (c <= rh)
        sl = (l < rl) & (c >= rl)
        den = np.ones(len(h)) if atr_arr is None else _f(atr_arr)
        eh = np.where(sh, (h - rh) / den, np.nan)
        el = np.where(sl, (rl - l) / den, np.nan)
    side = np.zeros(len(h), dtype=np.int8)
    side[sl & ~sh] = 1
    side[sh & ~sl] = -1
    exc = np.fmax(eh, el)
    return Sweeps(sh, sl, side, eh, el, exc)


# --------------------------------------------------------------------------- equal levels


class EqualLevels(NamedTuple):
    """Pools of near-equal confirmed swing highs/lows (resting liquidity).

    eqh_level/eqh_count/eqh_age   nearest pool of >= 2 equal highs at or above the close
                                  (level = highest member), its member count, and bars since its
                                  latest member was confirmed (-1 none)
    eqh_new                       a swing confirmed on this bar joined a pool (pool now >= 2)
    eqh_swept                     a pool of >= 2 was taken out this bar (high > level + tol)
    eqh_swept_level               the level of the highest pool swept this bar (NaN none)
    eql_*                         the same for lows (level = lowest member, nearest at or below)
    """

    eqh_level: np.ndarray
    eqh_count: np.ndarray
    eqh_age: np.ndarray
    eqh_new: np.ndarray
    eqh_swept: np.ndarray
    eqh_swept_level: np.ndarray
    eql_level: np.ndarray
    eql_count: np.ndarray
    eql_age: np.ndarray
    eql_new: np.ndarray
    eql_swept: np.ndarray
    eql_swept_level: np.ndarray


@njit(cache=True)
def _eq_kernel(high, low, close, sh_new, sh_p, sl_new, sl_p, tol, max_age, max_pools):
    n = high.shape[0]
    eh_lvl = np.full(n, np.nan)
    eh_cnt = np.zeros(n, np.int32)
    eh_age = np.full(n, -1, np.int64)
    eh_new = np.zeros(n, np.bool_)
    eh_sw = np.zeros(n, np.bool_)
    eh_swl = np.full(n, np.nan)
    el_lvl = np.full(n, np.nan)
    el_cnt = np.zeros(n, np.int32)
    el_age = np.full(n, -1, np.int64)
    el_new = np.zeros(n, np.bool_)
    el_sw = np.zeros(n, np.bool_)
    el_swl = np.full(n, np.nan)

    hl = np.zeros(max_pools)  # high pools
    hc = np.zeros(max_pools, np.int64)
    hi = np.zeros(max_pools, np.int64)
    hm = 0
    ll = np.zeros(max_pools)  # low pools
    lc = np.zeros(max_pools, np.int64)
    li = np.zeros(max_pools, np.int64)
    lm = 0
    for i in range(n):
        # ---- highs: sweeps and expiry
        k = 0
        for g in range(hm):
            keep = True
            if high[i] > hl[g] + tol[i]:
                keep = False
                if hc[g] >= 2:
                    eh_sw[i] = True
                    if np.isnan(eh_swl[i]) or hl[g] > eh_swl[i]:
                        eh_swl[i] = hl[g]
            elif i - hi[g] > max_age:
                keep = False
            if keep:
                if k != g:
                    hl[k] = hl[g]
                    hc[k] = hc[g]
                    hi[k] = hi[g]
                k += 1
        hm = k
        if sh_new[i]:
            p = sh_p[i]
            best = -1
            bd = 1e300
            for g in range(hm):
                d = abs(hl[g] - p)
                if d <= tol[i] and d < bd:
                    best = g
                    bd = d
            if best >= 0:
                hc[best] += 1
                if p > hl[best]:
                    hl[best] = p
                hi[best] = i
                eh_new[i] = True
            else:
                if hm == max_pools:
                    for g in range(1, hm):
                        hl[g - 1] = hl[g]
                        hc[g - 1] = hc[g]
                        hi[g - 1] = hi[g]
                    hm -= 1
                hl[hm] = p
                hc[hm] = 1
                hi[hm] = i
                hm += 1
        # ---- lows
        k = 0
        for g in range(lm):
            keep = True
            if low[i] < ll[g] - tol[i]:
                keep = False
                if lc[g] >= 2:
                    el_sw[i] = True
                    if np.isnan(el_swl[i]) or ll[g] < el_swl[i]:
                        el_swl[i] = ll[g]
            elif i - li[g] > max_age:
                keep = False
            if keep:
                if k != g:
                    ll[k] = ll[g]
                    lc[k] = lc[g]
                    li[k] = li[g]
                k += 1
        lm = k
        if sl_new[i]:
            p = sl_p[i]
            best = -1
            bd = 1e300
            for g in range(lm):
                d = abs(ll[g] - p)
                if d <= tol[i] and d < bd:
                    best = g
                    bd = d
            if best >= 0:
                lc[best] += 1
                if p < ll[best]:
                    ll[best] = p
                li[best] = i
                el_new[i] = True
            else:
                if lm == max_pools:
                    for g in range(1, lm):
                        ll[g - 1] = ll[g]
                        lc[g - 1] = lc[g]
                        li[g - 1] = li[g]
                    lm -= 1
                ll[lm] = p
                lc[lm] = 1
                li[lm] = i
                lm += 1
        # ---- nearest pools of >= 2 around the close
        c = close[i]
        bh = -1
        for g in range(hm):
            if hc[g] >= 2 and hl[g] >= c and (bh < 0 or hl[g] < hl[bh]):
                bh = g
        if bh >= 0:
            eh_lvl[i] = hl[bh]
            eh_cnt[i] = hc[bh]
            eh_age[i] = i - hi[bh]
        bl = -1
        for g in range(lm):
            if lc[g] >= 2 and ll[g] <= c and (bl < 0 or ll[g] > ll[bl]):
                bl = g
        if bl >= 0:
            el_lvl[i] = ll[bl]
            el_cnt[i] = lc[bl]
            el_age[i] = i - li[bl]
    return (
        eh_lvl, eh_cnt, eh_age, eh_new, eh_sw, eh_swl,
        el_lvl, el_cnt, el_age, el_new, el_sw, el_swl,
    )  # fmt: skip


def equal_levels(
    sw: Swings,
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    tol: float = 0.0,
    atr_arr: np.ndarray | None = None,
    tol_atr: float = 0.0,
    max_age: int = 2000,
    max_pools: int = 8,
) -> EqualLevels:
    """Cluster confirmed swing highs/lows that are within tolerance into liquidity pools.

    A newly confirmed swing joins the closest tracked pool whose level is within
    ``tol + tol_atr * ATR[i]`` (``i`` = confirmation bar), else starts a new pool. A pool dies
    when price trades more than that tolerance beyond its level (sweep: ``high > level + tol``
    for highs) or after ``max_age`` bars without a new member; ``max_pools`` bounds the stack
    per side. Only pools with >= 2 members are reported.
    To detect the sweep bar itself use ``eqh_swept_level`` (the pool is already gone from
    ``eqh_level`` on that bar) or ``shift(eqh_level, 1)``.
    Known at: the swing's confirmation bar (members), the sweeping bar (sweeps).
    """
    n = len(close)
    t = np.full(n, float(tol))
    if atr_arr is not None and tol_atr > 0.0:
        t = t + tol_atr * np.nan_to_num(_f(atr_arr), nan=0.0)
    return EqualLevels(
        *_eq_kernel(
            _f(high),
            _f(low),
            _f(close),
            sw.sh_new,
            sw.sh_price,
            sw.sl_new,
            sw.sl_price,
            t,
            int(max_age),
            int(max_pools),
        )  # fmt: skip
    )


# --------------------------------------------------------------------------- multi-timeframe


def htf_index(
    ltf_ts: np.ndarray, ltf_bar_ns: int, htf_ts: np.ndarray, htf_bar_ns: int
) -> np.ndarray:
    """For each lower-timeframe bar, the index of the latest higher-timeframe bar that has
    CLOSED by the LTF bar's close (``htf_ts + htf_bar_ns <= ltf_ts + ltf_bar_ns``); -1 if none.
    """
    ltf_close = np.asarray(ltf_ts, dtype=np.int64) + int(ltf_bar_ns)
    htf_close = np.asarray(htf_ts, dtype=np.int64) + int(htf_bar_ns)
    return np.searchsorted(htf_close, ltf_close, side="right") - 1


def _take(idx: np.ndarray, values: np.ndarray) -> np.ndarray:
    v = np.asarray(values)
    if v.dtype != np.float64:
        v = v.astype(np.float64)
    out = np.full((len(idx),) + v.shape[1:], np.nan)
    ok = idx >= 0
    out[ok] = v[idx[ok]]
    return out


def htf_align(
    ltf_ts: np.ndarray,
    ltf_bar_ns: int,
    htf_ts: np.ndarray,
    htf_bar_ns: int,
    htf_values: np.ndarray,
) -> np.ndarray:
    """Map values computed on a higher timeframe onto lower-timeframe bars.

    Each LTF bar receives the value of the latest HTF bar that has CLOSED by the LTF bar's
    close, so an unfinished HTF bar is never used and the value lags by up to one HTF bar.
    Output is float64 (bool/int inputs become 0/1 floats); NaN before the first closed HTF bar.
    ``htf_values`` may be 2-D (one row per HTF bar). Index-valued inputs (e.g. swing indices)
    keep HTF bar numbering. Known at: the LTF bar whose close completes the HTF bar.
    """
    return _take(htf_index(ltf_ts, ltf_bar_ns, htf_ts, htf_bar_ns), htf_values)


def htf_align_events(
    ltf_ts: np.ndarray,
    ltf_bar_ns: int,
    htf_ts: np.ndarray,
    htf_bar_ns: int,
    htf_events: np.ndarray,
) -> np.ndarray:
    """Like :func:`htf_align` but for event flags: the value appears only on the FIRST LTF bar
    after each HTF close and is 0 on the others (instead of persisting). Float output."""
    idx = htf_index(ltf_ts, ltf_bar_ns, htf_ts, htf_bar_ns)
    out = _take(idx, htf_events)
    fresh = np.zeros(len(idx), dtype=bool)
    fresh[0:1] = idx[0:1] >= 0
    fresh[1:] = idx[1:] != idx[:-1]
    fresh &= idx >= 0
    return np.where(fresh, out, 0.0)


def _align_any(obj, idx: np.ndarray):
    if isinstance(obj, np.ndarray):
        return _take(idx, obj)
    if hasattr(obj, "_fields"):
        return type(obj)(*[_align_any(x, idx) for x in obj])
    if isinstance(obj, tuple | list):
        return type(obj)(_align_any(x, idx) for x in obj)
    if isinstance(obj, dict):
        return {k: _align_any(v, idx) for k, v in obj.items()}
    raise TypeError(f"cannot align {type(obj).__name__}; return arrays, tuples or dicts")


def on_timeframe(bars, freq: str, fn: Callable):
    """Compute ``fn`` on ``bars`` resampled to ``freq`` and align the result back to ``bars``.

    ``fn(htf_bars)`` may return an array, a (named) tuple or a dict of arrays (nested allowed);
    the same structure comes back aligned to the original bars with :func:`htf_align`, i.e.
    using only higher-timeframe bars that have closed. Resampling is
    ``rizalgo.data.store.resample`` (bid and ask aggregated separately; daily buckets open at
    22:00 UTC).

    Example: ``bias = on_timeframe(bars, "1h", lambda b: trend_regime(b.mid_c, atr(b.mid_h,
    b.mid_l, b.mid_c, 14)))`` is a 1h trend regime usable on 5m bars.
    """
    htf = resample(bars, freq)
    idx = htf_index(
        bars.ts, FREQ_SECONDS[bars.freq] * NS_PER_SEC, htf.ts, FREQ_SECONDS[freq] * NS_PER_SEC
    )
    return _align_any(fn(htf), idx)
