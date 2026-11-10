"""Sharpe-ratio inference, multiple-testing deflation and overfitting statistics.

Conventions
-----------
* Inputs are 1-D numpy arrays of per-period simple returns unless stated otherwise.
* Sharpe ratios are PER-PERIOD (non-annualised) unless a function says otherwise;
  annualise with :func:`annualize` (``sr * sqrt(periods_per_year)``).
* Kurtosis is NON-excess (a normal distribution has kurtosis 3).

References
----------
[LLZ25] Lopez de Prado, Lipton & Zoonekynd (2025), "Sharpe Ratio Inference: A New Standard
        for Reporting and Decision-Making" (a.k.a. "How to use the Sharpe ratio"), SSRN
        5520741, and its replication code github.com/zoonek/2025-sharpe-ratio
        (``functions.py``).
[BL12]  Bailey & Lopez de Prado (2012), "The Sharpe Ratio Efficient Frontier",
        Journal of Risk 15(2).
[BL14]  Bailey & Lopez de Prado (2014), "The Deflated Sharpe Ratio", Journal of Portfolio
        Management 40(5).
[BBLZ]  Bailey, Borwein, Lopez de Prado & Zhu (2017), "The Probability of Backtest
        Overfitting", Journal of Computational Finance 20(4).

Two variance conventions exist for PSR / DSR / MinTRL and both are implemented:

``variance_at="benchmark"`` (default, [LLZ25])
    The standard error is evaluated under the null, i.e. at the benchmark Sharpe, with T
    observations. This makes ``1 - psr`` a proper p-value.
``variance_at="observed"`` ([BL12], [BL14])
    The standard error is evaluated at the observed Sharpe with ``T - 1`` in place of T (and
    MinTRL carries the papers' ``1 +``). This reproduces the published 2012/2014 numbers.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import numpy as np
from scipy import stats as _sps
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

__all__ = [
    "PBOResult",
    "SharpeStats",
    "annualize",
    "critical_sharpe",
    "dsr",
    "effective_trials",
    "expected_max_sharpe",
    "haircut_sharpe",
    "min_trl",
    "ofdr",
    "pbo_cscv",
    "periods_per_year",
    "pfdr",
    "psr",
    "sharpe",
    "sharpe_power",
    "sharpe_stats",
    "sharpe_variance",
    "top_share",
    "trades_needed",
    "trimmed_sharpe",
    "years_needed",
]

VarianceAt = Literal["benchmark", "observed"]

_EULER_GAMMA = float(np.euler_gamma)
_TINY = 1e-300
_RHO_CLIP = 0.99
_DAYS_PER_YEAR = 365.25


# --------------------------------------------------------------------------------------
# Basic Sharpe statistics
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SharpeStats:
    """Sample Sharpe ratio and the moments its standard error depends on.

    ``sr`` is per-period, ``se`` is the [LLZ25] standard error evaluated at ``sr``, ``kurt``
    is non-excess (normal = 3), ``rho`` is the lag-1 autocorrelation and ``T`` the number of
    observations.
    """

    sr: float
    se: float
    skew: float
    kurt: float
    rho: float
    T: int


def _clean(returns) -> np.ndarray:
    x = np.asarray(returns, dtype=float).ravel()
    return x[np.isfinite(x)]


def sharpe(returns) -> float:
    """Per-period Sharpe ratio, ``mean / std`` with the sample (ddof=1) standard deviation.

    Source: Sharpe (1966, 1994). Non-finite observations are dropped. Returns ``nan`` with
    fewer than two observations or zero variance.
    """
    x = _clean(returns)
    if x.size < 2:
        return float("nan")
    sd = float(x.std(ddof=1))
    if not sd > 0.0:
        return float("nan")
    return float(x.mean() / sd)


def annualize(sr: float, periods_per_year: float) -> float:
    """Annualised Sharpe ratio ``sr * sqrt(periods_per_year)`` (square-root-of-time rule,
    exact for IID returns; Lo 2002)."""
    return float(sr) * math.sqrt(float(periods_per_year))


def periods_per_year(day_numbers) -> float:
    """Observations per calendar year: ``n_obs / ((last_day - first_day + 1) / 365.25)``.

    ``day_numbers`` is an integer array with the calendar-day number of every observation
    (days since any epoch; repeats allowed for intraday bars). Markets that trade every day
    resolve to ~365, weekday-only markets to ~252-261, hourly bars to the matching multiple.
    Source: definition (empirical sampling frequency); no published formula.
    """
    d = np.asarray(day_numbers).ravel()
    if d.size == 0:
        raise ValueError("day_numbers is empty")
    span_days = float(d.max()) - float(d.min()) + 1.0
    return float(d.size / (span_days / _DAYS_PER_YEAR))


def _var_max_std_normal(k: float) -> float:
    """Variance of the maximum of ``k`` IID standard normals (Gauss-Hermite quadrature of
    the density ``k phi(x) Phi(x)^(k-1)``; ``moments_Mk`` in the [LLZ25] code)."""
    if k <= 1.0:
        return 1.0
    nodes, weights = np.polynomial.hermite.hermgauss(200)
    z = math.sqrt(2.0) * nodes
    w = weights / math.sqrt(math.pi)
    dens = k * _sps.norm.cdf(z) ** (k - 1.0)
    m1 = float(np.dot(w, z * dens))
    m2 = float(np.dot(w, z * z * dens))
    return m2 - m1 * m1


def sharpe_variance(
    sr: float,
    T: float,
    skew: float = 0.0,
    kurt: float = 3.0,
    rho: float = 0.0,
    *,
    n_trials: float = 1.0,
) -> float:
    """Asymptotic variance of the Sharpe-ratio estimator under non-normal AR(1) returns.

    ``Var = [(1 + 2B) - (1 + B + C) * skew * sr + (1 + 2C) * (kurt - 1) / 4 * sr^2] / T``
    with ``B = rho / (1 - rho)`` and ``C = rho^2 / (1 - rho^2)``.

    Source: [LLZ25] ``sharpe_ratio_variance`` (identical form). With ``rho = 0`` this is
    Mertens (2002) / Christie (2005), the formula used in [BL12]. ``n_trials > 1``
    multiplies by the variance of the maximum of that many IID standard normals (the ``K``
    argument of the reference code: the best-of-K Sharpe is less dispersed than one draw).
    The result is floored at a tiny positive number so impossible moment combinations
    (``kurt < skew^2 + 1``) cannot yield a negative variance.
    """
    if not T > 0:
        raise ValueError("T must be positive")
    if not -1.0 < rho < 1.0:
        raise ValueError("rho must lie strictly between -1 and 1")
    b = rho / (1.0 - rho)
    c = rho * rho / (1.0 - rho * rho)
    v = (
        (1.0 + 2.0 * b) - (1.0 + b + c) * skew * sr + (1.0 + 2.0 * c) * (kurt - 1.0) / 4.0 * sr * sr
    ) / T
    if n_trials > 1.0:
        v *= _var_max_std_normal(float(n_trials))
    return float(max(v, _TINY))


def sharpe_stats(returns) -> SharpeStats:
    """Sample Sharpe ratio with skewness, non-excess kurtosis, lag-1 autocorrelation and the
    [LLZ25] standard error evaluated at the observed Sharpe.

    Moments are the plain (biased) sample moments, as in the [LLZ25] replication code;
    the autocorrelation is the Pearson correlation of ``x[1:]`` with ``x[:-1]``, clipped to
    +/-0.99 so the AR(1) variance formula stays finite. Non-finite observations are dropped.
    """
    x = _clean(returns)
    n = int(x.size)
    sr = sharpe(x)
    if n < 3 or not np.isfinite(sr):
        return SharpeStats(sr=sr, se=float("nan"), skew=0.0, kurt=3.0, rho=0.0, T=n)
    skew = float(_sps.skew(x))
    kurt = float(_sps.kurtosis(x, fisher=False))
    a, b = x[1:], x[:-1]
    if a.std() > 0.0 and b.std() > 0.0:
        rho = float(np.clip(np.corrcoef(a, b)[0, 1], -_RHO_CLIP, _RHO_CLIP))
    else:
        rho = 0.0
    se = math.sqrt(sharpe_variance(sr, n, skew, kurt, rho))
    return SharpeStats(sr=sr, se=se, skew=skew, kurt=kurt, rho=rho, T=n)


# --------------------------------------------------------------------------------------
# Probabilistic / deflated Sharpe ratio, track-record length, power and FDR
# --------------------------------------------------------------------------------------


def _test_variance(
    sr: float,
    sr_benchmark: float,
    T: float,
    skew: float,
    kurt: float,
    rho: float,
    variance_at: VarianceAt,
    n_trials: float = 1.0,
) -> float:
    if variance_at == "benchmark":
        return sharpe_variance(sr_benchmark, T, skew, kurt, rho, n_trials=n_trials)
    if variance_at == "observed":
        return sharpe_variance(sr, max(T - 1.0, 1e-12), skew, kurt, rho, n_trials=n_trials)
    raise ValueError("variance_at must be 'benchmark' or 'observed'")


def psr(
    sr: float,
    sr_benchmark: float,
    T: float,
    skew: float = 0.0,
    kurt: float = 3.0,
    rho: float = 0.0,
    *,
    variance_at: VarianceAt = "benchmark",
    n_trials: float = 1.0,
) -> float:
    """Probabilistic Sharpe ratio: probability that the true Sharpe exceeds the benchmark,
    ``Phi((sr - sr_benchmark) / sigma_SR)``.

    Source: [LLZ25] ``probabilistic_sharpe_ratio`` (default): ``sigma_SR^2`` is
    :func:`sharpe_variance` evaluated at ``sr_benchmark`` with T observations.
    ``variance_at="observed"`` gives [BL12] eq. 11 instead:
    ``Phi((sr - sr*) sqrt(T - 1) / sqrt(1 - skew*sr + (kurt - 1)/4 * sr^2))``.
    """
    var = _test_variance(sr, sr_benchmark, T, skew, kurt, rho, variance_at, n_trials)
    return float(_sps.norm.cdf((sr - sr_benchmark) / math.sqrt(var)))


def expected_max_sharpe(n_trials: float, var_sr: float, mean_sr: float = 0.0) -> float:
    """Expected maximum Sharpe ratio among ``n_trials`` independent skill-less trials.

    ``mean_sr + sqrt(var_sr) * ((1 - g) * Phi^-1(1 - 1/N) + g * Phi^-1(1 - 1/(N e)))`` with
    ``g`` the Euler-Mascheroni constant.

    Source: False Strategy Theorem, [BL14] eq. 1; identical to
    ``expected_maximum_sharpe_ratio`` in the [LLZ25] code. ``n_trials`` may be non-integer
    (an effective number of trials). Returns ``mean_sr`` for ``n_trials <= 1``; because the
    approximation turns negative for N just above 1 (below ~1.25) it is floored at
    ``mean_sr`` there.
    """
    n = float(n_trials)
    if not n > 1.0 or not var_sr > 0.0:
        return float(mean_sr)
    z = (1.0 - _EULER_GAMMA) * _sps.norm.ppf(1.0 - 1.0 / n) + _EULER_GAMMA * _sps.norm.ppf(
        1.0 - 1.0 / (n * math.e)
    )
    return float(mean_sr + math.sqrt(var_sr) * max(float(z), 0.0))


def dsr(
    stats: SharpeStats,
    n_trials: float,
    var_trials_sr: float | None = None,
    *,
    variance_at: VarianceAt = "benchmark",
    shrink_variance: bool = False,
) -> float:
    """Deflated Sharpe ratio: :func:`psr` against the expected maximum Sharpe of
    ``n_trials`` skill-less trials, ``psr(sr, expected_max_sharpe(N, V), T, skew, kurt, rho)``.

    Source: [BL14] eq. 2 (reproduced exactly with ``variance_at="observed"``); the default
    evaluates the standard error at the deflated benchmark as in [LLZ25]. ``var_trials_sr``
    is the cross-trial variance of per-period Sharpe ratios; when ``None`` the candidate's
    own sampling variance under the null, ``sharpe_variance(0, T, skew, kurt, rho)``, is
    used (the dispersion skill-less trials of this length would show). With
    ``shrink_variance=True`` the standard error is additionally multiplied by the standard
    deviation of the maximum of N standard normals, as in the [LLZ25] numerical example
    (``K = number_of_trials``); this is less conservative and off by default.
    """
    if var_trials_sr is None:
        var_trials_sr = sharpe_variance(0.0, stats.T, stats.skew, stats.kurt, stats.rho)
    sr0 = expected_max_sharpe(n_trials, var_trials_sr)
    return psr(
        stats.sr,
        sr0,
        stats.T,
        stats.skew,
        stats.kurt,
        stats.rho,
        variance_at=variance_at,
        n_trials=float(n_trials) if shrink_variance else 1.0,
    )


def min_trl(
    sr: float,
    sr_benchmark: float,
    skew: float = 0.0,
    kurt: float = 3.0,
    rho: float = 0.0,
    alpha: float = 0.05,
    *,
    variance_at: VarianceAt = "benchmark",
) -> float:
    """Minimum track record length, in periods, for ``sr`` to exceed ``sr_benchmark`` at
    significance ``alpha``; ``inf`` if ``sr <= sr_benchmark``.

    Source: [LLZ25] ``minimum_track_record_length`` (default):
    ``T * Var[SR | sr_benchmark] * (z_{1-alpha} / (sr - sr_benchmark))^2``.
    ``variance_at="observed"`` gives [BL12] eq. 13:
    ``1 + (1 - skew*sr + (kurt - 1)/4 * sr^2) * (z_{1-alpha} / (sr - sr*))^2``.
    """
    if not sr > sr_benchmark:
        return float("inf")
    z = float(_sps.norm.ppf(1.0 - alpha))
    scale = (z / (sr - sr_benchmark)) ** 2
    if variance_at == "benchmark":
        return float(sharpe_variance(sr_benchmark, 1.0, skew, kurt, rho) * scale)
    if variance_at == "observed":
        return float(1.0 + sharpe_variance(sr, 1.0, skew, kurt, rho) * scale)
    raise ValueError("variance_at must be 'benchmark' or 'observed'")


def critical_sharpe(
    sr_benchmark: float,
    T: float,
    skew: float = 0.0,
    kurt: float = 3.0,
    rho: float = 0.0,
    alpha: float = 0.05,
) -> float:
    """Critical Sharpe ratio of the one-sided test H0: SR = sr_benchmark,
    ``sr_benchmark + z_{1-alpha} * sigma_SR(sr_benchmark)``.

    Source: [LLZ25] ``critical_sharpe_ratio``.
    """
    var = sharpe_variance(sr_benchmark, T, skew, kurt, rho)
    return float(sr_benchmark + _sps.norm.ppf(1.0 - alpha) * math.sqrt(var))


def sharpe_power(
    sr_benchmark: float,
    sr_alt: float,
    T: float,
    skew: float = 0.0,
    kurt: float = 3.0,
    rho: float = 0.0,
    alpha: float = 0.05,
) -> float:
    """Power ``1 - beta`` of the test H0: SR = sr_benchmark against H1: SR = sr_alt,
    ``1 - Phi((SR_c - sr_alt) / sigma_SR(sr_alt))``.

    Source: [LLZ25] ``sharpe_ratio_power``.
    """
    sr_c = critical_sharpe(sr_benchmark, T, skew, kurt, rho, alpha)
    var = sharpe_variance(sr_alt, T, skew, kurt, rho)
    return float(1.0 - _sps.norm.cdf((sr_c - sr_alt) / math.sqrt(var)))


def pfdr(p_h1: float, alpha: float, beta: float) -> float:
    """pFDR, the posterior probability of H0 given a rejection at the critical value:
    ``P[H0 | SR > SR_c] = 1 / (1 + (1 - beta) p1 / (alpha (1 - p1)))``.

    Source: [LLZ25] ``pFDR``. ``p_h1`` is the prior probability that a strategy is genuine,
    ``alpha`` the test size and ``beta`` the type II error (1 - power).
    """
    return float(1.0 / (1.0 + (1.0 - beta) * p_h1 / alpha / (1.0 - p_h1)))


def ofdr(
    sr: float,
    sr_benchmark: float,
    sr_alt: float,
    T: float,
    p_h1: float,
    skew: float = 0.0,
    kurt: float = 3.0,
    rho: float = 0.0,
) -> float:
    """oFDR, the posterior probability of H0 given a Sharpe above the one observed:
    ``P[H0 | SR > sr_observed] = p0 (1-p1) / (p0 (1-p1) + pa p1)``
    where ``p0 = 1 - psr(sr, sr_benchmark)`` and ``pa = 1 - psr(sr, sr_alt)``.

    Source: [LLZ25] ``oFDR``.
    """
    p0 = 1.0 - psr(sr, sr_benchmark, T, skew, kurt, rho)
    pa = 1.0 - psr(sr, sr_alt, T, skew, kurt, rho)
    p_h0 = 1.0 - p_h1
    return float(p0 * p_h0 / (p0 * p_h0 + pa * p_h1))


def years_needed(sr_annual: float, alpha: float = 0.05, power: float = 0.8) -> float:
    """Years of track record needed to detect an annualised Sharpe ``sr_annual`` against
    zero with one-sided size ``alpha`` and the given power:
    ``((z_{1-alpha} + z_{power}) / sr_annual)^2``.

    Source: standard one-sided z-test sample-size formula with ``Var[SR] = 1/T`` (IID
    normal returns, Lo 2002, small-SR limit). ``inf`` if ``sr_annual <= 0``.
    """
    if not sr_annual > 0.0:
        return float("inf")
    z = float(_sps.norm.ppf(1.0 - alpha) + _sps.norm.ppf(power))
    return float((z / sr_annual) ** 2)


def trades_needed(per_trade_sharpe: float, alpha: float = 0.05, power: float = 0.8) -> float:
    """Number of independent trades needed to detect a per-trade Sharpe (mean trade P&L over
    its standard deviation): ``((z_{1-alpha} + z_{power}) / per_trade_sharpe)^2``.

    Source: same z-test sample-size formula as :func:`years_needed`, in trade units.
    """
    return years_needed(per_trade_sharpe, alpha, power)


def haircut_sharpe(
    sr_oos: float, n_trials: float, var_sr: float, implementation_haircut: float
) -> float:
    """Sharpe to plan with:
    ``max(0, sr_oos - expected_max_sharpe(n_trials, var_sr)) * (1 - implementation_haircut)``.

    Source: selection-bias deflation by the False Strategy Theorem threshold ([BL14] eq. 1)
    followed by a proportional implementation haircut (house rule, not a published formula).
    ``sr_oos`` and ``var_sr`` must be in the same (per-period or annual) units.
    """
    deflated = max(0.0, float(sr_oos) - expected_max_sharpe(n_trials, var_sr))
    return float(deflated * (1.0 - implementation_haircut))


# --------------------------------------------------------------------------------------
# Outlier dependence
# --------------------------------------------------------------------------------------


def _top_k(n: int, frac: float) -> int:
    return min(n, max(1, int(frac * n + 1e-9)))


def trimmed_sharpe(x, frac: float = 0.01) -> float:
    """Sharpe ratio after deleting the top ``frac`` of observations by value (at least one).

    Source: one-sided trimming as an outlier-dependence check (house diagnostic, no
    published formula): an edge that vanishes without its best few periods is fragile.
    """
    v = np.sort(_clean(x))
    if v.size < 3:
        return float("nan")
    return sharpe(v[: v.size - _top_k(v.size, frac)])


def top_share(x, frac: float = 0.01) -> float:
    """Share of total profit contributed by the top ``frac`` of observations (at least one):
    ``sum(largest k) / sum(all)``.

    Source: concentration diagnostic (house definition). ``nan`` when total profit is not
    positive, where a share is meaningless.
    """
    v = np.sort(_clean(x))
    total = float(v.sum()) if v.size else 0.0
    if not total > 0.0:
        return float("nan")
    return float(v[v.size - _top_k(v.size, frac) :].sum() / total)


# --------------------------------------------------------------------------------------
# Effective number of independent trials
# --------------------------------------------------------------------------------------


def _pairwise_corr(R: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Pairwise-complete correlation matrix and pairwise observation counts."""
    valid = np.isfinite(R)
    v = valid.astype(float)
    x = np.where(valid, R, 0.0)
    n = v.T @ v
    sx = x.T @ v  # sx[i, j] = sum of column i over rows where i and j are both valid
    sxx = (x * x).T @ v
    sxy = x.T @ x
    with np.errstate(divide="ignore", invalid="ignore"):
        cov = sxy - sx * sx.T / n
        var_i = sxx - sx * sx / n
        corr = cov / np.sqrt(var_i * var_i.T)
    corr = np.where(np.isfinite(corr) & (n >= 3), corr, 0.0)
    corr = np.clip(corr, -1.0, 1.0)
    np.fill_diagonal(corr, 1.0)
    return corr, n


def _participation_ratio(corr: np.ndarray, n_obs: np.ndarray, debias: bool) -> float:
    m = corr.shape[0]
    off = ~np.eye(m, dtype=bool)
    r2 = corr[off] ** 2
    if debias:
        # E[r^2] ~ rho^2 + (1 - rho^2)^2 / (T - 1): remove the sampling-noise term.
        r2 = r2 - (1.0 - r2) ** 2 / np.maximum(n_obs[off] - 1.0, 1.0)
    sum_sq = m + max(float(r2.sum()), 0.0)
    return float(np.clip(m * m / sum_sq, 1.0, m))


def effective_trials(R, method: str = "eig", *, debias: bool = True) -> float:
    """Effective number of independent trials in a ``T x N`` matrix of trial returns.

    ``method="eig"``: participation ratio of the eigenvalues of the correlation matrix,
    ``(sum l)^2 / sum l^2``, computed as ``N^2 / ||C||_F^2`` (same quantity, no
    eigendecomposition, valid for pairwise-complete matrices). With ``debias=True`` the
    sampling noise ``(1 - r^2)^2 / (T - 1)`` is removed from every squared off-diagonal
    correlation so independent columns give ~N even when T is not much larger than N.
    Source: participation ratio / inverse Herfindahl of the spectrum (e.g. Bretherton et
    al. 1999, "effective number of spatial degrees of freedom").

    ``method="cluster"``: average-linkage hierarchical clustering on the correlation
    distance ``sqrt(0.5 * (1 - rho))``; the number of clusters is the one with the best
    mean silhouette. Source: Lopez de Prado (2018/2019), "Detection of false investment
    strategies using unsupervised learning methods" (distance and silhouette criterion;
    [BL14] appendix 3 for the idea). The silhouette is undefined for 1 and N clusters, so
    when no partition reaches 0.25 ("no substantial structure", Kaufman & Rousseeuw 1990)
    or N < 3 the participation ratio is returned instead.

    Columns that are constant or have fewer than three observations carry no information
    and are dropped; NaNs are handled pairwise. Returns 0.0 for an empty matrix and 1.0
    when at most one informative column remains.
    """
    if method not in ("eig", "cluster"):
        raise ValueError("method must be 'eig' or 'cluster'")
    X = np.asarray(R, dtype=float)
    if X.ndim == 1:
        X = X[:, None]
    if X.ndim != 2:
        raise ValueError("R must be a 2-D array (T x N)")
    if X.shape[1] == 0:
        return 0.0
    X = np.where(np.isfinite(X), X, np.nan)
    valid = np.isfinite(X)
    count = valid.sum(axis=0)
    filled = np.where(valid, X, 0.0)
    mean = filled.sum(axis=0) / np.maximum(count, 1)
    spread = np.where(valid, np.abs(X - mean), 0.0).max(axis=0, initial=0.0)
    tol = 1e-12 * np.maximum(np.abs(mean), 1.0)
    X = X[:, (count >= 3) & (spread > tol)]
    m = X.shape[1]
    if m <= 1:
        return 1.0
    corr, n_obs = _pairwise_corr(X)
    pr = _participation_ratio(corr, n_obs, debias)
    if method == "eig" or m < 3:
        return pr

    from sklearn.metrics import silhouette_score

    dist = np.sqrt(np.clip(0.5 * (1.0 - corr), 0.0, None))
    np.fill_diagonal(dist, 0.0)
    dist = 0.5 * (dist + dist.T)
    if float(dist.max()) < 1e-6:
        return 1.0
    tree = linkage(squareform(dist, checks=False), method="average")
    best_k, best_score = 0, -np.inf
    for k in range(2, m):
        labels = fcluster(tree, t=k, criterion="maxclust")
        n_found = int(np.unique(labels).size)
        if n_found < 2 or n_found >= m:
            continue
        score = float(silhouette_score(dist, labels, metric="precomputed"))
        if score > best_score + 1e-12:
            best_k, best_score = n_found, score
    if best_k == 0 or best_score < 0.25:
        return pr
    return float(best_k)


# --------------------------------------------------------------------------------------
# Probability of backtest overfitting (CSCV)
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class PBOResult:
    """Output of :func:`pbo_cscv`.

    ``pbo``: share of combinations where the in-sample best is below the out-of-sample
    median (logit < 0; a logit of exactly 0 counts one half). ``logits``: one per
    combination. ``n_combinations``: combinations evaluated. ``median_oos_rank``: median
    relative OOS rank of the IS-best in (0, 1), 1 = best. ``degradation_slope``: OLS slope
    of OOS on IS performance of the IS-best. ``prob_oos_loss``: share of combinations where
    the IS-best has negative OOS performance.
    """

    pbo: float
    logits: np.ndarray
    n_combinations: int
    median_oos_rank: float
    degradation_slope: float
    prob_oos_loss: float


def _half_combinations(s: int, max_combinations: int, seed: int) -> np.ndarray:
    """0/1 matrix (n_comb x s): every row marks the s/2 in-sample blocks of a combination."""
    half = s // 2
    total = math.comb(s, half)
    if total <= max_combinations:
        out = np.zeros((total, s), dtype=bool)
        for i, c in enumerate(itertools.combinations(range(s), half)):
            out[i, list(c)] = True
        return out
    rng = np.random.default_rng(seed)
    chosen = np.zeros((0, s), dtype=bool)
    while chosen.shape[0] < max_combinations:
        need = max_combinations - chosen.shape[0]
        order = np.argsort(rng.random((2 * need + 16, s)), axis=1)[:, :half]
        cand = np.zeros((order.shape[0], s), dtype=bool)
        np.put_along_axis(cand, order, True, axis=1)
        stacked = np.vstack([chosen, cand])
        _, first = np.unique(stacked, axis=0, return_index=True)
        chosen = stacked[np.sort(first)]  # keep draw order, drop duplicates
    return chosen[:max_combinations]


def _block_metric(n: np.ndarray, s1: np.ndarray, s2: np.ndarray, metric: str) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        mean = s1 / n
        if metric == "mean":
            out = mean
        else:
            var = (s2 - s1 * s1 / n) / (n - 1.0)
            out = mean / np.sqrt(var)
            out = np.where(var > 1e-300, out, np.nan)
    return np.where(np.isfinite(out), out, -np.inf)


def pbo_cscv(
    M,
    n_splits: int = 16,
    metric: str | Callable[[np.ndarray], np.ndarray] = "sharpe",
    *,
    max_combinations: int = 20_000,
    seed: int = 0,
) -> PBOResult:
    """Probability of backtest overfitting by combinatorially symmetric cross-validation.

    ``M`` is ``T x N`` (rows = time, columns = strategy configurations). Rows are cut into
    ``n_splits`` contiguous equal blocks (leading rows are dropped if T is not divisible);
    for every way of choosing half the blocks as in-sample (IS) the remaining half is
    out-of-sample (OOS). For each combination the IS-best column ``n*`` is found, its OOS
    relative rank is ``w = rank / (N + 1)`` (average rank on ties) and the logit is
    ``ln(w / (1 - w))``. ``PBO = P[logit <= 0]`` (ties at 0 count one half).

    Source: [BBLZ] section 2.2 (algorithm), 3.1 (PBO), 3.2 (performance degradation and
    probability of loss). ``metric`` is ``"sharpe"`` (per-period, ddof=1), ``"mean"`` or a
    callable mapping a ``t x N`` array to N scores (slow path; rows are passed in their
    original order). When ``C(n_splits, n_splits/2)`` exceeds ``max_combinations`` that many
    distinct combinations are sampled without replacement with ``seed``. Columns whose
    metric is undefined (e.g. zero variance) rank last.
    """
    A = np.asarray(M, dtype=float)
    if A.ndim != 2:
        raise ValueError("M must be a 2-D array (T x N)")
    s = int(n_splits)
    if s < 2 or s % 2:
        raise ValueError("n_splits must be an even integer >= 2")
    t_total, n_cols = A.shape
    if n_cols < 2:
        raise ValueError("M needs at least two columns (strategies)")
    rows = t_total // s
    if rows < 2:
        raise ValueError("need at least two rows per split")
    A = A[t_total - rows * s :]
    combos = _half_combinations(s, int(max_combinations), seed)
    n_comb = combos.shape[0]

    is_best = np.empty(n_comb)
    oos_best = np.empty(n_comb)
    omega = np.empty(n_comb)

    def _record(lo: int, r_is: np.ndarray, r_oos: np.ndarray) -> None:
        k = r_is.shape[0]
        star = np.argmax(r_is, axis=1)
        pick = np.arange(k)
        best_is = r_is[pick, star]
        best_oos = r_oos[pick, star]
        less = (r_oos < best_oos[:, None]).sum(axis=1)
        equal = (r_oos == best_oos[:, None]).sum(axis=1)
        is_best[lo : lo + k] = best_is
        oos_best[lo : lo + k] = best_oos
        omega[lo : lo + k] = (less + 0.5 * (equal + 1.0)) / (n_cols + 1.0)

    if callable(metric):
        blocks = A.reshape(s, rows, n_cols)
        for i in range(n_comb):
            sel = combos[i]
            r_is = np.asarray(metric(blocks[sel].reshape(-1, n_cols)), dtype=float)
            r_oos = np.asarray(metric(blocks[~sel].reshape(-1, n_cols)), dtype=float)
            r_is = np.where(np.isfinite(r_is), r_is, -np.inf)[None, :]
            r_oos = np.where(np.isfinite(r_oos), r_oos, -np.inf)[None, :]
            _record(i, r_is, r_oos)
    elif metric in ("sharpe", "mean"):
        blocks = A.reshape(s, rows, n_cols)
        ok = np.isfinite(blocks)
        z = np.where(ok, blocks, 0.0)
        cnt = ok.sum(axis=1).astype(float)
        b1 = z.sum(axis=1)
        b2 = (z * z).sum(axis=1)
        tot_n, tot_1, tot_2 = cnt.sum(axis=0), b1.sum(axis=0), b2.sum(axis=0)
        chunk = max(1, int(4_000_000 // n_cols))
        for lo in range(0, n_comb, chunk):
            sel = combos[lo : lo + chunk].astype(float)
            n_is, s1_is, s2_is = sel @ cnt, sel @ b1, sel @ b2
            r_is = _block_metric(n_is, s1_is, s2_is, metric)
            r_oos = _block_metric(tot_n - n_is, tot_1 - s1_is, tot_2 - s2_is, metric)
            _record(lo, r_is, r_oos)
    else:
        raise ValueError("metric must be 'sharpe', 'mean' or a callable")

    logits = np.log(omega / (1.0 - omega))
    pbo = float(np.mean(logits < 0.0) + 0.5 * np.mean(logits == 0.0))
    fin = np.isfinite(is_best) & np.isfinite(oos_best)
    if fin.sum() >= 2 and np.ptp(is_best[fin]) > 0.0:
        slope = float(np.polyfit(is_best[fin], oos_best[fin], 1)[0])
    else:
        slope = float("nan")
    return PBOResult(
        pbo=pbo,
        logits=logits,
        n_combinations=int(n_comb),
        median_oos_rank=float(np.median(omega)),
        degradation_slope=slope,
        prob_oos_loss=float(np.mean(oos_best < 0.0)),
    )
