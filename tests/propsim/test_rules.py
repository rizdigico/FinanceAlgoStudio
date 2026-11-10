"""One test per rule, on hand-built day sequences run through ``run_days``."""

from __future__ import annotations

import numpy as np
import pytest

from rizalgo.propsim.engine import run_days
from rizalgo.propsim.policy import Policy

from .helpers import NO_LOCK, PPY, SIZE, dd, instant, phase, spec

# ----------------------------------------------------------------------------- drawdown


def test_static_drawdown_breach_on_close():
    s = spec(phases=[phase(0.50, dd("static", 0.10))])
    r = run_days(s, [-0.04, -0.04, -0.02, 0.05], policy=NO_LOCK)
    assert not r.passed
    assert r.eval_breach == "max_drawdown"
    assert r.event[2] == "breach:max_drawdown"
    # the account is over: later days are not traded
    assert r.phase[3] == -1


def test_static_drawdown_touch_counts_and_near_miss_does_not():
    s = spec(phases=[phase(0.50, dd("static", 0.10))])
    # intraday low exactly at the floor is a breach
    r = run_days(s, [0.0], low=[-0.10], policy=NO_LOCK)
    assert r.eval_breach == "max_drawdown"
    # a hair above the floor is not
    r = run_days(s, [0.0], low=[-0.0999], policy=NO_LOCK)
    assert r.eval_breach == "none"
    # a static floor does not move up with profit: +5% then -0.0999 below the 0.90 floor line
    r = run_days(s, [0.05, -0.14], policy=NO_LOCK)
    assert r.eval_breach == "none"  # 1.05 -> 0.91 stays above 0.90
    r = run_days(s, [0.05, -0.15], policy=NO_LOCK)
    assert r.eval_breach == "max_drawdown"  # 0.90 touched


def test_trailing_intraday_assumes_high_before_low():
    tr = spec(phases=[phase(0.50, dd("trailing_intraday", 0.05))])
    st = spec(phases=[phase(0.50, dd("static", 0.05))])
    day = dict(ret=[0.0], low=[-0.04], high=[0.03])
    # high first: floor ratchets to 1.03 - 0.05 = 0.98, then the 0.96 low is below it
    r = run_days(tr, **day, policy=NO_LOCK)
    assert r.eval_breach == "max_drawdown"
    # the same day is harmless under a static floor at 0.95
    r = run_days(st, **day, policy=NO_LOCK)
    assert r.eval_breach == "none"


def test_trailing_intraday_floor_ratchets_and_never_falls():
    tr = spec(phases=[phase(0.50, dd("trailing_intraday", 0.05))])
    r = run_days(
        tr, [0.01, -0.01, 0.0], low=[0.0, -0.01, 0.0], high=[0.04, 0.0, 0.0], policy=NO_LOCK
    )
    # day 1 high 1.04 -> floor 0.99; day 2 closes lower but the floor stays
    assert r.floor[0] == pytest.approx(0.99 * SIZE)
    assert r.floor[1] == pytest.approx(0.99 * SIZE)
    assert r.floor[2] == pytest.approx(0.99 * SIZE)
    assert r.balance[1] == pytest.approx(1.00 * SIZE)


def test_trailing_intraday_lock_at_initial_balance():
    locked = spec(phases=[phase(0.50, dd("trailing_intraday", 0.05, lock="at_initial_balance"))])
    free = spec(phases=[phase(0.50, dd("trailing_intraday", 0.05))])
    # +6% day: unlocked floor 1.01, locked floor capped at the initial balance 1.00
    days = dict(ret=[0.06, 0.0], low=[0.0, -0.055], high=[0.06, 0.0])
    r = run_days(locked, **days, policy=NO_LOCK)
    assert r.floor[0] == pytest.approx(1.00 * SIZE)
    assert r.eval_breach == "none"  # 1.06 - 0.055 = 1.005 > 1.00
    r = run_days(free, **days, policy=NO_LOCK)
    assert r.eval_breach == "max_drawdown"  # floor 1.01
    # and the lock is itself a floor: touching 1.00 is a breach
    r = run_days(locked, ret=[0.06, 0.0], low=[0.0, -0.06], high=[0.06, 0.0], policy=NO_LOCK)
    assert r.eval_breach == "max_drawdown"


def test_lock_offset_moves_the_locked_floor():
    s = spec(
        phases=[
            phase(0.50, dd("trailing_intraday", 0.05, lock="at_initial_balance", lock_offset=0.01))
        ]
    )
    r = run_days(s, [0.10], policy=NO_LOCK)
    assert r.floor[0] == pytest.approx(1.01 * SIZE)


def test_trailing_eod_floor_moves_only_on_closes():
    eod = spec(phases=[phase(0.50, dd("trailing_eod", 0.05))])
    intra = spec(phases=[phase(0.50, dd("trailing_intraday", 0.05))])
    # day 1 closes +2% after a +4% intraday high; day 2 dips 4.5% below its open
    days = dict(ret=[0.02, 0.0], low=[0.0, -0.045], high=[0.04, 0.0])
    r = run_days(eod, **days, policy=NO_LOCK)
    assert r.floor[0] == pytest.approx(1.02 * SIZE - 0.05 * SIZE)  # from the close, not the high
    assert r.eval_breach == "none"  # 1.02 - 0.045 = 0.975 > 0.97
    r = run_days(intra, **days, policy=NO_LOCK)
    assert r.eval_breach == "max_drawdown"  # floor 1.04 - 0.05 = 0.99 > 0.975
    # touching the EOD floor breaches
    r = run_days(eod, ret=[0.02, 0.0], low=[0.0, -0.05], policy=NO_LOCK)
    assert r.eval_breach == "max_drawdown"


# ------------------------------------------------------------------------------ daily loss


def _dl(amount=0.05, floating=True, action="breach", **kw):
    return {
        "amount": amount,
        "basis": "day_start_balance",
        "includes_floating": floating,
        "action": action,
        **kw,
    }


def test_daily_loss_with_floating_uses_the_intraday_low():
    s = spec(phases=[phase(0.50, dd("static", 0.20), daily_loss=_dl(0.05, floating=True))])
    # closes +1% but dipped 5% intraday: equity touched the limit
    r = run_days(s, [0.01], low=[-0.05], policy=NO_LOCK)
    assert r.eval_breach == "daily_loss"
    r = run_days(s, [0.01], low=[-0.049], policy=NO_LOCK)
    assert r.eval_breach == "none"


def test_daily_loss_without_floating_uses_the_close():
    s = spec(phases=[phase(0.50, dd("static", 0.20), daily_loss=_dl(0.05, floating=False))])
    # the same deep intraday dip is not a breach when only closing balance counts
    r = run_days(s, [0.01], low=[-0.07], policy=NO_LOCK)
    assert r.eval_breach == "none"
    # but a -5% close is
    r = run_days(s, [-0.05], policy=NO_LOCK)
    assert r.eval_breach == "daily_loss"


def test_daily_loss_level_follows_the_day_start_balance():
    s = spec(phases=[phase(0.50, dd("static", 0.20), daily_loss=_dl(0.05))])
    # after +4% the limit is 1.04 - 0.05 = 0.99 (5% of the INITIAL balance)
    r = run_days(s, [0.04, 0.0], low=[0.0, -0.0499], policy=NO_LOCK)
    assert r.eval_breach == "none"
    r = run_days(s, [0.04, 0.0], low=[0.0, -0.05], policy=NO_LOCK)
    assert r.eval_breach == "daily_loss"


def test_daily_loss_amount_of_basis_scales_with_the_day_start_value():
    s = spec(phases=[phase(0.50, dd("static", 0.30), daily_loss=_dl(0.05, amount_of="basis"))])
    # after +20% the limit is 5% of 1.20 = 0.06 below the start
    r = run_days(s, [0.20, 0.0], low=[0.0, -0.059], policy=NO_LOCK)
    assert r.eval_breach == "none"
    r = run_days(s, [0.20, 0.0], low=[0.0, -0.06], policy=NO_LOCK)
    assert r.eval_breach == "daily_loss"


def test_breach_cause_is_the_higher_level_crossed_first():
    both = spec(phases=[phase(0.50, dd("static", 0.10), daily_loss=_dl(0.05))])
    r = run_days(both, [-0.02], low=[-0.12], policy=NO_LOCK)
    assert r.eval_breach == "daily_loss"  # 0.95 is hit before 0.90
    wide = spec(phases=[phase(0.50, dd("static", 0.10), daily_loss=_dl(0.12))])
    r = run_days(wide, [-0.02], low=[-0.11], policy=NO_LOCK)
    assert r.eval_breach == "max_drawdown"  # the 0.90 floor is above the 0.88 daily level


def test_pause_day_caps_the_loss_and_keeps_the_account_alive():
    s = spec(phases=[phase(0.50, dd("static", 0.20), daily_loss=_dl(0.05, action="pause_day"))])
    r = run_days(s, [-0.08, 0.02], low=[-0.09, 0.0], policy=NO_LOCK)
    assert r.eval_breach == "none"
    assert r.event[0] == "paused"
    assert r.balance[0] == pytest.approx(0.95 * SIZE)  # loss capped at the limit
    assert r.balance[1] == pytest.approx(0.97 * SIZE)  # trading resumes next day
    # the pause also applies when the day would have closed up after touching the limit
    r = run_days(s, [0.02], low=[-0.06], policy=NO_LOCK)
    assert r.balance[0] == pytest.approx(0.95 * SIZE)


def test_pause_day_does_not_hide_a_deeper_floor_that_is_above_the_daily_level():
    # floor 0.97 is above the daily level 0.95 => the max-loss breach comes first
    s = spec(phases=[phase(0.50, dd("static", 0.03), daily_loss=_dl(0.05, action="pause_day"))])
    r = run_days(s, [-0.04], policy=NO_LOCK)
    assert r.eval_breach == "max_drawdown"


# --------------------------------------------------------------------- targets, min days


def test_profit_target_advances_the_phase_and_funds_the_account():
    s = spec(phases=[phase(0.05), phase(0.03)])
    r = run_days(s, [0.03, 0.03, 0.01, 0.03], policy=NO_LOCK)
    assert r.event[1] == "phase_passed"  # 6% >= 5%
    assert list(r.phase[:4]) == [0, 0, 1, 1][:4] or r.phase[2] == 1
    assert r.event[3] == "phase_passed"  # fresh phase, 1% + 3% >= 3%
    assert r.passed and r.days_to_pass == 4
    # each phase restarts at the initial balance
    assert r.balance[1] == pytest.approx(1.06 * SIZE)


def test_phase_target_needs_the_close_and_no_lock_means_no_intraday_pass():
    s = spec(phases=[phase(0.05)])
    r = run_days(s, [0.02], low=[0.0], high=[0.08], policy=NO_LOCK)
    assert not r.passed


def test_lock_target_flattens_at_the_target_when_the_high_reaches_it():
    s = spec(phases=[phase(0.05)])
    r = run_days(s, [0.02], low=[0.0], high=[0.08], policy=Policy().with_eval(lock_target=True))
    assert r.passed and r.days_to_pass == 1
    assert r.balance[0] == pytest.approx(1.05 * SIZE)  # flattened at the target, not at +2%
    # a deep low on the same day is assumed to come first: no flatten
    r = run_days(s, [0.02], low=[-0.12], high=[0.08], policy=Policy())
    assert r.eval_breach == "max_drawdown"


def test_minimum_trading_days_blocks_an_early_pass():
    s = spec(phases=[phase(0.05, min_trading_days=4)])
    # +6% on day 1, then flat days (not trading days), then three more trading days
    r = run_days(s, [0.06, 0.0, 0.0, 0.001, -0.001, 0.001], policy=NO_LOCK)
    assert r.passed
    assert r.days_to_pass == 6  # trading days: 1, 4, 5, 6
    r = run_days(s, [0.06, 0.0, 0.001, 0.001, 0.001], policy=NO_LOCK)
    assert r.days_to_pass == 5
    r = run_days(s, [0.06, 0.001, 0.001], policy=NO_LOCK)
    assert not r.passed


def test_consistency_blocks_the_pass_until_the_best_day_share_is_small_enough():
    s = spec(phases=[phase(0.10, consistency={"max_best_day_share": 0.5, "applies_to": "pass"})])
    r = run_days(s, [0.08, 0.02, 0.02, 0.02, 0.02, 0.02], policy=NO_LOCK)
    # profit 0.10, 0.12, 0.14 all leave the 0.08 best day above 50%; 0.16 is exactly 50%
    assert r.days_to_pass == 5
    assert r.eval_breach == "none"  # a failed consistency check never fails the account
    # and a smaller best day passes as soon as the target is met
    r = run_days(s, [0.03, 0.03, 0.02, 0.02], policy=NO_LOCK)
    assert r.days_to_pass == 4


def test_consistency_is_respected_by_the_target_lock():
    s = spec(phases=[phase(0.10, consistency={"max_best_day_share": 0.5, "applies_to": "pass"})])
    # a single huge day cannot be flattened into a pass: the best day would be 100% of profit
    r = run_days(s, [0.01, 0.0], low=[0.0, 0.0], high=[0.01, 0.20], policy=Policy())
    assert not r.passed


def test_day_share_of_target_caps_what_each_day_counts():
    s = spec(phases=[phase(0.10, consistency={"max_day_share_of_target": 0.4})])
    # each +9% day counts only 4%: two days give 8% < 10%, three give 12%
    r = run_days(s, [0.09, 0.09, 0.09], policy=NO_LOCK)
    assert r.days_to_pass == 3
    r = run_days(s, [0.09, 0.09], policy=NO_LOCK)
    assert not r.passed
    # losing days always count in full
    r = run_days(s, [0.09, -0.05, 0.09, 0.09], policy=NO_LOCK)
    assert not r.passed


def test_minimum_profitable_days():
    s = spec(phases=[phase(0.05, min_profitable_days=3, profitable_day_min=0.005)])
    # day 2 (+0.4%) is not a profitable day; days 1, 3, 4 are
    r = run_days(s, [0.06, 0.004, 0.006, 0.006], policy=NO_LOCK)
    assert r.days_to_pass == 4
    r = run_days(s, [0.06, 0.004, 0.006, 0.004], policy=NO_LOCK)
    assert not r.passed


def test_time_limit_fails_the_phase():
    s = spec(phases=[phase(0.50, max_calendar_days=30)])
    r = run_days(s, [0.0001] * 40, policy=NO_LOCK, periods_per_year=PPY)
    assert r.eval_breach == "time_limit"
    assert r.event[30] == "fail:time_limit"
    s2 = spec(phases=[phase(0.002, max_calendar_days=30)])
    r = run_days(s2, [0.0001] * 40, policy=NO_LOCK, periods_per_year=PPY)
    assert r.passed and r.days_to_pass == 20


# ---------------------------------------------------------------------------- payouts


def _funded(**payout):
    p = {"split": 0.8, "first_after_days": 14, "every_days": 14}
    p.update(payout)
    return phase(None, dd("static", 0.10), payout=p)


def test_payout_timing_and_split():
    s = instant(_funded())
    r = run_days(s, [0.001] * 40, policy=NO_LOCK, periods_per_year=PPY)
    idx = [i for i, e in enumerate(r.event) if e == "payout"]
    assert idx == [13, 27]  # day 14 and day 28 (every 14 calendar days)
    # 14 days * 0.1% = 1.4% = 1,400 withdrawn; the trader gets 80%
    assert r.payout[13] == pytest.approx(1120.0)
    assert r.payout[27] == pytest.approx(1120.0)
    assert r.n_payouts == 2 and r.payouts == pytest.approx(2240.0)
    assert r.first_payout_day == 14
    # the withdrawn profit leaves the account
    assert r.balance[13] == pytest.approx(SIZE)


def test_payout_cap_applies_to_the_withdrawn_amount():
    s = instant(_funded(cap=1000.0))
    r = run_days(s, [0.001] * 14, policy=NO_LOCK, periods_per_year=PPY)
    assert r.payout[13] == pytest.approx(800.0)  # 1,000 gross * 80%
    assert r.balance[13] == pytest.approx(SIZE + 400.0)  # the rest stays in the account


def test_payout_buffer_stays_in_the_account():
    s = instant(_funded(buffer=500.0))
    r = run_days(s, [0.001] * 14, policy=NO_LOCK, periods_per_year=PPY)
    assert r.payout[13] == pytest.approx(0.8 * 900.0)
    assert r.balance[13] == pytest.approx(SIZE + 500.0)


def test_payout_minimum_amount_defers_the_request():
    s = instant(_funded(min_amount=2000.0))
    r = run_days(s, [0.001] * 25, policy=NO_LOCK, periods_per_year=PPY)
    # 2,000 of profit is reached on day 20 (the timing condition was met from day 14)
    assert r.first_payout_day == 20
    # minimum measured after the split: net 0.8 * gross >= 2,000 needs gross 2,500
    s = instant(_funded(min_amount=2000.0, min_amount_basis="net"))
    r = run_days(s, [0.001] * 30, policy=NO_LOCK, periods_per_year=PPY)
    assert r.first_payout_day == 25


def test_payout_max_share_of_profit():
    s = instant(_funded(max_share_of_profit=0.5))
    r = run_days(s, [0.002] * 14, policy=NO_LOCK, periods_per_year=PPY)
    assert r.payout[13] == pytest.approx(0.8 * 0.5 * 2800.0)
    assert r.balance[13] == pytest.approx(SIZE + 1400.0)


def test_payout_needs_winning_days():
    s = instant(_funded(min_winning_days=5, winning_day_min=150.0))
    # +100 per day never counts as a winning day (needs 150)
    r = run_days(s, [0.001] * 40, policy=NO_LOCK, periods_per_year=PPY)
    assert r.n_payouts == 0
    # four +200 days among small ones by day 14: still short; the fifth, on day 15, unlocks it
    days = [0.0005] * 10 + [0.002] * 4 + [0.002] + [0.0005] * 3
    r = run_days(s, days, policy=NO_LOCK, periods_per_year=PPY)
    assert r.first_payout_day == 15


def test_payout_max_payouts_ends_the_account():
    s = instant(_funded(max_payouts=2))
    r = run_days(s, [0.001] * 100, policy=NO_LOCK, periods_per_year=PPY)
    assert r.n_payouts == 2
    assert r.phase[27] == 0 and r.phase[28] == -1  # nothing is traded after the last payout


def test_payout_consistency_resets_each_cycle():
    f = phase(
        None,
        dd("static", 0.10),
        consistency={"max_best_day_share": 0.4, "applies_to": "payout"},
        payout={"split": 1.0, "first_after_days": 0, "every_days": 0},
    )
    s = instant(f)
    # best day 0.04 of profit 0.06 = 67% > 40%: blocked; reaches 40% at profit 0.10
    r = run_days(
        s, [0.04, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01], policy=NO_LOCK, periods_per_year=PPY
    )
    assert r.first_payout_day == 7  # profit 0.10, best 0.04 = 40%
    assert r.payout[6] == pytest.approx(0.10 * SIZE)


def test_payout_never_withdraws_into_a_trailing_floor():
    f = phase(
        None,
        dd("trailing_eod", 0.05),
        payout={"split": 1.0, "first_after_days": 0, "every_days": 0},
    )
    s = instant(f)
    # +8% with the floor at 1.03: a 100% withdrawal is limited to balance - floor = 0.05
    r = run_days(s, [0.08], policy=NO_LOCK, periods_per_year=PPY)
    assert r.payout[0] == pytest.approx(0.05 * SIZE)


def test_floor_locks_after_the_first_payout():
    f = phase(
        None,
        dd("trailing_eod", 0.04, lock="at_initial_balance"),
        payout={
            "split": 0.9,
            "first_after_days": 0,
            "every_days": 0,
            "max_share_of_profit": 0.5,
            "floor_locks_after_payout": True,
        },
    )
    s = instant(f)
    r = run_days(s, [0.04, -0.019], policy=NO_LOCK, periods_per_year=PPY)
    # the payout takes half the +4% profit, leaving 1.02; the floor is now fixed at 1.00
    assert r.payout[0] == pytest.approx(0.9 * 0.02 * SIZE)
    assert r.floor[0] == pytest.approx(1.0 * SIZE)
    assert r.eval_breach == "none" and r.funded_breach == "none"
    r = run_days(s, [0.04, -0.02], policy=NO_LOCK, periods_per_year=PPY)
    assert r.funded_breach == "max_drawdown"  # 1.02 - 0.02 touches 1.00


def test_balance_resets_drawdown_after_payout():
    f = phase(
        None,
        dd("trailing_eod", 0.05),
        payout={
            "split": 1.0,
            "first_after_days": 0,
            "every_days": 0,
            "balance_resets_drawdown": True,
        },
    )
    r = run_days(instant(f), [0.03, 0.0], policy=NO_LOCK, periods_per_year=PPY)
    assert r.floor[0] == pytest.approx(0.95 * SIZE)  # trailing restarts from the new balance 1.00


def test_forfeit_excess_profit_over_the_payout_cap():
    f = phase(
        None,
        dd("static", 0.10),
        payout={
            "split": 0.8,
            "first_after_days": 0,
            "every_days": 0,
            "cap": 5000.0,
            "forfeit_excess": True,
        },
    )
    r = run_days(instant(f), [0.08], policy=NO_LOCK, periods_per_year=PPY)
    assert r.payout[0] == pytest.approx(0.8 * 5000.0)
    assert r.balance[0] == pytest.approx(SIZE)  # the 3,000 above the cap is lost


def test_funded_breach_is_recorded_with_its_day():
    s = instant(_funded())
    r = run_days(s, [0.001] * 5 + [-0.12], policy=NO_LOCK, periods_per_year=PPY)
    assert r.funded_breach == "max_drawdown"
    assert r.funded_breach_day == 6


def test_policy_scale_and_daily_stop():
    s = spec(phases=[phase(0.50, dd("static", 0.20))])
    r = run_days(s, [0.01, -0.02], policy=Policy.naive(2.0).with_eval(lock_target=False))
    assert r.balance[0] == pytest.approx(1.02 * SIZE)
    assert r.balance[1] == pytest.approx(0.98 * SIZE)
    pol = Policy().with_eval(lock_target=False, daily_stop=0.01)
    r = run_days(s, [-0.05], low=[-0.06], policy=pol)
    assert r.balance[0] == pytest.approx(0.99 * SIZE)  # stopped for the day at -1%
    assert np.isfinite(r.scale[0])


# ------------------------------------------------------------------------------- fees


def test_fee_accounting_monthly_cycle():
    s = spec(phases=[phase(0.50)], fees={"evaluation": 500.0, "monthly": 100.0})
    r = run_days(s, [0.0001] * 70, policy=NO_LOCK, periods_per_year=PPY)
    assert r.fees_cum[0] == pytest.approx(600.0)  # purchase + first month
    assert r.fees_cum[28] == pytest.approx(600.0)
    assert r.fees_cum[29] == pytest.approx(700.0)  # day 30
    assert r.fees_cum[58] == pytest.approx(700.0)
    assert r.fees_cum[59] == pytest.approx(800.0)  # day 60
    assert r.fees_gross == pytest.approx(800.0) and r.refunds == 0.0


def test_fee_accounting_activation_and_refund_on_first_payout():
    fees = {
        "evaluation": 500.0,
        "monthly": 0.0,
        "activation": 150.0,
        "refundable_on_first_payout": True,
    }
    f = phase(
        None, dd("static", 0.10), payout={"split": 0.8, "first_after_days": 14, "every_days": 14}
    )
    s = spec(phases=[phase(0.05)], funded=f, fees=fees)
    days = [0.06] + [0.001] * 20
    r = run_days(s, days, policy=NO_LOCK, periods_per_year=PPY)
    assert r.passed and r.days_to_pass == 1
    assert r.fees_gross == pytest.approx(650.0)  # evaluation + activation
    assert r.first_payout_day == 15  # 14 calendar days after funding (day 1)
    assert r.refunds == pytest.approx(500.0)
    assert r.fees == pytest.approx(150.0)
    # before the first payout nothing is refunded
    assert r.fees_cum[13] == pytest.approx(650.0) and r.fees_cum[14] == pytest.approx(150.0)


def test_refund_share_is_a_fraction_of_the_evaluation_fee():
    fees = {
        "evaluation": 500.0,
        "refundable_on_first_payout": True,
        "refund_share": 0.7,
    }
    f = phase(
        None, dd("static", 0.10), payout={"split": 0.8, "first_after_days": 0, "every_days": 0}
    )
    s = spec(phases=[phase(0.05)], funded=f, fees=fees)
    r = run_days(s, [0.06, 0.01], policy=NO_LOCK, periods_per_year=PPY)
    assert r.refunds == pytest.approx(350.0)


def test_not_refundable_fee_is_kept():
    f = phase(
        None, dd("static", 0.10), payout={"split": 0.8, "first_after_days": 0, "every_days": 0}
    )
    s = spec(phases=[phase(0.05)], funded=f, fees={"evaluation": 500.0})
    r = run_days(s, [0.06, 0.01], policy=NO_LOCK, periods_per_year=PPY)
    assert r.n_payouts == 1 and r.refunds == 0.0 and r.fees == pytest.approx(500.0)


def test_reset_on_fail_charges_the_reset_fee_or_a_new_purchase():
    base = {"evaluation": 500.0, "monthly": 100.0}
    s = spec(phases=[phase(0.50)], fees={**base, "reset": 50.0})
    r = run_days(s, [-0.11, 0.0, 0.0], policy=NO_LOCK, reset_on_fail=True)
    assert r.attempts == 2
    assert r.fees_gross == pytest.approx(600.0 + 50.0)
    s = spec(phases=[phase(0.50)], fees=base)  # no reset product: buy again
    r = run_days(s, [-0.11, 0.0, 0.0], policy=NO_LOCK, reset_on_fail=True)
    assert r.attempts == 2
    assert r.fees_gross == pytest.approx(1200.0)
    # without reset_on_fail the account just ends
    r = run_days(s, [-0.11, 0.0, 0.0], policy=NO_LOCK, reset_on_fail=False)
    assert r.attempts == 1 and r.fees_gross == pytest.approx(600.0)


def test_fees_in_another_currency_use_fx_to_account():
    s = spec(
        phases=[phase(0.50)],
        fees={"evaluation": 500.0, "currency": "EUR", "fx_to_account": 1.1},
        currency="USD",
    )
    r = run_days(s, [0.001], policy=NO_LOCK)
    assert r.fees_gross == pytest.approx(550.0)
