"""Position-size policy, evaluated inside the numba kernel as a plain (2, N_POL) array.

Row 0 applies to every evaluation phase, row 1 to the funded phase.

scale           multiplier on unit size.
dd_taper        0..1; scale is multiplied by
                clip(distance_to_floor / max_drawdown_amount, dd_taper_floor, 1) ** dd_taper,
                measured at the start of the day.
coast           once the remaining profit target is within this fraction of the target, scale is
                multiplied by coast_scale (evaluation only; the funded phase has no target).
daily_stop      stop trading for the day after losing this fraction of the initial balance.
                Modelled by capping the day's loss: if the scaled intraday low reaches the stop,
                the day closes at -daily_stop (no slippage through the stop is modelled).
daily_cap       stop for the day after gaining this fraction: a day that CLOSES above the cap is
                truncated to +daily_cap. This is how consistency rules are respected. The intraday
                high is never used to bank the cap, because recorded highs are upper bounds.
lock_target     evaluation only: flatten as soon as intraday equity reaches the profit target, if
                closing the day there completes the phase (minimum days and consistency included).
payout_cushion  funded only: a withdrawal never leaves the balance closer than this fraction of
                the initial balance to the drawdown floor that applies after the payout.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

POL_SCALE = 0
POL_TAPER = 1
POL_TAPER_FLOOR = 2
POL_COAST = 3
POL_COAST_SCALE = 4
POL_DSTOP = 5
POL_DCAP = 6
POL_LOCK = 7
POL_CUSHION = 8
N_POL = 9


@dataclass(frozen=True)
class PhasePolicy:
    scale: float = 1.0
    dd_taper: float = 0.0
    dd_taper_floor: float = 0.25
    coast: float = 0.0
    coast_scale: float = 0.5
    daily_stop: float | None = None
    daily_cap: float | None = None
    lock_target: bool = False
    payout_cushion: float = 0.0

    def __post_init__(self) -> None:
        if self.scale < 0:
            raise ValueError("scale must be >= 0")
        if not 0.0 <= self.dd_taper <= 1.0:
            raise ValueError("dd_taper must be in [0, 1]")
        if not 0.0 < self.dd_taper_floor <= 1.0:
            raise ValueError("dd_taper_floor must be in (0, 1]")
        if not 0.0 <= self.coast <= 1.0:
            raise ValueError("coast must be in [0, 1]")
        if self.coast_scale < 0:
            raise ValueError("coast_scale must be >= 0")
        for name in ("daily_stop", "daily_cap"):
            v = getattr(self, name)
            if v is not None and v <= 0:
                raise ValueError(f"{name} must be > 0 or None")
        if self.payout_cushion < 0:
            raise ValueError("payout_cushion must be >= 0")

    def to_row(self) -> np.ndarray:
        row = np.empty(N_POL, dtype=np.float64)
        row[POL_SCALE] = self.scale
        row[POL_TAPER] = self.dd_taper
        row[POL_TAPER_FLOOR] = self.dd_taper_floor
        row[POL_COAST] = self.coast
        row[POL_COAST_SCALE] = self.coast_scale
        row[POL_DSTOP] = np.inf if self.daily_stop is None else self.daily_stop
        row[POL_DCAP] = np.inf if self.daily_cap is None else self.daily_cap
        row[POL_LOCK] = 1.0 if self.lock_target else 0.0
        row[POL_CUSHION] = self.payout_cushion
        return row


@dataclass(frozen=True)
class Policy:
    evaluation: PhasePolicy = field(default_factory=PhasePolicy)
    funded: PhasePolicy = field(default_factory=PhasePolicy)

    def to_array(self) -> np.ndarray:
        return np.vstack([self.evaluation.to_row(), self.funded.to_row()])

    @staticmethod
    def naive(scale: float = 1.0) -> Policy:
        """Constant size in every phase, no state dependence."""
        return Policy(PhasePolicy(scale=scale), PhasePolicy(scale=scale))

    def with_eval(self, **kw) -> Policy:
        return replace(self, evaluation=replace(self.evaluation, **kw))

    def with_funded(self, **kw) -> Policy:
        return replace(self, funded=replace(self.funded, **kw))

    def describe(self) -> dict[str, dict]:
        return {"evaluation": dict(self.evaluation.__dict__), "funded": dict(self.funded.__dict__)}
