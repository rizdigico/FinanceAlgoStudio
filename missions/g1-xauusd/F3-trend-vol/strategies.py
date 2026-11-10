"""F3 (trend, momentum, volatility regimes, sessions) strategies for mission g1-xauusd.

All strategies are position strategies sized with ``vol_target_units`` (or a variant) and are
causal: the desired position at bar i is a function of bars 0..i. A decision at the close of bar
i executes at the open of bar i+1. Every strategy refuses to trade when the EXECUTION bar opens
in the hour after the 17:00 New York roll (18:00-19:00 NY): the previous desired position is
held through those bars instead.

Time convention. ``L`` is the "trading-day linear hour": New York clock hour h, with hours
before 18:00 shifted by +24, so a trading day runs from L=18 (18:00 NY, the reopening) to L=41+
(17:00 NY next calendar day). Asia 20:00-03:00 NY is L in [20, 27); London 03:00-08:00 NY is
[27, 32); the NY morning 08:00-12:00 is [32, 36); 16:00 NY is 40. Windows that start before
L=19 are never used for entries.

Strategies (names are the ledger keys; if the logic changes after use, a new name is needed):
    f3_trend     momentum / moving-average / Donchian trend with optional vol-regime, higher-
                 timeframe agreement, decision-hour, execution-window and intraday gating, and
                 trailing-vol / forecast-vol sizing
    f3_break     compression -> expansion: break of the previous day's range or the Asian range
                 in the first London/NY hours (direction: with trend / first move / fade)
    f3_session   fixed-window drift ("tod") and session-to-session momentum/reversal ("xsess")
    f3_reversal  continuation / reversal after a bar move larger than k trailing standard
                 deviations, by session window, fixed holding period
    f3_pullback  pullback or breakout entries inside a trend, same exit (trend flips)
"""

from __future__ import annotations

import numpy as np
from numba import njit

from rizalgo.core.types import FREQ_SECONDS, BarData, Signals
from rizalgo.features.rolling import (
    atr,
    ema,
    log_returns,
    rolling_max,
    rolling_mean,
    rolling_min,
    rolling_std,
    shift,
)
from rizalgo.features.sessions import local_clock, trading_day, weekday_of_day
from rizalgo.features.structure import vol_rank
from rizalgo.strategies.base import Context, Strategy, positions_to_signals, vol_target_units
from rizalgo.strategies.library import _channel_state

NY = "America/New_York"


# ------------------------------------------------------------------------------ clock helpers
def clock(bars: BarData) -> dict:
    """Per-bar clock arrays, all functions of the bar's OWN timestamp (so strictly causal):
    L (linear hour at open), Lc (at close), Ln (NOMINAL next-bar open = Lc), td (trading-day
    id), tdn (trading day of the nominal next open), kday (dense day index), kn (kday of the
    nominal next open), wd (weekday of td)."""
    h, _, _ = local_clock(bars.ts, NY)
    L = np.where(h >= 18.0, h, h + 24.0)
    bar_h = FREQ_SECONDS[bars.freq] / 3600.0
    bar_ns = FREQ_SECONDS[bars.freq] * 1_000_000_000
    td = trading_day(bars.ts)
    tdn = trading_day(bars.ts + bar_ns)
    days, first, inv = np.unique(td, return_index=True, return_inverse=True)
    kday = inv.astype(np.int64)
    return {
        "h": h, "L": L, "Lc": L + bar_h, "Ln": L + bar_h, "td": td, "tdn": tdn,
        "kday": kday, "kn": kday + (tdn != td), "first": first, "days": days, "bar_h": bar_h,
        "wd": weekday_of_day(td),
    }  # fmt: skip


def exec_ok(ck: dict, lo: float | None = None, hi: float | None = None) -> np.ndarray:
    """True where a position change decided at this bar may execute in the NEXT bar: never when
    the nominal next open is 18:00-19:00 NY or at/after the 17:00 roll (closure); optionally only
    when it opens in linear hours [lo, hi)."""
    Ln = ck["Ln"]
    ok = (Ln >= 19.0) & (Ln < 41.0)
    if lo is not None and hi is not None:
        ok &= (Ln >= lo) & (Ln < hi)
    return ok


def ffill_allowed(d: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """Hold the last value decided on an allowed bar; changes only happen where ``ok``."""
    idx = np.where(ok, np.arange(len(d)), 0)
    np.maximum.accumulate(idx, out=idx)
    return d[idx]


@njit(cache=True)
def _rebalance(d, units, thr, ok, pickup):
    n = len(d)
    out = np.zeros(n)
    cur_u = 0.0
    prev = 0.0
    for i in range(n):
        di = d[i]
        if di == 0.0:
            cur_u = 0.0
        elif di != prev:
            cur_u = units[i]
        elif pickup and cur_u == 0.0 and units[i] > 0.0 and ok[i]:
            cur_u = units[i]  # opt-in: a position opened while the size was still warming up
        elif thr > 0.0 and cur_u > 0.0 and ok[i] and abs(units[i] / cur_u - 1.0) > thr:
            cur_u = units[i]
        out[i] = di * cur_u
        prev = di
    return out


# ------------------------------------------------------------------------------ sizing
def har_daily_vol(bars: BarData, train: int = 500, refit: int = 21, min_rows: int = 120):
    """HAR-style forecast of the next trading day's close-to-close volatility (decimal).

    Realised variance per trading day = sum of squared bar log returns. Features at completed
    day t: log RV[t], mean of last 5, mean of last 22; target log RV[t+1]. Refit by OLS every
    ``refit`` days on the trailing ``train`` completed days (targets already known). The value
    for bar i is the forecast for its own trading day made from days BEFORE it (prefix-invariant).
    Returns (per-bar forecast, per-bar mean-RV-22 vol, per-bar EWMA vol) for comparison sizing.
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
    # forward fill stub / missing days (no back fill)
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
        t = k - 1  # last completed day
        if not np.isnan(rv_f[t]):
            ew = rv_f[t] if np.isnan(ew) else lam * ew + (1 - lam) * rv_f[t]
        ew_day[k] = np.sqrt(ew) if not np.isnan(ew) else np.nan
        if t >= 21 and cn[t] - cn[t - 22] == 22:
            rv22_day[k] = np.sqrt(np.exp(lrv_f[t - 21 : t + 1]).mean())
        if t % refit == 0 or coef is None:
            lo = max(21, t - train)
            rows = np.arange(lo, t)  # t' with target t'+1 <= t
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


def size_units(bars: BarData, ctx: Context, p: dict) -> np.ndarray:
    """Units per bar. sizing: trail (library 20-day bar-return vol), har, rv22, ewma."""
    s = p.get("sizing", "trail")
    if s == "trail":
        return vol_target_units(bars, ctx, p["ann_vol"])
    har, rv22, ew = har_daily_vol(bars)
    fv = {"har": har, "rv22": rv22, "ewma": ew}[s]
    px = bars.mid_c
    target_daily = p["ann_vol"] / np.sqrt(252.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        units = ctx.capital * target_daily / (px * fv * ctx.q2a)
        cap = ctx.capital * 20.0 / (px * ctx.q2a)
    units = np.minimum(units, cap)
    units[~np.isfinite(units)] = 0.0
    return units


def finish(bars, ctx, p, d, ck, ok) -> Signals:
    """Direction path -> sized signals (size frozen at entry unless ``resize`` > 0)."""
    d = ffill_allowed(np.asarray(d, dtype=np.float64), ok)
    units = size_units(bars, ctx, p)
    pos = _rebalance(d, units, float(p.get("resize", 0.0)), ok, bool(p.get("pickup", False)))
    return positions_to_signals(pos)


# ------------------------------------------------------------------------------ f3_trend
@njit(cache=True)
def _schmitt(z, band):
    n = len(z)
    out = np.zeros(n)
    s = 0.0
    for i in range(n):
        zi = z[i]
        if np.isnan(zi):
            s = 0.0
        elif zi > band:
            s = 1.0
        elif zi < -band:
            s = -1.0
        out[i] = s
    return out


def _vol_filter(c, p) -> np.ndarray:
    kind = p["vol"]
    r = log_returns(c)
    vlen = int(p["vlen"])
    sd = rolling_std(r, vlen)
    if kind in ("hi", "lo"):
        rk = vol_rank(sd, int(p["vwin"]))
        with np.errstate(invalid="ignore"):
            return (rk >= p["vthr"]) if kind == "hi" else (rk <= p["vthr"])
    if kind == "rise":
        sd_l = rolling_std(r, 4 * vlen)
        with np.errstate(invalid="ignore"):
            return sd > p["vthr"] * sd_l
    raise ValueError(kind)


class F3Trend(Strategy):
    name = "f3_trend"
    defaults = {
        "kind": "mom", "lb": 120, "fast": 24, "slow": 240, "entry": 120, "exit": 40,
        "lbs": [24, 120, 480, 1500], "er_n": 0, "er_thr": 0.0,
        "mode": 0, "band": 0.0, "decide_hour": None,
        "vol": None, "vlen": 120, "vwin": 1500, "vthr": 0.5,
        "agree": 0, "agree2": 0,
        "intraday": False, "h0": 27.0, "h1": 40.0, "no_weekend": False, "fh": 39.0,
        "exec_lo": None, "exec_hi": None,
        "ann_vol": 0.10, "sizing": "trail", "resize": 0.0,
    }  # fmt: skip

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        p = params
        c = bars.mid_c
        n = len(c)
        ck = clock(bars)
        kind = p["kind"]
        if kind == "mom":
            lb = int(p["lb"])
            lr = np.log(c / shift(c, lb))
            if p["band"] > 0:
                sd = shift(rolling_std(log_returns(c), max(lb, 24)), 0)
                with np.errstate(invalid="ignore", divide="ignore"):
                    z = lr / (sd * np.sqrt(lb))
                raw = _schmitt(z, float(p["band"]))
            else:
                raw = np.nan_to_num(np.sign(lr))
            warm = lb
        elif kind == "ema":
            raw = np.sign(ema(c, p["fast"]) - ema(c, p["slow"]))
            warm = int(p["slow"])
        elif kind == "sma":
            fs, sl = int(p["fast"]), int(p["slow"])
            raw = np.nan_to_num(np.sign(rolling_mean(c, fs) - rolling_mean(c, sl)))
            warm = sl
        elif kind == "ens":  # equal-weight vote of sign(L-bar return) over several look-backs
            votes = []
            for lb in p["lbs"]:
                votes.append(np.nan_to_num(np.sign(np.log(c / shift(c, int(lb))))))
            raw = np.mean(votes, axis=0)
            warm = int(max(p["lbs"]))
        elif kind == "long":  # benchmark: always long (sized like the others)
            raw = np.ones(n)
            warm = 1
        elif kind == "donch":
            ni, no = int(p["entry"]), int(p["exit"])
            hi_in = shift(rolling_max(bars.mid_h, ni), 1)
            lo_in = shift(rolling_min(bars.mid_l, ni), 1)
            hi_out = shift(rolling_max(bars.mid_h, no), 1)
            lo_out = shift(rolling_min(bars.mid_l, no), 1)
            raw = _channel_state(c, hi_in, lo_in, hi_out, lo_out)
            warm = ni
        else:
            raise ValueError(kind)
        raw = np.asarray(raw, dtype=np.float64).copy()
        raw[:warm] = 0.0
        # filters (evaluated at the decision bar)
        if p["vol"]:
            raw = np.where(_vol_filter(c, p), raw, 0.0)
        if p["er_n"]:  # Kaufman efficiency ratio over er_n bars as a trend-quality filter
            en = int(p["er_n"])
            path = rolling_mean(np.abs(np.diff(c, prepend=c[0])), en) * en
            with np.errstate(invalid="ignore", divide="ignore"):
                er = np.abs(c - shift(c, en)) / path
            raw = np.where(np.nan_to_num(er, nan=0.0) >= p["er_thr"], raw, 0.0)
        for key in ("agree", "agree2"):
            if p[key]:
                bias = np.sign(c - ema(c, float(p[key])))
                raw = np.where(bias == raw, raw, 0.0)
        mode = int(p["mode"])
        if mode > 0:
            raw = np.maximum(raw, 0.0)
        elif mode < 0:
            raw = np.minimum(raw, 0.0)
        ok_base = exec_ok(ck)
        # decision-hour sampling: the position may change only on bars whose open hour matches
        if p["decide_hour"] is not None:
            dec = np.abs(ck["h"] - float(p["decide_hour"])) < 1e-9
            raw = ffill_allowed(raw, dec & ok_base)
        # intraday window / weekend flattening (decided so that the NEXT bar is flat)
        if p["intraday"]:
            inwin = (ck["Ln"] >= p["h0"]) & (ck["Ln"] < p["h1"]) & (ck["tdn"] == ck["td"])
            raw = np.where(inwin, raw, 0.0)
        if p["no_weekend"]:
            fri_late = (ck["wd"] == 4) & (ck["Ln"] >= p["fh"])
            raw = np.where(fri_late, 0.0, raw)
        ok = exec_ok(ck, p["exec_lo"], p["exec_hi"])
        if p["intraday"] or p["no_weekend"]:
            # flattening and (re-)entry must not be delayed by the execution window
            ok = ok_base if p["exec_lo"] is None else ok
        return finish(bars, ctx, p, raw, ck, ok)


# ------------------------------------------------------------------------------ f3_break
def _har_day_cond(bars, first, kind: str, thr: float) -> np.ndarray:
    """Per trading day: HAR forecast of THIS day's volatility (made from earlier days) ranked
    against the previous 250 forecasts; True when the rank is >= thr (harhi) or <= thr (harlo)."""
    har, _, _ = har_daily_vol(bars)
    fd = har[first]
    nd = len(fd)
    out = np.zeros(nd, dtype=bool)
    for t in range(1, nd):
        w = fd[max(0, t - 250) : t]
        w = w[np.isfinite(w)]
        if len(w) >= 60 and np.isfinite(fd[t]):
            rk = float((w <= fd[t]).mean())
            out[t] = rk >= thr if kind == "harhi" else rk <= thr
    return out


@njit(cache=True)
def _break_kernel(c, L, Ln, k, kn, cond, hi_ref, lo_ref, trend, e0, e1, exit_h, hold_days, dirmode):
    """dirmode 0 = with trend, 1 = first break direction, 2 = fade the first break."""
    n = len(c)
    d = np.zeros(n)
    pos = 0.0
    entry_k = -1
    traded_k = -1
    for i in range(n):
        if pos != 0.0:
            if (k[i] - entry_k >= hold_days - 1) and (Ln[i] >= exit_h or kn[i] != k[i]):
                pos = 0.0
        if pos == 0.0 and traded_k != k[i] and cond[i] and L[i] >= e0 and L[i] < e1 and Ln[i] >= 19.0:
            hr = hi_ref[i]
            lr = lo_ref[i]
            if not (np.isnan(hr) or np.isnan(lr)):
                brk = 0.0
                if c[i] > hr:
                    brk = 1.0
                elif c[i] < lr:
                    brk = -1.0
                if brk != 0.0:
                    if dirmode == 0:
                        if trend[i] == brk:
                            pos = brk
                    elif dirmode == 1:
                        pos = brk
                    else:
                        pos = -brk
                    if pos != 0.0:
                        entry_k = k[i]
                        traded_k = k[i]
        d[i] = pos
    return d


class F3Break(Strategy):
    name = "f3_break"
    defaults = {
        "ref": "prevday", "comp": "none", "cthr": 0.3, "dirmode": 0, "tl": 240,
        "e0": 27.0, "e1": 36.0, "exit_h": 40.0, "hold_days": 1,
        "a0": 20.0, "a1": 27.0, "side": 0, "lag": 1, "ann_vol": 0.10, "sizing": "trail", "resize": 0.0,
    }  # fmt: skip

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        p = params
        n = len(bars)
        ck = clock(bars)
        kd = ck["kday"]
        first = ck["first"]
        nd = len(first)
        h, l, c = bars.mid_h, bars.mid_l, bars.mid_c
        cond_day = np.ones(nd, dtype=bool)
        if p["ref"] == "prevday":
            dh = np.maximum.reduceat(h, first)
            dl = np.minimum.reduceat(l, first)
            cnt = np.diff(np.append(first, n))
            bpd = 86400.0 / FREQ_SECONDS[bars.freq]
            full = cnt >= 0.5 * bpd
            rng = dh - dl
            comp = p["comp"]
            cd = np.ones(nd, dtype=bool)  # condition on the day itself (as a PREVIOUS day later)
            if comp == "inside":
                cd = np.zeros(nd, dtype=bool)
                cd[1:] = (dh[1:] < dh[:-1]) & (dl[1:] > dl[:-1])
            elif comp in ("nr4", "nr7"):
                m = 4 if comp == "nr4" else 7
                cd = np.zeros(nd, dtype=bool)
                for t in range(m - 1, nd):
                    cd[t] = rng[t] <= rng[t - m + 1 : t + 1].min()
            elif comp == "lowvol":
                r = log_returns(c)
                rv = np.add.reduceat(r * r, first)
                lrv = np.log(np.maximum(rv, 1e-14))
                cd = np.zeros(nd, dtype=bool)
                for t in range(59, nd):
                    cd[t] = (lrv[t - 59 : t + 1] <= lrv[t]).mean() <= p["cthr"]
            elif comp in ("harhi", "harlo"):
                pass  # condition is on the CURRENT day (forecast known at the day's start)
            elif comp != "none":
                raise ValueError(comp)
            cd &= full
            lag = max(1, int(p["lag"]))  # lag > 1 = placebo reference: the range of the day `lag` days back
            prev_ok = np.zeros(nd, dtype=bool)
            prev_ok[lag:] = cd[:-lag]
            hi_d = np.full(nd, np.nan)
            lo_d = np.full(nd, np.nan)
            hi_d[lag:] = dh[:-lag]
            lo_d[lag:] = dl[:-lag]
            cond = prev_ok[kd]
            if comp in ("harhi", "harlo"):
                cond = cond & _har_day_cond(bars, first, comp, float(p["cthr"]))[kd]
            hi_ref, lo_ref = hi_d[kd], lo_d[kd]
        elif p["ref"] == "asia":
            a0, a1 = float(p["a0"]), float(p["a1"])
            m = (ck["L"] >= a0) & (ck["L"] < a1)
            ah = np.maximum.reduceat(np.where(m, h, -np.inf), first)
            al = np.minimum.reduceat(np.where(m, l, np.inf), first)
            has = np.add.reduceat(m.astype(np.int64), first) >= 3
            arng = np.where(has, ah - al, np.nan)
            comp = p["comp"]
            cd = has.copy()
            if comp == "narrow":
                # today's asia range relative to the mean of the previous 20 asia ranges
                cd = np.zeros(nd, dtype=bool)
                for t in range(20, nd):
                    prev = arng[t - 20 : t]
                    if np.isfinite(arng[t]) and np.isfinite(prev).sum() >= 10:
                        cd[t] = arng[t] <= p["cthr"] * np.nanmean(prev)
            elif comp in ("harhi", "harlo"):
                cd = _har_day_cond(bars, first, comp, float(p["cthr"]))
            elif comp != "none":
                raise ValueError(comp)
            cd &= has
            cond = cd[kd]
            hi_ref = np.where(has, ah, np.nan)[kd]
            lo_ref = np.where(has, al, np.nan)[kd]
        else:
            raise ValueError(p["ref"])
        tl = int(p["tl"])
        trend = np.nan_to_num(np.sign(np.log(c / shift(c, tl))))
        d = _break_kernel(
            c, ck["L"], ck["Ln"], kd, ck["kn"], cond.astype(np.bool_), hi_ref, lo_ref, trend,
            float(p["e0"]), float(p["e1"]), float(p["exit_h"]), int(p["hold_days"]),
            int(p["dirmode"]),
        )  # fmt: skip
        if p["side"] > 0:
            d = np.maximum(d, 0.0)
        elif p["side"] < 0:
            d = np.minimum(d, 0.0)
        return finish(bars, ctx, p, d, ck, exec_ok(ck))


# ------------------------------------------------------------------------------ f3_session
@njit(cache=True)
def _xsess_kernel(td, tdn, L, Lc, Ln, o, c, p0, p1, t0, t1, sgn, thr):
    n = len(c)
    d = np.zeros(n)
    cur = -1
    popen = np.nan
    pclose = np.nan
    complete = False
    dirv = 0.0
    ring = np.zeros(20)
    nring = 0
    rp = 0
    for i in range(n):
        if td[i] != cur:
            cur = td[i]
            popen = np.nan
            pclose = np.nan
            complete = False
            dirv = 0.0
        if not complete:
            if L[i] >= p0 and L[i] < p1:
                if np.isnan(popen):
                    popen = o[i]
                pclose = c[i]
            if (not np.isnan(popen)) and (Lc[i] >= p1 - 1e-9 or L[i] >= p1):
                move = np.log(pclose / popen)
                ok = True
                if thr > 0.0:
                    if nring >= 10:
                        s = 0.0
                        for j in range(nring):
                            s += ring[j]
                        ok = abs(move) >= thr * s / nring
                    else:
                        ok = False
                if ok:
                    dirv = sgn * (1.0 if move > 0 else (-1.0 if move < 0 else 0.0))
                ring[rp] = abs(move)
                rp = (rp + 1) % 20
                if nring < 20:
                    nring += 1
                complete = True
        if complete and dirv != 0.0 and tdn[i] == cur and Ln[i] >= t0 and Ln[i] < t1:
            d[i] = dirv
    return d


class F3Session(Strategy):
    name = "f3_session"
    defaults = {
        "kind": "tod", "direction": 1, "a": 20.0, "b": 27.0, "wd_mask": 31,
        "p0": 20.0, "p1": 27.0, "t0": 27.0, "t1": 36.0, "sgn": 1, "thr": 0.0,
        "ann_vol": 0.10, "sizing": "trail", "resize": 0.0,
    }  # fmt: skip

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        p = params
        n = len(bars)
        ck = clock(bars)
        if p["kind"] == "tod":
            wdok = np.array([(int(p["wd_mask"]) >> w) & 1 for w in range(7)], dtype=bool)
            in_wd = wdok[np.clip(ck["wd"], 0, 6)]
            inwin = (ck["Ln"] >= p["a"]) & (ck["Ln"] < p["b"]) & (ck["tdn"] == ck["td"]) & in_wd
            d = np.where(inwin, float(p["direction"]), 0.0)
        elif p["kind"] == "xsess":
            d = _xsess_kernel(
                ck["td"], ck["tdn"], ck["L"], ck["Lc"], ck["Ln"], bars.mid_o, bars.mid_c,
                float(p["p0"]), float(p["p1"]), float(p["t0"]), float(p["t1"]),
                float(p["sgn"]), float(p["thr"]),
            )  # fmt: skip
        else:
            raise ValueError(p["kind"])
        return finish(bars, ctx, p, d, ck, exec_ok(ck))


# ------------------------------------------------------------------------------ f3_reversal
@njit(cache=True)
def _reversal_kernel(r, sd, gap, L, Ln, td, tdn, k, sgn, H, s0, s1):
    n = len(r)
    d = np.zeros(n)
    pos = 0.0
    left = 0
    for i in range(n):
        if left > 0:
            left -= 1
            if left == 0 or tdn[i] != td[i]:
                pos = 0.0
                left = 0
        if pos == 0.0 and (not gap[i]) and sd[i] > 0.0 and L[i] >= s0 and L[i] < s1:
            z = r[i] / sd[i]
            if abs(z) >= k and Ln[i] >= 19.0 and tdn[i] == td[i]:
                pos = sgn * (1.0 if z > 0 else -1.0)
                left = H
        d[i] = pos
    return d


class F3Reversal(Strategy):
    name = "f3_reversal"
    defaults = {
        "k": 2.0, "sgn": -1, "hold": 2, "sdw": 120, "s0": 18.0, "s1": 42.0,
        "ann_vol": 0.10, "sizing": "trail", "resize": 0.0,
    }  # fmt: skip

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        p = params
        n = len(bars)
        ck = clock(bars)
        bar_ns = FREQ_SECONDS[bars.freq] * 1_000_000_000
        gap = np.zeros(n, dtype=bool)
        gap[1:] = (bars.ts[1:] - bars.ts[:-1]) > 1.5 * bar_ns
        gap[0] = True
        r = log_returns(bars.mid_c)
        r[gap] = 0.0
        sd = shift(rolling_std(r, int(p["sdw"])), 1)
        sd = np.nan_to_num(sd, nan=0.0)
        d = _reversal_kernel(
            r, sd, gap, ck["L"], ck["Ln"], ck["td"], ck["tdn"], float(p["k"]), float(p["sgn"]),
            int(p["hold"]), float(p["s0"]), float(p["s1"]),
        )  # fmt: skip
        return finish(bars, ctx, p, d, ck, exec_ok(ck))


# ------------------------------------------------------------------------------ f3_pullback
@njit(cache=True)
def _pullback_kernel(trend, c, hi_roll, lo_roll, a, ema_m, hi_prev, lo_prev, mode, k, maxhold, ok):
    """mode 0 = pullback of k ATR from the rolling extreme, 1 = touch of the EMA,
    2 = breakout of the prior-N-bar extreme in the direction of the trend."""
    n = len(c)
    d = np.zeros(n)
    state = 0.0
    held = 0
    for i in range(n):
        t = trend[i]
        if state != 0.0:
            held += 1
            if t != state or (maxhold > 0 and held >= maxhold):
                state = 0.0
        if state == 0.0 and t != 0.0 and ok[i]:
            if mode == 0:
                if t > 0 and hi_roll[i] - c[i] >= k * a[i]:
                    state = 1.0
                    held = 0
                elif t < 0 and c[i] - lo_roll[i] >= k * a[i]:
                    state = -1.0
                    held = 0
            elif mode == 1:
                if t > 0 and c[i] <= ema_m[i]:
                    state = 1.0
                    held = 0
                elif t < 0 and c[i] >= ema_m[i]:
                    state = -1.0
                    held = 0
            else:
                if t > 0 and c[i] > hi_prev[i]:
                    state = 1.0
                    held = 0
                elif t < 0 and c[i] < lo_prev[i]:
                    state = -1.0
                    held = 0
        d[i] = state
    return d


class F3Pullback(Strategy):
    name = "f3_pullback"
    defaults = {
        "fast": 24, "slow": 240, "mode": 0, "k": 1.0, "nbars": 48, "ema_m": 48, "maxhold": 0,
        "atr_len": 24, "ann_vol": 0.10, "sizing": "trail", "resize": 0.0,
    }  # fmt: skip

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        p = params
        c, h, l = bars.mid_c, bars.mid_h, bars.mid_l
        ck = clock(bars)
        trend = np.sign(ema(c, p["fast"]) - ema(c, p["slow"]))
        trend[: int(p["slow"])] = 0.0
        a = np.nan_to_num(atr(h, l, c, int(p["atr_len"])), nan=np.inf)
        nb = int(p["nbars"])
        hi_roll = np.nan_to_num(rolling_max(h, nb), nan=-np.inf)
        lo_roll = np.nan_to_num(rolling_min(l, nb), nan=np.inf)
        hi_prev = np.nan_to_num(shift(rolling_max(h, nb), 1), nan=np.inf)
        lo_prev = np.nan_to_num(shift(rolling_min(l, nb), 1), nan=-np.inf)
        em = ema(c, float(p["ema_m"]))
        ok = exec_ok(ck)
        d = _pullback_kernel(
            trend, c, hi_roll, lo_roll, a, em, hi_prev, lo_prev, int(p["mode"]), float(p["k"]),
            int(p["maxhold"]), ok,
        )  # fmt: skip
        return finish(bars, ctx, p, d, ck, ok)


STRATEGIES = {
    s.name: s() for s in (F3Trend, F3Break, F3Session, F3Reversal, F3Pullback)
}
