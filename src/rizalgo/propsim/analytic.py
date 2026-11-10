"""Closed forms for a Brownian account path with constant size.

The account value follows X_t = mu * t + sigma * W_t with mu = sharpe * sigma (annual units),
starting at 0, as fractions of the initial balance. With theta = 2 * mu / sigma**2
= 2 * sharpe / sigma:

* static floor at -a, target at +b:
      P(pass) = (exp(theta*a) - 1) / (exp(theta*a) - exp(-theta*b)),   -> a / (a + b) as theta -> 0
* trailing drawdown d from the running peak, target at +b:
      P(pass) = exp(-b * theta / (exp(theta*d) - 1)),                  -> exp(-b / d) as theta -> 0

Checks: sharpe 1.5, sigma 0.20, a = b = 0.10 gives 0.818 (static) and 0.65 (trailing);
zero edge gives 0.50 and 0.368.

Expected time until the account is resolved (target hit OR floor hit), from optional stopping
(E[X_tau] = mu * E[tau]; for mu = 0 use E[X_tau**2] = sigma**2 * E[tau]):

* static:    E[tau] = (b*p - a*(1 - p)) / mu,                    -> a*b / sigma**2 as mu -> 0
* trailing:  the peak at the moment of a drawdown stop is exponential with rate
             lam = theta / (exp(theta*d) - 1), truncated at b, so
             E[X_tau] = (1 - p) * (1/lam - d) and
             E[tau] = (1 - p) * (1/lam - d) / mu,                -> (1 - p) * d**2 / sigma**2

These are exact for the diffusion and only approximate for real daily paths (discrete
monitoring, fat tails, serial dependence, daily-loss and consistency rules). Times are in years.
"""

from __future__ import annotations

import math

_SMALL = 1e-9


def _theta(sharpe: float, sigma: float) -> float:
    if sigma <= 0:
        raise ValueError("sigma must be > 0")
    return 2.0 * sharpe / sigma


def p_pass_static(sharpe: float, sigma: float, drawdown: float, target: float) -> float:
    """P(reach +target before -drawdown) with a static floor."""
    a, b = drawdown, target
    if a <= 0 or b <= 0:
        raise ValueError("drawdown and target must be > 0")
    th = _theta(sharpe, sigma)
    if abs(th) * max(a, b) < _SMALL:
        return a / (a + b)
    # With phi = |theta| every exponent below is <= 0, so nothing overflows for large |theta|:
    #   theta > 0:  (1 - exp(-phi a)) / (1 - exp(-phi (a + b)))
    #   theta < 0:  the same times exp(-phi b)   (the textbook form with numerator and
    #               denominator divided by exp(phi b))
    phi = abs(th)
    p = -math.expm1(-phi * a) / -math.expm1(-phi * (a + b))
    return p if th > 0 else p * math.exp(-phi * b)


def p_pass_trailing(sharpe: float, sigma: float, drawdown: float, target: float) -> float:
    """P(reach +target before a drawdown of ``drawdown`` from the running peak)."""
    d, b = drawdown, target
    if d <= 0 or b <= 0:
        raise ValueError("drawdown and target must be > 0")
    return math.exp(-b * _trailing_rate(_theta(sharpe, sigma), d))


def _trailing_rate(th: float, d: float) -> float:
    """lam = theta / (exp(theta*d) - 1); 1/d at theta = 0."""
    x = th * d
    if abs(x) < _SMALL:
        return (1.0 - 0.5 * x) / d
    if x > 700.0:
        return 0.0
    return th / math.expm1(x)


def expected_time_static(sharpe: float, sigma: float, drawdown: float, target: float) -> float:
    """Expected years until the target or the static floor is hit."""
    a, b = drawdown, target
    mu = sharpe * sigma
    p = p_pass_static(sharpe, sigma, a, b)
    if abs(_theta(sharpe, sigma)) * max(a, b) < 1e-6:
        return a * b / sigma**2
    return (b * p - a * (1.0 - p)) / mu


def expected_time_trailing(sharpe: float, sigma: float, drawdown: float, target: float) -> float:
    """Expected years until the target or the trailing drawdown is hit."""
    d, b = drawdown, target
    mu = sharpe * sigma
    th = _theta(sharpe, sigma)
    p = p_pass_trailing(sharpe, sigma, d, b)
    x = th * d
    if abs(x) < 1e-6:
        return (1.0 - p) * d * d / sigma**2
    lam = _trailing_rate(th, d)
    return (1.0 - p) * (1.0 / lam - d) / mu
