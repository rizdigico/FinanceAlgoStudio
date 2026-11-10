"""Connect gauntlet verdicts to PropSim (gate G7).

Takes one or more validated candidates, builds the portfolio if there are several, and runs the
programme at three edge levels: the planning Sharpe, half of it, and zero. The deploy rule is
positive expected value at half the planning Sharpe.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from rizalgo.core.config import missions_dir
from rizalgo.core.types import Daily
from rizalgo.engine.metrics import periods_per_year
from rizalgo.portfolio.build import Component, build
from rizalgo.propsim import is_stale, load_program, optimise


def load_component(mission: str, name: str, root: Path | None = None) -> tuple[Component, dict]:
    d = (root or missions_dir()) / mission / "verdicts"
    meta = json.loads((d / f"{name}.json").read_text())
    z = np.load(d / f"{name}.npz")
    daily = Daily(z["day"], z["ret"], z["low"], z["high"])
    v = meta["verdict"]
    return Component(name, daily, float(v["planning_sharpe"]), v["grade"]), meta


def _row(label: str, r) -> str:
    return (
        f"| {label} | {r.sharpe_annual:.2f} | {r.p_pass:.1%} | "
        f"{'-' if np.isnan(r.days_to_pass_q50) else f'{r.days_to_pass_q50:.0f}'} | "
        f"{r.p_first_payout:.1%} | {r.p_funded_breach_180:.1%} | {r.expected_payouts_365:,.0f} | "
        f"{r.expected_fees:,.0f} | {r.expected_value:,.0f} | {r.ev_per_fee_dollar:.2f} |"
    )


def run(
    program: str,
    components: list[tuple[str, str]],
    profile: str = "consistent",
    *,
    n_paths: int = 4000,
    seed: int = 0,
    root: Path | None = None,
) -> str:
    """Markdown report for a programme and a list of (mission, verdict name) components."""
    spec = load_program(program)
    loaded = [load_component(m, n, root) for m, n in components]
    comps = [c for c, _ in loaded]
    notes: list[str] = []
    for c, meta in loaded:
        label = meta["verdict"]["label"]
        if label not in ("COMPONENT", "CORE"):
            notes.append(
                f"`{c.name}` has verdict {label}, not Component or Core. Its numbers are "
                "illustrative only; it is not cleared for deployment."
            )
    if len(comps) == 1:
        daily, planning, stress = comps[0].daily, comps[0].planning_sharpe, 1.0
        what = f"`{comps[0].name}`"
    else:
        usable = [c for c in comps if c.planning_sharpe > 0]
        if not usable:
            usable = comps
            for c in usable:
                c.planning_sharpe = 0.0
        port = build(usable)
        daily = port.daily
        planning = float(port.stats["planning_sharpe_stressed"])
        stress = float(port.stats["loss_stress_factor"])
        what = f"portfolio of {len(usable)} components ({', '.join(port.names)})"
        notes.append(
            f"Portfolio planning Sharpe {port.stats['planning_sharpe']:.2f} "
            f"({planning:.2f} with stressed correlations, which is the figure used); "
            f"losses scaled by {stress:.2f} for correlation stress; "
            f"{port.stats['n_clusters']} independent clusters."
        )
    ppy = periods_per_year(daily.day)
    if planning <= 0:
        notes.append(
            "Planning Sharpe is zero: there is no validated edge, so every scenario below is "
            "the zero-edge case. Sizing cannot create an edge."
        )
    if not spec.source.verified:
        notes.append(
            f"Programme rules are NOT verified against the firm's page ({spec.source.notes})"
        )
    elif is_stale(spec):
        notes.append(
            "Programme rules were verified more than 30 days ago; re-check before relying on them."
        )

    policy, res, _ = optimise(
        spec, daily.ret, daily.low, daily.high, profile, max(planning, 0.0),
        n_paths=n_paths, seed=seed, periods_per_year=ppy, loss_stress=stress,
    )  # fmt: skip
    sc = res.scenarios or {"planning": res}
    half = sc.get("half", res)
    zero = sc.get("zero", res)
    plan_res = sc.get("planning", res)
    cleared = all(meta["verdict"]["label"] in ("COMPONENT", "CORE") for _, meta in loaded)
    deploy = cleared and planning > 0 and half.expected_value > 0
    if zero.expected_value > 0:
        notes.append(
            f"The zero-edge scenario already shows positive value ({zero.expected_value:,.0f}). "
            "That comes from the payoff asymmetry (losses capped at the fee, profits shared) at "
            "high risk, not from skill. Firms treat that pattern as gambling and can refuse "
            "payouts for it, and a real zero-skill account loses to costs, so it is not counted: "
            f"the value attributable to the validated edge is "
            f"{plan_res.expected_value - zero.expected_value:,.0f}."
        )
    L = [
        f"# PropSim: {spec.firm} {spec.program} ({spec.account_size:,.0f} {spec.currency})",
        "",
        f"Input: {what}. Profile: **{profile}**. {n_paths:,} simulated paths per scenario, "
        f"{len(daily.ret)} days of history resampled in blocks.",
        "",
        f"**Deploy rule (validated edge, and positive value at half the planning Sharpe): "
        f"{'met' if deploy else 'NOT met'}.**",
        "",
        "| Scenario | Sharpe | Pass | Median days to pass | First payout | Funded breach in 180 days | "
        "Payouts in 365 days | Fees | Expected value | Value per fee unit |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for key, label in (("planning", "Planning edge"), ("half", "Half edge"), ("zero", "Zero edge")):
        if key in sc:
            L.append(_row(label, sc[key]))
    L += [
        "",
        "**Chosen sizing:**",
        "",
        "```json",
        json.dumps(policy.describe(), indent=1),
        "```",
        "",
    ]
    eb = res.eval_breach
    L.append(
        "Evaluation failures at the planning edge: "
        + ", ".join(f"{k.replace('_', ' ')} {v:.1%}" for k, v in eb.items() if v > 0.0005)
        + "."
    )
    for w in [*notes, *res.warnings]:
        L.append(f"- {w}")
    L += [
        "",
        "Days are trading days. Money is in account currency. Sizing is a multiple of each "
        "component's unit size (10% annual volatility on the account). Intraday order of highs "
        "and lows is unknown, so breaches are judged pessimistically.",
    ]
    return "\n".join(L) + "\n"


def run_for_verdict(program: str, mission: str, name: str, profile: str = "consistent",
                    n_paths: int = 4000) -> str:  # fmt: skip
    """``name`` may list several verdicts separated by commas, each optionally `mission:name`."""
    comps = []
    for tok in name.split(","):
        tok = tok.strip()
        if not tok:
            continue
        m, _, n = tok.rpartition(":")
        comps.append((m or mission, n))
    report = run(program, comps, profile, n_paths=n_paths)
    out = missions_dir() / mission / "propsim"
    out.mkdir(parents=True, exist_ok=True)
    tag = "+".join(n for _, n in comps)[:80]
    (out / f"{program}__{tag}__{profile}.md").write_text(report)
    return report
