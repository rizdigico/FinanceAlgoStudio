"""Stationary (block) bootstrap, bootstrap confidence intervals and drawdown envelopes.

Sources
-------
* Politis & Romano (1994), "The Stationary Bootstrap", JASA 89(428): blocks start at a
  uniformly random position, have geometric length with mean ``mean_block`` and wrap
  around the end of the sample.
* Politis & White (2004), "Automatic Block-Length Selection for the Dependent Bootstrap",
  with the correction of Patton, Politis & White (2009), Econometric Reviews 28(4).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
from numba import njit

__all__ = [
    "bootstrap_ci",
    "drawdown_envelope",
    "max_drawdown",
    "optimal_block_length",
    "stationary_bootstrap",
    "stationary_bootstrap_indices",
]

_CHUNK_CELLS = 4_000_000


@njit(cache=True)
def _fill_indices(starts, new_block, n, out):  # pragma: no cover - compiled
    n_paths, size = out.shape
    for i in range(n_paths):
        cur = starts[i, 0]
        out[i, 0] = cur
        for t in range(1, size):
            if new_block[i, t]:
                cur = starts[i, t]
            else:
                cur += 1
                if cur >= n:
                    cur = 0
            out[i, t] = cur


def _indices_2d(
    n: int, n_paths: int, size: int, mean_block: float, rng: np.random.Generator
) -> np.ndarray:
    if n < 1:
        raise ValueError("n must be positive")
    if size < 1 or n_paths < 1:
        raise ValueError("size and n_paths must be positive")
    if not mean_block >= 1.0:
        raise ValueError("mean_block must be >= 1")
    starts = rng.integers(0, n, size=(n_paths, size), dtype=np.int64)
    new_block = rng.random((n_paths, size)) < 1.0 / float(mean_block)
    out = np.empty((n_paths, size), dtype=np.int64)
    _fill_indices(starts, new_block, n, out)
    return out


def stationary_bootstrap_indices(
    n: int, size: int, mean_block: float, rng: np.random.Generator
) -> np.ndarray:
    """One stationary-bootstrap index path of length ``size`` into a sample of length ``n``.

    Source: Politis & Romano (1994): at each step a new block starts at a uniform random
    index with probability ``1 / mean_block``, otherwise the previous index advances by one
    with wrap-around, so block lengths are geometric with mean ``mean_block``
    (``mean_block = 1`` is the IID bootstrap).
    """
    return _indices_2d(n, 1, size, mean_block, rng)[0]


def stationary_bootstrap(
    x, n_paths: int, size: int | None = None, mean_block: float = 10, seed: int = 0
) -> np.ndarray:
    """Stationary-bootstrap resamples of ``x``, shape ``(n_paths, size, ...)``.

    ``x`` is 1-D or 2-D with rows = time; columns are resampled jointly (same row indices),
    preserving cross-sectional dependence. ``size`` defaults to ``len(x)``.
    Source: Politis & Romano (1994).
    """
    a = np.asarray(x)
    if a.ndim not in (1, 2):
        raise ValueError("x must be 1-D or 2-D (rows = time)")
    n = a.shape[0]
    size = n if size is None else int(size)
    idx = _indices_2d(n, int(n_paths), size, mean_block, np.random.default_rng(seed))
    return a[idx]


def _politis_white(x: np.ndarray) -> float:
    """Optimal stationary-bootstrap block length, Politis & White (2004) as corrected by
    Patton, Politis & White (2009): ``b = (2 G^2 / D_SB)^(1/3) n^(1/3)`` with flat-top
    kernel estimates of ``G = sum |k| gamma_k`` and ``D_SB = 2 (sum gamma_k)^2``."""
    x = np.asarray(x, dtype=float)
    n = x.size
    if n < 8 or not np.ptp(x) > 0.0:
        return 1.0
    e = x - x.mean()
    k_n = max(5, int(math.log10(n)))
    m_max = min(int(math.ceil(math.sqrt(n))) + k_n, n - 2)
    b_max = math.ceil(min(3.0 * math.sqrt(n), n / 3.0))
    gamma = np.array([np.dot(e[: n - k], e[k:]) / n for k in range(m_max + 1)])
    small = np.abs(gamma / gamma[0]) < 2.0 * math.sqrt(math.log10(n) / n)
    # First lag that opens a run of k_n insignificant autocorrelations (arch's convention).
    m_big = m_max
    for m in range(1, m_max - k_n + 1):
        if small[m : m + k_n].all():
            m_big = min(2 * m, m_max)
            break
    k = np.arange(1, m_big + 1)
    t = k / m_big
    lam = np.where(t <= 0.5, 1.0, 2.0 * (1.0 - t))
    g = 2.0 * float(np.sum(lam * k * gamma[1 : m_big + 1]))
    long_run = gamma[0] + 2.0 * float(np.sum(lam * gamma[1 : m_big + 1]))
    d_sb = 2.0 * long_run * long_run
    if not d_sb > 0.0:
        return 1.0
    b = (2.0 * g * g / d_sb) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    return float(min(max(b, 1.0), b_max))


def optimal_block_length(x) -> float:
    """Optimal mean block length for the stationary bootstrap of ``x``.

    Uses ``arch.bootstrap.optimal_block_length`` (its ``"stationary"`` column) when ``arch``
    is importable; otherwise an in-module implementation of the same Politis & White (2004)
    / Patton, Politis & White (2009) rule. For 2-D input the mean across columns is
    returned. The result is at least 1.
    """
    a = np.asarray(x, dtype=float)
    if a.ndim == 1:
        a = a[:, None]
    cols = [c[np.isfinite(c)] for c in a.T]
    try:
        from arch.bootstrap import optimal_block_length as _arch_obl
    except ImportError:  # pragma: no cover - arch is a declared dependency
        _arch_obl = None
    vals = []
    for c in cols:
        if c.size < 8 or not np.ptp(c) > 0.0:
            vals.append(1.0)
        elif _arch_obl is not None:
            vals.append(float(np.asarray(_arch_obl(c)["stationary"], dtype=float).ravel()[0]))
        else:  # pragma: no cover - exercised directly in the tests via _politis_white
            vals.append(_politis_white(c))
    out = float(np.mean(vals))
    return max(out, 1.0) if np.isfinite(out) else 1.0


def bootstrap_ci(
    x,
    stat_fn: Callable[[np.ndarray], float],
    n_paths: int = 2000,
    mean_block: float = 10,
    alpha: float = 0.10,
    seed: int = 0,
) -> tuple[float, float]:
    """Percentile confidence interval ``(lo, hi)`` with coverage ``1 - alpha`` for
    ``stat_fn(x)`` from ``n_paths`` stationary-bootstrap resamples.

    Source: Efron's percentile interval applied to the stationary bootstrap of Politis &
    Romano (1994). ``stat_fn`` receives one resample (same shape as ``x``).
    """
    paths = stationary_bootstrap(x, n_paths, mean_block=mean_block, seed=seed)
    vals = np.array([stat_fn(p) for p in paths], dtype=float)
    lo, hi = np.nanquantile(vals, [alpha / 2.0, 1.0 - alpha / 2.0])
    return float(lo), float(hi)


def max_drawdown(cum) -> float:
    """Maximum additive drawdown of a cumulative-return curve: ``max_t (peak_t - cum_t)``
    with ``peak_t = max(0, max_{s<=t} cum_s)``; returned as a non-negative number.

    ``cum`` is the cumulative SUM of returns, so the curve implicitly starts at 0 before
    the first observation (an immediate loss counts as drawdown). Source: standard
    definition (e.g. Magdon-Ismail & Atiya 2004) in additive form.
    """
    c = np.asarray(cum, dtype=float).ravel()
    if c.size == 0:
        return 0.0
    peak = np.maximum.accumulate(np.maximum(c, 0.0))
    return float(np.max(peak - c))


def _max_drawdowns(paths: np.ndarray) -> np.ndarray:
    cum = np.cumsum(paths, axis=1)
    peak = np.maximum.accumulate(np.maximum(cum, 0.0), axis=1)
    return (peak - cum).max(axis=1)


def drawdown_envelope(
    returns,
    horizon: int,
    quantiles: Sequence[float] = (0.5, 0.95, 0.99),
    n_paths: int = 5000,
    mean_block: float = 10,
    seed: int = 0,
) -> dict[float, float]:
    """Quantiles of the maximum additive drawdown over ``horizon`` periods.

    ``n_paths`` stationary-bootstrap paths of length ``horizon`` are drawn from ``returns``
    and :func:`max_drawdown` is taken on each cumulative sum. Returns
    ``{quantile: drawdown}`` with drawdowns as non-negative numbers, e.g.
    ``{0.5: ..., 0.95: ..., 0.99: ...}``; a live drawdown beyond the 0.95 / 0.99 entries is
    unusual under the backtest's own return distribution. Source: Politis & Romano (1994)
    resampling; drawdown definition as in :func:`max_drawdown`.
    """
    x = np.asarray(returns, dtype=float).ravel()
    x = x[np.isfinite(x)]
    if x.size == 0:
        raise ValueError("returns is empty")
    horizon = int(horizon)
    rng = np.random.default_rng(seed)
    chunk = max(1, _CHUNK_CELLS // max(horizon, 1))
    dds = np.empty(int(n_paths))
    for lo in range(0, int(n_paths), chunk):
        k = min(chunk, int(n_paths) - lo)
        idx = _indices_2d(x.size, k, horizon, mean_block, rng)
        dds[lo : lo + k] = _max_drawdowns(x[idx])
    return {float(q): float(np.quantile(dds, q)) for q in quantiles}
