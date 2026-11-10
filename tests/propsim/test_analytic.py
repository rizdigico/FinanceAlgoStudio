"""Closed forms for a Brownian account path."""

from __future__ import annotations

import math

import numpy as np
import pytest

from rizalgo.propsim import analytic as an


def test_verified_values():
    # Sharpe 1.5, annual vol 20%, 10% target and 10% drawdown
    assert an.p_pass_static(1.5, 0.20, 0.10, 0.10) == pytest.approx(0.818, abs=5e-4)
    assert an.p_pass_trailing(1.5, 0.20, 0.10, 0.10) == pytest.approx(0.650, abs=5e-4)
    # zero edge: a / (a + b) and exp(-b / d)
    assert an.p_pass_static(0.0, 0.20, 0.10, 0.10) == pytest.approx(0.5)
    assert an.p_pass_trailing(0.0, 0.20, 0.10, 0.10) == pytest.approx(math.exp(-1.0), abs=1e-9)
    assert an.p_pass_trailing(0.0, 0.20, 0.10, 0.10) == pytest.approx(0.368, abs=5e-4)


@pytest.mark.parametrize(
    "sharpe,vol,expected",
    [
        (0.0, 0.10, 0.50),
        (0.0, 0.20, 0.50),
        (0.0, 0.40, 0.50),
        (0.5, 0.10, 0.73),
        (0.5, 0.20, 0.62),
        (0.5, 0.40, 0.56),
        (1.0, 0.10, 0.88),
        (1.0, 0.20, 0.73),
        (1.0, 0.40, 0.62),
        (1.5, 0.10, 0.95),
        (1.5, 0.20, 0.82),
        (1.5, 0.40, 0.68),
        (2.0, 0.10, 0.98),
        (2.0, 0.20, 0.88),
        (2.0, 0.40, 0.73),
    ],
)
def test_build_plan_table(sharpe, vol, expected):
    # docs/BUILD_PLAN.md section 7.3: static 10% target / 10% drawdown
    assert an.p_pass_static(sharpe, vol, 0.10, 0.10) == pytest.approx(expected, abs=0.006)


def test_small_edge_limits_are_continuous():
    for fn, limit in ((an.p_pass_static, 0.5), (an.p_pass_trailing, math.exp(-1.0))):
        a = fn(1e-12, 0.2, 0.1, 0.1)
        b = fn(1e-4, 0.2, 0.1, 0.1)
        c = fn(1e-2, 0.2, 0.1, 0.1)
        assert a == pytest.approx(limit, abs=1e-9)
        assert abs(b - a) < 1e-3 and abs(c - a) < 0.02


def test_asymmetric_zero_edge_limit():
    assert an.p_pass_static(0.0, 0.2, 0.06, 0.10) == pytest.approx(0.06 / 0.16)
    assert an.p_pass_trailing(0.0, 0.2, 0.05, 0.10) == pytest.approx(math.exp(-2.0))


def test_monotonic_in_edge_and_in_vol():
    ps = [an.p_pass_static(s, 0.2, 0.1, 0.1) for s in (-1.0, -0.5, 0.0, 0.5, 1.0, 2.0)]
    assert ps == sorted(ps)
    pt = [an.p_pass_trailing(s, 0.2, 0.1, 0.1) for s in (-1.0, 0.0, 1.0, 2.0)]
    assert pt == sorted(pt)
    # positive edge: more volatility hurts; trailing is never easier than static
    vols = [an.p_pass_static(1.0, v, 0.1, 0.1) for v in (0.05, 0.1, 0.2, 0.4)]
    assert vols == sorted(vols, reverse=True)
    for s in (0.0, 0.5, 1.5):
        assert an.p_pass_trailing(s, 0.2, 0.1, 0.1) < an.p_pass_static(s, 0.2, 0.1, 0.1)


def test_large_edge_is_numerically_stable():
    assert an.p_pass_static(50.0, 0.01, 0.1, 0.1) == pytest.approx(1.0)
    assert an.p_pass_trailing(50.0, 0.01, 0.1, 0.1) == pytest.approx(1.0)
    assert 0.0 <= an.p_pass_static(-50.0, 0.01, 0.1, 0.1) < 1e-12
    assert 0.0 <= an.p_pass_trailing(-50.0, 0.2, 0.1, 0.1) < 1e-12


def test_expected_time_limits_and_signs():
    # zero-edge limits: a b / sigma^2 (static), (1 - p) d^2 / sigma^2 (trailing)
    assert an.expected_time_static(0.0, 0.2, 0.1, 0.1) == pytest.approx(0.01 / 0.04)
    p0 = math.exp(-1.0)
    assert an.expected_time_trailing(0.0, 0.2, 0.1, 0.1) == pytest.approx((1 - p0) * 0.01 / 0.04)
    for s in (0.5, 1.5, -0.5):
        assert an.expected_time_static(s, 0.2, 0.1, 0.1) > 0
        assert an.expected_time_trailing(s, 0.2, 0.1, 0.1) > 0
    # continuity through the zero-edge limit
    assert an.expected_time_static(1e-4, 0.2, 0.1, 0.1) == pytest.approx(0.25, rel=1e-3)
    # a positive edge resolves the account faster than no edge
    assert an.expected_time_static(1.5, 0.2, 0.1, 0.1) < an.expected_time_static(0.0, 0.2, 0.1, 0.1)


def test_bad_arguments():
    with pytest.raises(ValueError):
        an.p_pass_static(1.0, 0.0, 0.1, 0.1)
    with pytest.raises(ValueError):
        an.p_pass_static(1.0, 0.2, 0.0, 0.1)
    with pytest.raises(ValueError):
        an.p_pass_trailing(1.0, 0.2, 0.1, -0.1)


def _brownian_resolution(sharpe, sigma, a, b, kind, n=6000, dt=5e-5, seed=0):
    """Fine-step Brownian paths until the target or the floor is hit: (P(target), mean years)."""
    rng = np.random.default_rng(seed)
    mu = sharpe * sigma
    x = np.zeros(n)
    peak = np.zeros(n)
    t = np.zeros(n)
    alive = np.ones(n, bool)
    hit = np.zeros(n, bool)
    while alive.any():
        idx = np.flatnonzero(alive)
        x[idx] += mu * dt + sigma * math.sqrt(dt) * rng.standard_normal(idx.size)
        peak[idx] = np.maximum(peak[idx], x[idx])
        t[idx] += dt
        up = x[idx] >= b
        down = (x[idx] <= -a) if kind == "static" else (peak[idx] - x[idx] >= a)
        hit[idx[up]] = True
        alive[idx[up | down]] = False
    return float(hit.mean()), float(t.mean())


def test_expected_time_matches_a_fine_step_brownian_simulation():
    # Discrete monitoring (dt = 5e-5 year, step sd 0.0014) makes the simulated barriers slightly
    # harder to hit: measured +0.3% on the probability and +0.5% to +1.7% on the time. Tolerances
    # are 4% on the time (Monte Carlo s.e. about 0.7%) and 0.012 on the probability.
    for kind, p_fn, t_fn in (
        ("static", an.p_pass_static, an.expected_time_static),
        ("trailing", an.p_pass_trailing, an.expected_time_trailing),
    ):
        for sharpe in (1.5, 0.0):
            p, t = _brownian_resolution(sharpe, 0.2, 0.1, 0.1, kind)
            assert p == pytest.approx(p_fn(sharpe, 0.2, 0.1, 0.1), abs=0.012)
            assert t == pytest.approx(t_fn(sharpe, 0.2, 0.1, 0.1), rel=0.04)
