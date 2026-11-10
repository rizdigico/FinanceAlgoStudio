"""Prop-firm rule engine: one account path, day by day, in a numba kernel.

Units. Everything inside the kernel is a fraction of the account's initial balance: every
phase starts a fresh account at balance 1.0, and fees and payouts are divided by the account
size. One simulated step is one TRADING day; rules quoted in calendar days (payout intervals,
time limits, the 30-day fee cycle) use ``cal_per_tday = 365 / periods_per_year``.

Inputs per day: ``ret`` (close-to-close), ``low`` (worst intraday equity excursion from the
day's start, <= min(ret, 0)) and ``high`` (best excursion, >= max(ret, 0)), all at unit size and
multiplied by the policy's size multiplier for that day.

Intraday ordering is unknown, so the engine is pessimistic on the breach side:

1. The policy's own daily stop / daily cap are applied first (see ``policy.py``); if a day
   touches both, the loss is taken.
2. Intraday-trailing drawdown: the day's HIGH is assumed to come first. The floor ratchets up to
   (start + high - amount) and only then is the LOW tested against it. A day whose low is zero
   (it never dipped below its open) is tested at its CLOSE instead: the open is not a point the
   path revisits after the high, so testing it would breach every large up day.
3. Static and end-of-day-trailing floors are tested against the day's low; an EOD-trailing floor
   moves only on closing balances.
4. Daily loss: tested against the day's low when ``includes_floating`` else against the close.
   When the low crosses both the daily-loss level and the drawdown floor, the HIGHER level is hit
   first and names the breach. ``pause_day`` closes the day at the daily-loss level instead.
5. Touching a level counts as a breach (``<=``).
6. With ``lock_target`` (policy) an evaluation day whose high reaches the remaining target, and
   whose low did not breach, closes at the target if that completes the phase. This is the one
   place where the high is used in the trader's favour; set ``lock_target=False`` for a
   close-only test.

Daily model limits. Balance and equity are identical at every day boundary (positions are
marked at the close), so the three daily-loss bases coincide. A day counts as a trading day
when any of ret/low/high is non-zero. Gaps through stops, contract limits, scaling plans,
inactivity rules and per-trade rules are not modelled.

Passing an evaluation phase needs, at a day's close: profit >= target, the minimum trading and
profitable days, and the consistency rule (best day <= share * total profit). A violated
consistency rule never fails the account; it just has to keep trading.

Fees: the evaluation fee (and first month) up front, the monthly fee again each time 30
calendar days elapse in evaluation, the activation fee on reaching funded, a refund of
``refund_share`` of the evaluation fee with the first payout when the spec says so. With
``reset_on_fail`` a failed account is replaced the next day: by the reset fee when an
evaluation fails and the spec has one, otherwise by a full new purchase.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from numba import njit, prange

from rizalgo.propsim.policy import (
    POL_COAST,
    POL_COAST_SCALE,
    POL_CUSHION,
    POL_DCAP,
    POL_DSTOP,
    POL_LOCK,
    POL_SCALE,
    POL_TAPER,
    POL_TAPER_FLOOR,
    Policy,
)
from rizalgo.propsim.spec import PhaseRules, ProgramSpec

EPS = 1e-12

# --- phase parameter columns -------------------------------------------------------------
PH_TARGET = 0
PH_DD_TYPE = 1
PH_DD_AMOUNT = 2
PH_DD_LOCK = 3
PH_DD_LOCK_OFF = 4
PH_DL_AMOUNT = 5  # nan = no daily-loss rule
PH_DL_OF_BASIS = 6
PH_DL_FLOATING = 7
PH_DL_PAUSE = 8
PH_MIN_TDAYS = 9
PH_MAX_CAL = 10  # nan = no limit
PH_CONS_SHARE = 11  # nan = no rule
PH_CONS_PAYOUT = 12
PH_DAY_SHARE = 13  # nan = no rule
PH_MIN_PDAYS = 14
PH_PDAY_MIN = 15
N_PH = 16

DD_STATIC = 0
DD_TRAIL_INTRADAY = 1
DD_TRAIL_EOD = 2
_DD_CODE = {
    "static": DD_STATIC,
    "trailing_intraday": DD_TRAIL_INTRADAY,
    "trailing_eod": DD_TRAIL_EOD,
}

# --- payout parameter vector ------------------------------------------------------------
PY_FIRST = 0  # inf = no payouts
PY_EVERY = 1
PY_SPLIT = 2
PY_MIN = 3
PY_MIN_NET = 4
PY_CAP = 5  # inf = none
PY_MAX_SHARE = 6
PY_MIN_WINS = 7
PY_WIN_MIN = 8
PY_BUFFER = 9
PY_MAX_N = 10  # inf = unlimited
PY_RESETS_DD = 11
PY_LOCKS_FLOOR = 12
PY_FORFEIT = 13
N_PY = 14

# --- fee vector ---------------------------------------------------------------------------
F_EVAL = 0
F_MONTHLY = 1
F_ACT = 2
F_RESET = 3  # nan = no reset product
F_REFUND = 4  # refundable share of the evaluation fee (0 = not refundable)
N_F = 5

# --- per-path outputs ---------------------------------------------------------------------
O_PASS_T = 0  # trading days until the funded phase was first reached (-1 = never)
O_FIRST_PAY_T = 1  # trading days until the first payout (-1 = never)
O_EVAL_CAUSE = 2  # how the FIRST evaluation attempt ended (cause code, 0 = no breach)
O_FUNDED_CAUSE = 3  # how the FIRST funded account ended
O_FUNDED_BREACH_T = 4  # trading days from funding to that breach (-1 = none)
O_PAY_180 = 5  # payouts received within 180 calendar days
O_PAY_365 = 6
O_PAY_TOTAL = 7  # payouts received within the simulated horizon
O_FEES_GROSS = 8
O_REFUNDS = 9
O_N_PAY = 10
O_ATTEMPTS = 11
O_FIRM_FAILED = 12
O_FIRST_FUNDED_PAID = 13  # the first funded account produced at least one payout
N_OUT = 14

CAUSE_NONE = 0
CAUSE_MAX_DRAWDOWN = 1
CAUSE_DAILY_LOSS = 2
CAUSE_TIME_LIMIT = 3
CAUSE_NAMES = {
    CAUSE_NONE: "none",
    CAUSE_MAX_DRAWDOWN: "max_drawdown",
    CAUSE_DAILY_LOSS: "daily_loss",
    CAUSE_TIME_LIMIT: "time_limit",
}

# --- trace columns (unit tests and diagnostics) -------------------------------------------
TR_PHASE = 0
TR_BALANCE = 1  # closing balance, after any payout
TR_FLOOR = 2  # drawdown floor in force after the day
TR_EVENT = 3
TR_PAYOUT = 4  # net amount paid to the trader that day
TR_SCALE = 5
TR_FEES = 6  # cumulative fees net of refunds
N_TR = 7

EV_NONE = 0
EV_BREACH_MAX_DRAWDOWN = 1
EV_BREACH_DAILY_LOSS = 2
EV_TIME_LIMIT = 3
EV_PHASE_PASSED = 4
EV_PAYOUT = 5
EV_PAUSED = 6
EVENT_NAMES = {
    EV_NONE: "",
    EV_BREACH_MAX_DRAWDOWN: "breach:max_drawdown",
    EV_BREACH_DAILY_LOSS: "breach:daily_loss",
    EV_TIME_LIMIT: "fail:time_limit",
    EV_PHASE_PASSED: "phase_passed",
    EV_PAYOUT: "payout",
    EV_PAUSED: "paused",
}


@dataclass(frozen=True)
class CompiledSpec:
    phases: np.ndarray  # (n_eval + 1, N_PH); the last row is the funded phase
    payout: np.ndarray  # (N_PY,)
    fees: np.ndarray  # (N_F,)
    n_eval: int
    account_size: float
    warnings: tuple[str, ...] = ()


def _phase_row(ph: PhaseRules) -> np.ndarray:
    row = np.full(N_PH, np.nan)
    row[PH_TARGET] = np.nan if ph.profit_target is None else ph.profit_target
    dd = ph.max_drawdown
    row[PH_DD_TYPE] = _DD_CODE[dd.type]
    row[PH_DD_AMOUNT] = dd.amount
    row[PH_DD_LOCK] = 1.0 if dd.lock == "at_initial_balance" else 0.0
    row[PH_DD_LOCK_OFF] = dd.lock_offset
    dl = ph.daily_loss
    if dl is not None:
        row[PH_DL_AMOUNT] = dl.amount
        row[PH_DL_OF_BASIS] = 1.0 if dl.amount_of == "basis" else 0.0
        row[PH_DL_FLOATING] = 1.0 if dl.includes_floating else 0.0
        row[PH_DL_PAUSE] = 1.0 if dl.action == "pause_day" else 0.0
    else:
        row[PH_DL_OF_BASIS] = row[PH_DL_FLOATING] = row[PH_DL_PAUSE] = 0.0
    row[PH_MIN_TDAYS] = ph.min_trading_days
    row[PH_MAX_CAL] = np.nan if ph.max_calendar_days is None else ph.max_calendar_days
    c = ph.consistency
    row[PH_CONS_PAYOUT] = 0.0
    if c is not None:
        if c.max_best_day_share is not None:
            row[PH_CONS_SHARE] = c.max_best_day_share
        row[PH_CONS_PAYOUT] = 1.0 if c.applies_to == "payout" else 0.0
        if c.max_day_share_of_target is not None:
            row[PH_DAY_SHARE] = c.max_day_share_of_target
    row[PH_MIN_PDAYS] = ph.min_profitable_days
    row[PH_PDAY_MIN] = ph.profitable_day_min
    return row


def compile_spec(spec: ProgramSpec) -> CompiledSpec:
    """Flatten a ProgramSpec into the arrays the kernel reads."""
    size = spec.account_size
    warnings: list[str] = []
    phases = np.vstack([_phase_row(p) for p in [*spec.phases, spec.funded]])

    pay = np.zeros(N_PY)
    pay[PY_FIRST] = np.inf
    pay[PY_CAP] = np.inf
    pay[PY_MAX_N] = np.inf
    pay[PY_SPLIT] = 1.0
    pay[PY_MAX_SHARE] = 1.0
    p = spec.funded.payout
    if p is None:
        warnings.append("funded phase has no payout rules: no payouts are simulated")
    else:
        pay[PY_FIRST] = p.first_after_days
        pay[PY_EVERY] = p.every_days
        pay[PY_SPLIT] = p.split
        pay[PY_MIN] = p.min_amount / size
        pay[PY_MIN_NET] = 1.0 if p.min_amount_basis == "net" else 0.0
        pay[PY_CAP] = np.inf if p.cap is None else p.cap / size
        pay[PY_MAX_SHARE] = p.max_share_of_profit
        pay[PY_MIN_WINS] = p.min_winning_days
        pay[PY_WIN_MIN] = p.winning_day_min / size
        pay[PY_BUFFER] = p.buffer / size
        pay[PY_MAX_N] = np.inf if p.max_payouts is None else p.max_payouts
        pay[PY_RESETS_DD] = 1.0 if p.balance_resets_drawdown else 0.0
        pay[PY_LOCKS_FLOOR] = 1.0 if p.floor_locks_after_payout else 0.0
        pay[PY_FORFEIT] = 1.0 if p.forfeit_excess else 0.0

    f = spec.fees
    fx = 1.0
    if f.currency is not None and f.currency != spec.currency:
        if f.fx_to_account is None:
            warnings.append(
                f"fees are in {f.currency} but no fx_to_account is set: "
                f"treated 1:1 as {spec.currency}"
            )
        else:
            fx = f.fx_to_account

    def fee(name: str) -> float:
        v = getattr(f, name)
        if v is None:
            warnings.append(f"fees.{name} is unknown (null): treated as 0")
            return 0.0
        return v * fx / size

    fees = np.zeros(N_F)
    fees[F_EVAL] = fee("evaluation")
    fees[F_MONTHLY] = fee("monthly")
    fees[F_ACT] = fee("activation")
    fees[F_RESET] = np.nan if f.reset is None else f.reset * fx / size
    fees[F_REFUND] = f.refund_share if f.refundable_on_first_payout else 0.0
    return CompiledSpec(phases, pay, fees, spec.n_eval_phases, size, tuple(warnings))


@njit(cache=True)
def _floor_level(dd_type, amount, lock, lock_off, hwm, locked):
    if locked:
        return 1.0 + lock_off
    if dd_type == DD_STATIC:
        return 1.0 - amount
    f = hwm - amount
    if lock == 1.0 and f > 1.0 + lock_off:
        f = 1.0 + lock_off
    return f


@njit(cache=True)
def run_path(
    ret,
    low,
    high,
    idx,
    n_days,
    p_new,
    path_seed,
    phases,
    pay,
    fees,
    pol,
    n_eval,
    cal_per_tday,
    reset_on_fail,
    eval_only,
    fail_t,
    out,
    trace,
):
    """Simulate one account path of ``n_days`` trading days.

    Days are ``idx`` (indices into ret/low/high) when it is non-empty. With an empty ``idx``
    they are drawn on the fly by a stationary bootstrap seeded with ``path_seed`` (a new block
    starts with probability ``p_new`` each day), exactly as ``bootstrap_path`` draws them.

    ``eval_only``: stop as soon as the funded phase is reached (pass statistics only).
    ``fail_t``: trading-day index at which the firm closes (no activity from then on).
    ``out``: (N_OUT,) result row. ``trace``: (T, N_TR) per-day record, or an empty array.
    """
    T = n_days
    do_trace = trace.shape[0] > 0
    lazy = idx.shape[0] == 0
    n_obs = ret.shape[0]
    k = 0
    if lazy:
        np.random.seed(path_seed)  # noqa: NPY002 - numba kernels cannot use Generator objects
        k = np.random.randint(0, n_obs)  # noqa: NPY002 - numba kernels cannot use Generator objects

    fees_gross = fees[F_EVAL]
    if n_eval > 0:
        fees_gross += fees[F_MONTHLY]
    else:
        fees_gross += fees[F_ACT]
    refunds = 0.0
    refund_due = True
    pay180 = 0.0
    pay365 = 0.0
    paytot = 0.0
    pass_t = -1.0
    first_pay_t = -1.0
    eval_cause = 0.0
    funded_cause = 0.0
    funded_breach_t = -1.0
    n_pay_total = 0.0
    attempts = 1.0
    firm_failed = 0.0
    first_funded_paid = 0.0
    first_eval = True
    funded_count = 0

    ph = 0
    bal = 1.0
    hwm = 1.0
    locked = False
    tdays = 0
    pdays = 0
    best = 0.0
    counted = 0.0
    phase_start = 0
    month_start = 0
    months_billed = 1
    fund_start = 0
    last_pay = 0
    cyc_wins = 0
    cyc_best = 0.0
    cyc_tdays = 0
    cyc_base = 1.0
    n_pay = 0
    if n_eval == 0:
        pass_t = 0.0
        funded_count = 1
    alive = True

    for t in range(T):
        if not alive:
            break
        if t >= fail_t:
            firm_failed = 1.0
            break
        if lazy:
            if t > 0:
                if np.random.random() < p_new:  # noqa: NPY002 - numba kernels cannot use Generator objects
                    k = np.random.randint(0, n_obs)  # noqa: NPY002 - numba kernels cannot use Generator objects
                else:
                    k += 1
                    if k >= n_obs:
                        k = 0
        else:
            k = idx[t]
        r = ret[k]
        lo = low[k]
        hi = high[k]
        ph_day = ph
        is_eval = ph < n_eval
        row = 0 if is_eval else 1
        P = phases[ph]
        dd_type = P[PH_DD_TYPE]
        dd_amt = P[PH_DD_AMOUNT]
        dd_lock = P[PH_DD_LOCK]
        dd_off = P[PH_DD_LOCK_OFF]
        target = P[PH_TARGET]
        day_share = P[PH_DAY_SHARE]
        cap_day = np.inf
        if is_eval and not np.isnan(day_share):
            cap_day = day_share * target
        floor = _floor_level(dd_type, dd_amt, dd_lock, dd_off, hwm, locked)

        # ---- position size for the day ----
        s = pol[row, POL_SCALE]
        taper = pol[row, POL_TAPER]
        if taper > 0.0:
            frac = (bal - floor) / dd_amt
            tf = pol[row, POL_TAPER_FLOOR]
            if frac < tf:
                frac = tf
            if frac > 1.0:
                frac = 1.0
            s *= frac**taper
        progress = counted if cap_day < np.inf else bal - 1.0
        if is_eval and pol[row, POL_COAST] > 0.0:
            if target - progress <= pol[row, POL_COAST] * target:
                s *= pol[row, POL_COAST_SCALE]
        r *= s
        lo *= s
        hi *= s
        traded = (r != 0.0) or (lo != 0.0) or (hi != 0.0)

        # ---- the policy's own daily stop / cap ----
        stopped = False
        if lo <= -pol[row, POL_DSTOP]:
            r = -pol[row, POL_DSTOP]
            lo = r
            stopped = True
        elif r >= pol[row, POL_DCAP]:
            # The cap only ever truncates a day that CLOSED above it. The recorded intraday high
            # is an upper bound (it adds every component's best moment as if simultaneous), so
            # banking the cap whenever the high touched it would manufacture profit from nothing.
            r = pol[row, POL_DCAP]

        # ---- firm rules ----
        start = bal
        has_dl = not np.isnan(P[PH_DL_AMOUNT])
        dl_level = -np.inf
        if has_dl:
            if P[PH_DL_OF_BASIS] == 1.0:
                dl_level = start - P[PH_DL_AMOUNT] * start
            else:
                dl_level = start - P[PH_DL_AMOUNT]
        if dd_type == DD_TRAIL_INTRADAY and not locked:
            if start + hi > hwm:
                hwm = start + hi
            floor = _floor_level(dd_type, dd_amt, dd_lock, dd_off, hwm, locked)
        low_eq = start + lo
        if lo > -EPS:
            # The day never dipped below its open, so "the low after the high" is the close, not
            # the open (testing the open against the ratcheted floor would breach every big up day).
            low_eq = start + r
        breach = CAUSE_NONE
        paused = False
        if has_dl and P[PH_DL_FLOATING] == 1.0:
            if low_eq <= floor + EPS or low_eq <= dl_level + EPS:
                if dl_level >= floor:
                    if P[PH_DL_PAUSE] == 1.0:
                        paused = True
                        r = dl_level - start
                        lo = r
                    else:
                        breach = CAUSE_DAILY_LOSS
                else:
                    breach = CAUSE_MAX_DRAWDOWN
        else:
            if low_eq <= floor + EPS:
                breach = CAUSE_MAX_DRAWDOWN
            elif has_dl and start + r <= dl_level + EPS:
                if P[PH_DL_PAUSE] == 1.0:
                    paused = True
                    r = dl_level - start
                else:
                    breach = CAUSE_DAILY_LOSS

        event = EV_NONE
        paid_today = 0.0
        bal_close = start
        floor_close = floor
        if paused:
            event = EV_PAUSED

        if breach == CAUSE_NONE:
            # ---- flatten at the target intraday when that completes the phase ----
            if is_eval and pol[row, POL_LOCK] == 1.0 and not paused and not stopped:
                d_lock = target - progress
                if d_lock > 0.0 and hi >= d_lock - EPS and d_lock <= cap_day + EPS:
                    ok = tdays + 1 >= P[PH_MIN_TDAYS]
                    pd_new = pdays
                    if d_lock >= P[PH_PDAY_MIN] - EPS:
                        pd_new += 1
                    ok = ok and pd_new >= P[PH_MIN_PDAYS]
                    if not np.isnan(P[PH_CONS_SHARE]):
                        b_new = best if best > d_lock else d_lock
                        ok = ok and b_new <= P[PH_CONS_SHARE] * (start + d_lock - 1.0) + EPS
                    if ok:
                        r = d_lock

            # ---- close the day ----
            bal = start + r
            bal_close = bal
            d = r
            if dd_type == DD_TRAIL_EOD and not locked and bal > hwm:
                hwm = bal
            floor_close = _floor_level(dd_type, dd_amt, dd_lock, dd_off, hwm, locked)
            if traded:
                tdays += 1
            if d > best:
                best = d
            if d > 0.0 and d >= P[PH_PDAY_MIN] - EPS:
                pdays += 1
            counted += d if d < cap_day else cap_day

            if is_eval:
                progress = counted if cap_day < np.inf else bal - 1.0
                ok = progress >= target - EPS
                ok = ok and tdays >= P[PH_MIN_TDAYS] and pdays >= P[PH_MIN_PDAYS]
                if ok and not np.isnan(P[PH_CONS_SHARE]):
                    ok = best <= P[PH_CONS_SHARE] * (bal - 1.0) + EPS
                if ok:
                    event = EV_PHASE_PASSED
                    ph += 1
                    bal = 1.0
                    hwm = 1.0
                    locked = False
                    tdays = 0
                    pdays = 0
                    best = 0.0
                    counted = 0.0
                    phase_start = t + 1
                    if ph == n_eval:
                        if pass_t < 0.0:
                            pass_t = t + 1.0
                        funded_count += 1
                        first_eval = False
                        fees_gross += fees[F_ACT]
                        fund_start = t + 1
                        last_pay = t + 1
                        cyc_wins = 0
                        cyc_best = 0.0
                        cyc_tdays = 0
                        cyc_base = 1.0
                        n_pay = 0
                        if eval_only:
                            alive = False
                elif not np.isnan(P[PH_MAX_CAL]):
                    if (t + 1 - phase_start) * cal_per_tday > P[PH_MAX_CAL] + 1e-9:
                        breach = CAUSE_TIME_LIMIT
            else:
                # ---- funded: payout bookkeeping ----
                if traded:
                    cyc_tdays += 1
                if d > 0.0 and d >= pay[PY_WIN_MIN] - EPS:
                    cyc_wins += 1
                if d > cyc_best:
                    cyc_best = d
                since = (t + 1 - last_pay) * cal_per_tday
                need = pay[PY_FIRST] if n_pay == 0 else pay[PY_EVERY]
                elig = since >= need - 1e-9
                elig = elig and cyc_wins >= pay[PY_MIN_WINS] and cyc_tdays >= P[PH_MIN_TDAYS]
                if elig and not np.isnan(P[PH_CONS_SHARE]):
                    cyc_profit = bal - cyc_base
                    elig = cyc_profit > 0.0 and cyc_best <= P[PH_CONS_SHARE] * cyc_profit + EPS
                if elig:
                    profit = bal - 1.0
                    gross = profit - pay[PY_BUFFER]
                    if gross > pay[PY_CAP]:
                        gross = pay[PY_CAP]
                    if gross > pay[PY_MAX_SHARE] * profit:
                        gross = pay[PY_MAX_SHARE] * profit
                    # never withdraw into the floor that applies after the payout
                    if pay[PY_LOCKS_FLOOR] == 1.0:
                        floor_after = 1.0 + dd_off
                    elif dd_type == DD_STATIC:
                        floor_after = 1.0 - dd_amt
                    elif pay[PY_RESETS_DD] == 1.0:
                        floor_after = -np.inf
                    else:
                        floor_after = _floor_level(dd_type, dd_amt, dd_lock, dd_off, hwm, locked)
                    room = bal - floor_after - pol[row, POL_CUSHION]
                    if gross > room:
                        gross = room
                    net = gross * pay[PY_SPLIT]
                    basis = net if pay[PY_MIN_NET] == 1.0 else gross
                    if gross > EPS and basis >= pay[PY_MIN] - EPS:
                        cal_now = (t + 1) * cal_per_tday
                        paytot += net
                        if cal_now <= 180.0 + 1e-9:
                            pay180 += net
                        if cal_now <= 365.0 + 1e-9:
                            pay365 += net
                        paid_today = net
                        event = EV_PAYOUT
                        if pay[PY_FORFEIT] == 1.0:
                            bal = 1.0 + pay[PY_BUFFER]
                        else:
                            bal -= gross
                        if refund_due and fees[F_REFUND] > 0.0:
                            refunds += fees[F_REFUND] * fees[F_EVAL]
                        refund_due = False
                        if first_pay_t < 0.0:
                            first_pay_t = t + 1.0
                        if funded_count == 1:
                            first_funded_paid = 1.0
                        n_pay += 1
                        n_pay_total += 1.0
                        last_pay = t + 1
                        cyc_wins = 0
                        cyc_best = 0.0
                        cyc_tdays = 0
                        cyc_base = bal
                        if pay[PY_RESETS_DD] == 1.0:
                            hwm = bal
                        if pay[PY_LOCKS_FLOOR] == 1.0:
                            locked = True
                        bal_close = bal
                        floor_close = _floor_level(dd_type, dd_amt, dd_lock, dd_off, hwm, locked)
                        if n_pay >= pay[PY_MAX_N]:
                            alive = False

        if breach != CAUSE_NONE:
            if breach == CAUSE_MAX_DRAWDOWN:
                event = EV_BREACH_MAX_DRAWDOWN
            elif breach == CAUSE_DAILY_LOSS:
                event = EV_BREACH_DAILY_LOSS
            else:
                event = EV_TIME_LIMIT
            if is_eval:
                if first_eval:
                    eval_cause = breach
            elif funded_count == 1:
                funded_cause = breach
                funded_breach_t = t + 1.0 - fund_start
            first_eval = False
            if breach != CAUSE_TIME_LIMIT:
                bal_close = start + lo
            if reset_on_fail and t + 1 < T:
                if is_eval and not np.isnan(fees[F_RESET]):
                    fees_gross += fees[F_RESET]
                else:
                    fees_gross += fees[F_EVAL]
                    refund_due = True
                    if n_eval > 0:
                        fees_gross += fees[F_MONTHLY]
                    else:
                        fees_gross += fees[F_ACT]
                attempts += 1.0
            else:
                alive = False

        if do_trace:
            trace[t, TR_PHASE] = ph_day
            trace[t, TR_BALANCE] = bal_close
            trace[t, TR_FLOOR] = floor_close
            trace[t, TR_EVENT] = event
            trace[t, TR_PAYOUT] = paid_today
            trace[t, TR_SCALE] = s
            trace[t, TR_FEES] = fees_gross - refunds

        if breach != CAUSE_NONE and alive:
            # a replacement account starts tomorrow
            ph = 0
            bal = 1.0
            hwm = 1.0
            locked = False
            tdays = 0
            pdays = 0
            best = 0.0
            counted = 0.0
            phase_start = t + 1
            month_start = t + 1
            months_billed = 1
            if n_eval == 0:
                funded_count += 1
                fund_start = t + 1
                last_pay = t + 1
                cyc_wins = 0
                cyc_best = 0.0
                cyc_tdays = 0
                cyc_base = 1.0
                n_pay = 0

        # ---- 30-day billing cycle while still in evaluation ----
        if alive and ph < n_eval and fees[F_MONTHLY] > 0.0 and t + 1 < T:
            while (t + 1 - month_start) * cal_per_tday >= 30.0 * months_billed - 1e-9:
                fees_gross += fees[F_MONTHLY]
                months_billed += 1
                if do_trace:
                    trace[t, TR_FEES] = fees_gross - refunds

    out[O_PASS_T] = pass_t
    out[O_FIRST_PAY_T] = first_pay_t
    out[O_EVAL_CAUSE] = eval_cause
    out[O_FUNDED_CAUSE] = funded_cause
    out[O_FUNDED_BREACH_T] = funded_breach_t
    out[O_PAY_180] = pay180
    out[O_PAY_365] = pay365
    out[O_PAY_TOTAL] = paytot
    out[O_FEES_GROSS] = fees_gross
    out[O_REFUNDS] = refunds
    out[O_N_PAY] = n_pay_total
    out[O_ATTEMPTS] = attempts
    out[O_FIRM_FAILED] = firm_failed
    out[O_FIRST_FUNDED_PAID] = first_funded_paid


@njit(cache=True, parallel=True)
def run_paths(
    ret,
    low,
    high,
    n_paths,
    n_days,
    mean_block,
    seed,
    phases,
    pay,
    fees,
    pol,
    n_eval,
    cal_per_tday,
    reset_on_fail,
    eval_only,
    fail_t,
):
    """Bootstrap ``n_paths`` paths of ``n_days`` days and run each through the rules.

    Path ``p`` always sees the same resampled days for a given ``seed`` (see ``path_seed``),
    whatever the policy and however the threads are scheduled. Returns (n_paths, N_OUT).
    """
    out = np.zeros((n_paths, N_OUT))
    p_new = 1.0 / mean_block
    for p in prange(n_paths):
        trace = np.empty((0, N_TR))
        idx = np.empty(0, dtype=np.int64)
        run_path(
            ret,
            low,
            high,
            idx,
            n_days,
            p_new,
            path_seed(seed, p),
            phases,
            pay,
            fees,
            pol,
            n_eval,
            cal_per_tday,
            reset_on_fail,
            eval_only,
            fail_t[p],
            out[p],
            trace,
        )
    return out


@njit(cache=True)
def path_seed(seed, p):
    """32-bit seed of path ``p``: one independent, reproducible random stream per path."""
    return (((seed % 2147483647) * 2654435761 + p * 40503 + 12345) % 4294967296 + 4294967296) % (
        4294967296
    )


@njit(cache=True)
def bootstrap_path(n_obs, n_days, mean_block, seed, p):
    """Day indices that path ``p`` of ``run_paths`` resamples (stationary bootstrap)."""
    idx = np.empty(n_days, dtype=np.int64)
    np.random.seed(path_seed(seed, p))  # noqa: NPY002 - numba kernels cannot use Generator objects
    p_new = 1.0 / mean_block
    k = np.random.randint(0, n_obs)  # noqa: NPY002 - numba kernels cannot use Generator objects
    for t in range(n_days):
        if t > 0:
            if np.random.random() < p_new:  # noqa: NPY002 - numba kernels cannot use Generator objects
                k = np.random.randint(0, n_obs)  # noqa: NPY002 - numba kernels cannot use Generator objects
            else:
                k += 1
                if k >= n_obs:
                    k = 0
        idx[t] = k
    return idx


@dataclass
class PathResult:
    """One explicit day sequence run through a programme (amounts in account currency)."""

    passed: bool
    days_to_pass: int | None  # trading days
    first_payout_day: int | None
    eval_breach: str  # cause of the first evaluation attempt's failure, or "none"
    funded_breach: str
    funded_breach_day: int | None  # trading days after funding
    payouts: float
    n_payouts: int
    fees_gross: float
    refunds: float
    attempts: int
    phase: np.ndarray  # phase index the day was traded in (-1 = account already ended)
    balance: np.ndarray
    floor: np.ndarray
    event: list[str] = field(default_factory=list)
    payout: np.ndarray = field(default_factory=lambda: np.empty(0))
    scale: np.ndarray = field(default_factory=lambda: np.empty(0))
    fees_cum: np.ndarray = field(default_factory=lambda: np.empty(0))

    @property
    def fees(self) -> float:
        return self.fees_gross - self.refunds


def clean_days(ret, low, high) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Contiguous float64 copies with low <= min(ret, 0) and high >= max(ret, 0) enforced."""
    r = np.ascontiguousarray(ret, dtype=np.float64).copy()
    lo = np.ascontiguousarray(low, dtype=np.float64).copy()
    hi = np.ascontiguousarray(high, dtype=np.float64).copy()
    if not (r.shape == lo.shape == hi.shape) or r.ndim != 1:
        raise ValueError("ret, low and high must be 1-D arrays of the same length")
    if not (np.isfinite(r).all() and np.isfinite(lo).all() and np.isfinite(hi).all()):
        raise ValueError("ret, low and high must be finite")
    lo = np.minimum(lo, np.minimum(r, 0.0))
    hi = np.maximum(hi, np.maximum(r, 0.0))
    return r, lo, hi


def run_days(
    spec: ProgramSpec,
    ret,
    low=None,
    high=None,
    policy: Policy | None = None,
    *,
    periods_per_year: float = 252,
    reset_on_fail: bool = False,
) -> PathResult:
    """Run one hand-built sequence of days through a programme, with a per-day trace.

    ``low`` / ``high`` default to min(ret, 0) / max(ret, 0) (no intraday excursion beyond the
    close).
    """
    r = np.asarray(ret, dtype=np.float64)
    lo = np.minimum(r, 0.0) if low is None else low
    hi = np.maximum(r, 0.0) if high is None else high
    r, lo, hi = clean_days(r, lo, hi)
    cs = compile_spec(spec)
    pol = (policy or Policy()).to_array()
    T = r.shape[0]
    out = np.zeros(N_OUT)
    trace = np.full((T, N_TR), np.nan)
    trace[:, TR_PHASE] = -1.0
    trace[:, TR_EVENT] = EV_NONE
    trace[:, TR_PAYOUT] = 0.0
    run_path(
        r,
        lo,
        hi,
        np.arange(T, dtype=np.int64),
        T,
        1.0,
        0,
        cs.phases,
        cs.payout,
        cs.fees,
        pol,
        cs.n_eval,
        365.0 / periods_per_year,
        reset_on_fail,
        False,
        T + 1,
        out,
        trace,
    )
    size = spec.account_size

    def day(v: float) -> int | None:
        return None if v < 0 else int(v)

    return PathResult(
        passed=out[O_PASS_T] >= 0,
        days_to_pass=day(out[O_PASS_T]),
        first_payout_day=day(out[O_FIRST_PAY_T]),
        eval_breach=CAUSE_NAMES[int(out[O_EVAL_CAUSE])],
        funded_breach=CAUSE_NAMES[int(out[O_FUNDED_CAUSE])],
        funded_breach_day=day(out[O_FUNDED_BREACH_T]),
        payouts=float(out[O_PAY_TOTAL] * size),
        n_payouts=int(out[O_N_PAY]),
        fees_gross=float(out[O_FEES_GROSS] * size),
        refunds=float(out[O_REFUNDS] * size),
        attempts=int(out[O_ATTEMPTS]),
        phase=trace[:, TR_PHASE].astype(np.int64),
        balance=trace[:, TR_BALANCE] * size,
        floor=trace[:, TR_FLOOR] * size,
        event=[EVENT_NAMES[int(e)] for e in trace[:, TR_EVENT]],
        payout=trace[:, TR_PAYOUT] * size,
        scale=trace[:, TR_SCALE],
        fees_cum=trace[:, TR_FEES] * size,
    )
