"""F1 (levels and liquidity) setups for mission g1-xauusd. Every name is prefixed ``f1_``.

Importing this module registers the setups with ``rizalgo.strategies.events.SETUPS``.

Setups (all causal: the value at bar i uses bars 0..i only; ``check_causality.py`` verifies it
with a prefix-invariance test on real discovery bars):

f1_level_event   generic level event: BREAK / SWEEP / APPROACH of a reference level, traded WITH or
                 AGAINST the pierced direction. Level families: prior day (pd), prior week (pw),
                 prior month (pm), Tokyo-session range (asia), London-session range (ldn), last
                 confirmed swing (swing), equal-high/low pools (eq). Optional confluence filter
                 (number of other levels / a round number within a tolerance of the event level).
f1_round_event   the same event machinery with the nearest round number (step $) above / below the
                 previous close as the level.
f1_asia_range    Tokyo range vs the London session: BREAK (close beyond the range) or FAIL
                 ("Judas": beyond the range then closes back inside), with range-size conditioning.
f1_orb           opening-range break / fade / fail for an arbitrary clock window (London open,
                 NY 08:30 data time, US cash open), with overnight-move and range-size conditioning.

Shared pre-declared filters (all optional): session window, volatility regime (ATR / long-ATR
ratio), efficiency-ratio regime, previous-day / previous-week direction, position inside a
reference range, higher-timeframe trend. Entries are never allowed on decisions made in the
hour after the 17:00 New York rollover.
"""

from __future__ import annotations

import numpy as np
from numba import njit

from rizalgo.core.types import NS_PER_SEC
from rizalgo.features.levels import (
    LI_BREAK_DOWN,
    LI_BREAK_UP,
    LI_SWEEP_HIGH,
    LI_SWEEP_LOW,
    level_interactions,
    opening_range,
    prev_day_levels,
    prev_month_levels,
    prev_week_levels,
    round_number_distances,
)
from rizalgo.features.rolling import atr, shift
from rizalgo.features.sessions import (
    ASIA,
    LONDON_TZ,
    NY,
    WINDOWS,
    bar_ns_of,
    in_window,
    local_clock,
    trading_day,
)
from rizalgo.features.structure import equal_levels, swings
from rizalgo.strategies.events import Setup, htf_bias, register_setup

# --------------------------------------------------------------------------- helpers


@njit(cache=True)
def _group_cum(x, g, mode):
    """Running max (mode > 0) or min (mode < 0) of x, restarted whenever the group id changes."""
    n = len(x)
    out = np.full(n, np.nan)
    cur = np.nan
    gp = -(1 << 62)
    for i in range(n):
        if g[i] != gp:
            gp = g[i]
            cur = np.nan
        v = x[i]
        if not np.isnan(v):
            if np.isnan(cur) or (mode > 0 and v > cur) or (mode < 0 and v < cur):
                cur = v
        out[i] = cur
    return out


@njit(cache=True)
def _prior_touch_count(h, l, day, level, mask):
    """For bars where ``mask`` is set: number of EARLIER bars of the same trading day whose
    range contained this bar's level value (only past bars are scanned)."""
    n = len(h)
    out = np.zeros(n, np.int32)
    s = 0
    for i in range(n):
        if i == 0 or day[i] != day[i - 1]:
            s = i
        if mask[i] and not np.isnan(level[i]):
            k = 0
            for j in range(s, i):
                if l[j] <= level[i] and level[i] <= h[j]:
                    k += 1
            out[i] = k
    return out


def _eff_ratio(c: np.ndarray, n: int) -> np.ndarray:
    """Kaufman efficiency ratio over the last n bars (1 = straight line, 0 = pure chop)."""
    d = np.abs(np.diff(c, prepend=c[0]))
    cs = np.cumsum(d)
    with np.errstate(invalid="ignore", divide="ignore"):
        er = np.abs(c - shift(c, n)) / (cs - shift(cs, n))
    er[~np.isfinite(er)] = np.nan
    return er


def _bar_hours(bars) -> float:
    return bar_ns_of(bars) / (3600.0 * NS_PER_SEC)


FILTER_DEFAULTS: dict = {
    "atr_len": 14,
    "sess_tz": NY,
    "sess_start": None,  # decision bars must OPEN inside [sess_start, sess_end) local hours
    "sess_end": None,
    "vr_hours": 120.0,  # long-ATR window for the volatility ratio, in hours
    "vr_lo": None,  # ATR(14) / ATR(vr_hours) bounds
    "vr_hi": None,
    "er_len": 0,  # efficiency-ratio regime over the last er_len bars (0 = off)
    "er_min": None,
    "er_max": None,
    "bias_pd": 0,  # +1: trade only WITH the previous day's direction, -1: only against
    "bias_pw": 0,  # same for the previous week
    "trend_dir": 0,  # +1 with / -1 against the higher-timeframe trend regime (0 = off)
    "htf": "1h",
    "htf_ma": 20,
    "htf_slope": 5,
    "htf_thr": 0.1,
    "pos_ref": None,  # None | "pd" | "pw" | "wk" | "dd": reference range for the position filter
    "pos_lo": -99.0,  # direction-adjusted position in the range (long: x, short: 1 - x)
    "pos_hi": 99.0,
}


def _filters(bars, p, h, l, c, a):
    """(long_ok, short_ok) masks implementing the shared pre-declared filters."""
    n = len(c)
    ok = np.ones(n, bool)
    # never act on a decision made in the hour after the 17:00 New York rollover
    hr = local_clock(bars.ts + bar_ns_of(bars), NY)[0]
    ok &= ~((hr >= 16.999) & (hr < 17.999))
    if p["sess_start"] is not None:
        ok &= in_window(bars.ts, p["sess_tz"], p["sess_start"], p["sess_end"])
    with np.errstate(invalid="ignore", divide="ignore"):
        if p["vr_lo"] is not None or p["vr_hi"] is not None:
            nlong = max(int(round(p["vr_hours"] / _bar_hours(bars))), int(p["atr_len"]) + 1)
            ratio = a / atr(h, l, c, nlong)
            if p["vr_lo"] is not None:
                ok &= ratio >= p["vr_lo"]
            if p["vr_hi"] is not None:
                ok &= ratio <= p["vr_hi"]
        if int(p["er_len"]) > 0:
            er = _eff_ratio(c, int(p["er_len"]))
            if p["er_min"] is not None:
                ok &= er >= p["er_min"]
            if p["er_max"] is not None:
                ok &= er <= p["er_max"]
    lok, sok = ok.copy(), ok.copy()
    if p["bias_pd"]:
        pl = prev_day_levels(bars)
        d = np.sign(pl.prev_close - pl.prev_open)
        lok &= d == p["bias_pd"]
        sok &= d == -p["bias_pd"]
    if p["bias_pw"]:
        pw = prev_week_levels(bars)
        d = np.sign(pw.prev_close - pw.prev_open)
        lok &= d == p["bias_pw"]
        sok &= d == -p["bias_pw"]
    if p["trend_dir"]:
        b = htf_bias(bars, p["htf"], int(p["htf_ma"]), int(p["htf_slope"]), p["htf_thr"],
                     int(p["atr_len"]))  # fmt: skip
        lok &= b == p["trend_dir"]
        sok &= b == -p["trend_dir"]
    if p["pos_ref"]:
        if p["pos_ref"] == "pd":
            lv = prev_day_levels(bars)
            lo_, hi_ = lv.prev_low, lv.prev_high
        elif p["pos_ref"] == "pw":
            lv = prev_week_levels(bars)
            lo_, hi_ = lv.prev_low, lv.prev_high
        elif p["pos_ref"] == "wk":
            lv = prev_week_levels(bars)
            lo_, hi_ = lv.cur_low, lv.cur_high
        else:  # "dd": the developing current trading day
            lv = prev_day_levels(bars)
            lo_, hi_ = lv.cur_low, lv.cur_high
        with np.errstate(invalid="ignore", divide="ignore"):
            pos = (c - lo_) / (hi_ - lo_)
            lok &= (pos >= p["pos_lo"]) & (pos <= p["pos_hi"])
            sok &= ((1.0 - pos) >= p["pos_lo"]) & ((1.0 - pos) <= p["pos_hi"])
    return lok, sok


# --------------------------------------------------------------------------- level families


def _family(name, bars, p, h, l, c, a, cache):
    """(high_level, low_level) per bar for a level family; causal; NaN where unavailable."""
    if name in cache:
        return cache[name]
    if name == "pd":
        lv = prev_day_levels(bars)
        out = (lv.prev_high, lv.prev_low)
    elif name == "pw":
        lv = prev_week_levels(bars)
        out = (lv.prev_high, lv.prev_low)
    elif name == "pm":
        lv = prev_month_levels(bars)
        out = (lv.prev_high, lv.prev_low)
    elif name == "pdx":  # placebo: prior-day levels moved out (+) / in (-) by a share of its range
        lv = prev_day_levels(bars)
        rg = lv.prev_high - lv.prev_low
        fr = float(p.get("plc_frac", 0.25))
        out = (lv.prev_high + fr * rg, lv.prev_low - fr * rg)
    elif name in ("asia", "ldn"):
        st = (ASIA if name == "asia" else WINDOWS["london"]).stats(bars)
        fresh = (st.bars_since >= 0) & (st.bars_since * _bar_hours(bars) <= 24.0)
        out = (np.where(fresh, st.prev_high, np.nan), np.where(fresh, st.prev_low, np.nan))
    elif name == "swing":
        sw = swings(h, l, int(p["sw_left"]), int(p["sw_right"]))
        out = (sw.sh_price, sw.sl_price)
    elif name == "eq":
        sw = swings(h, l, int(p["sw_left"]), int(p["sw_right"]))
        eq = equal_levels(sw, h, l, c, 0.0, a, float(p["eq_tol_atr"]))
        cnt_h, cnt_l = shift(eq.eqh_count.astype(float), 1), shift(eq.eql_count.astype(float), 1)
        out = (
            np.where(cnt_h >= p["eq_min_count"], shift(eq.eqh_level, 1), np.nan),
            np.where(cnt_l >= p["eq_min_count"], shift(eq.eql_level, 1), np.nan),
        )
    else:
        raise ValueError(f"unknown level family {name!r}")
    cache[name] = (np.asarray(out[0], float), np.asarray(out[1], float))
    return cache[name]


EVENT_DEFAULTS: dict = {
    **FILTER_DEFAULTS,
    "levels": ["pd"],  # families, see _family
    "event": "break",  # "break" | "sweep" | "approach"
    "dir": "with",  # trade WITH the pierced direction or AGAINST it
    "min_exc_atr": 0.0,  # minimum excursion beyond the level (close for break, wick for sweep)
    "app_atr": 1.0,  # approach zone width in ATR
    "max_prior": None,  # max earlier touches of this level value today (0 = first touch only)
    "min_prior": 0,
    "stop_mode": "atr",  # "atr" (management stop_atr) | "level" | "bar"
    "stop_k_atr": 0.5,  # distance beyond the level / event bar for "level" / "bar" stops
    "sw_left": 3,
    "sw_right": 3,
    "eq_tol_atr": 0.3,
    "eq_min_count": 2,
    "confl_min": 0,  # other levels (or a round number) that must lie within confl_tol_atr
    "confl_tol_atr": 3.0,
    "confl_with": ["pd", "pw", "asia"],
    "confl_round": 0.0,
    "max_trades_per_day": 1,
}


def _event_setup(bars, ctx, p, fam_fn, names):
    _, h, l, c = bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c
    n = len(c)
    a = atr(h, l, c, int(p["atr_len"]))
    day = trading_day(bars.ts)
    cache: dict = {}
    fams = {nm: fam_fn(nm, bars, p, h, l, c, a, cache) for nm in names}
    lok, sok = _filters(bars, p, h, l, c, a)
    longs = np.zeros(n, bool)
    shorts = np.zeros(n, bool)
    stop_l = np.full(n, np.nan)
    stop_s = np.full(n, np.nan)
    ev, dr, mode = p["event"], p["dir"], p["stop_mode"]
    buf = p["stop_k_atr"] * a
    for nm in names:
        hi, lo = fams[nm]
        with np.errstate(invalid="ignore", divide="ignore"):
            if ev == "approach":
                du, dd = (hi - c) / a, (c - lo) / a
                e_up = (du >= 0) & (du <= p["app_atr"]) & (shift(du, 1) > p["app_atr"]) & (h <= hi)
                e_dn = (dd >= 0) & (dd <= p["app_atr"]) & (shift(dd, 1) > p["app_atr"]) & (l >= lo)
            else:
                ui = level_interactions(h, l, c, hi, day)
                di = level_interactions(h, l, c, lo, day)
                if ev == "break":
                    e_up = (ui.code == LI_BREAK_UP) & ((c - hi) >= p["min_exc_atr"] * a)
                    e_dn = (di.code == LI_BREAK_DOWN) & ((lo - c) >= p["min_exc_atr"] * a)
                elif ev == "sweep":
                    e_up = (ui.code == LI_SWEEP_HIGH) & ((h - hi) >= p["min_exc_atr"] * a)
                    e_dn = (di.code == LI_SWEEP_LOW) & ((lo - l) >= p["min_exc_atr"] * a)
                elif ev == "pierce":  # the bar trades beyond the level coming from the near side
                    e_up = ((ui.code == LI_BREAK_UP) | (ui.code == LI_SWEEP_HIGH)) & (
                        (h - hi) >= p["min_exc_atr"] * a
                    )
                    e_dn = ((di.code == LI_BREAK_DOWN) | (di.code == LI_SWEEP_LOW)) & (
                        (lo - l) >= p["min_exc_atr"] * a
                    )
                else:
                    raise ValueError(f"unknown event {ev!r}")
        if p["max_prior"] is not None or p["min_prior"] > 0:
            pu = _prior_touch_count(h, l, day, hi, e_up)
            pd_ = _prior_touch_count(h, l, day, lo, e_dn)
            if p["max_prior"] is not None:
                e_up &= pu <= p["max_prior"]
                e_dn &= pd_ <= p["max_prior"]
            if p["min_prior"] > 0:
                e_up &= pu >= p["min_prior"]
                e_dn &= pd_ >= p["min_prior"]
        if p["confl_min"] > 0:
            tol = p["confl_tol_atr"] * a
            for side, lev, e in (("u", hi, e_up), ("d", lo, e_dn)):
                cnt = np.zeros(n, np.int32)
                for o in p["confl_with"]:
                    if o == nm:
                        continue
                    oh, ol = _family(o, bars, p, h, l, c, a, cache)
                    with np.errstate(invalid="ignore"):
                        cnt += ((np.abs(oh - lev) <= tol) | (np.abs(ol - lev) <= tol)).astype(
                            np.int32
                        )
                if p["confl_round"] > 0:
                    st_ = p["confl_round"]
                    with np.errstate(invalid="ignore"):
                        cnt += (np.abs(lev - np.round(lev / st_) * st_) <= tol).astype(np.int32)
                e &= cnt >= p["confl_min"]
        # trade direction: "with" = long on an up-pierce, short on a down-pierce
        if dr == "with":
            lg, sh, lg_lv, sh_lv = e_up, e_dn, hi, lo
        else:
            lg, sh, lg_lv, sh_lv = e_dn, e_up, lo, hi
        lg = lg & lok
        sh = sh & sok
        if mode == "level":
            stop_l = np.where(lg & np.isnan(stop_l), lg_lv - buf, stop_l)
            stop_s = np.where(sh & np.isnan(stop_s), sh_lv + buf, stop_s)
        elif mode == "bar":
            stop_l = np.where(lg & np.isnan(stop_l), l - buf, stop_l)
            stop_s = np.where(sh & np.isnan(stop_s), h + buf, stop_s)
        longs |= lg
        shorts |= sh
    if mode == "atr":
        return Setup(longs, shorts)
    return Setup(longs, shorts, stop_long=stop_l, stop_short=stop_s)


@register_setup("f1_level_event", EVENT_DEFAULTS)
def f1_level_event(bars, ctx, p):
    """Break / sweep / approach of a reference level (prior day / week / month, Asia or London
    range, swing, equal-high pool), traded with or against the pierced direction."""
    return _event_setup(bars, ctx, p, _family, list(p["levels"]))


ROUND_DEFAULTS: dict = {**EVENT_DEFAULTS, "levels": ["rn"], "step": 10.0}


@register_setup("f1_round_event", ROUND_DEFAULTS)
def f1_round_event(bars, ctx, p):
    """Break / sweep / approach of the round number ($ ``step``) just above / below the previous
    close, traded with or against the pierced direction."""

    def fam(name, bars_, p_, h, l, c, a, cache):
        if name == "rn":
            key = ("rn", float(p_["step"]))
            if key not in cache:
                rn = round_number_distances(shift(c, 1), float(p_["step"]))
                cache[key] = (rn.level_above, rn.level_below)
            return cache[key]
        return _family(name, bars_, p_, h, l, c, a, cache)

    return _event_setup(bars, ctx, p, fam, ["rn"])


@register_setup("f1_level_event2", {**EVENT_DEFAULTS, "plc_frac": 0.25})
def f1_level_event2(bars, ctx, p):
    """f1_level_event plus the event "pierce" (any trade beyond the level from the near side) and
    the placebo family "pdx" (prior-day levels moved by ``plc_frac`` of the prior-day range)."""
    return _event_setup(bars, ctx, p, _family, list(p["levels"]))


@register_setup("f1_round_event2", {**ROUND_DEFAULTS, "step_offset": 0.0})
def f1_round_event2(bars, ctx, p):
    """f1_round_event with levels at ``k * step + step_offset`` (a nonzero offset is a placebo:
    equally spaced arbitrary levels that are not round numbers)."""

    def fam(name, bars_, p_, h, l, c, a, cache):
        if name == "rn":
            key = ("rn", float(p_["step"]), float(p_["step_offset"]))
            if key not in cache:
                off = float(p_["step_offset"])
                rn = round_number_distances(shift(c, 1) - off, float(p_["step"]))
                cache[key] = (rn.level_above + off, rn.level_below + off)
            return cache[key]
        return _family(name, bars_, p_, h, l, c, a, cache)

    return _event_setup(bars, ctx, p, fam, ["rn"])


@register_setup("f1_leg_wrap", {"base": "f1_level_event", "leg": "long"})
def f1_leg_wrap(bars, ctx, p):
    """Run another registered F1 setup (``base``) with its parameters in ``p`` and keep only the
    long or only the short signals (``leg``): used for the long-only / short-only robustness legs."""
    from rizalgo.strategies.events import SETUPS

    spec = SETUPS[p["base"]]
    su = spec.fn(bars, ctx, {**spec.defaults, **p})
    z = np.zeros(len(bars), bool)
    if p["leg"] == "long":
        su.short = z
    else:
        su.long = z
    return su


# --------------------------------------------------------------------------- range events


def _range_events(h, l, c, hi, lo, valid, k, cross):
    """Break and fail events of a range [lo, hi] (per-bar levels) on bars where ``valid``.

    break_*: close beyond the range (``cross``: only the first close beyond, previous close not
             beyond). fail_*: the bar's high (low) went beyond the level within the last ``k``
             bars (this bar included), this bar closes back inside, and it is the first such
             close (its own high beyond the level, or the previous close beyond it).
    """
    pc = shift(c, 1)
    with np.errstate(invalid="ignore"):
        bu = valid & (c > hi)
        bd = valid & (c < lo)
        if cross:
            bu &= pc <= hi
            bd &= pc >= lo
        xu = (valid & (h > hi)).astype(np.int64)
        xd = (valid & (l < lo)).astype(np.int64)
        cu, cd = np.cumsum(xu), np.cumsum(xd)
        rec_u = (cu - np.concatenate([np.zeros(k, np.int64), cu[:-k]])) > 0
        rec_d = (cd - np.concatenate([np.zeros(k, np.int64), cd[:-k]])) > 0
        fu = valid & rec_u & (c <= hi) & ((h > hi) | (pc > hi))
        fd = valid & rec_d & (c >= lo) & ((l < lo) | (pc < lo))
    return bu, bd, fu, fd


def _range_stops(mode, hi, lo, a, buf_atr):
    if mode == "range":
        return lo, hi  # stop for long = range low, for short = range high
    if mode == "mid":
        m = 0.5 * (hi + lo)
        return m, m
    return None, None


ASIA_DEFAULTS: dict = {
    **FILTER_DEFAULTS,
    "london_start": 8.0,
    "london_end": 11.0,
    "max_age_hours": 9.0,
    "mode": "break",  # "break" | "fade" (against a break) | "fail" (Judas swing)
    "cross": False,
    "break_exc_atr": 0.0,
    "fail_bars": 6,
    "rank_n": 60,  # compare the range with the previous rank_n Asian ranges
    "rank_lo": None,  # share of previous ranges that are <= this one (0..1)
    "rank_hi": None,
    "stop_mode": "range",  # "range" | "mid" | "atr" | "bar" | "ext" (running extreme, fail only)
    "stop_k_atr": 0.2,
    "max_trades_per_day": 1,
}


def _range_rank(completed, rng, n_prev):
    """Share of the previous ``n_prev`` completed ranges that are <= the latest completed one,
    forward-filled to every bar (NaN until 10 ranges exist). Only past completions are used."""
    n = len(rng)
    idx = np.flatnonzero(completed & np.isfinite(rng))
    vals = rng[idx]
    r = np.full(len(idx), np.nan)
    for k in range(len(idx)):
        prev = vals[max(0, k - n_prev) : k]
        if len(prev) >= 10:
            r[k] = float((prev <= vals[k]).mean())
    pos = np.searchsorted(idx, np.arange(n), side="right") - 1
    out = np.full(n, np.nan)
    ok = pos >= 0
    out[ok] = r[pos[ok]]
    return out


def _range_setup(bars, p, h, l, c, a, hi, lo, valid, lok, sok, group, mode):
    n = len(c)
    bu, bd, fu, fd = _range_events(h, l, c, hi, lo, valid, int(p["fail_bars"]), bool(p["cross"]))
    exc = p.get("break_exc_atr", 0.0) * a
    with np.errstate(invalid="ignore"):
        bu &= (c - hi) >= exc
        bd &= (lo - c) >= exc
    if mode == "break":
        lg, sh = bu, bd
    elif mode == "fade":
        lg, sh = bd, bu
    else:  # fail: price went beyond and came back -> trade toward the other side
        lg, sh = fd, fu
    lg = lg & lok
    sh = sh & sok
    sm = p["stop_mode"]
    if sm == "bar":
        buf = p["stop_k_atr"] * a
        return Setup(lg, sh, stop_long=l - buf, stop_short=h + buf)
    if sm == "ext" and mode == "fail":
        run_hi = _group_cum(h, group, 1)
        run_lo = _group_cum(l, group, -1)
        buf = p["stop_k_atr"] * a
        return Setup(lg, sh, stop_long=run_lo - buf, stop_short=run_hi + buf)
    if sm in ("range", "mid"):
        if mode == "break":
            sl_, ss_ = _range_stops(sm, hi, lo, a, 0)
        elif mode == "fade":  # long after a down-break: stop below the broken low
            ex = p["stop_k_atr"] * a
            if sm == "range":
                sl_, ss_ = lo - ex, hi + ex
            else:
                m = 0.5 * (hi + lo)
                sl_, ss_ = m, m
        else:  # fail: stop beyond the opposite side would be huge; use the range side that failed
            ex = p["stop_k_atr"] * a
            sl_, ss_ = lo - ex, hi + ex
        return Setup(lg, sh, stop_long=sl_, stop_short=ss_)
    return Setup(lg, sh)


@register_setup("f1_asia_range", ASIA_DEFAULTS)
def f1_asia_range(bars, ctx, p):
    """Tokyo-session range vs the London open: break (close beyond), fade of the break, or fail
    (traded beyond the range, closed back inside -> trade back through it), with optional
    conditioning on how wide the Asian range was relative to the previous ``rank_n`` ranges."""
    _, h, l, c = bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c
    a = atr(h, l, c, int(p["atr_len"]))
    st = ASIA.stats(bars)
    fresh = (st.bars_since >= 0) & (st.bars_since * _bar_hours(bars) <= p["max_age_hours"])
    lon = in_window(bars.ts, LONDON_TZ, p["london_start"], p["london_end"])
    hi, lo = st.prev_high, st.prev_low
    valid = fresh & lon
    if p["rank_lo"] is not None or p["rank_hi"] is not None:
        rk = _range_rank(st.completed, hi - lo, int(p["rank_n"]))
        with np.errstate(invalid="ignore"):
            if p["rank_lo"] is not None:
                valid &= rk >= p["rank_lo"]
            if p["rank_hi"] is not None:
                valid &= rk <= p["rank_hi"]
    lok, sok = _filters(bars, p, h, l, c, a)
    return _range_setup(bars, p, h, l, c, a, hi, lo, valid, lok, sok, st.prev_occ, p["mode"])


ORB_DEFAULTS: dict = {
    **FILTER_DEFAULTS,
    "tz": NY,
    "start_hour": 9.5,
    "minutes": 30,
    "trade_end_hour": 15.5,
    "mode": "break",  # "break" | "fade" | "fail"
    "cross": True,
    "break_exc_atr": 0.0,
    "fail_bars": 6,
    "rng_pd_min": None,  # opening-range size / previous-day range
    "rng_pd_max": None,
    "ovn_dir": 0,  # +1 trade only WITH the move from yesterday's close to the OR open, -1 against
    "ovn_thr": 0.0,  # ... when that move exceeds this share of yesterday's range
    "stop_mode": "range",
    "stop_k_atr": 0.2,
    "max_trades_per_day": 1,
}


@register_setup("f1_orb", ORB_DEFAULTS)
def f1_orb(bars, ctx, p):
    """Opening-range break / fade / fail for a clock window (tz, start_hour, minutes), traded
    until ``trade_end_hour``; optional conditioning on range size and the overnight move."""
    _, h, l, c = bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c
    a = atr(h, l, c, int(p["atr_len"]))
    orr = opening_range(bars, p["tz"], p["start_hour"], int(p["minutes"]))
    end = p["start_hour"] + p["minutes"] / 60.0
    win = in_window(bars.ts, p["tz"], end, p["trade_end_hour"])
    hi, lo = orr.or_high, orr.or_low
    valid = orr.today & win
    pl = prev_day_levels(bars)
    pdr = pl.prev_high - pl.prev_low
    with np.errstate(invalid="ignore", divide="ignore"):
        rng = (hi - lo) / pdr
        if p["rng_pd_min"] is not None:
            valid &= rng >= p["rng_pd_min"]
        if p["rng_pd_max"] is not None:
            valid &= rng <= p["rng_pd_max"]
        ovn = (orr.or_open - pl.prev_close) / pdr
    lok, sok = _filters(bars, p, h, l, c, a)
    if p["ovn_dir"]:
        with np.errstate(invalid="ignore"):
            lok &= (ovn * p["ovn_dir"]) >= p["ovn_thr"]
            sok &= (-ovn * p["ovn_dir"]) >= p["ovn_thr"]
    group = np.cumsum(orr.complete.astype(np.int64))  # id of the latest completed range
    return _range_setup(bars, p, h, l, c, a, hi, lo, valid, lok, sok, group, p["mode"])
