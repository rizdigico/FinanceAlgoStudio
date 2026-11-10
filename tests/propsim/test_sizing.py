"""The optimiser against the naive scale = 1 policy, on a synthetic positive-edge series."""

from __future__ import annotations

import math

import numpy as np
import pytest

from rizalgo.propsim.montecarlo import PropSimResult
from rizalgo.propsim.policy import PhasePolicy, Policy
from rizalgo.propsim.sizing import PROFILES, optimise, reference_scale

from .helpers import dd, phase, spec

DL = {"amount": 0.05, "basis": "day_start_balance", "includes_floating": True}


def program():
    return spec(
        phases=[phase(0.08, dd("static", 0.10), daily_loss=DL, min_trading_days=4)],
        funded=phase(
            None,
            dd("static", 0.10),
            daily_loss=DL,
            payout={"split": 0.8, "first_after_days": 14, "every_days": 14, "min_amount": 200.0},
        ),
        fees={"evaluation": 500.0, "refundable_on_first_payout": True},
    )


def series(n=1500, seed=0):
    """Unit-size path with a real edge (annual Sharpe about 2) and small account volatility."""
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0004, 0.003, n)
    lo = np.minimum(r, 0.0) - np.abs(rng.normal(0, 0.001, n))
    hi = np.maximum(r, 0.0) + np.abs(rng.normal(0, 0.001, n))
    return r, lo, hi


def rows(table, stage):
    return [x for x in table if x["stage"] == stage]


@pytest.mark.parametrize("profile", ["fast", "consistent"])
def test_optimiser_beats_naive_scale_one_on_its_own_objective(profile):
    r, lo, hi = series()
    pol, res, table = optimise(
        program(), r, lo, hi, profile, 1.5, n_paths=1500, budget=60, seed=3, pass_within_days=60
    )
    naive = rows(table, "naive")[0]
    chosen = rows(table, "chosen:planning")[0]
    # both rows are scored on the same fresh paths with the same score function
    assert chosen["objective"] > naive["objective"] * 1.05 + 1e-9
    assert isinstance(res, PropSimResult) and isinstance(pol, Policy)
    assert set(res.scenarios) == {"planning", "half", "zero"}
    assert res.scenarios["planning"].p_pass == res.p_pass
    # a unit-size account is far too small for this series: the optimiser sizes up
    assert pol.evaluation.scale > 1.5


def test_safe_profile_returns_a_feasible_policy_that_beats_naive():
    r, lo, hi = series()
    pol, res, table = optimise(
        program(), r, lo, hi, "safe", 1.5, n_paths=1500, budget=60, seed=3, min_payout_prob=0.5
    )
    naive = rows(table, "naive")[0]
    chosen = rows(table, "chosen:planning")[0]
    assert chosen["feasible"]
    assert res.expected_value > 0
    assert res.p_payout_given_funded >= 0.5
    # unit size cannot meet the payout requirement on this series, or it is no safer
    assert (not naive["feasible"]) or chosen["objective"] <= naive["objective"] + 1e-12


def test_table_reports_chosen_policy_at_three_edges():
    r, lo, hi = series()
    _, res, table = optimise(
        program(), r, lo, hi, "consistent", 1.5, n_paths=800, budget=30, seed=1
    )
    stages = [x["stage"] for x in table]
    assert stages[-4:] == ["naive", "chosen:planning", "chosen:half", "chosen:zero"]
    assert 1 < len(rows(table, "grid")) + len(rows(table, "refine")) <= 30
    half, zero, plan = (rows(table, f"chosen:{k}")[0] for k in ("half", "zero", "planning"))
    # the policy is judged honestly: with no edge the expected value falls
    assert zero["expected_value"] < plan["expected_value"]
    assert half["expected_value"] <= plan["expected_value"] + 1e-6
    assert res.scenarios["zero"].sharpe_annual == pytest.approx(0.0, abs=1e-9)


def test_optimiser_is_deterministic():
    r, lo, hi = series()
    a = optimise(program(), r, lo, hi, "consistent", 1.5, n_paths=600, budget=25, seed=4)
    b = optimise(program(), r, lo, hi, "consistent", 1.5, n_paths=600, budget=25, seed=4)
    assert a[0] == b[0]
    assert a[2] == b[2]
    assert np.array_equal(a[1].raw, b[1].raw)


def test_budget_is_respected_and_naive_is_always_a_candidate():
    r, lo, hi = series()
    _, _, table = optimise(program(), r, lo, hi, "fast", 1.5, n_paths=500, budget=5, seed=1)
    search = rows(table, "grid") + rows(table, "refine")
    assert len(search) <= 5
    assert any(x["eval_scale"] == 1.0 and x["funded_scale"] == 1.0 for x in search)


def test_bad_arguments():
    r, lo, hi = series(200)
    with pytest.raises(ValueError):
        optimise(program(), r, lo, hi, "reckless", 1.0)
    with pytest.raises(ValueError):
        optimise(program(), r, lo, hi, "fast", 1.0, budget=0)
    assert PROFILES == ("fast", "consistent", "safe")


def test_reference_scale_sets_a_month_of_vol_to_a_quarter_of_the_drawdown():
    r, _, _ = series()
    s = program()
    ref = reference_scale(s, r, 252)
    month_vol = float(np.std(r, ddof=1)) * math.sqrt(252 / 12) * ref
    assert month_vol == pytest.approx(0.25 * 0.10)
    with pytest.raises(ValueError):
        reference_scale(s, np.zeros(10), 252)


def test_policy_validation_and_helpers():
    p = Policy.naive(2.0)
    assert p.evaluation.scale == p.funded.scale == 2.0
    assert p.with_eval(scale=3.0).evaluation.scale == 3.0 and p.evaluation.scale == 2.0
    assert p.to_array().shape == (2, 9)
    assert set(p.describe()) == {"evaluation", "funded"}
    assert hash(p) == hash(Policy.naive(2.0))
    for bad in (
        dict(scale=-1),
        dict(dd_taper=1.5),
        dict(dd_taper_floor=0.0),
        dict(coast=2.0),
        dict(daily_stop=0.0),
        dict(daily_cap=-0.1),
        dict(payout_cushion=-1),
    ):
        with pytest.raises(ValueError):
            PhasePolicy(**bad)
