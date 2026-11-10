"""Live-monitoring statistics: CUSUM on the Sharpe ratio and drawdown-envelope alerts.

Sources
-------
* Page (1954), "Continuous Inspection Schemes", Biometrika 41: the CUSUM
  ``S_t = max(0, S_{t-1} + l_t)`` on log-likelihood-ratio increments ``l_t``, alarm when
  ``S_t >= h``. Optimal detection delay for a given false-alarm rate (Lorden 1971;
  Moustakides 1986).
* Average run length (ARL) calibration by Monte Carlo; the Siegmund (1985) approximation
  ``ARL0 ~ (exp(h') - h' - 1) / (delta^2 / 2)``, ``h' = h + 1.166 * delta``, is the usual
  analytical cross-check.
"""

from __future__ import annotations

import numpy as np
from numba import njit

from .bootstrap import max_drawdown

__all__ = ["cusum_sharpe", "cusum_threshold_for_arl", "drawdown_alert"]


@njit(cache=True)
def _cusum_path(increments, threshold):  # pragma: no cover - compiled
    n = increments.shape[0]
    path = np.empty(n)
    s = 0.0
    alarm = -1
    for t in range(n):
        s += increments[t]
        if s < 0.0:
            s = 0.0
        path[t] = s
        if alarm < 0 and s >= threshold:
            alarm = t
    return path, alarm


@njit(cache=True)
def _run_lengths(sr_good, sr_bad, threshold, n_sim, max_len, seed):  # pragma: no cover
    """Sum of (censored) run lengths and number of alarms under the good regime."""
    w = sr_bad - sr_good
    mid = 0.5 * (sr_good + sr_bad)
    total = 0.0
    alarms = 0
    for i in range(n_sim):
        # Inside numba these calls drive numba's own generator (not NumPy's global state);
        # reseeding per path gives every path the same stream at every threshold, which
        # makes its run length monotone in the threshold.
        np.random.seed(seed + i)  # noqa: NPY002
        s = 0.0
        run = max_len
        for t in range(max_len):
            z = sr_good + np.random.standard_normal()  # noqa: NPY002
            s += w * (z - mid)
            if s < 0.0:
                s = 0.0
            if s >= threshold:
                run = t + 1
                alarms += 1
                break
        total += run
    return total, alarms


def _expanding_vol(x: np.ndarray, warmup: int) -> np.ndarray:
    """Sample std (ddof=1) of ``x[:t]`` for every t, i.e. using data strictly before t;
    ``nan`` while fewer than ``warmup`` observations are available."""
    n = x.size
    count = np.arange(n, dtype=float)  # observations available before t
    c1 = np.concatenate(([0.0], np.cumsum(x)[:-1]))
    c2 = np.concatenate(([0.0], np.cumsum(x * x)[:-1]))
    with np.errstate(divide="ignore", invalid="ignore"):
        var = (c2 - c1 * c1 / count) / (count - 1.0)
    vol = np.sqrt(np.where(var > 0.0, var, np.nan))
    vol[count < max(int(warmup), 2)] = np.nan
    return vol


def cusum_sharpe(
    returns,
    sr_good: float,
    sr_bad: float,
    threshold: float,
    vol=None,
    warmup: int = 20,
) -> tuple[np.ndarray, int]:
    """Page's CUSUM for a drop of the per-period Sharpe ratio from ``sr_good`` to ``sr_bad``.

    Returns are standardised, ``z_t = r_t / vol_t``, so that ``z_t ~ N(SR, 1)``; the
    Gaussian log-likelihood ratio of "bad" against "good" is
    ``l_t = (sr_bad - sr_good) * (z_t - (sr_good + sr_bad) / 2)`` and the statistic is
    ``S_t = max(0, S_{t-1} + l_t)``. Returns ``(statistic_path, first_alarm_index)`` where
    the index is the first t with ``S_t >= threshold`` or -1; the path is not reset after
    an alarm.

    Volatility choice: pass ``vol`` (scalar or per-period array, same units as ``returns``)
    to standardise by a known volatility, e.g. the backtest's; this is the setting
    :func:`cusum_threshold_for_arl` calibrates for. With ``vol=None`` an expanding sample
    standard deviation of the returns strictly BEFORE t is used (no look-ahead), and the
    first ``warmup`` observations contribute nothing. Non-finite standardised returns
    contribute nothing. Source: Page (1954); Gaussian mean-shift likelihood ratio.
    """
    x = np.asarray(returns, dtype=float).ravel()
    if not sr_good > sr_bad:
        raise ValueError("sr_good must exceed sr_bad")
    if vol is None:
        sigma = _expanding_vol(x, warmup)
    else:
        sigma = np.broadcast_to(np.asarray(vol, dtype=float), x.shape)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = x / np.where(sigma > 0.0, sigma, np.nan)
    inc = (sr_bad - sr_good) * (z - 0.5 * (sr_good + sr_bad))
    inc = np.where(np.isfinite(inc), inc, 0.0)
    path, alarm = _cusum_path(np.ascontiguousarray(inc), float(threshold))
    return path, int(alarm)


def _arl(
    sr_good: float, sr_bad: float, threshold: float, n_sim: int, max_len: int, seed: int
) -> float:
    total, alarms = _run_lengths(sr_good, sr_bad, threshold, n_sim, max_len, seed)
    return float(total / alarms) if alarms > 0 else float("inf")


def cusum_threshold_for_arl(
    sr_good: float,
    sr_bad: float,
    target_arl_periods: float,
    n_sim: int = 2000,
    seed: int = 0,
) -> float:
    """Threshold for :func:`cusum_sharpe` such that the average run length to a FALSE alarm
    while the strategy still earns ``sr_good`` is about ``target_arl_periods``.

    Calibrated by simulation: ``n_sim`` paths of ``z_t ~ N(sr_good, 1)`` (known volatility)
    are run until the alarm or ``10 * target`` periods; the ARL is estimated as total
    observed time divided by the number of alarms (the censoring-robust exponential MLE,
    since CUSUM run lengths are close to geometric) and the threshold is found by bisection
    using the same random streams at every step, which makes the estimate monotone in the
    threshold. Source: Page (1954) for the scheme; Monte Carlo ARL calibration is standard
    practice (cf. Siegmund 1985 for the closed-form approximation).
    """
    if not sr_good > sr_bad:
        raise ValueError("sr_good must exceed sr_bad")
    if not target_arl_periods >= 1.0:
        raise ValueError("target_arl_periods must be at least 1")
    max_len = int(np.ceil(10.0 * target_arl_periods))
    seed = int(seed) % (2**31)

    def arl(h: float) -> float:
        return _arl(float(sr_good), float(sr_bad), h, int(n_sim), max_len, seed)

    lo, hi = 0.0, 1.0
    while arl(hi) < target_arl_periods:
        lo, hi = hi, 2.0 * hi
        if hi > 1e6:  # pragma: no cover - unreachable for sane inputs
            raise RuntimeError("could not bracket the CUSUM threshold")
    while hi - lo > 1e-4 * max(hi, 1.0):
        mid = 0.5 * (lo + hi)
        if arl(mid) < target_arl_periods:
            lo = mid
        else:
            hi = mid
    return float(0.5 * (lo + hi))


def _band(envelope: dict, q: float) -> float:
    for key, value in envelope.items():
        try:
            if abs(float(key) - q) < 1e-9:
                return float(value)
        except (TypeError, ValueError):
            continue
    raise KeyError(f"envelope has no {q} quantile")


def drawdown_alert(cum_returns_live, envelope: dict) -> str:
    """Compare the live maximum additive drawdown with a bootstrap drawdown envelope.

    Returns ``"stop"`` if the live :func:`~rizalgo.validation.bootstrap.max_drawdown`
    exceeds the envelope's 0.99 quantile, ``"reduce"`` if it exceeds the 0.95 quantile and
    ``"ok"`` otherwise. ``envelope`` is the dict from
    :func:`~rizalgo.validation.bootstrap.drawdown_envelope` (keys 0.95 and 0.99 required;
    string keys from a JSON round-trip are accepted) and should be built for a horizon at
    least as long as the live record. ``cum_returns_live`` is the cumulative SUM of live
    returns (starting implicitly from 0). Source: house rule on top of the Politis & Romano
    (1994) bootstrap envelope.
    """
    dd = max_drawdown(cum_returns_live)
    if dd > _band(envelope, 0.99):
        return "stop"
    if dd > _band(envelope, 0.95):
        return "reduce"
    return "ok"
