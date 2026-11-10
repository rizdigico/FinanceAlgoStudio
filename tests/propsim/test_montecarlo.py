"""Monte Carlo against closed forms, scaling invariance, edge response, determinism."""

from __future__ import annotations

import math

import numpy as np
import pytest

from rizalgo.propsim import analytic as an
from rizalgo.propsim.montecarlo import annualised_sharpe, scenarios, simulate
from rizalgo.propsim.policy import Policy

from .helpers import dd, instant, phase, spec

# Close-to-close monitoring only: the intraday low/high of an IID Gaussian step are taken to be
# min(ret, 0) / max(ret, 0), so the engine sees exactly the discretely monitored random walk.
BGK = 0.5826  # Broadie-Glasserman-Kou continuity correction constant


def gaussian_days(sd: float, n: int = 300_000, seed: int = 11):
    x = np.random.default_rng(seed).normal(0.0, sd, n)
    return x, np.minimum(x, 0.0), np.maximum(x, 0.0)


NO_LOCK = Policy().with_eval(lock_target=False)


def mc_pass(kind, sharpe, sigma, *, a=0.10, b=0.10, ppy=6300, years=3.0, n_paths=40_000, seed=5):
    """P(pass) of a one-phase programme (target b, drawdown a) on IID Gaussian steps."""
    sd = sigma / math.sqrt(ppy)
    s = spec(phases=[phase(b, dd(kind, a))])
    res = simulate(
        s,
        *gaussian_days(sd),
        NO_LOCK,
        n_paths=n_paths,
        horizon_days=365 * years,
        mean_block=1,
        seed=seed,
        target_sharpe_annual=sharpe,
        periods_per_year=ppy,
        eval_only=True,
    )
    return res.p_pass, res.se["p_pass"], sd


# Discretisation bias. The formulas are for continuous monitoring; the engine looks at daily
# closes. With ppy = 6300 steps a year and annual vol 0.15-0.20 a step has sd 0.0019-0.0025, i.e.
# about 2% of the 0.10 barriers. A discretely monitored barrier sits about 0.5826 * sd further
# out (Broadie-Glasserman-Kou), so we compare with the formula evaluated at barriers + 0.5826 sd.
# Measured raw (uncorrected) bias, MC minus formula, at these settings: static between -0.001 and
# +0.004; trailing between +0.003 and +0.011 (positive: a discretely monitored drawdown barrier is
# hit later, and the BGK shift only removes about a third of the trailing bias). It shrinks with
# the step size (trailing at Sharpe 1.5: +0.024 at sd 0.005, +0.004 at 0.0025, +0.003 at 0.00126,
# the last within noise). So: the raw bias is asserted to stay below 0.015, and the corrected
# comparison to stay inside 4 standard errors plus 0.004 (that margin covers the second-order
# discretisation term and the finite 300k-day Gaussian pool, whose sampling error is shared by all
# paths and is not part of the reported standard error).
CASES = [(0.0, 0.20), (1.5, 0.20), (1.0, 0.15), (0.5, 0.20)]


@pytest.mark.parametrize("sharpe,sigma", CASES)
def test_static_pass_probability_matches_closed_form(sharpe, sigma):
    p, se, sd = mc_pass("static", sharpe, sigma)
    raw = an.p_pass_static(sharpe, sigma, 0.10, 0.10)
    corrected = an.p_pass_static(sharpe, sigma, 0.10 + BGK * sd, 0.10 + BGK * sd)
    assert abs(p - corrected) < 4 * se + 0.004
    assert abs(p - raw) < 0.015


@pytest.mark.parametrize("sharpe,sigma", CASES)
def test_trailing_pass_probability_matches_closed_form(sharpe, sigma):
    p, se, sd = mc_pass("trailing_eod", sharpe, sigma)
    raw = an.p_pass_trailing(sharpe, sigma, 0.10, 0.10)
    corrected = an.p_pass_trailing(sharpe, sigma, 0.10 + BGK * sd, 0.10 + BGK * sd)
    assert abs(p - corrected) < 4 * se + 0.004
    assert abs(p - raw) < 0.015


def test_zero_edge_values_are_one_half_and_one_over_e():
    p, se, _ = mc_pass("static", 0.0, 0.20)
    assert abs(p - 0.5) < 4 * se + 0.004
    p, se, _ = mc_pass("trailing_eod", 0.0, 0.20)
    assert abs(p - math.exp(-1.0)) < 4 * se + 0.004


def test_asymmetric_barriers_match_the_closed_form():
    # drawdown 6%, target 10%, positive edge: exercises the a != b branch of the formulas
    p, se, sd = mc_pass("static", 1.0, 0.20, a=0.06, b=0.10)
    corrected = an.p_pass_static(1.0, 0.20, 0.06 + BGK * sd, 0.10 + BGK * sd)
    assert abs(p - corrected) < 4 * se + 0.004


def test_scaling_invariance_at_zero_edge():
    # Only a target and a static floor: the pass probability a / (a + b) does not depend on size.
    # Larger size means larger daily steps and slightly more discretisation bias (formula value
    # 0.375 -> at most about +0.016 at the largest scale here), well inside the tolerance.
    sd = 0.0025
    x = gaussian_days(sd, seed=21)
    s = spec(phases=[phase(0.10, dd("static", 0.06))])
    ps = []
    for scale in (1.0, 2.0, 4.0):
        res = simulate(
            s,
            *x,
            Policy.naive(scale).with_eval(lock_target=False),
            n_paths=20_000,
            horizon_days=365 * 4,
            mean_block=1,
            seed=9,
            target_sharpe_annual=0.0,
            periods_per_year=6300,
            eval_only=True,
        )
        ps.append(res.p_pass)
        assert abs(res.p_pass - 0.375) < 0.02
    assert max(ps) - min(ps) < 0.02


def test_positive_edge_smaller_size_passes_more_often_but_slower():
    sd = 0.01
    x = gaussian_days(sd, 200_000, seed=3)
    s = spec(phases=[phase(0.10, dd("static", 0.10))])
    res = {}
    for scale in (0.5, 1.0, 2.0, 4.0):
        res[scale] = simulate(
            s,
            *x,
            Policy.naive(scale).with_eval(lock_target=False),
            n_paths=8000,
            horizon_days=365 * 8,
            mean_block=1,
            seed=4,
            target_sharpe_annual=1.2,
            periods_per_year=252,
            eval_only=True,
        )
    p = [res[k].p_pass for k in (0.5, 1.0, 2.0, 4.0)]
    t = [res[k].days_to_pass_q50 for k in (0.5, 1.0, 2.0, 4.0)]
    assert all(p[i] > p[i + 1] + 0.03 for i in range(3)), p  # far outside the 0.006 s.e.
    assert all(t[i] > t[i + 1] * 1.2 for i in range(3)), t


def test_edge_scenarios_are_ordered():
    x = gaussian_days(0.01, 100_000, seed=8)
    s = spec(phases=[phase(0.10, dd("static", 0.10))])
    sc = scenarios(
        s,
        *x,
        NO_LOCK,
        1.5,
        n_paths=6000,
        horizon_days=365,
        mean_block=1,
        seed=2,
        eval_only=True,
    )
    assert set(sc) == {"planning", "half", "zero"}
    assert sc["planning"].p_pass > sc["half"].p_pass > sc["zero"].p_pass
    assert sc["planning"].sharpe_annual == pytest.approx(1.5, rel=0.02)
    assert sc["half"].sharpe_annual == pytest.approx(0.75, rel=0.02)
    assert abs(sc["zero"].sharpe_annual) < 1e-9
    with pytest.raises(TypeError):
        scenarios(s, *x, NO_LOCK, 1.5, target_sharpe_annual=1.0)


def test_loss_stress_lowers_the_pass_probability():
    x = gaussian_days(0.01, 100_000, seed=8)
    s = spec(phases=[phase(0.10, dd("static", 0.10))])
    kw = dict(
        n_paths=6000,
        horizon_days=365,
        mean_block=1,
        seed=2,
        target_sharpe_annual=1.0,
        eval_only=True,
    )
    base = simulate(s, *x, NO_LOCK, **kw)
    stressed = simulate(s, *x, NO_LOCK, loss_stress=1.3, **kw)
    assert stressed.p_pass < base.p_pass
    assert stressed.sharpe_annual < base.sharpe_annual


# ------------------------------------------------------------------------- determinism


def _series(seed=0, n=1500):
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0006, 0.007, n)
    return (
        r,
        np.minimum(r, 0) - np.abs(rng.normal(0, 0.002, n)),
        np.maximum(r, 0) + np.abs(rng.normal(0, 0.002, n)),
    )


def _full_spec():
    return spec(
        phases=[
            phase(
                0.08,
                dd("static", 0.10),
                daily_loss={"amount": 0.05, "basis": "day_start_balance"},
                min_trading_days=4,
            ),
            phase(
                0.05,
                dd("static", 0.10),
                daily_loss={"amount": 0.05, "basis": "day_start_balance"},
                min_trading_days=4,
            ),
        ],
        funded=phase(
            None,
            dd("static", 0.10),
            daily_loss={"amount": 0.05, "basis": "day_start_balance"},
            payout={"split": 0.8, "first_after_days": 14, "every_days": 14},
        ),
        fees={"evaluation": 500.0, "refundable_on_first_payout": True},
    )


def test_same_seed_gives_identical_results():
    r, lo, hi = _series()
    s = _full_spec()
    kw = dict(
        n_paths=3000,
        horizon_days=365,
        mean_block=8,
        firm_failure_annual_prob=0.2,
        reset_on_fail=True,
    )
    a = simulate(s, r, lo, hi, seed=17, **kw)
    b = simulate(s, r, lo, hi, seed=17, **kw)
    assert np.array_equal(a.raw, b.raw)
    assert a.summary() == b.summary()
    c = simulate(s, r, lo, hi, seed=18, **kw)
    assert not np.array_equal(a.raw, c.raw)


def test_scenarios_and_policies_share_random_numbers():
    # the same seed means the same resampled days whatever the policy: zero-size trades nothing
    r, lo, hi = _series()
    s = _full_spec()
    a = simulate(s, r, lo, hi, Policy.naive(0.0), n_paths=500, seed=1)
    assert a.p_pass == 0.0 and a.expected_payouts == 0.0


# --------------------------------------------------------------------- result invariants


def test_result_fields_are_consistent():
    r, lo, hi = _series(2)
    s = _full_spec()
    res = simulate(s, r, lo, hi, Policy.naive(1.0), n_paths=4000, seed=5, horizon_days=365)
    # the first evaluation attempt either passes or ends in exactly one way (or is unresolved)
    first_try_pass = res.raw[:, 2] == 0
    assert sum(res.eval_breach.values()) + float(
        np.mean(first_try_pass & (res.raw[:, 0] >= 0))
    ) == pytest.approx(1.0)
    assert 0.0 <= res.p_first_payout <= res.p_pass <= 1.0
    assert res.expected_value == pytest.approx(res.expected_payouts - res.expected_fees)
    assert res.expected_fees <= res.expected_fees_gross + 1e-9
    assert res.ev_per_fee_dollar == pytest.approx(res.expected_value / res.expected_fees_gross)
    assert res.ev_per_30d == pytest.approx(res.expected_value / (365 / 30))
    assert res.expected_payouts_180 <= res.expected_payouts_365 <= res.expected_payouts + 1e-9
    assert res.days_to_pass_q10 <= res.days_to_pass_q50 <= res.days_to_pass_q90
    assert res.p_pass_within(res.n_trading_days) == pytest.approx(res.p_pass)
    assert res.p_pass_within(5) <= res.p_pass_within(50)
    assert res.n_trading_days == round(365 * 252 / 365)
    assert set(res.se) >= {"p_pass", "expected_value"}
    # unverified rule file is flagged
    assert any("unverified" in w or "stale" in w for w in res.warnings)


def test_firm_failure_lowers_expected_value():
    r, lo, hi = _series(3)
    s = _full_spec()
    kw = dict(n_paths=6000, seed=6, horizon_days=365)
    safe = simulate(s, r, lo, hi, **kw)
    risky = simulate(s, r, lo, hi, firm_failure_annual_prob=0.6, **kw)
    assert risky.p_firm_failed > 0.0 and safe.p_firm_failed == 0.0
    assert risky.expected_payouts < safe.expected_payouts


def test_instant_funding_programme_runs():
    s = instant(
        phase(
            None, dd("static", 0.05), payout={"split": 0.9, "first_after_days": 7, "every_days": 7}
        ),
        fees={"evaluation": 300.0},
    )
    r, lo, hi = _series(4)
    res = simulate(s, r, lo, hi, Policy.naive(0.5), n_paths=2000, seed=1)
    assert res.p_pass == 1.0  # funded on day 0
    assert res.expected_payouts > 0


def test_annualised_sharpe_helper():
    x = np.random.default_rng(0).normal(0.001, 0.01, 5000)
    assert annualised_sharpe(x, 252) == pytest.approx(x.mean() / x.std(ddof=1) * math.sqrt(252))
    assert annualised_sharpe(np.zeros(10)) == 0.0


def test_bad_inputs_are_rejected():
    s = _full_spec()
    r, lo, hi = _series()
    with pytest.raises(ValueError):
        simulate(s, r, lo[:-1], hi, n_paths=10)
    with pytest.raises(ValueError):
        simulate(s, r, lo, hi, n_paths=0)
    with pytest.raises(ValueError):
        simulate(s, r, lo, hi, n_paths=10, mean_block=0.5)
    with pytest.raises(ValueError):
        simulate(s, r, lo, hi, n_paths=10, firm_failure_annual_prob=1.0)
    with pytest.raises(ValueError):
        simulate(
            s,
            np.full(50, 0.001),
            np.zeros(50),
            np.full(50, 0.001),
            n_paths=10,
            target_sharpe_annual=1.0,
        )
