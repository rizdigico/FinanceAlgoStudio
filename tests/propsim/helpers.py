"""Builders for small, hand-checkable programme specs."""

from __future__ import annotations

from typing import Any

from rizalgo.propsim.policy import Policy
from rizalgo.propsim.spec import ProgramSpec

SIZE = 100_000.0

# A trading day equals a calendar day, so payout timing and fee cycles can be read off directly.
PPY = 365

# No intraday flattening at the target: evaluation days close where the series says they close.
NO_LOCK = Policy().with_eval(lock_target=False)


def dd(kind: str = "static", amount: float = 0.10, **kw: Any) -> dict[str, Any]:
    return {"type": kind, "amount": amount, **kw}


def phase(target: float | None = 0.10, drawdown: dict | None = None, **kw: Any) -> dict[str, Any]:
    out: dict[str, Any] = {"max_drawdown": drawdown or dd()}
    if target is not None:
        out["profit_target"] = target
    out.update(kw)
    return out


def spec(
    phases: list[dict] | None = None,
    funded: dict | None = None,
    fees: dict | None = None,
    **kw: Any,
) -> ProgramSpec:
    """Default: one evaluation phase (+10%, static 10% drawdown) and a funded phase."""
    raw: dict[str, Any] = {
        "id": "test",
        "firm": "Test",
        "program": "Test",
        "market": "cfd",
        "account_size": SIZE,
        "phases": [phase()] if phases is None else phases,
        "funded": funded or phase(None, payout={"split": 0.8}),
    }
    if fees is not None:
        raw["fees"] = fees
    raw.update(kw)
    return ProgramSpec.model_validate(raw)


def instant(funded: dict, fees: dict | None = None) -> ProgramSpec:
    """Instant-funding programme (no evaluation phases)."""
    return spec(phases=[], funded=funded, fees=fees)
