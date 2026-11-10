"""F2 (imbalance and market structure) setups for the g1-xauusd programme.

Everything here is built from the audited toolkit (`rizalgo.features.structure`, `sessions`,
`levels`) plus three pieces of our own code whose causality is checked by
`check_causality.py` (prefix invariance, run on synthetic and on discovery bars):

* ``_gap_events``   fair value gaps on ANY timeframe, mapped to the execution timeframe (a gap
                    becomes known on the first execution bar whose close is at or after the
                    gap timeframe's close);
* ``_zone_kernel``  a tracker of those zones on the EXECUTION bars: first touch, fill, close
                    through (failure), confirmation, age. This is what lets a 1h/4h/daily gap be
                    retested on 5-minute bars without waiting for the next HTF close;
* ``_since_extreme`` running extreme since the last flagged bar (sweep stop reference).

Setups (all registered with the ``f2_`` prefix; a setup that changes after use gets a new name):

``f2_fvg``    gap retest (limit at edge/mid), confirmation close, or failure (close through)
``f2_full``   the practitioner "full model": HTF bias + liquidity sweep + displacement gap +
              killzone retest; same function as ``f2_fvg`` with every ingredient switched on
``f2_ob``     order-block retest / confirmation / failure (toolkit ``order_blocks``)
``f2_bos``    break of structure continuation, change of character reversal (+ retest entry)
``f2_disp``   displacement follow-through (``mode`` follow) or exhaustion fade (``mode`` fade)

Placebo: ``placebo_seed > 0`` in ``f2_fvg`` moves every gap to a random bar with the same
New York half-hour, keeping its size and distance from the close in ATR units. It is a NULL
reference (it uses the random future position of the event, so it is not a tradable strategy
and is excluded from the causality test).

Conventions: all prices are mid; a decision at the close of bar i executes in bar i+1; intraday
management flattens at 16:30 New York and takes no new entry between 16:30 New York and
midnight (so nothing is entered in the hour after the 17:00 rollover); `swing` management
holds through the rollover but still never enters between 17:00 and 18:00 New York.
"""

from __future__ import annotations

import numpy as np
from numba import njit

from rizalgo.core.types import FREQ_SECONDS, NS_PER_SEC
from rizalgo.data.store import resample
from rizalgo.features.levels import prev_day_levels
from rizalgo.features.rolling import atr
from rizalgo.features.sessions import (
    ASIA,
    NY,
    WINDOWS,
    bar_ns_of,
    local_clock,
)
from rizalgo.features.structure import (
    displacement,
    htf_index,
    liquidity_sweeps,
    market_structure,
    on_timeframe,
    order_blocks,
)
from rizalgo.strategies.events import (
    Setup,
    filter_vol_regime,
    htf_bias,
    register_setup,
)

KZ = {
    "ldn": ["kz_london"],
    "nyam": ["kz_ny_am"],
    "both": ["kz_london", "kz_ny_am"],
    "ldn_ny": ["london", "new_york"],  # broad sessions (not killzones)
    "ny": ["new_york"],
    "london": ["london"],
}
INTRADAY_TFS = ("5m", "15m", "30m", "1h")


# ------------------------------------------------------------------ small helpers
def _f(x) -> np.ndarray:
    return np.ascontiguousarray(x, dtype=np.float64)


def _window_mask(ts: np.ndarray, key: str | None) -> np.ndarray:
    if not key:
        return np.ones(len(ts), dtype=bool)
    out = np.zeros(len(ts), dtype=bool)
    for name in KZ[key]:
        out |= WINDOWS[name].mask(ts)
    return out


def _rollover_ok(bars) -> np.ndarray:
    """False for signal bars whose NEXT bar opens in the hour after the 17:00 New York roll."""
    hour, _, _ = local_clock(bars.ts + bar_ns_of(bars), NY)
    return ~((hour >= 17.0) & (hour < 18.0))


@njit(cache=True)
def _since_extreme(flag, x, win, use_min):
    """Extreme of ``x`` from the latest flagged bar through the current one, NaN when the
    latest flag is more than ``win`` bars old (or there is none)."""
    n = x.shape[0]
    out = np.full(n, np.nan)
    last = -1
    ext = np.nan
    for j in range(n):
        if flag[j]:
            last = j
            ext = x[j]
        elif last >= 0:
            if use_min:
                if x[j] < ext:
                    ext = x[j]
            else:
                if x[j] > ext:
                    ext = x[j]
        if last >= 0 and j - last <= win:
            out[j] = ext
    return out


def _struct_trend(bars, tf: str, n: int) -> np.ndarray:
    def fn(b):
        return market_structure(b.mid_h, b.mid_l, b.mid_c, n, n).trend.astype(np.float64)

    if tf == bars.freq:
        return fn(bars)
    return on_timeframe(bars, tf, fn)


def _filters(bars, p: dict, a: np.ndarray):
    """Direction-specific masks for the signal bar: rollover, session, vol regime, bias, structure."""
    n = len(bars)
    c = bars.mid_c
    ok = _rollover_ok(bars) & _window_mask(bars.ts, p.get("sig_session"))
    if float(p.get("vol_lo", 0.0)) > 0.0 or float(p.get("vol_hi", 1.0)) < 1.0:
        ok &= filter_vol_regime(bars, int(p["atr_len"]), 500, float(p["vol_lo"]), float(p["vol_hi"]))
    okl, oks = ok.copy(), ok.copy()
    b = p.get("bias")
    if b in ("dayopen_disc", "dayopen_trend"):
        op = prev_day_levels(bars).cur_open
        with np.errstate(invalid="ignore"):
            below, above = c < op, c > op
        if b == "dayopen_disc":  # buy below the trading day's open, sell above it
            okl &= below
            oks &= above
        else:
            okl &= above
            oks &= below
    elif b:
        bias = htf_bias(bars, b, int(p["bias_ma"]), int(p["bias_slope"]), float(p["bias_thr"]),
                        int(p["atr_len"]))  # fmt: skip
        okl &= bias == 1
        oks &= bias == -1
    s = p.get("struct")
    if s:
        tr = _struct_trend(bars, s, int(p["struct_n"]))
        okl &= tr == 1
        oks &= tr == -1
    side = p.get("side")  # robustness legs: "long" or "short" only (absent = both)
    if side == "long":
        oks = np.zeros(n, dtype=bool)
    elif side == "short":
        okl = np.zeros(n, dtype=bool)
    assert len(okl) == n
    return okl, oks


# ------------------------------------------------------------------ gap events
def _gap_events(bars, p: dict, a_ltf: np.ndarray):
    """Fair value gaps on ``p['gap_tf']`` as events on the execution bars.

    Returns ev_bar, ev_dir, ev_top, ev_bot, ev_stop (sorted by ev_bar). A gap completed by the
    gap-timeframe bar k is known on the first execution bar whose close is >= that bar's close.
    The three gap-timeframe bars must be contiguous in time (no weekend, no daily break) for
    intraday gap timeframes; daily gaps need three consecutive trading days.
    """
    n = len(bars)
    ltf_ns = bar_ns_of(bars)
    tf = p["gap_tf"]
    hns = FREQ_SECONDS[tf] * NS_PER_SEC
    htf = bars if tf == bars.freq else resample(bars, tf)
    o, h, l, c = htf.mid_o, htf.mid_h, htf.mid_l, htf.mid_c
    m = len(c)
    empty = (np.empty(0, np.int64), np.empty(0, np.int8), np.empty(0), np.empty(0), np.empty(0))
    if m < 20:
        return empty
    a = atr(h, l, c, int(p["atr_len"]))
    ts = htf.ts
    cont = np.zeros(m, dtype=bool)
    if tf == "1d":
        d = np.diff(ts)
        lim = 4 * 86400 * NS_PER_SEC
        cont[2:] = (d[1:] <= lim) & (d[:-1] <= lim)
    else:
        d = np.diff(ts)
        cont[2:] = (d[1:] == hns) & (d[:-1] == hns)
    bull = np.zeros(m, dtype=bool)
    bear = np.zeros(m, dtype=bool)
    sz = np.full(m, np.nan)
    with np.errstate(invalid="ignore"):
        bull[2:] = l[2:] > h[:-2]
        bear[2:] = h[2:] < l[:-2]
        sz[2:] = np.where(bull[2:], l[2:] - h[:-2], np.where(bear[2:], l[:-2] - h[2:], np.nan))
        a2 = np.full(m, np.nan)
        a2[2:] = a[:-2]  # ATR known BEFORE the middle bar of the pattern
        size_atr = sz / a2
        q = np.isfinite(size_atr) & (size_atr >= float(p["min_size_atr"]))
        mx = float(p.get("max_size_atr", 0.0))
        if mx > 0:
            q &= size_atr <= mx
    if p.get("need_disp"):
        dsp = displacement(o, h, l, c, a, float(p["disp_k"]), float(p["disp_close"]))
        mid_d = np.zeros(m, dtype=np.int8)
        mid_d[1:] = dsp[:-1]  # direction of the middle bar of the three
        bull &= mid_d == 1
        bear &= mid_d == -1
    kz = p.get("kz")
    if kz and tf in INTRADAY_TFS:
        mid_open = np.zeros(m, dtype=np.int64)
        mid_open[1:] = ts[:-1]
        q &= _window_mask(mid_open, kz)
    q &= cont
    kb = np.flatnonzero(q & bull)
    ks = np.flatnonzero(q & bear)
    k_all = np.concatenate([kb, ks])
    dr = np.concatenate([np.ones(len(kb), np.int8), -np.ones(len(ks), np.int8)])
    top = np.concatenate([l[kb], l[ks - 2]])
    bot = np.concatenate([h[kb - 2], h[ks]])
    if len(k_all) == 0:
        return empty
    idx = htf_index(bars.ts, ltf_ns, ts, hns)
    j = np.searchsorted(idx, k_all, side="left")
    keep = j < n
    j, dr, top, bot = j[keep], dr[keep], top[keep], bot[keep]
    stop = np.full(len(j), np.nan)

    # optional liquidity-sweep precondition (full model): a sweep of a reference level on the
    # execution bars within `sweep_win` bars before the gap is known; stop ref = sweep extreme
    ref = p.get("sweep_ref")
    if ref:
        lh, ll, lc = bars.mid_h, bars.mid_l, bars.mid_c
        flag_lo = np.zeros(n, dtype=bool)
        flag_hi = np.zeros(n, dtype=bool)
        if ref in ("pdhl", "any"):
            pl = prev_day_levels(bars)
            sw = liquidity_sweeps(lh, ll, lc, pl.prev_high, pl.prev_low)
            flag_lo |= sw.sweep_low
            flag_hi |= sw.sweep_high
        if ref in ("asia", "any"):
            st = ASIA.stats(bars)
            sw = liquidity_sweeps(lh, ll, lc, st.prev_high, st.prev_low)
            flag_lo |= sw.sweep_low
            flag_hi |= sw.sweep_high
        win = int(p["sweep_win"])
        ext_lo = _since_extreme(flag_lo, _f(ll), win, True)  # bullish: lowest low since a low sweep
        ext_hi = _since_extreme(flag_hi, _f(lh), win, False)
        ok = np.where(dr > 0, np.isfinite(ext_lo[j]), np.isfinite(ext_hi[j]))
        stop = np.where(dr > 0, ext_lo[j], ext_hi[j])
        j, dr, top, bot, stop = j[ok], dr[ok], top[ok], bot[ok], stop[ok]

    order = np.argsort(j, kind="stable")
    j, dr, top, bot, stop = j[order], dr[order], top[order], bot[order], stop[order]
    seed = int(p.get("placebo_seed", 0))
    if seed > 0 and len(j):
        j, dr, top, bot, stop = _placebo(bars, a_ltf, j, dr, top, bot, stop, seed)
    return j.astype(np.int64), dr.astype(np.int8), _f(top), _f(bot), _f(stop)


def _placebo(bars, a_ltf, j, dr, top, bot, stop, seed):
    """Move each event to a random bar with the same New York half-hour; keep its geometry in
    ATR units relative to the close. NULL reference only (not causal by construction)."""
    rng = np.random.default_rng(seed)
    c = bars.mid_c
    hour, _, _ = local_clock(bars.ts, NY)
    hb = np.floor(hour * 2.0).astype(np.int64)
    good = np.isfinite(a_ltf) & (a_ltf > 0)
    pools = {b: np.flatnonzero((hb == b) & good) for b in range(48)}
    out_j = np.empty(len(j), np.int64)
    out_top = np.empty(len(j))
    out_bot = np.empty(len(j))
    out_stop = np.empty(len(j))
    keep = np.zeros(len(j), dtype=bool)
    for e in range(len(j)):
        je = int(j[e])
        pool = pools.get(int(hb[je]))
        if pool is None or len(pool) == 0 or not good[je]:
            continue
        t = int(pool[rng.integers(len(pool))])
        r = a_ltf[t] / a_ltf[je]
        out_j[e] = t
        out_top[e] = c[t] + (top[e] - c[je]) * r
        out_bot[e] = c[t] + (bot[e] - c[je]) * r
        out_stop[e] = c[t] + (stop[e] - c[je]) * r if np.isfinite(stop[e]) else np.nan
        keep[e] = True
    j2, d2, t2, b2, s2 = out_j[keep], dr[keep], out_top[keep], out_bot[keep], out_stop[keep]
    o = np.argsort(j2, kind="stable")
    return j2[o], d2[o], t2[o], b2[o], s2[o]


@njit(cache=True)
def _zone_kernel(h, l, c, ev_bar, ev_dir, ev_top, ev_bot, ev_stop, max_age, max_active,
                 trig_frac, first_touch_only, confirm_bars):  # fmt: skip
    """Track zones on the execution bars.

    Zone created at bar j is evaluated from bar j+1 on. Bullish zone [bot, top] (support):
      touch      low <= top (first touch recorded);
      trigger    low <= top - trig_frac*(top-bot): the limit level; with ``first_touch_only`` the
                 zone is no longer offered for a limit entry after it;
      failure    close < bot: short signal, zone dead;
      fill       low <= bot (wick through the far edge): zone dead;
      confirm    within ``confirm_bars`` bars of the first touch, a close > top while the far
                 edge was never reached: long signal once, zone dead; after the window the zone
                 is dead (only when confirm_bars > 0).
    Bearish zones mirror this. Per bar outputs (state at the CLOSE of bar j):
      nearest offered bullish zone whose limit level is below the close (``bl_*``) and nearest
      offered bearish zone whose limit level is above the close (``sh_*``), plus the confirm
      (``cf_*``) and failure (``fl_*``) events of this bar.
    """
    n = c.shape[0]
    K = max_active
    nan = np.nan
    bl_e = np.full(n, nan)
    bl_top = np.full(n, nan)
    bl_bot = np.full(n, nan)
    bl_stop = np.full(n, nan)
    bl_age = np.full(n, -1, np.int64)
    sh_e = np.full(n, nan)
    sh_top = np.full(n, nan)
    sh_bot = np.full(n, nan)
    sh_stop = np.full(n, nan)
    sh_age = np.full(n, -1, np.int64)
    cf_dir = np.zeros(n, np.int8)
    cf_top = np.full(n, nan)
    cf_bot = np.full(n, nan)
    cf_ext = np.full(n, nan)
    fl_dir = np.zeros(n, np.int8)
    fl_top = np.full(n, nan)
    fl_bot = np.full(n, nan)
    tc_dir = np.zeros(n, np.int8)
    tc_top = np.full(n, nan)
    tc_bot = np.full(n, nan)
    tc_ext = np.full(n, nan)
    zt = np.zeros(K)
    zb = np.zeros(K)
    zs = np.zeros(K)
    zd = np.zeros(K, np.int8)
    zc = np.zeros(K, np.int64)
    zav = np.zeros(K, np.bool_)
    zal = np.zeros(K, np.bool_)
    ztch = np.full(K, -1, np.int64)
    zext = np.zeros(K)
    p = 0
    ne = ev_bar.shape[0]
    for j in range(n):
        for g in range(K):
            if not zal[g]:
                continue
            if j - zc[g] > max_age:
                zal[g] = False
                continue
            top = zt[g]
            bot = zb[g]
            if zd[g] > 0:
                trig = top - trig_frac * (top - bot)
                first_now = False
                if l[j] <= top:
                    if ztch[g] < 0:
                        ztch[g] = j
                        zext[g] = l[j]
                        first_now = True
                    elif l[j] < zext[g]:
                        zext[g] = l[j]
                if zav[g] and first_touch_only and l[j] <= trig:
                    zav[g] = False
                if c[j] < bot:
                    if fl_dir[j] == 0:
                        fl_dir[j] = -1
                        fl_top[j] = top
                        fl_bot[j] = bot
                    zal[g] = False
                    continue
                if l[j] <= bot:
                    zal[g] = False
                    continue
                if first_now and tc_dir[j] == 0:
                    tc_dir[j] = 1
                    tc_top[j] = top
                    tc_bot[j] = bot
                    tc_ext[j] = zext[g]
                if confirm_bars > 0 and ztch[g] >= 0:
                    if c[j] > top and cf_dir[j] == 0:
                        cf_dir[j] = 1
                        cf_top[j] = top
                        cf_bot[j] = bot
                        cf_ext[j] = zext[g]
                        zal[g] = False
                        continue
                    if j - ztch[g] >= confirm_bars - 1:
                        zal[g] = False
                        continue
            else:
                trig = bot + trig_frac * (top - bot)
                first_now = False
                if h[j] >= bot:
                    if ztch[g] < 0:
                        ztch[g] = j
                        zext[g] = h[j]
                        first_now = True
                    elif h[j] > zext[g]:
                        zext[g] = h[j]
                if zav[g] and first_touch_only and h[j] >= trig:
                    zav[g] = False
                if c[j] > top:
                    if fl_dir[j] == 0:
                        fl_dir[j] = 1
                        fl_top[j] = top
                        fl_bot[j] = bot
                    zal[g] = False
                    continue
                if h[j] >= top:
                    zal[g] = False
                    continue
                if first_now and tc_dir[j] == 0:
                    tc_dir[j] = -1
                    tc_top[j] = top
                    tc_bot[j] = bot
                    tc_ext[j] = zext[g]
                if confirm_bars > 0 and ztch[g] >= 0:
                    if c[j] < bot and cf_dir[j] == 0:
                        cf_dir[j] = -1
                        cf_top[j] = top
                        cf_bot[j] = bot
                        cf_ext[j] = zext[g]
                        zal[g] = False
                        continue
                    if j - ztch[g] >= confirm_bars - 1:
                        zal[g] = False
                        continue
        while p < ne and ev_bar[p] == j:
            slot = -1
            for g in range(K):
                if not zal[g]:
                    slot = g
                    break
            if slot < 0:
                oldest = 0
                for g in range(1, K):
                    if zc[g] < zc[oldest]:
                        oldest = g
                slot = oldest
            zt[slot] = ev_top[p]
            zb[slot] = ev_bot[p]
            zs[slot] = ev_stop[p]
            zd[slot] = ev_dir[p]
            zc[slot] = j
            zav[slot] = True
            zal[slot] = True
            ztch[slot] = -1
            p += 1
        best_b = -1e300
        best_s = 1e300
        gb = -1
        gs = -1
        for g in range(K):
            if not (zal[g] and zav[g]):
                continue
            if zd[g] > 0:
                e = zt[g] - trig_frac * (zt[g] - zb[g])
                if e < c[j] and e > best_b:
                    best_b = e
                    gb = g
            else:
                e = zb[g] + trig_frac * (zt[g] - zb[g])
                if e > c[j] and e < best_s:
                    best_s = e
                    gs = g
        if gb >= 0:
            bl_e[j] = best_b
            bl_top[j] = zt[gb]
            bl_bot[j] = zb[gb]
            bl_stop[j] = zs[gb]
            bl_age[j] = j - zc[gb]
        if gs >= 0:
            sh_e[j] = best_s
            sh_top[j] = zt[gs]
            sh_bot[j] = zb[gs]
            sh_stop[j] = zs[gs]
            sh_age[j] = j - zc[gs]
    return (bl_e, bl_top, bl_bot, bl_stop, bl_age, sh_e, sh_top, sh_bot, sh_stop, sh_age,
            cf_dir, cf_top, cf_bot, cf_ext, fl_dir, fl_top, fl_bot,
            tc_dir, tc_top, tc_bot, tc_ext)  # fmt: skip


# ------------------------------------------------------------------ f2_fvg / f2_full
FVG_DEFAULTS = {
    "gap_tf": "15m",
    "mode": "retest",  # retest | confirm | touch | fail
    "entry": "edge",  # edge | mid   (retest only)
    "min_size_atr": 0.3,  # gap size / ATR(14) of the gap timeframe, measured before the gap
    "max_size_atr": 0.0,  # 0 = no upper limit
    "need_disp": False,  # middle bar of the three is a displacement bar
    "disp_k": 1.5,
    "disp_close": 0.25,
    "kz": None,  # gap created in a killzone: ldn | nyam | both (intraday gap timeframes only)
    "sig_session": None,  # signal bar in: ldn | nyam | both | ldn_ny | ny | london
    "bias": None,  # 1h | 4h | 1d (trend regime) | dayopen_disc | dayopen_trend
    "bias_ma": 20,
    "bias_slope": 5,
    "bias_thr": 0.1,
    "struct": None,  # 15m | 1h | 4h: market-structure trend must agree
    "struct_n": 3,
    "vol_lo": 0.0,
    "vol_hi": 1.0,
    "first_touch_only": True,
    "max_age": 24,  # in gap-timeframe bars
    "max_active": 16,
    "stop_buf_atr": 0.1,  # beyond the far edge, in ATR of the execution bars
    "stop_at": "gap",  # gap | sweep (sweep extreme when sweep_ref is on)
    "confirm_bars": 1,  # confirm mode: bars after the first touch in which the close must come
    "fail_stop": "gap",  # fail mode: gap (far edge of the gap) | atr (stop_atr ATRs)
    "sweep_ref": None,  # pdhl | asia | any  (liquidity sweep before the gap)
    "sweep_win": 24,  # execution bars
    "placebo_seed": 0,
    "target_r": 2.0,
    "flat_hour": 16.5,
    "max_trades_per_day": 0,
    "stop_atr": 1.5,
}


def _fvg_setup(bars, ctx, p: dict) -> Setup:
    h, l, c = bars.mid_h, bars.mid_l, bars.mid_c
    n = len(c)
    a = atr(h, l, c, int(p["atr_len"]))
    ev = _gap_events(bars, p, a)
    ltf_ns = bar_ns_of(bars)
    hns = FREQ_SECONDS[p["gap_tf"]] * NS_PER_SEC
    max_age = int(np.ceil(float(p["max_age"]) * hns / ltf_ns))
    mode = p["mode"]
    trig = 0.5 if (mode == "retest" and p["entry"] == "mid") else 0.0
    cb = int(p["confirm_bars"]) if mode == "confirm" else 0
    z = _zone_kernel(_f(h), _f(l), _f(c), ev[0], ev[1], ev[2], ev[3], ev[4], max_age,
                     int(p["max_active"]), trig, bool(p["first_touch_only"]), cb)  # fmt: skip
    (bl_e, bl_top, bl_bot, bl_stop, bl_age, sh_e, sh_top, sh_bot, sh_stop, sh_age,
     cf_dir, cf_top, cf_bot, cf_ext, fl_dir, fl_top, fl_bot,
     tc_dir, tc_top, tc_bot, tc_ext) = z  # fmt: skip
    okl, oks = _filters(bars, p, a)
    buf = float(p["stop_buf_atr"]) * a
    use_sweep = p["stop_at"] == "sweep"
    with np.errstate(invalid="ignore"):
        if mode == "retest":
            long = okl & (bl_age >= 0)
            short = oks & (sh_age >= 0)
            sl_ref = np.where(use_sweep & np.isfinite(bl_stop), np.minimum(bl_bot, bl_stop), bl_bot)
            ss_ref = np.where(use_sweep & np.isfinite(sh_stop), np.maximum(sh_top, sh_stop), sh_top)
            return Setup(long, short, stop_long=sl_ref - buf, stop_short=ss_ref + buf,
                         entry_long=bl_e, entry_short=sh_e, entry_kind="limit")  # fmt: skip
        if mode == "confirm":
            long = okl & (cf_dir == 1)
            short = oks & (cf_dir == -1)
            sl = np.minimum(cf_bot, cf_ext) - buf
            ss = np.maximum(cf_top, cf_ext) + buf
            return Setup(long, short, stop_long=sl, stop_short=ss, entry_kind="market")
        if mode == "touch":  # market entry at the open after the first-touch bar, whatever its close
            long = okl & (tc_dir == 1)
            short = oks & (tc_dir == -1)
            sl = np.minimum(tc_bot, tc_ext) - buf
            ss = np.maximum(tc_top, tc_ext) + buf
            return Setup(long, short, stop_long=sl, stop_short=ss, entry_kind="market")
        # fail: a bullish gap closed through (short), a bearish gap closed through (long)
        long = okl & (fl_dir == 1)
        short = oks & (fl_dir == -1)
        if p["fail_stop"] == "gap":
            sl, ss = fl_bot - buf, fl_top + buf
        else:
            sl = ss = None
        return Setup(long, short, stop_long=sl, stop_short=ss, entry_kind="market")


@register_setup("f2_fvg", FVG_DEFAULTS)
def f2_fvg(bars, ctx, p):
    """Fair value gap on any timeframe traded on the execution bars: first-touch limit retest at
    the edge or mid-point (stop beyond the far edge), confirmation close after the first touch,
    or failure (close through the gap, trade the other way). Quality filters are parameters."""
    return _fvg_setup(bars, ctx, p)


FULL_DEFAULTS = dict(
    FVG_DEFAULTS,
    gap_tf="5m",
    need_disp=True,
    min_size_atr=0.0,
    bias="4h",
    sweep_ref="any",
    sweep_win=24,
    sig_session="both",
    stop_at="sweep",
    max_age=36,
)


@register_setup("f2_full", FULL_DEFAULTS)
def f2_full(bars, ctx, p):
    """The practitioner 'full model': higher-timeframe bias (4h trend regime), a sweep of the
    prior-day or Asian-range extreme, a displacement bar that leaves a fair value gap within
    `sweep_win` bars of the sweep, then a limit entry on the first retest of the gap inside a
    killzone (London or New York morning), stop beyond the sweep extreme. Each ingredient is
    switched off by setting its parameter to None/False for the ablation."""
    return _fvg_setup(bars, ctx, p)


# ------------------------------------------------------------------ f2_ob
OB_DEFAULTS = {
    "mode": "retest",  # retest | confirm | fail
    "entry": "edge",  # edge | mid
    "left": 3,
    "right": 3,
    "disp_k": 1.5,
    "disp_close": 0.25,
    "ob_lookback": 10,
    "disp_lookback": 3,
    "max_age": 200,
    "min_size_atr": 0.0,
    "max_dist_atr": 1e9,
    "trend_align": True,
    "sig_session": None,
    "bias": None,
    "bias_ma": 20,
    "bias_slope": 5,
    "bias_thr": 0.1,
    "struct": None,
    "struct_n": 3,
    "vol_lo": 0.0,
    "vol_hi": 1.0,
    "stop_buf_atr": 0.1,
    "target_r": 2.0,
    "flat_hour": 16.5,
    "max_trades_per_day": 0,
    "stop_atr": 1.5,
}


@register_setup("f2_ob", OB_DEFAULTS)
def f2_ob(bars, ctx, p):
    """Order blocks (last opposite candle before a displacement that broke structure) on the
    execution bars: limit retest at the block edge or mid-point, confirmation close on the
    retest bar, or failure (close through the block, trade the other way)."""
    o, h, l, c = bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c
    a = atr(h, l, c, int(p["atr_len"]))
    ms = market_structure(h, l, c, int(p["left"]), int(p["right"]))
    ob = order_blocks(o, h, l, c, a, int(p["left"]), int(p["right"]), float(p["disp_k"]),
                      float(p["disp_close"]), int(p["ob_lookback"]), int(p["disp_lookback"]),
                      int(p["max_age"]), 8, False, ms)  # fmt: skip
    okl, oks = _filters(bars, p, a)
    if p["trend_align"]:
        okl &= ms.trend > 0
        oks &= ms.trend < 0
    buf = float(p["stop_buf_atr"]) * a
    mx = float(p["max_dist_atr"])
    ms_ = float(p["min_size_atr"])
    with np.errstate(invalid="ignore"):
        if p["mode"] == "retest":
            szl = (ob.bull_top - ob.bull_bottom) >= ms_ * a
            szs = (ob.bear_top - ob.bear_bottom) >= ms_ * a
            if p["entry"] == "mid":
                el = 0.5 * (ob.bull_top + ob.bull_bottom)
                es = 0.5 * (ob.bear_top + ob.bear_bottom)
            else:
                el, es = ob.bull_top, ob.bear_bottom
            long = okl & (ob.bull_age >= 0) & szl & ((c - el) <= mx * a)
            short = oks & (ob.bear_age >= 0) & szs & ((es - c) <= mx * a)
            return Setup(long, short, stop_long=ob.bull_bottom - buf, stop_short=ob.bear_top + buf,
                         entry_long=el, entry_short=es, entry_kind="limit")  # fmt: skip
        if p["mode"] == "confirm":
            szl = (ob.rt_bull_top - ob.rt_bull_bottom) >= ms_ * a
            szs = (ob.rt_bear_top - ob.rt_bear_bottom) >= ms_ * a
            long = okl & ob.retest_bull & (c > ob.rt_bull_top) & szl
            short = oks & ob.retest_bear & (c < ob.rt_bear_bottom) & szs
            return Setup(long, short, stop_long=np.minimum(ob.rt_bull_bottom, l) - buf,
                         stop_short=np.maximum(ob.rt_bear_top, h) + buf, entry_kind="market")  # fmt: skip
        # fail: a bullish block closed through -> short; bearish block closed through -> long
        long = okl & ob.inval_bear
        short = oks & ob.inval_bull
        return Setup(long, short, entry_kind="market")


def _placebo_bos(bars, a, okl, oks, long, short, sl, ss, seed):
    """Move each long/short event to a random bar with the same New York half-hour where the
    same filters (bias, session...) allow that direction; keep the stop distance in ATR units."""
    rng = np.random.default_rng(seed)
    c = bars.mid_c
    n = len(c)
    hour, _, _ = local_clock(bars.ts, NY)
    hb = np.floor(hour * 2.0).astype(np.int64)
    good = np.isfinite(a) & (a > 0)
    nl, ns = np.zeros(n, dtype=bool), np.zeros(n, dtype=bool)
    nsl, nss = (None if sl is None else np.full(n, np.nan)), (None if ss is None else np.full(n, np.nan))
    for direction, flags, ok, stop, nflag, nstop in ((1, long, okl, sl, nl, nsl), (-1, short, oks, ss, ns, nss)):
        pools = {b: np.flatnonzero((hb == b) & good & ok) for b in range(48)}
        for j in np.flatnonzero(flags):
            pool = pools.get(int(hb[j]))
            if pool is None or len(pool) == 0:
                continue
            t = int(pool[rng.integers(len(pool))])
            nflag[t] = True
            if stop is not None:
                d_atr = (c[j] - stop[j]) / a[j] if direction > 0 else (stop[j] - c[j]) / a[j]
                nstop[t] = c[t] - d_atr * a[t] if direction > 0 else c[t] + d_atr * a[t]
    return nl, ns, nsl, nss


# ------------------------------------------------------------------ f2_bos
BOS_DEFAULTS = {
    "kind": "bos",  # bos (continuation) | choch (reversal)
    "entry": "market",  # market | retest (limit at the broken swing level, ttl = entry_ttl)
    "left": 3,
    "right": 3,
    "stop_mode": "swing",  # swing | atr
    "max_stop_atr": 4.0,
    "sig_session": None,
    "bias": None,
    "bias_ma": 20,
    "bias_slope": 5,
    "bias_thr": 0.1,
    "struct": None,
    "struct_n": 3,
    "vol_lo": 0.0,
    "vol_hi": 1.0,
    "stop_buf_atr": 0.1,
    "target_r": 2.0,
    "flat_hour": 16.5,
    "max_trades_per_day": 0,
    "stop_atr": 1.5,
    "entry_ttl": 1,
}


@register_setup("f2_bos", BOS_DEFAULTS)
def f2_bos(bars, ctx, p):
    """Break of structure continuation or change-of-character reversal as a stand-alone signal:
    the break bar's direction is traded at the next open (or by a limit at the broken level);
    stop beyond the opposite confirmed swing, or `stop_atr` ATRs."""
    h, l, c = bars.mid_h, bars.mid_l, bars.mid_c
    a = atr(h, l, c, int(p["atr_len"]))
    ms = market_structure(h, l, c, int(p["left"]), int(p["right"]))
    ev = ms.bos if p["kind"] == "bos" else ms.choch
    okl, oks = _filters(bars, p, a)
    long = okl & (ev == 1)
    short = oks & (ev == -1)
    buf = float(p["stop_buf_atr"]) * a
    sl = ss = None
    if p["stop_mode"] == "swing":
        sl = ms.sw.sl_price - buf
        ss = ms.sw.sh_price + buf
        with np.errstate(invalid="ignore"):
            dl = c - sl
            ds = ss - c
            long &= np.isfinite(dl) & (dl > 0) & (dl <= float(p["max_stop_atr"]) * a)
            short &= np.isfinite(ds) & (ds > 0) & (ds <= float(p["max_stop_atr"]) * a)
    seed = int(p.get("placebo_seed", 0))
    if seed > 0:  # NULL reference: same events moved to random bars (same NY half-hour, bias-aligned)
        long, short, sl, ss = _placebo_bos(bars, a, okl, oks, long, short, sl, ss, seed)
    if p["entry"] == "retest":
        return Setup(long, short, stop_long=sl, stop_short=ss, entry_long=ms.break_level,
                     entry_short=ms.break_level, entry_kind="limit")  # fmt: skip
    return Setup(long, short, stop_long=sl, stop_short=ss, entry_kind="market")


# ------------------------------------------------------------------ f2_disp
DISP_DEFAULTS = {
    "mode": "follow",  # follow | fade
    "disp_k": 1.5,
    "disp_close": 0.25,
    "stop_mode": "atr",  # atr | bar (beyond the displacement bar's far end, for follow)
    "sig_session": None,
    "bias": None,
    "bias_ma": 20,
    "bias_slope": 5,
    "bias_thr": 0.1,
    "struct": None,
    "struct_n": 3,
    "vol_lo": 0.0,
    "vol_hi": 1.0,
    "stop_buf_atr": 0.1,
    "target_r": 0.0,
    "max_hold_bars": 12,
    "flat_hour": 16.5,
    "max_trades_per_day": 0,
    "stop_atr": 2.0,
}


@register_setup("f2_disp", DISP_DEFAULTS)
def f2_disp(bars, ctx, p):
    """Displacement bar (wide range, close near the extreme): trade the next `max_hold_bars` bars
    in its direction (follow-through) or against it (exhaustion fade)."""
    o, h, l, c = bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c
    a = atr(h, l, c, int(p["atr_len"]))
    d = displacement(o, h, l, c, a, float(p["disp_k"]), float(p["disp_close"]))
    okl, oks = _filters(bars, p, a)
    sgn = 1 if p["mode"] == "follow" else -1
    long = okl & (d == sgn)
    short = oks & (d == -sgn)
    buf = float(p["stop_buf_atr"]) * a
    if p["stop_mode"] == "bar":
        return Setup(long, short, stop_long=l - buf, stop_short=h + buf, entry_kind="market")
    return Setup(long, short, entry_kind="market")


# ------------------------------------------------------------------ f2_donch (control, not an ICT concept)
DONCH_DEFAULTS = {
    "n": 20,  # channel length in bars
    "bias": None,
    "bias_ma": 20,
    "bias_slope": 5,
    "bias_thr": 0.1,
    "sig_session": None,
    "struct": None,
    "struct_n": 3,
    "vol_lo": 0.0,
    "vol_hi": 1.0,
    "stop_buf_atr": 0.1,
    "max_stop_atr": 4.0,
    "target_r": 3.0,
    "flat_hour": 16.5,
    "max_trades_per_day": 0,
    "stop_atr": 1.5,
}


@register_setup("f2_donch", DONCH_DEFAULTS)
def f2_donch(bars, ctx, p):
    """CONTROL for f2_bos: a plain channel breakout. First close above the previous `n` bars' high
    (below their low) -> trade it at the next open; stop at the other side of the channel (skipped
    if more than `max_stop_atr` ATR away). Same bias filter, exits and management as f2_bos, so a
    structure break can be compared with an ordinary breakout of similar frequency."""
    from rizalgo.features.levels import prior_high, prior_low

    h, l, c = bars.mid_h, bars.mid_l, bars.mid_c
    a = atr(h, l, c, int(p["atr_len"]))
    n = int(p["n"])
    ph, pl_ = prior_high(h, n), prior_low(l, n)
    pc = np.concatenate([[np.nan], c[:-1]])
    prev_ph, prev_pl = np.concatenate([[np.nan], ph[:-1]]), np.concatenate([[np.nan], pl_[:-1]])
    with np.errstate(invalid="ignore"):
        up = (c > ph) & ~(pc > prev_ph)  # first close beyond the channel
        dn = (c < pl_) & ~(pc < prev_pl)
    okl, oks = _filters(bars, p, a)
    buf = float(p["stop_buf_atr"]) * a
    sl, ss = pl_ - buf, ph + buf
    with np.errstate(invalid="ignore"):
        dl, ds = c - sl, ss - c
        long = okl & up & np.isfinite(dl) & (dl > 0) & (dl <= float(p["max_stop_atr"]) * a)
        short = oks & dn & np.isfinite(ds) & (ds > 0) & (ds <= float(p["max_stop_atr"]) * a)
    return Setup(long, short, stop_long=sl, stop_short=ss, entry_kind="market")
