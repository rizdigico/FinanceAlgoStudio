"""Engine fills checked against trades worked out by hand.

Fixture bars: mid open 100,101,...,105; high = open+1; low = open-1; close = open+0.5;
spread 0.2, so bid = mid-0.1 and ask = mid+0.1.
"""

import numpy as np
import pytest

from rizalgo.core.types import CostModel, ExecConfig, Signals
from rizalgo.engine.backtest import carry_arrays, run_backtest

NAN = np.nan


def sig(target, **kw):
    return Signals(target=np.array(target, dtype=float), **{k: np.array(v) for k, v in kw.items()})


def test_market_order_fills_next_open_on_correct_side(bars6, inst):
    # buy 10 decided at bar 0 -> fills at bar 1 ask open 101.1; exit decided bar 3 -> bar 4 bid 103.9
    r = run_backtest(bars6, sig([10, NAN, NAN, 0, NAN, NAN]), inst, CostModel())
    assert r.trades.pnl == pytest.approx([(103.9 - 101.1) * 10])
    assert r.trades.entry_i.tolist() == [1] and r.trades.exit_i.tolist() == [4]
    assert r.position.tolist() == [0, 10, 10, 10, 0, 0]


def test_slippage_and_commission(bars6, inst):
    c = CostModel(slippage_ticks=1, commission_per_unit=1.0)
    r = run_backtest(bars6, sig([10, NAN, NAN, 0, NAN, NAN]), inst, c)
    assert r.trades.pnl == pytest.approx([(103.89 - 101.11) * 10 - 20])
    assert r.totals["commission"] == pytest.approx(20.0)
    assert r.totals["slippage"] == pytest.approx(0.2)


def test_bps_commission(bars6, inst):
    r = run_backtest(bars6, sig([10, NAN, NAN, 0, NAN, NAN]), inst, CostModel(commission_bps=10))
    fee = 10e-4 * (101.1 * 10 + 103.9 * 10)
    assert r.trades.pnl == pytest.approx([(103.9 - 101.1) * 10 - fee])


def test_protective_stop_hit_intrabar(bars6, inst):
    # long at 101.1, stop 100.5: bar 1 bid low is 99.9, so the stop fills at 100.5
    r = run_backtest(bars6, sig([10] + [NAN] * 5, stop=[100.5] + [NAN] * 5), inst, CostModel())
    assert r.trades.pnl == pytest.approx([(100.5 - 101.1) * 10])
    assert r.trades.reason.tolist() == [1]


def test_stop_gap_fills_at_open_not_at_stop(bars6, inst):
    # stop above the bar-1 bid open (100.9): the fill is the worse of stop and open
    r = run_backtest(bars6, sig([10] + [NAN] * 5, stop=[101.0] + [NAN] * 5), inst, CostModel())
    assert r.trades.exit_px == pytest.approx([100.9])


def test_stop_and_target_same_bar_pessimistic_vs_optimistic(bars6, inst):
    s = sig([10] + [NAN] * 5, stop=[100.5] + [NAN] * 5, take=[101.8] + [NAN] * 5)
    pess = run_backtest(bars6, s, inst, CostModel(), ExecConfig(pessimistic=True))
    opt = run_backtest(bars6, s, inst, CostModel(), ExecConfig(pessimistic=False))
    assert pess.trades.pnl == pytest.approx([-6.0]) and pess.trades.reason.tolist() == [1]
    assert opt.trades.pnl == pytest.approx([7.0]) and opt.trades.reason.tolist() == [2]


def test_target_needs_trade_through_when_pessimistic(bars6, inst):
    # bar-1 bid high is exactly 101.9: a touch is not a fill in pessimistic mode
    s = sig([10] + [NAN] * 5, take=[101.9] + [NAN] * 5)
    pess = run_backtest(bars6, s, inst, CostModel(), ExecConfig(pessimistic=True))
    opt = run_backtest(bars6, s, inst, CostModel(), ExecConfig(pessimistic=False))
    assert pess.trades.exit_i.tolist() == [2]  # filled a bar later, once traded through
    assert opt.trades.exit_i.tolist() == [1]


def test_flip_through_flat_makes_two_trades(bars6, inst):
    r = run_backtest(bars6, sig([10, NAN, -5, NAN, 0, NAN]), inst, CostModel())
    assert r.trades.pnl == pytest.approx([(102.9 - 101.1) * 10, (102.9 - 105.1) * 5])
    assert r.trades.side.tolist() == [1, -1]


def test_scale_in_averages_entry(bars6, inst):
    # buy 10 at 101.1, add 10 at 102.1 -> average 101.6; exit all at bar 4 bid 103.9
    r = run_backtest(bars6, sig([10, 20, NAN, 0, NAN, NAN]), inst, CostModel())
    assert r.trades.pnl == pytest.approx([(103.9 - 101.6) * 20])
    assert r.trades.qty.tolist() == [20]


def test_partial_exit(bars6, inst):
    # buy 10 at 101.1; sell 4 at bar 3 bid 102.9; sell 6 at bar 5 bid 104.9
    r = run_backtest(bars6, sig([10, NAN, 6, NAN, 0, NAN]), inst, CostModel())
    assert r.trades.pnl == pytest.approx([(102.9 - 101.1) * 4 + (104.9 - 101.1) * 6])


def test_stop_entry_order(bars6, inst):
    # buy-stop 102.5: bar-1 ask high 102.1 (no), bar-2 ask high 103.1 (yes) -> fill 102.5
    s = sig(
        [10, 10, NAN, 0, NAN, NAN],
        entry_kind=np.array([1, 1, 0, 0, 0, 0], dtype=np.int8),
        entry_px=[102.5, 102.5, NAN, NAN, NAN, NAN],
    )
    r = run_backtest(bars6, s, inst, CostModel())
    assert r.trades.entry_i.tolist() == [2]
    assert r.trades.pnl == pytest.approx([(103.9 - 102.5) * 10])


def test_stop_entry_gap_fills_at_open(bars6, inst):
    # buy-stop below the next ask open (101.1) fills at the open, not at the better level
    s = sig(
        [10, NAN, NAN, 0, NAN, NAN],
        entry_kind=np.array([1, 0, 0, 0, 0, 0], dtype=np.int8),
        entry_px=[100.5] + [NAN] * 5,
    )
    r = run_backtest(bars6, s, inst, CostModel())
    assert r.trades.entry_px == pytest.approx([101.1])


def test_limit_entry_needs_trade_through(bars6, inst):
    kind = np.array([2, 0, 0, 0, 0, 0], dtype=np.int8)
    touch = sig([10, NAN, NAN, 0, NAN, NAN], entry_kind=kind, entry_px=[100.1] + [NAN] * 5)
    through = sig([10, NAN, NAN, 0, NAN, NAN], entry_kind=kind, entry_px=[100.2] + [NAN] * 5)
    assert run_backtest(bars6, touch, inst, CostModel()).n_trades == 0  # ask low is 100.1
    r = run_backtest(bars6, through, inst, CostModel())
    assert r.trades.entry_px == pytest.approx([100.2])
    opt = run_backtest(bars6, touch, inst, CostModel(), ExecConfig(pessimistic=False))
    assert opt.n_trades == 1


def test_intrabar_entry_can_be_stopped_same_bar(bars6, inst):
    # buy-stop 102.5 triggers in bar 2 (bid low 100.9); protective stop 101.5 is inside the bar
    s = sig(
        [NAN, 10, NAN, NAN, NAN, NAN],
        entry_kind=np.array([0, 1, 0, 0, 0, 0], dtype=np.int8),
        entry_px=[NAN, 102.5, NAN, NAN, NAN, NAN],
        stop=[NAN, 101.5, NAN, NAN, NAN, NAN],
    )
    r = run_backtest(bars6, s, inst, CostModel())
    assert r.trades.pnl == pytest.approx([(101.5 - 102.5) * 10])
    assert r.trades.entry_i.tolist() == r.trades.exit_i.tolist() == [2]


def test_short_side_uses_ask_for_stops(bars6, inst):
    # short at bar-1 bid open 100.9; stop 101.5: bar-1 ask high 102.1 -> stop at max(101.5, 101.1)
    r = run_backtest(bars6, sig([-10] + [NAN] * 5, stop=[101.5] + [NAN] * 5), inst, CostModel())
    assert r.trades.pnl == pytest.approx([(100.9 - 101.5) * 10])


def test_delay_shifts_execution(bars6, inst):
    s = sig([10, NAN, NAN, 0, NAN, NAN])
    r = run_backtest(bars6, s, inst, CostModel(), ExecConfig(delay_bars=1))
    assert r.trades.entry_i.tolist() == [2] and r.trades.exit_i.tolist() == [5]


def test_cost_mult_widens_spread(bars6, inst):
    s = sig([10, NAN, NAN, 0, NAN, NAN])
    r1 = run_backtest(bars6, s, inst, CostModel())
    r2 = run_backtest(bars6, s, inst, CostModel(), ExecConfig(cost_mult=2.0))
    # spread doubles from 0.2 to 0.4: a round trip costs 0.2 more per unit
    assert r1.trades.pnl[0] - r2.trades.pnl[0] == pytest.approx(0.2 * 10)


def test_equity_matches_trades_and_daily(bars6, inst):
    r = run_backtest(bars6, sig([10, NAN, -5, NAN, 0, NAN]), inst, CostModel(slippage_ticks=2))
    assert r.equity[-1] == pytest.approx(r.trades.pnl.sum())
    assert r.daily.ret.sum() * r.capital == pytest.approx(r.equity[-1])


def test_quote_currency_conversion(bars6, inst):
    q2a = np.full(6, 0.5)
    r = run_backtest(bars6, sig([10, NAN, NAN, 0, NAN, NAN]), inst, CostModel(), q2a=q2a)
    assert r.trades.pnl == pytest.approx([(103.9 - 101.1) * 10 * 0.5])


def test_financing_triple_on_wednesday_roll(inst):
    from rizalgo.core.types import BarData

    # hourly bars across Tue 2024-01-02 20:00 UTC .. Thu 2024-01-04 23:00 UTC
    t0 = np.datetime64("2024-01-02T20:00", "ns").astype(np.int64)
    ts = t0 + np.arange(52) * 3600 * 10**9
    px = np.full(52, 100.0)
    bars = BarData.from_mid("TEST", "1h", ts, px, px, px, px)
    cl, cs = carry_arrays(bars, inst, CostModel(swap_long_bps_day=1.0), roll_hour_utc=22)
    charged = {
        str(np.datetime64(int(t), "ns"))[:13]: v for t, v in zip(ts, cl, strict=True) if v > 0
    }
    assert charged == {
        "2024-01-02T22": pytest.approx(0.01),  # Tuesday roll: one day
        "2024-01-03T22": pytest.approx(0.03),  # Wednesday roll: three days
        "2024-01-04T22": pytest.approx(0.01),
    }
    assert not cs.any()


def test_deterministic_and_skip_reduces_trades(inst):
    from rizalgo.core.types import BarData

    n = 50_000
    rng = np.random.default_rng(1)
    px = 100 * np.exp(np.cumsum(rng.normal(0, 2e-4, n)))
    ts = (np.arange(n) * 60 * 10**9).astype(np.int64)
    bars = BarData.from_mid("TEST", "1m", ts, px, px * 1.0003, px * 0.9997, px, spread=0.01)
    tg = np.full(n, NAN)
    tg[::50] = 1.0
    tg[25::50] = 0.0
    s = Signals(target=tg)
    full = run_backtest(bars, s, inst, CostModel())
    a = run_backtest(bars, s, inst, CostModel(), ExecConfig(skip_prob=0.2, seed=3))
    b = run_backtest(bars, s, inst, CostModel(), ExecConfig(skip_prob=0.2, seed=3))
    assert np.array_equal(a.equity, b.equity)
    assert 0.7 * full.n_trades < a.n_trades < 0.9 * full.n_trades


def test_limit_entry_gapping_through_its_own_stop_cannot_profit(inst):
    from rizalgo.core.types import BarData

    # buy limit 100 with stop 99; the next bar gaps down and opens at 97 (ask 97.1, bid 96.9)
    ts = (np.arange(4) * 60 * 10**9).astype(np.int64)
    o = np.array([101.0, 97.0, 97.0, 97.0])
    bars = BarData.from_mid("TEST", "1m", ts, o, o + 0.5, o - 0.5, o, spread=0.2)
    s = sig(
        [10, NAN, NAN, NAN],
        entry_kind=np.array([2, 0, 0, 0], dtype=np.int8),
        entry_px=[100.0, NAN, NAN, NAN],
        stop=[99.0, NAN, NAN, NAN],
    )
    r = run_backtest(bars, s, inst, CostModel())
    assert r.n_trades == 1
    assert r.trades.entry_px == pytest.approx([97.1])  # filled at the better open
    assert r.trades.exit_px == pytest.approx([96.9])  # and out at the bid, not at the stop level
    assert r.trades.pnl[0] == pytest.approx(-0.2 * 10)
