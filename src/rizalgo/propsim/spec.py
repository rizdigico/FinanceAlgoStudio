"""Prop-firm programme schema (pydantic v2) and YAML loader.

One YAML file per programme lives in ``configs/propfirms/<id>.yaml``. Conventions:

* Rule sizes that the firms quote as a percentage (profit target, drawdown, daily loss,
  consistency shares, profitable-day threshold) are FRACTIONS of the phase's initial balance.
* Money amounts (fees, payout cap / minimum / buffer, winning-day threshold) are ABSOLUTE,
  in ``currency`` (fees may be in ``fees.currency`` when the firm bills in another currency).
* Every evaluation phase and the funded phase start a fresh account at the initial balance.
* ``null`` means "no such rule" for a rule field and "unknown" for a fee; unknown values are
  never guessed - they are listed in ``source.notes``.

Fields beyond the original brief exist because verified firm rules needed them:
``PhaseRules.min_profitable_days`` / ``profitable_day_min`` (The5ers),
``Consistency.max_day_share_of_target`` (HyroTrader's "profit distribution" rule),
``DailyLoss.amount_of`` (The5ers: percent of the day's start value, not of initial balance),
``Payout.max_share_of_profit`` / ``floor_locks_after_payout`` (Topstep), ``Payout.forfeit_excess``
(HyroTrader), ``Payout.min_amount_basis``, ``Fees.refund_share`` (The5ers 70% refund) and
``Fees.currency`` / ``fx_to_account`` (FTMO bills in EUR).
"""

from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from rizalgo.core.config import configs_dir


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Fees(_Model):
    evaluation: float | None = Field(0.0, ge=0)  # one-time purchase fee; None = unknown
    monthly: float | None = Field(0.0, ge=0)  # recurring fee per 30 days while in evaluation
    activation: float | None = Field(0.0, ge=0)  # charged on reaching the funded phase
    reset: float | None = Field(
        None, ge=0
    )  # cost of restarting a failed evaluation; None = buy new
    refundable_on_first_payout: bool = False
    refund_share: float = Field(1.0, ge=0, le=1)  # share of the evaluation fee that is refunded
    currency: str | None = None  # currency the fees are billed in when it differs from the account
    fx_to_account: float | None = Field(None, gt=0)  # fee currency -> account currency; None = 1.0


class MaxDrawdown(_Model):
    type: Literal["static", "trailing_intraday", "trailing_eod"]
    amount: float = Field(gt=0, lt=1)
    # at_initial_balance: the floor stops trailing once it reaches initial balance + lock_offset
    lock: Literal["none", "at_initial_balance"] = "none"
    lock_offset: float = 0.0  # fraction of initial balance


class DailyLoss(_Model):
    amount: float = Field(gt=0, lt=1)
    # what ``amount`` is a fraction of: the initial balance, or the day's reference value (basis)
    amount_of: Literal["initial_balance", "basis"] = "initial_balance"
    basis: Literal["day_start_balance", "day_start_equity", "prior_day_high_of_balance_equity"]
    includes_floating: bool = True
    action: Literal["breach", "pause_day"] = "breach"


class Consistency(_Model):
    # best single day's profit as a share of total profit; None = no such rule
    max_best_day_share: float | None = Field(None, gt=0, le=1)
    applies_to: Literal["pass", "payout"] = "pass"
    # profit counted towards the target from any one day is capped at this share of the target
    max_day_share_of_target: float | None = Field(None, gt=0, le=1)


class Payout(_Model):
    first_after_days: float = Field(0, ge=0)  # calendar days after the funded account starts
    every_days: float = Field(0, ge=0)  # calendar days between payouts
    split: float = Field(gt=0, le=1)  # trader's share of the withdrawn profit
    min_amount: float = Field(0.0, ge=0)  # absolute
    min_amount_basis: Literal["gross", "net"] = "gross"  # before or after the split
    cap: float | None = Field(None, gt=0)  # per payout, absolute, on the withdrawn (gross) profit
    max_share_of_profit: float = Field(1.0, gt=0, le=1)  # of the profit above initial balance
    min_winning_days: int = Field(0, ge=0)  # per payout cycle
    winning_day_min: float = Field(0.0, ge=0)  # absolute
    buffer: float = Field(0.0, ge=0)  # absolute profit that must remain after a withdrawal
    max_payouts: int | None = Field(None, gt=0)
    # after a payout the trailing high-water mark restarts from the new balance
    balance_resets_drawdown: bool = False
    # after the first payout the floor is fixed at initial balance + max_drawdown.lock_offset
    floor_locks_after_payout: bool = False
    # profit above what a payout may withdraw is lost (balance returns to initial + buffer)
    forfeit_excess: bool = False


class PhaseRules(_Model):
    name: str = ""
    profit_target: float | None = Field(None, gt=0)  # None for the funded phase
    max_drawdown: MaxDrawdown
    daily_loss: DailyLoss | None = None
    # evaluation: trading days needed to pass; funded: trading days needed per payout cycle
    min_trading_days: int = Field(0, ge=0)
    min_profitable_days: int = Field(0, ge=0)
    profitable_day_min: float = Field(0.0, ge=0)  # fraction of initial balance
    max_calendar_days: int | None = Field(None, gt=0)
    consistency: Consistency | None = None
    payout: Payout | None = None  # funded phase only


class Conduct(_Model):
    ea_allowed: bool | None = None
    min_hold_seconds: float | None = Field(None, ge=0)
    # largest allowed share of gross profit coming from trades held under min_hold_seconds
    min_hold_profit_share: float | None = Field(None, ge=0, le=1)
    max_orders_per_day: int | None = Field(None, gt=0)
    news_window_minutes: float | None = Field(None, ge=0)  # no executions within +/- this window
    weekend_holding_allowed: bool | None = None
    vps_allowed: bool | None = None
    notes: str = ""


class Source(_Model):
    urls: list[str] = Field(default_factory=list)
    verified: bool = False
    verified_on: date | None = None
    notes: str = ""

    @model_validator(mode="after")
    def _check(self) -> Source:
        if self.verified and (self.verified_on is None or not self.urls):
            raise ValueError("verified programmes need verified_on and at least one source URL")
        if not self.verified and self.verified_on is not None:
            raise ValueError("verified_on must be null when verified is false")
        return self


class ProgramSpec(_Model):
    id: str
    firm: str
    program: str
    market: Literal["cfd", "futures", "crypto"]
    account_size: float = Field(gt=0)
    currency: str = "USD"
    fees: Fees = Field(default_factory=Fees)
    phases: list[PhaseRules] = Field(default_factory=list)  # empty = instant funding
    funded: PhaseRules
    conduct: Conduct = Field(default_factory=Conduct)
    source: Source = Field(default_factory=Source)

    @model_validator(mode="after")
    def _check(self) -> ProgramSpec:
        for i, ph in enumerate(self.phases):
            if ph.profit_target is None:
                raise ValueError(f"evaluation phase {i} needs a profit_target")
            if ph.payout is not None:
                raise ValueError(f"evaluation phase {i} cannot have payout rules")
            if ph.consistency is not None and ph.consistency.applies_to != "pass":
                raise ValueError(f"evaluation phase {i}: consistency must apply to 'pass'")
        if self.funded.profit_target is not None:
            raise ValueError("the funded phase has no profit_target")
        c = self.funded.consistency
        if c is not None and c.max_best_day_share is not None and c.applies_to != "payout":
            raise ValueError("funded consistency must apply to 'payout'")
        return self

    @property
    def n_eval_phases(self) -> int:
        return len(self.phases)


def propfirms_dir() -> Path:
    return configs_dir() / "propfirms"


def load_program_file(path: str | Path) -> ProgramSpec:
    with open(path) as f:
        raw = yaml.safe_load(f)
    spec = ProgramSpec.model_validate(raw)
    stem = Path(path).stem
    if spec.id != stem:
        raise ValueError(f"{path}: id '{spec.id}' must match the file name '{stem}'")
    return spec


def list_programs() -> list[str]:
    """Ids of every programme in configs/propfirms, sorted."""
    return sorted(p.stem for p in propfirms_dir().glob("*.yaml"))


@lru_cache(maxsize=64)
def load_program(program_id: str) -> ProgramSpec:
    path = propfirms_dir() / f"{program_id}.yaml"
    if not path.exists():
        raise KeyError(f"unknown programme '{program_id}'; known: {list_programs()}")
    return load_program_file(path)


def is_stale(spec: ProgramSpec, max_age_days: int = 30, today: date | None = None) -> bool:
    """True when the rules were never verified or were verified more than max_age_days ago."""
    if not spec.source.verified or spec.source.verified_on is None:
        return True
    today = today or date.today()
    return (today - spec.source.verified_on).days > max_age_days
