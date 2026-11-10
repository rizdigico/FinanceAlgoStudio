"""Monte Carlo over resampled account paths.

Days are resampled jointly (ret, low and high of a day stay together) with a stationary block
bootstrap: block lengths are geometric with mean ``mean_block``, blocks wrap around the end of
the sample. ``mean_block=1`` is an IID bootstrap.

Time. ``horizon_days`` is in CALENDAR days; the simulation runs
``round(horizon_days * periods_per_year / 365)`` trading days. ``days_to_pass`` is reported in
trading days (multiply by 365 / periods_per_year for calendar days).

Edge scenarios. ``target_sharpe_annual`` shifts every day's ``ret`` by a constant so that the
series has that annualised Sharpe at unchanged volatility. ``low`` and ``high`` (excursions from
the day's start) are left as they are, except where the shifted close would lie outside them.
``loss_stress`` is applied after the shift: on days with ret < 0 both ret and low are multiplied
by it, so a stressed scenario has a lower Sharpe than the target.

Standard errors are Monte Carlo errors only. They say nothing about the sampling error of the
input series itself, which is usually much larger; that is what the half-edge and zero-edge
scenarios are for.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
from numba import njit

from rizalgo.propsim.engine import (
    CAUSE_DAILY_LOSS,
    CAUSE_MAX_DRAWDOWN,
    CAUSE_NONE,
    CAUSE_TIME_LIMIT,
    O_ATTEMPTS,
    O_EVAL_CAUSE,
    O_FEES_GROSS,
    O_FIRM_FAILED,
    O_FIRST_FUNDED_PAID,
    O_FIRST_PAY_T,
    O_FUNDED_BREACH_T,
    O_FUNDED_CAUSE,
    O_PASS_T,
    O_PAY_180,
    O_PAY_365,
    O_PAY_TOTAL,
    O_REFUNDS,
    CompiledSpec,
    bootstrap_path,
    clean_days,
    compile_spec,
    run_paths,
)
from rizalgo.propsim.policy import Policy
from rizalgo.propsim.spec import ProgramSpec, is_stale


@njit(cache=True)
def stationary_bootstrap_indices(n_obs, n_days, n_paths, mean_block, seed):
    """(n_paths, n_days) indices into a sample of n_obs days (Politis-Romano, wrap-around).

    Row p is exactly what path p of a simulation with the same seed resamples. The simulator
    itself draws the indices on the fly (no index array is stored), so this is for inspection
    and tests.
    """
    idx = np.empty((n_paths, n_days), dtype=np.int64)
    for i in range(n_paths):
        idx[i] = bootstrap_path(n_obs, n_days, mean_block, seed, i)
    return idx


def annualised_sharpe(ret: np.ndarray, periods_per_year: float = 252) -> float:
    sd = float(np.std(ret, ddof=1))
    return float(np.mean(ret)) / sd * float(np.sqrt(periods_per_year)) if sd > 0 else 0.0


def prepare_series(
    ret,
    low,
    high,
    *,
    target_sharpe_annual: float | None = None,
    periods_per_year: float = 252,
    loss_stress: float = 1.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Clean the unit-size series and apply the edge shift and the loss stress."""
    r, lo, hi = clean_days(ret, low, high)
    if target_sharpe_annual is not None:
        sd = float(np.std(r, ddof=1)) if r.shape[0] > 1 else 0.0
        if sd <= 0.0:
            raise ValueError("cannot set a target Sharpe on a series with zero volatility")
        r = r + (target_sharpe_annual * sd / np.sqrt(periods_per_year) - r.mean())
        lo = np.minimum(lo, np.minimum(r, 0.0))
        hi = np.maximum(hi, np.maximum(r, 0.0))
    if loss_stress != 1.0:
        if loss_stress <= 0:
            raise ValueError("loss_stress must be > 0")
        neg = r < 0.0
        r = np.where(neg, r * loss_stress, r)
        lo = np.where(neg, lo * loss_stress, lo)
        lo = np.minimum(lo, np.minimum(r, 0.0))
    return np.ascontiguousarray(r), np.ascontiguousarray(lo), np.ascontiguousarray(hi)


@dataclass
class PropSimResult:
    """Summary of one Monte Carlo run. Money is in the account currency."""

    program_id: str
    n_paths: int
    horizon_days: float
    n_trading_days: int
    periods_per_year: float
    sharpe_annual: float  # of the (shifted, stressed) unit series that was resampled
    p_pass: float  # reached the funded phase within the horizon
    p_first_payout: float  # received at least one payout within the horizon
    days_to_pass_q10: float  # trading days, conditional on passing
    days_to_pass_q50: float
    days_to_pass_q90: float
    eval_breach: dict[str, float]  # first evaluation attempt, share of all paths, by cause
    funded_breach: dict[str, float]  # first funded account, share of FUNDED paths, by cause
    p_funded_breach_180: float  # breach within 180 calendar days of funding, given funded
    p_payout_given_funded: float
    expected_payouts_180: float
    expected_payouts_365: float
    expected_payouts: float  # within the horizon
    expected_fees: float  # net of refunds
    expected_fees_gross: float
    expected_value: float  # expected_payouts - expected_fees
    ev_per_fee_dollar: float  # expected_value / expected_fees_gross
    ev_per_30d: float
    mean_attempts: float
    p_firm_failed: float
    se: dict[str, float] = field(default_factory=dict)  # Monte Carlo standard errors
    warnings: list[str] = field(default_factory=list)
    scenarios: dict[str, PropSimResult] | None = None
    raw: np.ndarray | None = field(default=None, repr=False)  # (n_paths, N_OUT), fractions

    def p_pass_within(self, trading_days: float) -> float:
        """P(funded phase reached within this many trading days)."""
        t = self.raw[:, O_PASS_T]
        return float(np.mean((t >= 0) & (t <= trading_days)))

    def summary(self) -> dict[str, float]:
        out = {
            k: getattr(self, k)
            for k in (
                "p_pass",
                "p_first_payout",
                "days_to_pass_q10",
                "days_to_pass_q50",
                "days_to_pass_q90",
                "p_funded_breach_180",
                "p_payout_given_funded",
                "expected_payouts_180",
                "expected_payouts_365",
                "expected_fees",
                "expected_value",
                "ev_per_fee_dollar",
                "ev_per_30d",
                "mean_attempts",
            )
        }
        out.update({f"eval_breach_{k}": v for k, v in self.eval_breach.items()})
        out.update({f"funded_breach_{k}": v for k, v in self.funded_breach.items()})
        return out


def _se_prob(p: float, n: int) -> float:
    return float(np.sqrt(max(p * (1.0 - p), 0.0) / n)) if n > 0 else float("nan")


@dataclass
class SimContext:
    """Everything fixed across candidate policies: rules, series, bootstrap indices, firm fate.

    Reusing one context gives common random numbers: two policies (or two edge scenarios made
    with ``with_series``) see exactly the same resampled days, because each path's bootstrap
    stream is seeded from (seed, path number) alone.
    """

    spec: ProgramSpec
    compiled: CompiledSpec
    base: tuple[np.ndarray, np.ndarray, np.ndarray]  # cleaned input series, before shift/stress
    series: tuple[np.ndarray, np.ndarray, np.ndarray]
    n_paths: int
    n_days: int
    mean_block: float
    seed: int
    fail_t: np.ndarray
    horizon_days: float
    periods_per_year: float
    reset_on_fail: bool
    loss_stress: float = 1.0
    eval_only: bool = False

    @staticmethod
    def build(
        spec: ProgramSpec,
        ret,
        low,
        high,
        *,
        n_paths: int = 10000,
        horizon_days: float = 365,
        mean_block: float = 10,
        seed: int = 0,
        target_sharpe_annual: float | None = None,
        periods_per_year: float = 252,
        loss_stress: float = 1.0,
        reset_on_fail: bool = False,
        firm_failure_annual_prob: float = 0.0,
        eval_only: bool = False,
    ) -> SimContext:
        if n_paths < 1:
            raise ValueError("n_paths must be >= 1")
        if mean_block < 1:
            raise ValueError("mean_block must be >= 1")
        if not 0.0 <= firm_failure_annual_prob < 1.0:
            raise ValueError("firm_failure_annual_prob must be in [0, 1)")
        base = clean_days(ret, low, high)
        if base[0].shape[0] < 2:
            raise ValueError("need at least 2 days")
        series = prepare_series(
            *base,
            target_sharpe_annual=target_sharpe_annual,
            periods_per_year=periods_per_year,
            loss_stress=loss_stress,
        )
        n_days = max(1, int(round(horizon_days * periods_per_year / 365.0)))
        fail_t = np.full(n_paths, n_days + 1, dtype=np.int64)
        if firm_failure_annual_prob > 0.0:
            rng = np.random.default_rng([int(seed), 104729])
            hazard = -np.log1p(-firm_failure_annual_prob)  # per year
            years = rng.exponential(1.0 / hazard, size=n_paths)
            fail_t = np.minimum(np.ceil(years * periods_per_year), n_days + 1).astype(np.int64)
        return SimContext(
            spec,
            compile_spec(spec),
            base,
            series,
            int(n_paths),
            n_days,
            float(mean_block),
            int(seed),
            fail_t,
            float(horizon_days),
            float(periods_per_year),
            bool(reset_on_fail),
            float(loss_stress),
            bool(eval_only),
        )

    def with_series(self, target_sharpe_annual: float | None) -> SimContext:
        """Same rules and random numbers, different edge."""
        series = prepare_series(
            *self.base,
            target_sharpe_annual=target_sharpe_annual,
            periods_per_year=self.periods_per_year,
            loss_stress=self.loss_stress,
        )
        return replace(self, series=series)

    def run(self, policy: Policy) -> np.ndarray:
        cs = self.compiled
        r, lo, hi = self.series
        return run_paths(
            r,
            lo,
            hi,
            self.n_paths,
            self.n_days,
            self.mean_block,
            self.seed,
            cs.phases,
            cs.payout,
            cs.fees,
            policy.to_array(),
            cs.n_eval,
            365.0 / self.periods_per_year,
            self.reset_on_fail,
            self.eval_only,
            self.fail_t,
        )

    def result(self, policy: Policy) -> PropSimResult:
        return summarise(self.run(policy), self)


def summarise(out: np.ndarray, ctx: SimContext) -> PropSimResult:
    n = out.shape[0]
    size = ctx.spec.account_size
    cal = 365.0 / ctx.periods_per_year
    pass_t = out[:, O_PASS_T]
    passed = pass_t >= 0
    n_funded = int(passed.sum())
    p_pass = float(passed.mean())
    paid = out[:, O_FIRST_PAY_T] >= 0
    p_pay = float(paid.mean())

    q = [float("nan")] * 3
    if n_funded > 0:
        q = [float(x) for x in np.quantile(pass_t[passed], [0.1, 0.5, 0.9])]

    ec = out[:, O_EVAL_CAUSE]
    eval_breach = {
        "max_drawdown": float(np.mean(ec == CAUSE_MAX_DRAWDOWN)),
        "daily_loss": float(np.mean(ec == CAUSE_DAILY_LOSS)),
        "time_limit": float(np.mean(ec == CAUSE_TIME_LIMIT)),
    }
    # with resets, a path can pass on a later attempt after its first attempt breached
    first_ok = passed & (ec == CAUSE_NONE)
    eval_breach["unresolved"] = float(np.mean((ec == CAUSE_NONE) & ~first_ok))

    fc = out[:, O_FUNDED_CAUSE]
    nan = float("nan")
    funded_breach = {"max_drawdown": nan, "daily_loss": nan}
    p_fb180 = nan
    p_pay_funded = nan
    if n_funded > 0:
        funded_breach = {
            "max_drawdown": float(np.mean(fc[passed] == CAUSE_MAX_DRAWDOWN)),
            "daily_loss": float(np.mean(fc[passed] == CAUSE_DAILY_LOSS)),
        }
        p_pay_funded = float(np.mean(out[passed, O_FIRST_FUNDED_PAID] > 0))
        # only paths funded early enough to be observed for 180 days (no censoring bias);
        # fall back to every funded path when too few qualify
        fb_t = out[:, O_FUNDED_BREACH_T]
        need = 180.0 / cal
        full = passed & (pass_t + need <= ctx.n_days)
        sel = full if int(full.sum()) >= 50 else passed
        p_fb180 = float(np.mean((fb_t[sel] >= 0) & (fb_t[sel] <= need)))

    pay_tot = out[:, O_PAY_TOTAL] * size
    fees_gross = out[:, O_FEES_GROSS] * size
    fees_net = fees_gross - out[:, O_REFUNDS] * size
    ev_path = pay_tot - fees_net
    ev = float(ev_path.mean())
    e_gross = float(fees_gross.mean())

    warnings = list(ctx.compiled.warnings)
    if is_stale(ctx.spec):
        s = ctx.spec.source
        state = f"last verified {s.verified_on}" if s.verified else "NOT verified"
        warnings.append(f"{ctx.spec.id}: rules are stale or unverified ({state})")
    if ctx.horizon_days < 365:
        warnings.append("horizon is shorter than 365 days: expected_payouts_365 is truncated")

    r = ctx.series[0]
    sd = float(np.std(r, ddof=1))
    sharpe = float(r.mean() / sd * np.sqrt(ctx.periods_per_year)) if sd > 0 else 0.0
    sqn = np.sqrt(n)
    return PropSimResult(
        program_id=ctx.spec.id,
        n_paths=n,
        horizon_days=ctx.horizon_days,
        n_trading_days=ctx.n_days,
        periods_per_year=ctx.periods_per_year,
        sharpe_annual=sharpe,
        p_pass=p_pass,
        p_first_payout=p_pay,
        days_to_pass_q10=q[0],
        days_to_pass_q50=q[1],
        days_to_pass_q90=q[2],
        eval_breach=eval_breach,
        funded_breach=funded_breach,
        p_funded_breach_180=p_fb180,
        p_payout_given_funded=p_pay_funded,
        expected_payouts_180=float(out[:, O_PAY_180].mean() * size),
        expected_payouts_365=float(out[:, O_PAY_365].mean() * size),
        expected_payouts=float(pay_tot.mean()),
        expected_fees=float(fees_net.mean()),
        expected_fees_gross=e_gross,
        expected_value=ev,
        ev_per_fee_dollar=ev / e_gross if e_gross > 0 else nan,
        ev_per_30d=ev / (ctx.horizon_days / 30.0),
        mean_attempts=float(out[:, O_ATTEMPTS].mean()),
        p_firm_failed=float(out[:, O_FIRM_FAILED].mean()),
        se={
            "p_pass": _se_prob(p_pass, n),
            "p_first_payout": _se_prob(p_pay, n),
            "eval_breach_max_drawdown": _se_prob(eval_breach["max_drawdown"], n),
            "eval_breach_daily_loss": _se_prob(eval_breach["daily_loss"], n),
            "p_funded_breach_180": _se_prob(p_fb180, n_funded) if n_funded > 0 else nan,
            "expected_payouts": float(pay_tot.std(ddof=1) / sqn) if n > 1 else nan,
            "expected_fees": float(fees_net.std(ddof=1) / sqn) if n > 1 else nan,
            "expected_value": float(ev_path.std(ddof=1) / sqn) if n > 1 else nan,
        },
        warnings=warnings,
        raw=out,
    )


def simulate(
    spec: ProgramSpec,
    ret,
    low,
    high,
    policy: Policy | None = None,
    *,
    n_paths: int = 10000,
    horizon_days: float = 365,
    mean_block: float = 10,
    seed: int = 0,
    target_sharpe_annual: float | None = None,
    periods_per_year: float = 252,
    loss_stress: float = 1.0,
    reset_on_fail: bool = False,
    firm_failure_annual_prob: float = 0.0,
    eval_only: bool = False,
) -> PropSimResult:
    """Simulate ``n_paths`` resampled futures of a unit-size account path through a programme.

    ``ret`` / ``low`` / ``high``: per trading day, as fractions of the account size, at unit
    position size (the policy's ``scale`` multiplies them).
    ``firm_failure_annual_prob``: each path draws an exponential firm-closure time with this
    annual probability; nothing is paid or charged from then on.
    ``eval_only``: stop each path when it reaches the funded phase. Much faster when only the
    pass statistics are wanted; payouts, funded breaches and expected value are then not
    meaningful.
    """
    ctx = SimContext.build(
        spec,
        ret,
        low,
        high,
        n_paths=n_paths,
        horizon_days=horizon_days,
        mean_block=mean_block,
        seed=seed,
        target_sharpe_annual=target_sharpe_annual,
        periods_per_year=periods_per_year,
        loss_stress=loss_stress,
        reset_on_fail=reset_on_fail,
        firm_failure_annual_prob=firm_failure_annual_prob,
        eval_only=eval_only,
    )
    return ctx.result(policy or Policy())


SCENARIO_EDGE = {"planning": 1.0, "half": 0.5, "zero": 0.0}


def scenarios(
    spec: ProgramSpec,
    ret,
    low,
    high,
    policy: Policy | None,
    planning_sharpe: float,
    **kwargs,
) -> dict[str, PropSimResult]:
    """Planning, half and zero edge with the same policy and the same random numbers.

    ``planning_sharpe`` is the annualised Sharpe of the unit series the plan assumes; the three
    runs use 1.0, 0.5 and 0.0 times it. Other keyword arguments are those of ``simulate``.
    """
    if "target_sharpe_annual" in kwargs:
        raise TypeError("scenarios() sets target_sharpe_annual itself; pass planning_sharpe")
    ctx = SimContext.build(spec, ret, low, high, target_sharpe_annual=planning_sharpe, **kwargs)
    return scenarios_from_context(ctx, policy or Policy(), planning_sharpe)


def scenarios_from_context(
    ctx: SimContext, policy: Policy, planning_sharpe: float
) -> dict[str, PropSimResult]:
    return {
        name: ctx.with_series(planning_sharpe * mult).result(policy)
        for name, mult in SCENARIO_EDGE.items()
    }
