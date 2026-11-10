"""Strategy interface and sizing helpers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np

from rizalgo.core.types import FREQ_SECONDS, BarData, Instrument, Signals
from rizalgo.features.rolling import log_returns, rolling_std


@dataclass
class Context:
    """Everything a strategy may use besides the bars. Nothing here may contain future data."""

    instrument: Instrument
    q2a: np.ndarray  # quote -> account currency, per bar
    capital: float = 100_000.0
    aux: dict = field(default_factory=dict)  # external point-in-time inputs keyed by name


class Strategy(ABC):
    """A strategy turns bars into Signals. It must be causal and deterministic.

    ``defaults`` are the parameters; ``grid`` (optional) is the search space used by gate G4.
    ``fitted`` marks strategies that learn from data (models), which changes how G4 treats them.
    """

    name: str = "strategy"
    defaults: dict = {}
    grid: dict | None = None
    fitted: bool = False
    tunable: list[str] | None = None  # numeric parameters the neighbourhood stress may perturb

    @abstractmethod
    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals: ...

    def params(self, overrides: dict | None = None) -> dict:
        p = dict(self.defaults)
        if overrides:
            p.update(overrides)
        return p


def vol_target_units(
    bars: BarData,
    ctx: Context,
    ann_vol: float = 0.10,
    lookback_days: int = 20,
    max_leverage: float = 20.0,
) -> np.ndarray:
    """Position size (units) that targets ``ann_vol`` annualised volatility of account equity.

    Uses a trailing volatility estimate, so the size at bar i depends only on bars up to i.
    One common risk unit across strategies is what makes their return streams comparable and
    lets the portfolio layer scale them linearly.
    """
    bar_sec = FREQ_SECONDS[bars.freq]
    bars_per_day = max(1, 86_400 // bar_sec)
    w = max(20, lookback_days * bars_per_day)  # fixed: must not depend on the sample length
    r = log_returns(bars.mid_c)
    sd_bar = rolling_std(r, w)
    daily_vol = sd_bar * np.sqrt(bars_per_day)
    target_daily = ann_vol / np.sqrt(252.0)
    px = bars.mid_c
    with np.errstate(divide="ignore", invalid="ignore"):
        units = ctx.capital * target_daily / (px * daily_vol * ctx.q2a)
        cap = ctx.capital * max_leverage / (px * ctx.q2a)
    units = np.minimum(units, cap)
    units[~np.isfinite(units)] = 0.0
    return units


def positions_to_signals(desired: np.ndarray) -> Signals:
    """Turn a desired-position path into orders: emit a target only when it changes."""
    d = np.asarray(desired, dtype=np.float64)
    tgt = np.full(len(d), np.nan)
    change = np.empty(len(d), dtype=bool)
    change[0] = d[0] != 0.0
    change[1:] = d[1:] != d[:-1]
    tgt[change] = d[change]
    return Signals(target=tgt)


def hold_direction(direction: np.ndarray, units: np.ndarray) -> np.ndarray:
    """Desired position = direction (-1/0/+1) times the size fixed when the direction changed.

    Size is frozen at entry so a position is not re-traded every bar as volatility drifts.
    """
    d = np.asarray(direction, dtype=np.float64)
    n = len(d)
    change = np.empty(n, dtype=bool)
    change[0] = True
    change[1:] = d[1:] != d[:-1]
    idx = np.where(change, np.arange(n), 0)
    np.maximum.accumulate(idx, out=idx)
    return d * units[idx]


class Ensemble(Strategy):
    """Several strategies run side by side at fixed weights and judged as one candidate.

    Each member trades its own positions; the ensemble's return is the weighted sum of the
    members' returns. Members are ``(strategy, params, weight)`` or
    ``(strategy, params, weight, freq)``; a member without its own bar size uses the
    candidate's. The weights are part of the frozen specification.
    """

    fitted = False
    tunable: list[str] = []

    def __init__(self, members: list[tuple], name: str = "ensemble"):
        if not members:
            raise ValueError("an ensemble needs at least one member")
        self.name = name
        self.members = [(m[0], m[0].params(m[1]), float(m[2]), m[3] if len(m) > 3 else None)
                        for m in members]  # fmt: skip
        self.defaults = {
            "members": [[m.name, p, w, f] for m, p, w, f in self.members],
        }
        self.grid = None

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        raise NotImplementedError("an ensemble is evaluated member by member, not as one signal")
