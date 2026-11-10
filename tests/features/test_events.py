"""EventStrategy: hand-built trades with known answers, then every reference setup through the
real engine with the strategy's own simulation checked against it."""

import contextlib
import itertools

import numpy as np
import pytest

from rizalgo.core.types import CostModel, ExecConfig
from rizalgo.engine.backtest import run_backtest
from rizalgo.features.sessions import NY, local_clock, trading_day
from rizalgo.strategies import events as E
from rizalgo.strategies.base import Context
from tests.features.synth import bars_from_ohlc

CAP = 100_000.0
FLAT = (100.0, 100.5, 99.5, 100.0)
_ids = itertools.count()


@contextlib.contextmanager
def temp_setup(fn, defaults=None):
    name = f"_test_setup_{next(_ids)}"
    E.register_setup(name, defaults)(fn)
    try:
        yield name
    finally:
        E.SETUPS.pop(name, None)


def fixed(
    long=(), short=(), stop_long=None, stop_short=None, entry_long=None, entry_short=None,
    kind="market",
):  # fmt: skip
    def fn(bars, ctx, p):
        n = len(bars)
        lg = np.zeros(n, bool)
        sh = np.zeros(n, bool)
        lg[list(long)] = True
        sh[list(short)] = True

        def arr(v):
            return None if v is None else np.full(n, float(v))

        return E.Setup(lg, sh, arr(stop_long), arr(stop_short), arr(entry_long), arr(entry_short), kind)

    return fn


def run(inst, bars, setup_fn, q2a=1.0, **params):
    """Run a hand-written setup through EventStrategy and the real engine."""
    params.setdefault("risk_frac", 0.01)
    params.setdefault("max_leverage", 0.0)
    with temp_setup(setup_fn) as name:
        st = E.EventStrategy(name, **params)
        ctx = Context(inst, np.full(len(bars), q2a), capital=CAP)
        p = st.params()
        sig, tr = st.simulate(bars, p, ctx)
    res = run_backtest(bars, sig, inst, CostModel(), ExecConfig(capital=CAP), q2a=ctx.q2a)
    return sig, tr, res


def assert_sim_matches_engine(tr, res):
    t = res.trades
    ends = t.reason != 3  # the engine closes an open position at the last bar for reporting only
    assert np.array_equal(np.flatnonzero(tr.ev & E.EV_ENTRY), t.entry_i)
    assert np.array_equal(
        np.flatnonzero(tr.ev & (E.EV_STOP | E.EV_TAKE | E.EV_FLAT)), t.exit_i[ends]
    )
    assert np.allclose(tr.pos, res.position)


# ----------------------------------------------------------------------------- sizing


def test_risk_units():
    assert E.risk_units(100_000, 0.01, 2.0, 1.0) == 500.0
    assert E.risk_units(100_000, 0.01, 2.0, 0.5) == 1000.0  # PnL is worth half as much per unit
    u = E.risk_units(100_000, 0.005, np.array([1.0, 2.0, 0.0, -1.0]), 1.0)
    assert u.tolist() == [500.0, 250.0, 0.0, 0.0]
    assert E.risk_units(1e5, 0.01, 2.0, np.array([1.0, 2.0])).tolist() == [500.0, 250.0]


# ----------------------------------------------------------------------------- market entries


MARKET_BARS = [FLAT] * 4 + [
    (100.0, 101.0, 99.5, 100.5),  # 4: filled at the open
    (100.5, 103.0, 100.0, 102.5),  # 5
    (102.5, 104.5, 102.0, 104.2),  # 6: high above 104 = entry + 2R
    FLAT, FLAT, FLAT,
]  # fmt: skip


def test_market_entry_next_open_take_profit_in_r(inst):
    b = bars_from_ohlc(MARKET_BARS)
    sig, tr, res = run(inst, b, fixed(long=[3], stop_long=98.0), target_r=2.0)
    assert sig.target[3] == 500.0 and sig.stop[3] == 98.0 and sig.take[3] == 104.0
    t = res.trades
    assert (t.entry_i[0], t.exit_i[0], t.reason[0], t.side[0]) == (4, 6, 2, 1)
    assert t.entry_px[0] == 100.0 and t.exit_px[0] == 104.0
    assert t.pnl[0] == pytest.approx(2 * 0.01 * CAP)  # +2R
    assert_sim_matches_engine(tr, res)
    assert len(t) == 1  # nothing else fires


def test_market_entry_stopped_out_loses_exactly_the_risk(inst):
    rows = list(MARKET_BARS)
    rows[5] = (100.5, 101.0, 97.5, 98.0)
    b = bars_from_ohlc(rows)
    _, tr, res = run(inst, b, fixed(long=[3], stop_long=98.0), target_r=2.0)
    t = res.trades
    assert (t.entry_i[0], t.exit_i[0], t.reason[0]) == (4, 5, 1)
    assert t.pnl[0] == pytest.approx(-0.01 * CAP)
    assert_sim_matches_engine(tr, res)


def test_market_entry_can_be_stopped_in_the_entry_bar(inst):
    rows = list(MARKET_BARS)
    rows[4] = (100.0, 100.2, 97.5, 98.0)
    b = bars_from_ohlc(rows)
    _, tr, res = run(inst, b, fixed(long=[3], stop_long=98.0))
    t = res.trades
    assert (t.entry_i[0], t.exit_i[0], t.reason[0]) == (4, 4, 1)
    assert t.pnl[0] == pytest.approx(-0.01 * CAP)
    assert tr.ev[4] == E.EV_ENTRY | E.EV_STOP
    assert_sim_matches_engine(tr, res)


@pytest.mark.parametrize("spread", [0.0, 0.4])
def test_stop_out_loses_risk_frac_on_both_sides_even_with_a_spread(inst, spread):
    # long: pay the ask, stopped on the bid; short: sell the bid, stopped on the ask. The stop
    # distance is measured from the side actually traded, so the loss is exact.
    up = [FLAT] * 4 + [(100.0, 100.4, 99.5, 99.9), (99.9, 100.0, 97.0, 97.5)] + [FLAT] * 3
    b = bars_from_ohlc(up, spread=spread)
    _, _, res = run(inst, b, fixed(long=[3], stop_long=98.0))
    assert res.trades.pnl[0] == pytest.approx(-0.01 * CAP)
    dn = [FLAT] * 4 + [(100.0, 100.5, 99.8, 100.1), (100.1, 103.0, 100.0, 102.5)] + [FLAT] * 3
    b = bars_from_ohlc(dn, spread=spread)
    sig, _, res = run(inst, b, fixed(short=[3], stop_short=102.0))
    assert sig.target[3] < 0 and res.trades.side[0] == -1
    assert res.trades.pnl[0] == pytest.approx(-0.01 * CAP)


def test_q2a_scales_units_but_not_the_dollar_risk(inst):
    rows = list(MARKET_BARS)
    rows[5] = (100.5, 101.0, 97.5, 98.0)
    b = bars_from_ohlc(rows)
    sig, _, res = run(inst, b, fixed(long=[3], stop_long=98.0), q2a=0.5)
    assert sig.target[3] == 1000.0
    assert res.trades.pnl[0] == pytest.approx(-0.01 * CAP)


def test_default_atr_stop_when_the_setup_gives_none(inst):
    rows = [(100.0, 101.0, 99.0, 100.0)] * 30
    b = bars_from_ohlc(rows)
    sig, _, _ = run(inst, b, fixed(long=[25]), stop_atr=1.5, atr_len=10)
    assert sig.stop[25] == pytest.approx(100.0 - 1.5 * 2.0)  # ATR is 2.0
    assert sig.target[25] == pytest.approx(0.01 * CAP / 3.0)


def test_conflicting_or_invalid_signals_do_not_trade(inst):
    b = bars_from_ohlc(MARKET_BARS)
    _, _, res = run(inst, b, fixed(long=[3], short=[3], stop_long=98.0, stop_short=102.0))
    assert res.n_trades == 0
    _, _, res = run(inst, b, fixed(long=[3], stop_long=101.0))  # stop above the entry
    assert res.n_trades == 0


# ----------------------------------------------------------------------------- pending entries


def _stop_entry_bars(bar5):
    return [FLAT] * 4 + [(100.0, 100.6, 99.6, 100.2), bar5, (101.2, 102.0, 100.9, 101.8)] + [FLAT] * 3


def test_stop_entry_waits_for_trigger_and_is_reissued_while_ttl_lasts(inst):
    b = bars_from_ohlc(_stop_entry_bars((100.2, 101.5, 100.0, 101.2)))
    setup = fixed(long=[3], stop_long=99.0, entry_long=101.0, kind="stop")
    # the order lives one bar only (bar 4, which never reaches 101): no trade at all
    _, tr, res = run(inst, b, setup, entry_ttl=1)
    assert res.n_trades == 0 and not tr.pos.any()
    # with ttl 2 it is re-issued for bar 5 and filled there at the trigger price
    sig, tr, res = run(inst, b, setup, entry_ttl=2)
    assert sig.entry_kind[3] == 1 and sig.entry_kind[4] == 1 and sig.entry_kind[5] == 0
    assert sig.entry_px[3] == sig.entry_px[4] == 101.0 and np.isnan(sig.entry_px[5])
    t = res.trades
    assert t.entry_i[0] == 5 and t.entry_px[0] == 101.0 and t.qty[0] == 500.0
    assert tr.pos[4] == 0 and res.position[4] == 0  # not filled in bar 4
    assert_sim_matches_engine(tr, res)


def test_stop_entry_gap_fills_at_the_open_and_same_bar_stop_applies(inst):
    gap = bars_from_ohlc(_stop_entry_bars((102.0, 102.5, 101.5, 102.2)))
    setup = fixed(long=[3], stop_long=99.0, entry_long=101.0, kind="stop")
    _, tr, res = run(inst, gap, setup, entry_ttl=2)
    assert res.trades.entry_px[0] == 102.0  # gapped through the trigger: worse fill
    assert tr.px[5] == 102.0
    assert_sim_matches_engine(tr, res)
    both = bars_from_ohlc(_stop_entry_bars((100.2, 101.5, 98.9, 99.2)))
    _, tr, res = run(inst, both, setup, entry_ttl=2)
    t = res.trades
    assert (t.entry_i[0], t.exit_i[0], t.reason[0]) == (5, 5, 1)
    assert t.pnl[0] == pytest.approx(-0.01 * CAP)
    assert_sim_matches_engine(tr, res)


def test_limit_entry_needs_price_to_trade_through(inst):
    rows = [FLAT] * 4 + [(100.0, 100.2, 99.0, 99.5), (99.5, 99.8, 98.9, 99.2)] + [FLAT] * 4
    b = bars_from_ohlc(rows)
    setup = fixed(long=[3], stop_long=97.0, entry_long=99.0, kind="limit")
    # bar 4 only touches 99.0 (pessimistic rule: no fill); bar 5 trades through it
    _, tr, res = run(inst, b, setup, entry_ttl=1)
    assert res.n_trades == 0 and not tr.pos.any()
    sig, tr, res = run(inst, b, setup, entry_ttl=2)
    t = res.trades
    assert sig.entry_kind[3] == 2 and t.entry_i[0] == 5 and t.entry_px[0] == 99.0
    assert tr.pos[4] == 0
    assert t.qty[0] == 500.0
    assert_sim_matches_engine(tr, res)
    # a sell limit mirrors it: bar 4 touches 101, bar 5 trades above
    rows = [FLAT] * 4 + [(100.0, 101.0, 99.8, 100.5), (100.5, 101.2, 100.1, 100.8)] + [FLAT] * 4
    sig, tr, res = run(
        inst, bars_from_ohlc(rows),
        fixed(short=[3], stop_short=103.0, entry_short=101.0, kind="limit"), entry_ttl=2,
    )  # fmt: skip
    assert res.trades.side[0] == -1 and res.trades.entry_i[0] == 5
    assert_sim_matches_engine(tr, res)


def test_a_new_signal_replaces_the_working_order(inst):
    rows = [FLAT] * 4 + [(100.0, 100.4, 99.6, 100.1), (100.1, 101.6, 100.0, 101.4)] + [FLAT] * 4
    b = bars_from_ohlc(rows)

    def setup(bars, ctx, p):
        n = len(bars)
        lg = np.zeros(n, bool)
        lg[[3, 4]] = True
        entry = np.full(n, 105.0)
        entry[4] = 101.5  # the refreshed order is closer and fills in bar 5
        return E.Setup(lg, np.zeros(n, bool), np.full(n, 99.0), None, entry, None, "stop")

    sig, tr, res = run(inst, b, setup, entry_ttl=3)
    assert res.trades.entry_i[0] == 5 and res.trades.entry_px[0] == 101.5
    assert_sim_matches_engine(tr, res)


# ----------------------------------------------------------------------------- management


def test_breakeven_moves_the_stop_after_the_entry_bar_only(inst):
    rows = [FLAT] * 4 + [
        (100.0, 101.0, 99.5, 100.5),  # 4: entry
        (100.5, 102.5, 100.2, 102.2),  # 5: +1R reached (bid high 102.5 >= 102)
        (102.2, 102.3, 99.8, 100.1),  # 6: back through the entry price
    ] + [FLAT] * 3  # fmt: skip
    sig, tr, res = run(inst, bars_from_ohlc(rows), fixed(long=[3], stop_long=98.0), breakeven_at_r=1.0)
    assert sig.stop[5] == 100.0  # stop moved to the entry price at the close of bar 5
    t = res.trades
    assert (t.entry_i[0], t.exit_i[0], t.reason[0]) == (4, 6, 1)
    assert t.pnl[0] == pytest.approx(0.0, abs=1e-9)
    assert_sim_matches_engine(tr, res)
    # a spike inside the ENTRY bar does not count: the move is judged from the next bar on
    rows[4] = (100.0, 102.5, 99.5, 100.5)
    rows[5] = (100.5, 101.0, 100.2, 100.8)
    rows[6] = (100.8, 101.0, 99.0, 99.5)
    sig, tr, res = run(inst, bars_from_ohlc(rows), fixed(long=[3], stop_long=98.0), breakeven_at_r=1.0)
    assert np.isnan(sig.stop[4]) and np.isnan(sig.stop[5])
    assert res.n_trades == 1 and res.trades.reason[0] == 3  # still open at the end of data
    assert_sim_matches_engine(tr, res)


def test_max_hold_bars_flattens_at_the_next_open(inst):
    b = bars_from_ohlc([FLAT] * 12)
    sig, tr, res = run(inst, b, fixed(long=[3], stop_long=98.0), max_hold_bars=3)
    t = res.trades
    # entered at bar 4: held through bars 4, 5, 6; the exit is the open of bar 7
    assert (t.entry_i[0], t.exit_i[0], t.reason[0]) == (4, 7, 0)
    assert sig.target[6] == 0.0
    assert res.position[4:7].tolist() == [500.0] * 3 and res.position[7] == 0.0
    assert_sim_matches_engine(tr, res)


def test_flat_hour_exit_and_no_entries_until_midnight(inst):
    # 5-minute bars from 00:00 UTC; flat at 00:30 UTC
    b = bars_from_ohlc([FLAT] * 16)
    sig, tr, res = run(
        inst, b, fixed(long=[2, 8], stop_long=98.0), flat_hour=0.5, flat_tz="UTC"
    )
    t = res.trades
    # the bar opening at 00:25 closes at 00:30 -> flatten decided there, executed at 00:30
    assert (t.entry_i[0], t.exit_i[0], t.reason[0]) == (3, 6, 0)
    assert res.n_trades == 1  # the signal at 00:40 is after the flat hour: never taken
    assert (res.position[6:] == 0).all()
    assert_sim_matches_engine(tr, res)


def test_flat_hour_follows_daylight_saving(inst):
    # flat at 16:00 New York: 20:00 UTC before the US DST change (EST), 20:00... after it, 20:00 UTC
    # would be 16:00 EDT only in summer; check both weeks produce the exit at the right UTC time
    for start_day, utc_exit_hour in ((6, 21), (10, 20)):  # Fri 03-06 EST, Tue 03-10 EDT
        start = 1583452800 + (start_day - 6) * 86400  # 2020-03-06 00:00 UTC + days
        n = 24 * 12
        rows = [FLAT] * n
        b = bars_from_ohlc(rows, start_sec=start)
        sig, tr, res = run(
            inst, b, fixed(long=[100], stop_long=98.0), flat_hour=16.0, flat_tz=NY
        )
        exit_ts = b.ts[res.trades.exit_i[0]]
        hour, _, _ = local_clock(np.array([exit_ts]), NY)
        assert hour[0] == 16.0
        assert (exit_ts // 10**9) % 86400 == utc_exit_hour * 3600 - 3600 * (start_day == 6)


def test_max_trades_per_day_uses_the_17_new_york_trading_day(inst):
    # hourly bars from Tue 2020-03-10 12:00 UTC. The trading day rolls at 21:00 UTC (17:00 EDT).
    # Signals at 14:00 (bar 2), 18:00 (bar 6) and 22:00 UTC (bar 10, next trading day).
    rows = [FLAT] * 16
    rows[4] = (100.0, 100.4, 97.0, 97.5)  # stops out the first trade
    rows[5] = FLAT
    b = bars_from_ohlc(rows, freq="1h", start_sec=1583798400 + 12 * 3600)
    setup = fixed(long=[2, 6, 10], stop_long=98.0)
    _, tr, res = run(inst, b, setup, max_trades_per_day=1)
    assert res.trades.entry_i.tolist() == [3, 11]
    assert_sim_matches_engine(tr, res)
    _, tr, res = run(inst, b, setup, max_trades_per_day=2)
    assert res.trades.entry_i.tolist() == [3, 7]  # the second stays open over the roll
    assert_sim_matches_engine(tr, res)
    _, _, res = run(inst, b, setup, max_trades_per_day=0)
    assert res.trades.entry_i.tolist() == [3, 7]


def test_cooldown_bars_after_an_exit(inst):
    rows = [FLAT] * 14
    rows[5] = (100.0, 100.2, 97.0, 97.5)  # first trade (entered bar 3) is stopped at bar 5
    b = bars_from_ohlc(rows)
    setup = fixed(long=[2, 6, 9], stop_long=98.0)
    _, tr, res = run(inst, b, setup, cooldown_bars=0)
    assert res.trades.entry_i.tolist() == [3, 7]  # bar 9 is ignored: already long
    assert_sim_matches_engine(tr, res)
    _, tr, res = run(inst, b, setup, cooldown_bars=3)
    # the bar-6 signal is only 1 bar after the exit (bar 5): blocked; bar 9 is 4 bars after
    assert res.trades.entry_i.tolist() == [3, 10]
    assert_sim_matches_engine(tr, res)


# ----------------------------------------------------------------------------- registry


def test_registry_has_the_reference_setups():
    expected = {
        "pdh_sweep_reversal", "pdh_breakout", "asia_london_breakout", "fvg_retest_htf",
        "bos_ob_retest", "orb_vol", "round_number_rejection",
    }  # fmt: skip
    assert expected <= set(E.SETUPS)
    for name in expected:
        assert E.SETUPS[name].doc  # each has a one-paragraph description


def test_register_and_params_merging():
    with temp_setup(fixed(), {"my_param": 3, "max_trades_per_day": 7}) as name:
        st = E.EventStrategy(name)
        p = st.params()
        assert p["my_param"] == 3 and p["max_trades_per_day"] == 7 and p["risk_frac"] == 0.005
        assert st.params({"my_param": 9})["my_param"] == 9
        # switching setup through overrides brings that setup's defaults
        q = st.params({"setup": "orb_vol"})
        assert q["setup"] == "orb_vol" and q["minutes"] == 30 and "my_param" not in q
    with pytest.raises(KeyError):
        E.EventStrategy("no_such_setup")


def test_setup_validation_errors(inst):
    b = bars_from_ohlc(MARKET_BARS)
    ctx = Context(inst, np.ones(len(b)), capital=CAP)

    def short_array(bars, c, p):
        return E.Setup(np.zeros(3, bool), np.zeros(3, bool))

    with temp_setup(short_array) as name, pytest.raises(ValueError):
        E.EventStrategy(name).signals(b, E.EventStrategy(name).params(), ctx)

    def no_entry(bars, c, p):
        n = len(bars)
        return E.Setup(np.zeros(n, bool), np.zeros(n, bool), entry_kind="limit")

    with temp_setup(no_entry) as name, pytest.raises(ValueError, match="entry_long"):
        E.EventStrategy(name).signals(b, E.EventStrategy(name).params(), ctx)


# ----------------------------------------------------------------------------- reference setups

CONFIGS = {
    "daytrade": dict(target_r=2.0, flat_hour=17.0, max_leverage=0.0),
    "managed": dict(breakeven_at_r=1.0, target_r=3.0, max_hold_bars=40, max_leverage=0.0),
    "patient": dict(entry_ttl=3, cooldown_bars=5, max_trades_per_day=2, target_r=1.5,
                    max_leverage=0.0),  # fmt: skip
}


@pytest.mark.parametrize("cfg", sorted(CONFIGS))
@pytest.mark.parametrize("name", sorted(E.SETUPS if False else [
    "pdh_sweep_reversal", "pdh_breakout", "asia_london_breakout", "fvg_retest_htf",
    "bos_ob_retest", "orb_vol", "round_number_rejection",
]))  # fmt: skip
def test_reference_setup_trades_match_the_strategys_intent(bars5, make_ctx, name, cfg):
    kw = CONFIGS[cfg]
    st = E.EventStrategy(name, **kw)
    ctx = make_ctx(bars5, CAP)
    p = st.params()
    sig, tr = st.simulate(bars5, p, ctx)
    res = run_backtest(bars5, sig, ctx.instrument, CostModel(), ExecConfig(capital=CAP), q2a=ctx.q2a)
    t = res.trades
    assert len(t) >= 3, "setup produced (almost) no trades on the synthetic series"

    # 1. the strategy's own simulation agrees with the engine on every entry, exit and position
    assert_sim_matches_engine(tr, res)

    # 2. every entry follows a setup signal in the right direction within `entry_ttl` bars
    su = E.SETUPS[name].fn(bars5, ctx, p)
    ttl = int(p["entry_ttl"])
    for e, s in zip(t.entry_i, t.side, strict=True):
        sig_arr = su.long if s > 0 else su.short
        assert sig_arr[max(0, e - ttl) : e].any(), (name, int(e))

    # 3. risk: a stop-out filled at the reference price loses exactly risk_frac of capital; a
    #    take-profit at the reference earns target_r times that
    risk = p["risk_frac"] * CAP
    checked = 0
    for k in range(len(t)):
        e = int(t.entry_i[k])
        side = int(t.side[k])
        d = e - 1  # decision bar of the (last re-issued) order
        while d > 0 and np.isnan(sig.target[d]):
            d -= 1
        ref = sig.entry_px[d] if sig.entry_kind[d] else (
            bars5.ask_c[d] if side > 0 else bars5.bid_c[d]
        )
        if not np.isclose(t.entry_px[k], ref, rtol=0, atol=1e-9):
            continue  # a gap gave a different fill
        if t.reason[k] == 1 and np.isclose(t.exit_px[k], sig.stop[d], rtol=0, atol=1e-9):
            if p["breakeven_at_r"] == 0:
                assert t.pnl[k] == pytest.approx(-risk, rel=1e-9), (name, e)
                checked += 1
        elif t.reason[k] == 2:
            assert t.pnl[k] == pytest.approx(p["target_r"] * risk, rel=1e-9), (name, e)
            checked += 1
    assert checked >= 1

    # 4. flat by flat_hour: no position in any bar opening from the flat hour to local midnight
    if p["flat_hour"] is not None:
        hour, _, _ = local_clock(bars5.ts, p["flat_tz"])
        late = hour >= p["flat_hour"]
        assert (res.position[late] == 0).all()

    # 5. at most max_trades_per_day entries per trading day
    cap = int(p["max_trades_per_day"])
    if cap > 0:
        days = trading_day(bars5.ts[t.entry_i])
        assert np.bincount(days - days.min()).max() <= cap

    # 6. max_hold_bars is respected
    if p["max_hold_bars"]:
        ends = t.reason != 3
        assert ((t.exit_i - t.entry_i)[ends] <= p["max_hold_bars"]).all()
