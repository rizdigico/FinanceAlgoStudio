"""Causal feature helpers for F4. Every function returns an array with the value at bar i that
depends only on inputs up to and including bar i (cumulative-sum rolling windows that ignore NaN
instead of being poisoned by it). Prefix invariance is verified in check_causality.py."""

from __future__ import annotations

import numpy as np

from rizalgo.core.types import FREQ_SECONDS, BarData
from rizalgo.features.sessions import local_clock, trading_day, weekday_of_day

NY = "America/New_York"


def bars_per_day(freq: str) -> int:
    return 86_400 // FREQ_SECONDS[freq]


def log_ret(x: np.ndarray, k: int = 1) -> np.ndarray:
    """k-bar log return at bar i (NaN where either end is NaN or non-positive)."""
    out = np.full(len(x), np.nan)
    if k < len(x):
        with np.errstate(invalid="ignore", divide="ignore"):
            out[k:] = np.log(x[k:] / x[:-k])
    out[~np.isfinite(out)] = np.nan
    return out


def _win_sum(x: np.ndarray, w: int) -> np.ndarray:
    c = np.concatenate([[0.0], np.cumsum(x)])
    out = np.full(len(x), np.nan)
    if w <= len(x):
        out[w - 1 :] = c[w:] - c[:-w]
    return out


def nan_roll_sums(x: np.ndarray, w: int):
    v = np.isfinite(x)
    xz = np.where(v, x, 0.0)
    return _win_sum(xz, w), _win_sum(xz * xz, w), _win_sum(v.astype(np.float64), w)


def nan_roll_std(x: np.ndarray, w: int, min_frac: float = 0.5) -> np.ndarray:
    s1, s2, n = nan_roll_sums(x, w)
    with np.errstate(invalid="ignore", divide="ignore"):
        var = (s2 - s1 * s1 / n) / (n - 1.0)
        out = np.sqrt(np.maximum(var, 0.0))
    out[~(n >= max(3, min_frac * w))] = np.nan
    return out


def nan_roll_corr_beta(x: np.ndarray, y: np.ndarray, w: int, min_frac: float = 0.5):
    """Rolling correlation of x and y and the regression slope of y on x (beta = cov / var x),
    over windows of w bars, ignoring bars where either is NaN."""
    v = np.isfinite(x) & np.isfinite(y)
    xz = np.where(v, x, 0.0)
    yz = np.where(v, y, 0.0)
    n = _win_sum(v.astype(np.float64), w)
    sx, sy = _win_sum(xz, w), _win_sum(yz, w)
    sxx, syy, sxy = _win_sum(xz * xz, w), _win_sum(yz * yz, w), _win_sum(xz * yz, w)
    with np.errstate(invalid="ignore", divide="ignore"):
        cxy = sxy - sx * sy / n
        vx = sxx - sx * sx / n
        vy = syy - sy * sy / n
        rho = cxy / np.sqrt(np.maximum(vx, 0.0) * np.maximum(vy, 0.0))
        beta = cxy / vx
    bad = ~(n >= max(5, min_frac * w))
    rho[bad] = np.nan
    beta[bad] = np.nan
    return rho, beta


def clock(bars: BarData) -> dict:
    """Per-bar clock arrays: h (NY open hour), hc (NY hour at the bar CLOSE, 0..24 wraps to 0),
    L / Lc (trading-day linear hours at open / close: NY hour, +24 before 18:00, so a trading day
    runs L = 18 .. 41), td (trading-day id), tdn (trading day of the close), kday (dense day
    index), first (first bar index of each day)."""
    bns = FREQ_SECONDS[bars.freq] * 1_000_000_000
    h, _, _ = local_clock(bars.ts, NY)
    hc, _, _ = local_clock(bars.ts + bns, NY)
    L = np.where(h >= 18.0, h, h + 24.0)
    Lc = np.where(hc >= 18.0, hc, hc + 24.0)
    td = trading_day(bars.ts)
    tdn = trading_day(bars.ts + bns)
    days, first, inv = np.unique(td, return_index=True, return_inverse=True)
    return {"h": h, "hc": hc, "L": L, "Lc": Lc, "td": td, "tdn": tdn, "kday": inv.astype(np.int64),
            "first": first, "days": days, "wd": weekday_of_day(td), "bns": bns}  # fmt: skip


def xz(x: np.ndarray, ts: np.ndarray, freq: str, w_hours: float, sd_days: int = 20) -> np.ndarray:
    """z-score of the log change of x over the last w_hours: change / (trailing sd of 1-bar log
    changes over sd_days * sqrt(bars in the window)). NaN across weekends / data gaps / NaN x."""
    from f4lib import bar_ns, lag_valid

    k = max(1, int(round(w_hours * 3600 / FREQ_SECONDS[freq])))
    r1 = log_ret(x, 1)
    sd = nan_roll_std(r1, sd_days * bars_per_day(freq))
    rk = log_ret(x, k)
    ok = lag_valid(ts, k, bar_ns(freq))
    with np.errstate(invalid="ignore", divide="ignore"):
        z = rk / (sd * np.sqrt(k))
    z[~ok] = np.nan
    z[~np.isfinite(z)] = np.nan
    return z


def day_broadcast(per_day: np.ndarray, kday: np.ndarray) -> np.ndarray:
    return per_day[kday]


def prior_day_rank(stat: np.ndarray, ck: dict, hist_days: int = 250, min_days: int = 60):
    """For each trading day, the percentile rank of ``stat`` at the LAST bar of the previous day
    among the previous ``hist_days`` days' values (known when the day starts), broadcast to bars."""
    first = ck["first"]
    nd = len(first)
    last = np.append(first[1:], len(stat)) - 1
    v = stat[last]  # value at the end of each trading day
    out = np.full(nd, np.nan)
    for k in range(1, nd):
        hist = v[max(0, k - hist_days) : k]
        hist = hist[np.isfinite(hist)]
        if len(hist) >= min_days and np.isfinite(v[k - 1]):
            out[k] = float((hist <= v[k - 1]).mean())
    return out[ck["kday"]]
