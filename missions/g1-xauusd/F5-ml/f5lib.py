"""F5 (machine learning) library for mission g1-xauusd.  Discovery data only.

Contents
--------
F5Provider        discovery provider wrapper that adds point-in-time cross-asset arrays
                  (``aux["eur_c"]``, ``aux["spx_c"]``: close of the latest 15-minute EURUSD /
                  US500 bar that had CLOSED by the traded bar's close).  Exposes ``.end``.
build_events      first-close-beyond-a-level events (prior day, prior week, London opening range,
                  round numbers), trailing features at each event, and the simulated outcome of
                  the continuation trade (entry next open, stop, flat 16:30 NY) used as the label.
walk-forward      calendar refits, labels only from events whose trade had ended before the refit.
f5_meta           registered EventStrategy setup: the events a walk-forward model selects.

Everything that feeds a decision at bar i uses bars 0..i only; ``check_causality.py`` verifies that
by truncating ALL inputs (gold, EURUSD, US500) and comparing the signals on the common prefix.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from numba import njit

from rizalgo import lab
from rizalgo.core.types import FREQ_SECONDS, NS_PER_DAY, NS_PER_SEC, BarData
from rizalgo.features.levels import (
    LI_BREAK_DOWN,
    LI_BREAK_UP,
    level_interactions,
    opening_range,
    prev_day_levels,
    prev_month_levels,
    prev_week_levels,
    round_number_distances,
)
from rizalgo.features.rolling import atr, log_returns, rolling_std, shift
from rizalgo.features.sessions import (
    LONDON_TZ,
    NY,
    bar_ns_of,
    local_clock,
    session_stats_arrays,
    trading_day,
    weekday_of_day,
)
from rizalgo.features.structure import (
    market_structure,
    on_timeframe,
    range_compression,
    trend_regime,
    vol_rank,
)
from rizalgo.strategies.events import Setup, register_setup
from rizalgo.validation.evaluate import MarketData

MISSION = "g1-xauusd"
HERE = Path(__file__).parent
COST_EXTRA = 0.13  # commission 0.07 + slippage 0.06 per ounce round trip (the spread is in bid/ask)


# =============================================================================== provider
def _asof_close(my_ts, my_bar_ns, ref: BarData, ref_bar_ns) -> np.ndarray:
    """Close of the latest reference bar whose close time is <= this bar's close time."""
    idx = np.searchsorted(ref.ts + ref_bar_ns, my_ts + my_bar_ns, side="right") - 1
    out = np.full(len(my_ts), np.nan)
    ok = idx >= 0
    out[ok] = ref.mid_c[idx[ok]]
    return out


class F5Provider:
    """Wraps the mission's discovery provider and adds ``eur_c`` / ``spx_c`` to XAUUSD ``aux``.

    ``cut_ts`` (ns) truncates gold AND both reference series at that bar-open time, used by the
    causality check to prove that nothing after the cut influences earlier signals.
    """

    def __init__(self, cut_ts: int | None = None):
        self.base = lab.discovery_provider(MISSION)
        self.start = self.base.start
        self.end = self.base.end
        assert str(self.end) <= "2021-12-31", self.end
        self.cut_ts = cut_ts
        self._cache: dict = {}

    def full(self, symbol, freq, token):  # pragma: no cover
        raise RuntimeError("F5 never opens the lockbox")

    def unlock(self, symbols, chash, reason):  # pragma: no cover
        raise RuntimeError("F5 never opens the lockbox")

    def data_hash(self, symbols):
        return self.base.data_hash(symbols)

    def _bars(self, symbol, freq) -> MarketData:
        md = self.base.dev(symbol, freq)
        if self.cut_ts is not None:
            k = int(np.searchsorted(md.bars.ts, self.cut_ts, side="left"))
            md = md.truncated(k)
        return md

    def dev(self, symbol: str, freq: str) -> MarketData:
        key = (symbol, freq)
        if key in self._cache:
            return self._cache[key]
        md = self._bars(symbol, freq)
        if symbol == "XAUUSD":
            aux = dict(md.aux)
            bn = FREQ_SECONDS[freq] * NS_PER_SEC
            for name, ref in (("eur_c", "EURUSD"), ("spx_c", "US500")):
                r = self._bars(ref, "15m").bars
                aux[name] = _asof_close(md.bars.ts, bn, r, 900 * NS_PER_SEC)
            md = MarketData(md.bars, md.inst, md.costs, md.q2a, aux, md.carry)
        self._cache[key] = md
        return md


_PROV = None


def provider() -> F5Provider:
    global _PROV
    if _PROV is None:
        _PROV = F5Provider()
    return _PROV


# =============================================================================== helpers
@njit(cache=True)
def _prior_touch_count(h, l, day, level, mask):
    """For bars where ``mask`` is set: number of EARLIER bars of the same trading day whose range
    contained this bar's level value (only past bars are scanned).  Same as the F1 helper."""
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


def _ffill(x: np.ndarray) -> np.ndarray:
    idx = np.where(np.isfinite(x), np.arange(len(x)), -1)
    np.maximum.accumulate(idx, out=idx)
    out = np.where(idx >= 0, x[np.maximum(idx, 0)], np.nan)
    return out


def _aux(aux: dict, key: str, n: int) -> np.ndarray:
    """Cross-asset array, or all-NaN when the provider does not supply it (rule-only strategies
    do not need it; the cross-asset features are then NaN)."""
    v = aux.get(key) if aux else None
    return np.full(n, np.nan) if v is None else np.asarray(v, float)


def _lag_ret(x: np.ndarray, k: int) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.log(x / shift(x, k))
    r[~np.isfinite(r)] = np.nan
    return r


def _nan_rolling_std(r: np.ndarray, w: int) -> np.ndarray:
    """Rolling std that treats NaN as 0 (so a NaN cannot poison the running sums)."""
    return rolling_std(np.nan_to_num(r, nan=0.0), w)


def har_daily_vol(bars: BarData, train: int = 500, refit: int = 21, min_rows: int = 120):
    """HAR-style forecast of the next trading day's close-to-close volatility (decimal).

    Copied from F3 (``missions/g1-xauusd/F3-trend-vol/strategies.py``), where it was shown to be
    prefix-invariant.  RV per trading day = sum of squared bar log returns; features at completed
    day t: log RV[t], mean of last 5, mean of last 22; target log RV[t+1]; OLS refit every
    ``refit`` days on the trailing ``train`` completed days.  The value for bar i is the forecast
    for ITS OWN trading day made from days BEFORE it.  Returns (forecast, rv22 vol, ewma vol).
    """
    n = len(bars)
    td = trading_day(bars.ts)
    days, first, inv = np.unique(td, return_index=True, return_inverse=True)
    nd = len(days)
    r = log_returns(bars.mid_c)
    rv = np.add.reduceat(r * r, first)
    cnt = np.diff(np.append(first, n))
    bpd = 86400.0 / FREQ_SECONDS[bars.freq]
    good = (cnt >= 0.5 * bpd) & (rv > 0)
    lrv = np.where(good, np.log(np.maximum(rv, 1e-14)), np.nan)
    idx = np.where(~np.isnan(lrv), np.arange(nd), -1)
    np.maximum.accumulate(idx, out=idx)
    lrv_f = np.where(idx >= 0, lrv[np.maximum(idx, 0)], np.nan)
    x1 = lrv_f
    x5 = np.full(nd, np.nan)
    x22 = np.full(nd, np.nan)
    cs = np.cumsum(np.where(np.isnan(lrv_f), 0.0, lrv_f))
    cn = np.cumsum(~np.isnan(lrv_f))
    for t in range(nd):
        if t >= 21 and cn[t] - cn[t - 22] == 22:
            x22[t] = (cs[t] - cs[t - 22]) / 22.0
            x5[t] = (cs[t] - cs[t - 5]) / 5.0
    fvol_day = np.full(nd, np.nan)
    rv22_day = np.full(nd, np.nan)
    ew_day = np.full(nd, np.nan)
    coef = None
    s2 = 0.0
    rv_f = np.where(np.isnan(lrv_f), np.nan, np.exp(lrv_f))
    lam = 0.94
    ew = np.nan
    for k in range(1, nd):
        t = k - 1
        if not np.isnan(rv_f[t]):
            ew = rv_f[t] if np.isnan(ew) else lam * ew + (1 - lam) * rv_f[t]
        ew_day[k] = np.sqrt(ew) if not np.isnan(ew) else np.nan
        if t >= 21 and cn[t] - cn[t - 22] == 22:
            rv22_day[k] = np.sqrt(np.exp(lrv_f[t - 21 : t + 1]).mean())
        if t % refit == 0 or coef is None:
            lo = max(21, t - train)
            rows = np.arange(lo, t)
            if len(rows):
                X = np.column_stack([np.ones(len(rows)), x1[rows], x5[rows], x22[rows]])
                y = x1[rows + 1]
                m = np.isfinite(X).all(axis=1) & np.isfinite(y)
                if m.sum() >= min_rows:
                    c_, *_ = np.linalg.lstsq(X[m], y[m], rcond=None)
                    res = y[m] - X[m] @ c_
                    coef = c_
                    s2 = float(res.var())
        if coef is not None and np.isfinite([x1[t], x5[t], x22[t]]).all():
            pred = coef[0] + coef[1] * x1[t] + coef[2] * x5[t] + coef[3] * x22[t]
            fvol_day[k] = np.sqrt(np.exp(pred + 0.5 * s2))
    return fvol_day[inv], rv22_day[inv], ew_day[inv]


def daily_atr(bars: BarData, n_days: int = 14):
    """Mean true range of the previous ``n_days`` completed trading days (price units), plus the
    previous day's range, per bar.  Day k uses days < k only."""
    td = trading_day(bars.ts)
    days, first, inv = np.unique(td, return_index=True, return_inverse=True)
    nd = len(days)
    cnt = np.diff(np.append(first, len(td)))
    H = np.maximum.reduceat(bars.mid_h, first)
    L = np.minimum.reduceat(bars.mid_l, first)
    last = np.append(first[1:], len(td)) - 1
    C = bars.mid_c[last]
    pc = np.concatenate([[np.nan], C[:-1]])
    tr = np.maximum(H - L, np.maximum(np.abs(H - pc), np.abs(L - pc)))
    tr[0] = H[0] - L[0]
    full = cnt >= 0.5 * (86400 // (FREQ_SECONDS[bars.freq]))
    tr = np.where(full, tr, np.nan)
    out = np.full(nd, np.nan)
    prng = np.full(nd, np.nan)
    for k in range(1, nd):
        w = tr[max(0, k - n_days) : k]
        w = w[np.isfinite(w)]
        if len(w) >= max(5, n_days // 2):
            out[k] = w.mean()
        if np.isfinite(tr[k - 1]):
            prng[k] = H[k - 1] - L[k - 1]
    return out[inv], prng[inv]


# =============================================================================== labels
@njit(cache=True)
def _simulate_outcomes(bid_o, bid_h, bid_l, ask_o, ask_h, ask_l, bid_c, ask_c, idx, dirn, dist,
                       hc, lday, flat_hour, cost_extra, target_r):
    """Outcome of the continuation trade for each event, following EventStrategy's market-entry
    rules: decision at close of bar i, entry at the next open (ask for long, bid for short), stop
    ``dist[k]`` from the close-side reference (ask close for long, bid close for short), stop checked from the entry bar on (stop
    wins; gap fills at the open), flat at the open of the bar after the first bar closing at or
    after ``flat_hour`` (or after the local date changes).  Returns exit bar, exit price, reason
    (1 stop, 8 time, 0 unknown), pnl per ounce net of ``cost_extra``, and R = pnl / stop distance.
    """
    m = len(idx)
    n = len(bid_o)
    exit_j = np.full(m, -1, np.int64)
    exit_px = np.full(m, np.nan)
    reason = np.zeros(m, np.int8)
    pnl = np.full(m, np.nan)
    rr = np.full(m, np.nan)
    for k in range(m):
        i = idx[k]
        s = dirn[k]
        j0 = i + 1
        if j0 >= n or not (dist[k] > 0.0):
            continue
        ref = ask_c[i] if s > 0 else bid_c[i]
        d = dist[k]
        sp = ref - s * d
        tp = ref + s * target_r * d if target_r > 0.0 else np.nan
        epx = ask_o[j0] if s > 0 else bid_o[j0]
        eday = lday[j0]
        j = j0
        done = False
        while j < n:
            if s > 0:
                if bid_l[j] <= sp:
                    exit_px[k] = min(sp, bid_o[j])
                    reason[k] = 1
                    exit_j[k] = j
                    done = True
                    break
            else:
                if ask_h[j] >= sp:
                    exit_px[k] = max(sp, ask_o[j])
                    reason[k] = 1
                    exit_j[k] = j
                    done = True
                    break
            if not np.isnan(tp):
                if (s > 0 and bid_h[j] > tp) or (s < 0 and ask_l[j] < tp):
                    exit_px[k] = tp
                    reason[k] = 4
                    exit_j[k] = j
                    done = True
                    break
            if hc[j] >= flat_hour or lday[j] != eday:
                if j + 1 < n:
                    exit_px[k] = bid_o[j + 1] if s > 0 else ask_o[j + 1]
                    reason[k] = 8
                    exit_j[k] = j + 1
                    done = True
                break
            j += 1
        if done:
            pnl[k] = s * (exit_px[k] - epx) - cost_extra
            rr[k] = pnl[k] / d
    return exit_j, exit_px, reason, pnl, rr


@njit(cache=True)
def _remaining_move_k(mid_h, mid_l, mid_o, mid_c, idx, dirn, hc, lday, flat_hour):
    m = len(idx)
    n = len(mid_h)
    rng = np.full(m, np.nan)
    cont = np.full(m, np.nan)
    for k in range(m):
        i = idx[k]
        j0 = i + 1
        if j0 >= n:
            continue
        eday = lday[j0]
        hi = -1e300
        lo = 1e300
        j = j0
        found = False
        while j < n:
            hi = max(hi, mid_h[j])
            lo = min(lo, mid_l[j])
            if hc[j] >= flat_hour or lday[j] != eday:
                if j + 1 < n:
                    found = True
                    cont[k] = dirn[k] * (mid_o[j + 1] - mid_c[i])
                break
            j += 1
        if found:
            rng[k] = hi - lo
    return rng, cont


def _remaining_move(bars, idx, dirn, hc, lday, flat_hour, atr_d):
    """Range (max high - min low) of the rest of the holding window and the signed move from the
    event close to the flat-time open, in units of the previous-14-day ATR.  Labels only."""
    rng, cont = _remaining_move_k(bars.mid_h, bars.mid_l, bars.mid_o, bars.mid_c, idx,
                                  dirn.astype(np.int64), hc, lday, flat_hour)
    return rng / atr_d, cont / atr_d


# =============================================================================== events
EVENT_DEFAULTS = {
    "families": ["pd", "pw", "pm", "orb", "rn10", "rn20", "rn50", "rn100"],
    "max_prior": 3,  # events with at most this many earlier touches of the level today
    "sess_lo": 0.0,  # decision bar CLOSES in [sess_lo, sess_hi) New York hours
    "sess_hi": 16.5,
    "stop_k": 1.0,  # protective stop = stop_k * (mean true range of the previous 14 trading days)
    "flat_hour": 16.5,  # flat at this New York hour
    "target_r": 0.0,  # take-profit at this multiple of the stop distance (0 = none)
}

FEATURE_GROUPS = {
    "break": ["exc_max", "exc_min", "n_flags", "bar_range_atr", "body_frac", "close_loc",
              "move_1h_atr", "vol_ratio_bar", "touch_min", "touch_max", "dir"],
    "flags": ["f_pd", "f_pw", "f_pm", "f_orb", "f_rn10", "f_rn20", "f_rn50", "f_rn100"],
    "time": ["hour", "weekday", "hours_since_day_open"],
    "vol": ["har_over_atrd", "atr15_over_atrd", "volrank_20d", "compress", "pd_range_atrd",
            "day_range_atrd", "asia_range_atrd", "rv1h_over_har", "atrd_over_price_bp",
            "har_bp"],
    "level": ["dist_rn10_atrd", "dist_rn50_atrd", "dist_pw_atrd", "dist_pm_atrd",
              "pos_pw_range", "pos_cur_week", "pos_pm_range", "pos_pd_range"],
    "trend": ["ret_day_atrd", "ret_ovn_atrd", "pd_dir", "pw_dir", "trend_1h", "trend_4h",
              "ms_trend", "ms_seq", "mom_16", "mom_96", "mom_480", "mom_2400"],
    "xasset": ["eur_1h", "eur_day", "spx_1h", "spx_day", "eur_corr_5d"],
    "hist": ["n_prev_events", "n_prev_same_dir", "mins_since_prev_event"],
}
ALL_FEATURES = [f for g in FEATURE_GROUPS.values() for f in g]
FLAG_NAMES = ["pd", "pw", "pm", "orb", "rn10", "rn20", "rn50", "rn100"]


def _levels_for_family(name, bars, h, l, c, cache):
    if name == "pd":
        lv = prev_day_levels(bars)
        return lv.prev_high, lv.prev_low
    if name == "pw":
        lv = prev_week_levels(bars)
        return lv.prev_high, lv.prev_low
    if name == "pm":
        lv = prev_month_levels(bars)
        return lv.prev_high, lv.prev_low
    if name == "orb":
        orr = opening_range(bars, LONDON_TZ, 8.0, 30)
        lh, _, _ = local_clock(bars.ts, LONDON_TZ)
        w = orr.today & (lh >= 8.5) & (lh < 12.0)
        return np.where(w, orr.or_high, np.nan), np.where(w, orr.or_low, np.nan)
    if name.startswith("rn"):
        step = float(name[2:])
        rn = round_number_distances(shift(c, 1), step)
        return rn.level_above, rn.level_below
    raise ValueError(name)


class EventSet:
    """Events and everything known about them.  Arrays are aligned and sorted by decision bar."""

    pass


def _per_bar_context(bars: BarData, aux: dict):
    """Per-bar causal arrays shared by event features."""
    ts = bars.ts
    n = len(bars)
    bn = bar_ns_of(bars)
    o, h, l, c = bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c
    a = atr(h, l, c, 14)
    pdl = prev_day_levels(bars)
    pwl = prev_week_levels(bars)
    pml = prev_month_levels(bars)
    td = trading_day(ts)
    hc = local_clock(ts + bn, NY)[0]
    ho = local_clock(ts, NY)[0]
    day_c = local_clock(ts + bn, NY)[2]
    atr_d, pd_rng = daily_atr(bars)
    har, _, _ = har_daily_vol(bars)
    r = log_returns(c)
    sd1 = rolling_std(r, 96 * 20)  # per-bar vol, 20 days
    ctx = dict(ts=ts, n=n, bn=bn, a=a, pdl=pdl, pwl=pwl, pml=pml, td=td, hc=hc, ho=ho,
               day_c=day_c, atr_d=atr_d, pd_rng=pd_rng, har=har, r=r, sd1=sd1)
    return ctx


def build_events(bars: BarData, aux: dict, p: dict) -> EventSet:
    """Detect events, compute features and label outcomes.  Cached by the caller."""
    q = {**EVENT_DEFAULTS, **{k: v for k, v in p.items() if k in EVENT_DEFAULTS}}
    X = _per_bar_context(bars, aux)
    ts, n, a, td = X["ts"], X["n"], X["a"], X["td"]
    o, h, l, c = bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c
    hc = X["hc"]
    fams = list(q["families"])
    up_flags = {}
    dn_flags = {}
    exc_up = {}
    exc_dn = {}
    tch_up = {}
    tch_dn = {}
    for nm in fams:
        hi, lo = _levels_for_family(nm, bars, h, l, c, None)
        ui = level_interactions(h, l, c, hi, td)
        di = level_interactions(h, l, c, lo, td)
        e_up = ui.code == LI_BREAK_UP
        e_dn = di.code == LI_BREAK_DOWN
        if nm == "orb":  # the opening range itself touches its own levels: use "first break today"
            e_up &= _first_in_group(e_up, td)
            e_dn &= _first_in_group(e_dn, td)
            pu = np.zeros(n, np.int32)
            pdn = np.zeros(n, np.int32)
        else:
            pu = _prior_touch_count(h, l, td, hi, e_up)
            pdn = _prior_touch_count(h, l, td, lo, e_dn)
            if q["max_prior"] is not None:
                e_up &= pu <= q["max_prior"]
                e_dn &= pdn <= q["max_prior"]
        up_flags[nm], dn_flags[nm] = e_up, e_dn
        tch_up[nm], tch_dn[nm] = pu, pdn
        with np.errstate(invalid="ignore"):
            exc_up[nm] = np.where(e_up, c - hi, np.nan)
            exc_dn[nm] = np.where(e_dn, lo - c, np.nan)
    any_up = np.zeros(n, bool)
    any_dn = np.zeros(n, bool)
    for nm in fams:
        any_up |= up_flags[nm]
        any_dn |= dn_flags[nm]
    sess = (hc >= q["sess_lo"]) & (hc < q["sess_hi"])
    valid = sess & np.isfinite(a) & np.isfinite(X["atr_d"]) & np.isfinite(X["pdl"].prev_high)
    ev_up = any_up & ~any_dn & valid
    ev_dn = any_dn & ~any_up & valid
    idx = np.flatnonzero(ev_up | ev_dn)
    dirn = np.where(ev_up[idx], 1, -1).astype(np.int64)
    m = len(idx)
    E = EventSet()
    E.idx, E.dir, E.ts = idx, dirn, ts[idx]
    E.n_bars = n
    # ---------------------------------------------------------------- labels
    ex_j, ex_px, reason, pnl, rr = _simulate_outcomes(
        bars.bid_o, bars.bid_h, bars.bid_l, bars.ask_o, bars.ask_h, bars.ask_l, bars.bid_c,
        bars.ask_c, idx, dirn, float(q["stop_k"]) * X["atr_d"][idx], hc, X["day_c"],
        float(q["flat_hour"]), COST_EXTRA, float(q["target_r"]),
    )
    E.rem_range, E.cont_ret = _remaining_move(bars, idx, dirn, hc, X["day_c"], float(q["flat_hour"]),
                                              X["atr_d"][idx])
    E.R = rr
    E.pnl = pnl
    E.exit_j = ex_j
    E.reason = reason
    big = np.iinfo(np.int64).max
    E.label_end = np.where(ex_j >= 0, ts[np.maximum(ex_j, 0)] + X["bn"], big)
    # ---------------------------------------------------------------- features
    sgn = dirn.astype(float)
    F: dict[str, np.ndarray] = {}
    atr_d = X["atr_d"]
    with np.errstate(divide="ignore", invalid="ignore"):
        # flags and break geometry
        for nm in FLAG_NAMES:
            if nm in fams:
                F["f_" + nm] = np.where(ev_up[idx], up_flags[nm][idx], dn_flags[nm][idx]).astype(float)
            else:
                F["f_" + nm] = np.zeros(m)
        F["n_flags"] = sum(F["f_" + nm] for nm in FLAG_NAMES)
        exc_stack = np.vstack([np.where(ev_up[idx], exc_up[nm][idx], exc_dn[nm][idx]) for nm in fams])
        with np.errstate(all="ignore"):
            F["exc_max"] = np.nanmax(exc_stack, axis=0) / a[idx]
            F["exc_min"] = np.nanmin(exc_stack, axis=0) / a[idx]
        pa = shift(a, 1)
        F["bar_range_atr"] = (h - l)[idx] / pa[idx]
        rng = (h - l)[idx]
        F["body_frac"] = sgn * (c - o)[idx] / rng
        F["close_loc"] = np.where(sgn > 0, (c - l)[idx] / rng, (h - c)[idx] / rng)
        F["move_1h_atr"] = sgn * (c[idx] - shift(c, 4)[idx]) / a[idx]
        vol = bars.volume.astype(float)
        vm = np.convolve(vol, np.ones(96) / 96, mode="full")[:n]  # trailing 96-bar mean (incl. i)
        F["vol_ratio_bar"] = vol[idx] / vm[idx]
        tstack = np.vstack([np.where(ev_up[idx], np.where(up_flags[nm][idx], tch_up[nm][idx], np.nan),
                                     np.where(dn_flags[nm][idx], tch_dn[nm][idx], np.nan))
                            for nm in fams])
        with np.errstate(all="ignore"):
            F["touch_min"] = np.nanmin(tstack, axis=0)
            F["touch_max"] = np.nanmax(tstack, axis=0)
        F["dir"] = sgn
        # time
        F["hour"] = X["hc"][idx]
        F["weekday"] = weekday_of_day(td)[idx].astype(float)
        hl = X["ho"]
        hr_open = np.where(hl >= 18, hl - 18, hl + 6)  # hours since 18:00 NY
        F["hours_since_day_open"] = hr_open[idx]
        # volatility
        har = X["har"]
        F["har_over_atrd"] = (har * c)[idx] / atr_d[idx]
        F["har_bp"] = har[idx] * 1e4
        F["atr15_over_atrd"] = a[idx] / atr_d[idx]
        F["atrd_over_price_bp"] = atr_d[idx] / c[idx] * 1e4
        vr = vol_rank(a, 96 * 20)
        F["volrank_20d"] = vr[idx]
        F["compress"] = range_compression(h, l, 8, 96)[idx].astype(float)
        F["pd_range_atrd"] = X["pd_rng"][idx] / atr_d[idx]
        pdl, pwl, pml = X["pdl"], X["pwl"], X["pml"]
        F["day_range_atrd"] = (pdl.cur_high - pdl.cur_low)[idx] / atr_d[idx]
        st = session_stats_arrays(ts, X["bn"], o, h, l, c, NY, 20.0, 3.0)
        asia_rng = st.prev_high - st.prev_low
        F["asia_range_atrd"] = asia_rng[idx] / atr_d[idx]
        rv1h = _nan_rolling_std(X["r"], 4) * np.sqrt(4)
        F["rv1h_over_har"] = rv1h[idx] / (har[idx] / np.sqrt(96))
        # levels
        rn10 = round_number_distances(c, 10.0)
        rn50 = round_number_distances(c, 50.0)
        F["dist_rn10_atrd"] = np.where(sgn > 0, rn10.dist_above[idx], rn10.dist_below[idx]) / atr_d[idx]
        F["dist_rn50_atrd"] = np.where(sgn > 0, rn50.dist_above[idx], rn50.dist_below[idx]) / atr_d[idx]
        F["dist_pw_atrd"] = np.where(sgn > 0, (pwl.prev_high - c)[idx], (c - pwl.prev_low)[idx]) / atr_d[idx]
        F["dist_pm_atrd"] = np.where(sgn > 0, (pml.prev_high - c)[idx], (c - pml.prev_low)[idx]) / atr_d[idx]
        pos_pw = (c - pwl.prev_low) / (pwl.prev_high - pwl.prev_low)
        pos_cw = (c - pwl.cur_low) / (pwl.cur_high - pwl.cur_low)
        pos_pm = (c - pml.prev_low) / (pml.prev_high - pml.prev_low)
        pos_pd = (c - pdl.prev_low) / (pdl.prev_high - pdl.prev_low)
        for nm, v in (("pos_pw_range", pos_pw), ("pos_cur_week", pos_cw), ("pos_pm_range", pos_pm),
                      ("pos_pd_range", pos_pd)):
            F[nm] = np.where(sgn > 0, v[idx], 1.0 - v[idx])
        # trend / momentum, direction aligned
        F["ret_day_atrd"] = sgn * (c - pdl.cur_open)[idx] / atr_d[idx]
        F["ret_ovn_atrd"] = sgn * (c - pdl.prev_close)[idx] / atr_d[idx]
        F["pd_dir"] = sgn * np.sign(pdl.prev_close - pdl.prev_open)[idx]
        F["pw_dir"] = sgn * np.sign(pwl.prev_close - pwl.prev_open)[idx]
        for nm, fq in (("trend_1h", "1h"), ("trend_4h", "4h")):
            b = on_timeframe(bars, fq, lambda b_: trend_regime(
                b_.mid_c, atr(b_.mid_h, b_.mid_l, b_.mid_c, 14), 20, 5, 0.1))
            F[nm] = sgn * b[idx]
        ms = market_structure(h, l, c, 3, 3)
        F["ms_trend"] = sgn * ms.trend[idx]
        F["ms_seq"] = sgn * ms.seq_trend[idx]
        sd = X["sd1"]
        for nm, k in (("mom_16", 16), ("mom_96", 96), ("mom_480", 480), ("mom_2400", 2400)):
            F[nm] = sgn * _lag_ret(c, k)[idx] / (sd[idx] * np.sqrt(k))
        # cross asset
        for nm, key in (("eur", "eur_c"), ("spx", "spx_c")):
            xc = _ffill(_aux(aux, key, n))
            xr1 = np.nan_to_num(_lag_ret(xc, 1), nan=0.0)
            xsd = rolling_std(xr1, 96 * 20)
            r4 = _lag_ret(xc, 4)
            F[nm + "_1h"] = sgn * r4[idx] / (xsd[idx] * 2.0)
            cur_open_x = _group_first(xc, td)
            with np.errstate(all="ignore"):
                rday = np.log(xc / cur_open_x)
            F[nm + "_day"] = sgn * rday[idx] / (xsd[idx] * np.sqrt(48))
        F["eur_corr_5d"] = _rolling_corr(X["r"], np.nan_to_num(_lag_ret(_ffill(_aux(aux, "eur_c", n)), 1), nan=0.0), 96 * 5)[idx]
        # event history (earlier events today, any family)
        npe = np.zeros(m)
        nps = np.zeros(m)
        gap = np.full(m, 999.0)
        tdi = td[idx]
        for k in range(m):
            j = k - 1
            while j >= 0 and tdi[j] == tdi[k]:
                npe[k] += 1
                if dirn[j] == dirn[k]:
                    nps[k] += 1
                j -= 1
            if k > 0 and tdi[k - 1] == tdi[k]:
                gap[k] = (idx[k] - idx[k - 1]) * 15.0
        F["n_prev_events"], F["n_prev_same_dir"], F["mins_since_prev_event"] = npe, nps, gap
    for k_ in F:
        v = np.asarray(F[k_], float)
        v[~np.isfinite(v)] = np.nan
        F[k_] = v
    E.F = F
    E.names = ALL_FEATURES
    E.X = np.column_stack([F[nm] for nm in ALL_FEATURES])
    E.hc = hc[idx]
    E.exit_h = None
    return E


@njit(cache=True)
def _first_in_group(flag, g):
    """True at the first flagged element of each group (earlier bars of the group only)."""
    n = len(flag)
    out = np.zeros(n, np.bool_)
    seen = False
    gp = -(1 << 62)
    for i in range(n):
        if g[i] != gp:
            gp = g[i]
            seen = False
        if flag[i] and not seen:
            out[i] = True
            seen = True
    return out


@njit(cache=True)
def _group_first_k(x, g):
    n = len(x)
    out = np.full(n, np.nan)
    cur = np.nan
    gp = -(1 << 62)
    for i in range(n):
        if g[i] != gp:
            gp = g[i]
            cur = x[i]
        out[i] = cur
    return out


def _group_first(x, g):
    return _group_first_k(np.ascontiguousarray(x, np.float64), np.ascontiguousarray(g, np.int64))


def _rolling_corr(x: np.ndarray, y: np.ndarray, w: int) -> np.ndarray:
    def cm(v):
        cs = np.cumsum(np.concatenate([[0.0], v]))
        out = np.full(len(v), np.nan)
        out[w - 1 :] = (cs[w:] - cs[:-w]) / w
        return out

    mx, my = cm(x), cm(y)
    cov = cm(x * y) - mx * my
    vx, vy = cm(x * x) - mx * mx, cm(y * y) - my * my
    with np.errstate(all="ignore"):
        r = cov / np.sqrt(vx * vy)
    r[~np.isfinite(r)] = np.nan
    return r


# =============================================================================== caching
_EV_CACHE: dict = {}
_SC_CACHE: dict = {}


def _bars_key(bars: BarData):
    return (len(bars), int(bars.ts[0]), int(bars.ts[-1]), bars.freq)


def get_events(bars: BarData, aux: dict, p: dict) -> EventSet:
    q = {k: p[k] for k in EVENT_DEFAULTS if k in p}
    key = (_bars_key(bars), json.dumps(q, sort_keys=True, default=str))
    if key not in _EV_CACHE:
        if len(_EV_CACHE) > 6:
            _EV_CACHE.clear()
        _EV_CACHE[key] = build_events(bars, aux, p)
    return _EV_CACHE[key]


# =============================================================================== models
MODEL_DEFAULTS = {
    "model": "lgbm_reg",  # regime (continue/fade by trailing performance) | lgbm_reg | lgbm_clf | ridge | logit | range_lgbm | range_ridge | rand | none | rule
    "gate_feat": None,  # two-stage: first keep events whose feature is in the top gate_frac...
    "gate_frac": 0.5,  # ...(trailing quantile), then let the model rank them
    "feat": ["break", "flags", "time", "vol", "level", "trend", "xasset", "hist"],
    "drop_dir": True,  # never let the model see the trade direction itself
    "label": "netR",  # netR | posR | rankR | cont (no-stop move to flat time, ATR_d units) | bigC
    "big_thr": 0.5,  # bigC: the continuation to flat time exceeds this many ATR_d
    "perf_n": 50,  # trail_perf: number of completed earlier events averaged
    "shuffle_seed": None,  # control: permute the training labels (must show no edge)
    "clip_lo": -2.0,
    "clip_hi": 2.0,
    "n_est": 120,
    "lr": 0.03,
    "leaves": 4,
    "min_child": 60,
    "colsample": 0.7,
    "reg_lambda": 10.0,
    "alpha": 300.0,  # ridge penalty / inverse of logit C scaling
    "seed": 7,
    "retrain_months": 3,
    "min_train": 600,
    "max_train": 0,  # 0 = expanding window, else most recent events
    "pred_start": "2017-01-01",
    "top_frac": 1.0 / 3.0,
    "hist_n": 400,
    "min_hist": 60,
    "min_score": None,  # also require predicted value above this (netR / probability)
    "rule_feat": "har_over_atrd",
    "rule_sign": 1.0,
    "max_trades_per_day": 2,
}


def feature_columns(feat, drop_dir=True):
    cols = []
    for g in feat:
        cols += FEATURE_GROUPS[g]
    if drop_dir:
        cols = [c for c in cols if c != "dir"]
    return [ALL_FEATURES.index(c) for c in dict.fromkeys(cols)]


def make_model(p):
    kind = p["model"]
    seed = int(p["seed"])
    if kind in ("lgbm_reg", "lgbm_clf", "range_lgbm"):
        from lightgbm import LGBMClassifier, LGBMRegressor

        cls = LGBMClassifier if kind == "lgbm_clf" else LGBMRegressor
        return cls(
            n_estimators=int(p["n_est"]), learning_rate=float(p["lr"]), num_leaves=int(p["leaves"]),
            min_child_samples=int(p["min_child"]), subsample=0.7, subsample_freq=1,
            colsample_bytree=float(p["colsample"]), reg_lambda=float(p["reg_lambda"]),
            random_state=seed, n_jobs=2, deterministic=True, force_row_wise=True, verbose=-1,
        )  # fmt: skip
    if kind in ("ridge", "logit", "range_ridge"):
        from sklearn.impute import SimpleImputer
        from sklearn.linear_model import LogisticRegression, Ridge
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler

        est = Ridge(alpha=float(p["alpha"])) if kind in ("ridge", "range_ridge") else LogisticRegression(
            C=1.0 / float(p["alpha"]), max_iter=500)
        return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                             StandardScaler(), est)
    raise ValueError(kind)


def _period_id(ts_ns: np.ndarray, months: int) -> np.ndarray:
    dt = ts_ns.astype("datetime64[ns]")
    y = dt.astype("datetime64[Y]").astype(int) + 1970
    mth = dt.astype("datetime64[M]").astype(int) % 12
    return (y * 12 + mth) // months


def _period_start_ns(pid: int, months: int) -> int:
    k = pid * months
    y, mth = divmod(k, 12)
    return int(np.datetime64(f"{y:04d}-{mth + 1:02d}-01", "ns").astype(np.int64))


def event_scores(E: EventSet, p: dict, return_models: bool = False):
    """Out-of-sample score per event (NaN where no model existed).  Fixed refit calendar; the
    model for a period is fitted at the period's first instant on events whose trade had ended
    (``label_end``) before it."""
    kind = p["model"]
    m = len(E.idx)
    if kind == "none":
        return np.ones(m)
    if kind == "rand":
        u = np.random.default_rng(int(p["seed"])).random(m)
        return u
    if kind == "rule":
        j = ALL_FEATURES.index(p["rule_feat"])
        return float(p["rule_sign"]) * E.X[:, j]
    if kind in ("trail_perf", "regime"):  # realised performance of earlier, COMPLETED events
        sc = np.full(m, np.nan)
        N = int(p["perf_n"])
        R = E.R
        for k in range(m):
            done = np.flatnonzero((E.label_end[:k] < E.ts[k]) & np.isfinite(R[:k]))[-N:]
            if len(done) >= N // 2:
                sc[k] = float(p["rule_sign"]) * R[done].mean()
        return sc
    if kind in ("twostage_lgbm", "twostage_ridge"):
        return _twostage_scores(E, p)
    cols = feature_columns(p["feat"], p["drop_dir"])
    Xf = E.X[:, cols]
    if kind in ("range_lgbm", "range_ridge"):
        with np.errstate(divide="ignore", invalid="ignore"):
            y = np.log(E.rem_range)
        y[~np.isfinite(y)] = np.nan
    elif p["label"] in ("cont", "bigC"):
        y = E.cont_ret.copy()
    else:
        y = E.R.copy()
    ok_lab = np.isfinite(y)
    is_rng = kind in ("range_lgbm", "range_ridge")
    yc = y if is_rng else np.clip(y, float(p["clip_lo"]), float(p["clip_hi"]))
    is_clf = (not is_rng) and (p["model"] in ("lgbm_clf", "logit") or p["label"] in ("posR", "bigC"))
    thr_y = float(p["big_thr"]) if p["label"] == "bigC" else 0.0
    ytr = (y > thr_y).astype(float) if is_clf else yc
    months = int(p["retrain_months"])
    pid = _period_id(E.ts, months)
    start_ns = int(np.datetime64(p["pred_start"], "ns").astype(np.int64))
    scores = np.full(m, np.nan)
    models = {}
    for q_ in np.unique(pid):
        t_fit = _period_start_ns(int(q_), months)
        if t_fit < start_ns - months * 31 * NS_PER_DAY:
            continue
        use = np.flatnonzero(pid == q_)
        tr = np.flatnonzero((E.label_end < t_fit) & ok_lab)
        if len(tr) < int(p["min_train"]):
            continue
        if int(p["max_train"]) > 0:
            tr = tr[-int(p["max_train"]) :]
        if p["gate_feat"]:  # second stage trains on the events the (model-free) gate would pass
            gv = E.X[:, ALL_FEATURES.index(p["gate_feat"])]
            gthr = np.nanquantile(gv[tr], 1.0 - float(p["gate_frac"]))
            tr = tr[np.isfinite(gv[tr]) & (gv[tr] >= gthr)]
            if len(tr) < int(p["min_train"]) // 3:
                continue
        yt = ytr[tr]
        if p["label"] == "rankR" and not is_clf:
            from scipy.stats import rankdata

            yt = (rankdata(yt) / len(yt) - 0.5) * 2.0
        if p["shuffle_seed"] is not None:
            yt = np.random.default_rng([int(p["shuffle_seed"]), int(q_)]).permutation(yt)
        if is_clf and yt.min() == yt.max():
            continue
        mdl = make_model(p)
        mdl.fit(Xf[tr], yt)
        if is_clf:
            scores[use] = mdl.predict_proba(Xf[use])[:, 1]
        else:
            scores[use] = mdl.predict(Xf[use])
        models[int(q_)] = (mdl, len(tr))
    if return_models:
        return scores, models
    return scores


def _twostage_scores(E: EventSet, p: dict) -> np.ndarray:
    """Two-stage model of the continuation to flat time: stage 1 forecasts the log of the remaining
    range (ATR_d units), stage 2 forecasts the efficiency = continuation / remaining range (in
    [-1, 1]); the score is exp(stage 1) * stage 2.  Same calendar, purge and features as the
    one-stage models."""
    base = "lgbm_reg" if p["model"] == "twostage_lgbm" else "ridge"
    cols = feature_columns(p["feat"], p["drop_dir"])
    Xf = E.X[:, cols]
    with np.errstate(divide="ignore", invalid="ignore"):
        y1 = np.log(E.rem_range)
        y2 = np.clip(E.cont_ret / E.rem_range, -1.0, 1.0)
    y1[~np.isfinite(y1)] = np.nan
    y2[~np.isfinite(y2)] = np.nan
    months = int(p["retrain_months"])
    pid = _period_id(E.ts, months)
    start_ns = int(np.datetime64(p["pred_start"], "ns").astype(np.int64))
    scores = np.full(len(E.idx), np.nan)
    for q_ in np.unique(pid):
        t_fit = _period_start_ns(int(q_), months)
        if t_fit < start_ns - months * 31 * NS_PER_DAY:
            continue
        use = np.flatnonzero(pid == q_)
        tr = np.flatnonzero((E.label_end < t_fit) & np.isfinite(y1) & np.isfinite(y2))
        if len(tr) < int(p["min_train"]):
            continue
        if int(p["max_train"]) > 0:
            tr = tr[-int(p["max_train"]) :]
        m1 = make_model({**p, "model": base})
        m1.fit(Xf[tr], y1[tr])
        yt2 = y2[tr]
        if p["shuffle_seed"] is not None:
            yt2 = np.random.default_rng([int(p["shuffle_seed"]), int(q_)]).permutation(yt2)
        m2 = make_model({**p, "model": base})
        m2.fit(Xf[tr], yt2)
        scores[use] = np.exp(m1.predict(Xf[use])) * m2.predict(Xf[use])
    return scores


def select_events(E: EventSet, scores: np.ndarray, p: dict) -> np.ndarray:
    if p["model"] == "regime":  # trade every event; the sign of the trailing performance picks the side
        start = int(np.datetime64(p["pred_start"], "ns").astype(np.int64))
        return (E.ts >= start) & np.isfinite(scores) & (scores != 0.0)
    return _select_events(E, scores, p)


def _select_events(E: EventSet, scores: np.ndarray, p: dict) -> np.ndarray:
    """Boolean mask of events to take.  Threshold = trailing quantile of the scores of the
    previous ``hist_n`` scored events (all strictly earlier), so it is causal; events before
    ``pred_start`` are never taken."""
    m = len(E.idx)
    start_ns = int(np.datetime64(p["pred_start"], "ns").astype(np.int64))
    take = np.zeros(m, bool)
    kind = p["model"]
    in_pred = E.ts >= start_ns
    if kind == "none":
        return in_pred.copy()
    tf = float(p["top_frac"])
    if kind == "rand":
        return in_pred & (scores < tf)
    hist: list[float] = []
    ghist: list[float] = []
    hn, mh = int(p["hist_n"]), int(p["min_hist"])
    ms = p["min_score"]
    gv = None
    if p["gate_feat"]:
        gv = E.X[:, ALL_FEATURES.index(p["gate_feat"])]
    for k in range(m):
        s = scores[k]
        if not np.isfinite(s):
            continue
        gate_ok = True
        if gv is not None:
            if not np.isfinite(gv[k]):
                continue
            if len(ghist) >= mh:
                gate_ok = gv[k] >= np.quantile(ghist[-hn:], 1.0 - float(p["gate_frac"]))
            else:
                gate_ok = False
            ghist.append(float(gv[k]))
        if gate_ok:
            if len(hist) >= mh and in_pred[k]:
                thr = np.quantile(hist[-hn:], 1.0 - tf)
                if s >= thr and (ms is None or s > float(ms)):
                    take[k] = True
            hist.append(float(s))
    return take


def meta_signals(bars: BarData, ctx, p: dict):
    n = len(bars)
    E = get_events(bars, ctx.aux, p)
    key = (_bars_key(bars), json.dumps({k: p[k] for k in sorted(p) if k != "setup"},
                                       sort_keys=True, default=str))
    if key not in _SC_CACHE:
        if len(_SC_CACHE) > 400:
            _SC_CACHE.clear()
        if p["model"] in ("cnn_meta", "gru_meta"):
            import seq

            sc = seq.event_scores_seq(E, bars, ctx.aux, {**p, "arch": p["model"][:3]})
        else:
            sc = event_scores(E, p)
        _SC_CACHE[key] = (sc, select_events(E, sc, p))
    sc, take = _SC_CACHE[key]
    d = E.dir.copy()
    if p["model"] == "regime":  # fade the break while continuation has been losing
        d = np.where(np.nan_to_num(sc) < 0, -d, d)
    long = np.zeros(n, bool)
    short = np.zeros(n, bool)
    long[E.idx[take & (d > 0)]] = True
    short[E.idx[take & (d < 0)]] = True
    return Setup(long, short), E, sc, take


META_DEFAULTS = {**EVENT_DEFAULTS, **MODEL_DEFAULTS}


def _stops(bars, E_idx_mask_long, E_idx_mask_short, atr_d, p):
    n = len(bars)
    k = float(p["stop_k"])
    sl = np.full(n, np.nan)
    ss = np.full(n, np.nan)
    sl[E_idx_mask_long] = (bars.ask_c - k * atr_d)[E_idx_mask_long]
    ss[E_idx_mask_short] = (bars.bid_c + k * atr_d)[E_idx_mask_short]
    return sl, ss


@register_setup("f5_meta2", META_DEFAULTS)
def f5_meta2(bars, ctx, p):
    """Meta-labelling of break-continuation events: events chosen by a walk-forward model.
    Stop = ``stop_k`` x previous-14-day ATR (so size is proportional to 1 / daily ATR)."""
    q = {**META_DEFAULTS, **p}
    su, E, sc, take = meta_signals(bars, ctx, q)
    atr_d, _ = daily_atr(bars)
    su.stop_long, su.stop_short = _stops(bars, su.long, su.short, atr_d, q)
    return su
