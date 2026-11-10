"""Sizing optimiser: find the position-size policy that is best for one objective.

Profiles
    fast        maximise P(funded phase reached within ``pass_within_days`` trading days).
    consistent  maximise expected value (payouts - fees) per 30 calendar days over the horizon.
    safe        minimise P(first funded account breached within 180 calendar days of funding),
                subject to expected value > 0 and to P(at least one payout | funded) >=
                ``min_payout_prob`` (the payout requirements must actually be met).

Method. Every candidate is scored on the SAME resampled paths (common random numbers), so
differences between candidates are not Monte Carlo noise. The search is coarse to fine: a grid
over the evaluation and funded size multipliers, then coordinate refinement of every policy
parameter with the size steps shrinking (x1.5, x1.25, x1.1) until ``budget`` candidate
evaluations are used or nothing improves. The naive constant-size policy (scale 1) is always a
candidate.

Honest reporting. Choosing the best of many candidates on one set of paths flatters the winner,
so the returned result is re-run on fresh paths (a different seed). It carries
``result.scenarios`` with the same policy at the planning, half and zero edge: a policy that
only works at the full planning Sharpe shows up there. The optimisation itself runs at the
planning Sharpe.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from rizalgo.propsim.montecarlo import (
    PropSimResult,
    SimContext,
    scenarios_from_context,
)
from rizalgo.propsim.policy import PhasePolicy, Policy
from rizalgo.propsim.spec import ProgramSpec

PROFILES = ("fast", "consistent", "safe")
_FRESH_SEED_OFFSET = 7919


def _score(profile: str, res: PropSimResult, pass_within_days: float, min_payout_prob: float):
    """(sortable score tuple - larger is better, objective value, feasible)."""
    if profile == "fast":
        obj = res.p_pass_within(pass_within_days)
        return (1, obj, res.p_pass), obj, True
    if profile == "consistent":
        obj = res.ev_per_30d
        return (1, obj, res.p_pass), obj, True
    # safe
    obj = res.p_funded_breach_180
    pay_ok = (not math.isnan(res.p_payout_given_funded)) and (
        res.p_payout_given_funded >= min_payout_prob
    )
    feasible = bool(res.expected_value > 0 and pay_ok and not math.isnan(obj))
    if feasible:
        return (1, -obj, res.expected_value), obj, True
    # infeasible candidates are ranked by how close they are to feasibility
    pay = 0.0 if math.isnan(res.p_payout_given_funded) else res.p_payout_given_funded
    return (0, min(pay, min_payout_prob) + res.p_pass, res.expected_value), obj, False


def _row(tag: str, pol: Policy, res: PropSimResult, obj: float, feasible: bool) -> dict:
    e, f = pol.evaluation, pol.funded
    return {
        "stage": tag,
        "objective": obj,
        "feasible": feasible,
        "eval_scale": e.scale,
        "eval_dd_taper": e.dd_taper,
        "eval_coast": e.coast,
        "eval_coast_scale": e.coast_scale,
        "eval_daily_stop": e.daily_stop,
        "eval_daily_cap": e.daily_cap,
        "funded_scale": f.scale,
        "funded_dd_taper": f.dd_taper,
        "funded_daily_stop": f.daily_stop,
        "funded_daily_cap": f.daily_cap,
        "funded_payout_cushion": f.payout_cushion,
        "p_pass": res.p_pass,
        "days_to_pass_q50": res.days_to_pass_q50,
        "p_first_payout": res.p_first_payout,
        "p_funded_breach_180": res.p_funded_breach_180,
        "expected_value": res.expected_value,
        "ev_per_30d": res.ev_per_30d,
        "sharpe_annual": res.sharpe_annual,
    }


def reference_scale(spec: ProgramSpec, ret: np.ndarray, periods_per_year: float) -> float:
    """Size at which one month of unit-series volatility is a quarter of the drawdown limit."""
    sd = float(np.std(ret, ddof=1))
    if sd <= 0:
        raise ValueError("the unit series has zero volatility")
    first = spec.phases[0] if spec.phases else spec.funded
    month_vol = sd * math.sqrt(periods_per_year / 12.0)
    return 0.25 * first.max_drawdown.amount / month_vol


def optimise(
    spec: ProgramSpec,
    ret,
    low,
    high,
    profile: str,
    planning_sharpe: float,
    *,
    n_paths: int = 4000,
    budget: int = 200,
    seed: int = 0,
    horizon_days: float = 365,
    mean_block: float = 10,
    periods_per_year: float = 252,
    loss_stress: float = 1.0,
    reset_on_fail: bool = False,
    firm_failure_annual_prob: float = 0.0,
    pass_within_days: float = 30,
    min_payout_prob: float = 0.5,
) -> tuple[Policy, PropSimResult, list[dict]]:
    """Search for the best policy for ``profile``.

    Returns ``(policy, result, table)``. ``result`` is the chosen policy at the planning Sharpe
    on fresh paths, with ``result.scenarios`` = {"planning", "half", "zero"}. ``table`` has one
    row per candidate tried (stage "grid"/"refine", scored on the search paths), then "naive",
    "chosen:planning", "chosen:half" and "chosen:zero" rows scored on the fresh paths.
    """
    if profile not in PROFILES:
        raise ValueError(f"profile must be one of {PROFILES}")
    if budget < 1:
        raise ValueError("budget must be >= 1")
    common = dict(
        n_paths=n_paths,
        horizon_days=horizon_days,
        mean_block=mean_block,
        periods_per_year=periods_per_year,
        loss_stress=loss_stress,
        reset_on_fail=reset_on_fail,
        firm_failure_annual_prob=firm_failure_annual_prob,
    )
    ctx = SimContext.build(
        spec,
        ret,
        low,
        high,
        seed=seed,
        target_sharpe_annual=planning_sharpe,
        eval_only=(profile == "fast"),
        **common,
    )
    s_ref = reference_scale(spec, ctx.series[0], periods_per_year)

    table: list[dict] = []
    cache: dict[Policy, tuple] = {}
    used = 0

    def evaluate(pol: Policy, tag: str):
        nonlocal used
        if pol in cache:
            return cache[pol]
        if used >= budget:
            return None
        used += 1
        res = ctx.result(pol)
        score, obj, feasible = _score(profile, res, pass_within_days, min_payout_prob)
        table.append(_row(tag, pol, res, obj, feasible))
        cache[pol] = (score, obj, feasible)
        return cache[pol]

    naive = Policy.naive(1.0)
    best_pol = naive
    best = evaluate(naive, "grid")

    def consider(pol: Policy, tag: str) -> bool:
        nonlocal best_pol, best
        got = evaluate(pol, tag)
        if got is not None and got[0] > best[0]:
            best_pol, best = pol, got
            return True
        return False

    # ---- stage 1: coarse grid over the two size multipliers ----
    if budget >= 60:
        e_mults = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0)
        f_mults = (0.125, 0.25, 0.5, 1.0, 2.0)
    else:
        e_mults = (0.5, 1.0, 2.0, 4.0)
        f_mults = (0.25, 0.5, 1.0)
    if profile == "fast":
        f_mults = (1.0,)  # the funded phase does not enter this objective
    for em in e_mults:
        for fm in f_mults:
            consider(Policy(PhasePolicy(scale=s_ref * em), PhasePolicy(scale=s_ref * fm)), "grid")

    # ---- stage 2: coordinate refinement ----
    first = spec.phases[0] if spec.phases else None
    target = first.profit_target if first is not None else None
    e_rules = first if first is not None else spec.funded
    f_rules = spec.funded

    def stop_levels(rules) -> list[float | None]:
        base = rules.daily_loss.amount if rules.daily_loss else 0.25 * rules.max_drawdown.amount
        return [None, 0.25 * base, 0.5 * base, 0.8 * base]

    cap_e: list[float | None] = [None]
    if target is not None:
        cap_e += [x * target for x in (0.2, 0.3, 0.4, 0.5)]
    cap_f: list[float | None] = [None, 0.005, 0.01, 0.02]
    dd_f = f_rules.max_drawdown.amount

    def moves(pol: Policy, step: float) -> list[Policy]:
        e, f = pol.evaluation, pol.funded
        out = [pol.with_eval(scale=e.scale * step), pol.with_eval(scale=e.scale / step)]
        if profile != "fast":
            out += [pol.with_funded(scale=f.scale * step), pol.with_funded(scale=f.scale / step)]
        out += [pol.with_eval(dd_taper=v) for v in (0.0, 0.5, 1.0)]
        out += [
            pol.with_eval(coast=c, coast_scale=cs)
            for c, cs in ((0.0, 0.5), (0.25, 0.5), (0.5, 0.5), (0.25, 0.25))
        ]
        out += [pol.with_eval(daily_cap=v) for v in cap_e]
        out += [pol.with_eval(daily_stop=v) for v in stop_levels(e_rules)]
        if profile != "fast":
            out += [pol.with_funded(dd_taper=v) for v in (0.0, 0.5, 1.0)]
            out += [pol.with_funded(daily_stop=v) for v in stop_levels(f_rules)]
            out += [pol.with_funded(daily_cap=v) for v in cap_f]
            out += [pol.with_funded(payout_cushion=v) for v in (0.0, 0.5 * dd_f, dd_f)]
        return out

    for step in (1.5, 1.25, 1.1):
        improved = True
        while improved and used < budget:
            improved = False
            for cand in moves(best_pol, step):
                if used >= budget:
                    break
                if consider(cand, "refine"):
                    improved = True

    # ---- report on fresh paths, at three edges ----
    fresh = SimContext.build(
        spec,
        ret,
        low,
        high,
        seed=seed + _FRESH_SEED_OFFSET,
        target_sharpe_annual=planning_sharpe,
        **common,
    )
    naive_res = fresh.result(naive)
    _, obj, feas = _score(profile, naive_res, pass_within_days, min_payout_prob)
    table.append(_row("naive", naive, naive_res, obj, feas))
    scen = scenarios_from_context(fresh, best_pol, planning_sharpe)
    for name, res in scen.items():
        _, obj, feas = _score(profile, res, pass_within_days, min_payout_prob)
        table.append(_row(f"chosen:{name}", best_pol, res, obj, feas))
    result = replace(scen["planning"], scenarios=scen)
    if profile == "safe" and not table[-3]["feasible"]:
        result.warnings.append(
            "safe profile: no candidate met the constraints (expected value > 0 and payout "
            "probability); the policy returned is the closest one found"
        )
    return best_pol, result, table
