"""Causality guarantee: PREFIX INVARIANCE.

Every public feature, every reference setup and the EventStrategy's final Signals are computed on
a 20,000-bar synthetic series and on truncations of it at several random cut points. All outputs
on the common prefix must be identical (NaN-aware). A feature that peeks at the future, however
slightly, fails here.
"""

import numpy as np
import pytest

from rizalgo.core.types import FREQ_SECONDS, Instrument
from rizalgo.features import levels as L
from rizalgo.features import sessions as S
from rizalgo.features import structure as T
from rizalgo.features.rolling import atr
from rizalgo.strategies import events as E
from rizalgo.strategies.base import Context
from tests.features.synth import assert_prefix_invariant

NS = 10**9
INST = Instrument("XAUUSD", "metal", "x", "XAUUSD", tick_size=0.01)


def a14(b):
    return atr(b.mid_h, b.mid_l, b.mid_c, 14)


def _all_but_last(b):
    return b.mid_h, b.mid_l, b.mid_c


FEATURES = {
    # --- sessions
    "local_clock_ny": lambda b: S.local_clock(b.ts, "America/New_York"),
    "local_clock_london": lambda b: S.local_clock(b.ts, "Europe/London"),
    "trading_ids": lambda b: (S.trading_day(b.ts), S.trading_week(b.ts), S.trading_month(b.ts)),
    "in_window": lambda b: [
        S.in_window(b.ts, "Europe/London", 8, 16.5),
        S.KZ_ASIA.mask(b.ts),
        S.US_CASH.mask(b.ts),
        S.LBMA_PM_FIX.bar(b.ts, FREQ_SECONDS[b.freq] * NS),
    ],
    "session_stats_asia": lambda b: S.ASIA.stats(b),
    "session_stats_london": lambda b: S.LONDON.stats(b),
    "session_stats_kz_asia_crossing": lambda b: S.KZ_ASIA.stats(b),
    "session_stats_us_cash": lambda b: S.US_CASH.stats(b),
    # --- levels
    "prev_day": L.prev_day_levels,
    "prev_week": L.prev_week_levels,
    "prev_month": L.prev_month_levels,
    "opening_range": lambda b: L.opening_range(b, "America/New_York", 9.5, 30),
    "opening_range_london": lambda b: L.opening_range(b, "Europe/London", 8.0, 60),
    "round_numbers": lambda b: [L.round_number_distances(b.mid_c, s) for s in (5.0, 10.0, 100.0)],
    "prior_high_low": lambda b: [L.prior_high(b.mid_h, 50), L.prior_low(b.mid_l, 50)],
    "pivots": L.pivots_from_prev_day,
    "level_interactions": lambda b: [
        L.level_interactions(b.mid_h, b.mid_l, b.mid_c, L.prior_high(b.mid_h, 50)),
        L.level_interactions(
            b.mid_h, b.mid_l, b.mid_c, L.prev_day_levels(b).prev_low, S.trading_day(b.ts)
        ),
    ],
    # --- structure
    "atr_true_range": lambda b: [a14(b), T.true_range(b.mid_h, b.mid_l, b.mid_c)],
    "swings": lambda b: T.swings(b.mid_h, b.mid_l, 3, 4),
    "market_structure": lambda b: T.market_structure(b.mid_h, b.mid_l, b.mid_c, 3, 3),
    "displacement": lambda b: T.displacement(b.mid_o, b.mid_h, b.mid_l, b.mid_c, a14(b), 1.2),
    "fair_value_gaps": lambda b: T.fair_value_gaps(
        b.mid_h, b.mid_l, b.mid_c, 0.0, 300, a14(b), 0.2, 12
    ),
    "order_blocks": lambda b: T.order_blocks(
        b.mid_o, b.mid_h, b.mid_l, b.mid_c, a14(b), 3, 3, 1.2, 0.3
    ),
    "liquidity_sweeps": lambda b: T.liquidity_sweeps(
        b.mid_h,
        b.mid_l,
        b.mid_c,
        L.prev_day_levels(b).prev_high,
        L.prev_day_levels(b).prev_low,
        a14(b),
    ),
    "equal_levels": lambda b: T.equal_levels(
        T.swings(b.mid_h, b.mid_l, 3, 3), b.mid_h, b.mid_l, b.mid_c, 0.0, a14(b), 0.15
    ),
    "vol_rank": lambda b: T.vol_rank(a14(b), 300),
    "range_compression": lambda b: T.range_compression(b.mid_h, b.mid_l, 12, 60),
    "trend_regime": lambda b: T.trend_regime(b.mid_c, a14(b), 30, 8, 0.2),
}


@pytest.mark.parametrize("name", sorted(FEATURES))
def test_feature_prefix_invariance(bars5, cuts, name):
    assert_prefix_invariant(FEATURES[name], bars5, cuts, name)


def _htf_cuts(b):
    """Cuts in the middle of an hour, one bar before and exactly at an hour boundary, and around
    the daily bucket edge (22:00 UTC; the synthetic series has a 22-23 UTC break)."""
    sec = b.ts // NS
    minute = (sec // 60) % 60
    hour = (sec // 3600) % 24
    out = []
    for cond in (
        (minute == 20),
        (minute == 55),
        (minute == 0),
        (hour == 21) & (minute == 55),
        (hour == 23) & (minute == 0),
    ):
        idx = np.flatnonzero(cond)
        out += [int(idx[len(idx) // 3]), int(idx[2 * len(idx) // 3])]
    return sorted({k + 1 for k in out})


MTF = {
    "htf_align_fixed_values": lambda b: T.htf_align(
        b.ts, 300 * NS, b.ts[::12], 3600 * NS, np.arange(len(b.ts[::12]), dtype=float)
    ),
    "on_timeframe_1h_fvg": lambda b: T.on_timeframe(
        b, "1h", lambda h: T.fair_value_gaps(h.mid_h, h.mid_l, h.mid_c, 0.0, 100)
    ),
    "on_timeframe_1h_structure": lambda b: T.on_timeframe(
        b, "1h", lambda h: T.market_structure(h.mid_h, h.mid_l, h.mid_c, 2, 2)
    ),
    "on_timeframe_4h_swings_regime": lambda b: T.on_timeframe(
        b,
        "4h",
        lambda h: (
            T.swings(h.mid_h, h.mid_l, 2, 2),
            T.trend_regime(h.mid_c, atr(h.mid_h, h.mid_l, h.mid_c, 14), 10, 3, 0.1),
        ),
    ),
    "on_timeframe_1d_levels": lambda b: T.on_timeframe(b, "1d", L.prev_day_levels),
    "htf_bias": lambda b: E.htf_bias(b, "1h", 20, 5, 0.1),
    "on_timeframe_bool": lambda b: T.on_timeframe(b, "1h", lambda h: h.mid_c > h.mid_o),
}


@pytest.mark.parametrize("name", sorted(MTF))
def test_multi_timeframe_prefix_invariance(bars5, cuts, name):
    assert_prefix_invariant(MTF[name], bars5, sorted(set(cuts) | set(_htf_cuts(bars5))), name)


def _ctx(b):
    return Context(INST, np.ones(len(b)), capital=100_000.0)


SETUP_PARAMS = {  # looser thresholds so every setup fires often enough to be a real test
    "fvg_retest_htf": {"bias_thr": 0.05, "min_gap_atr": 0.2},
    "bos_ob_retest": {"disp_k": 1.0},
}


@pytest.mark.parametrize("name", sorted(E.SETUPS))
def test_setup_arrays_prefix_invariance(bars5, cuts, name):
    st = E.EventStrategy(name, **SETUP_PARAMS.get(name, {}))
    p = st.params()

    def fn(b):
        su = E.SETUPS[name].fn(b, _ctx(b), p)
        return [su.long, su.short, su.stop_long, su.stop_short, su.entry_long, su.entry_short]

    assert_prefix_invariant(fn, bars5, cuts, name)
    su = E.SETUPS[name].fn(bars5, _ctx(bars5), p)
    assert su.long.sum() + su.short.sum() > 5, "the setup never fired: the test would be vacuous"


STRATEGY_CONFIGS = {
    "plain": dict(max_hold_bars=60),
    "daytrade": dict(target_r=2.0, flat_hour=17.0, flat_tz="America/New_York"),
    "managed": dict(
        breakeven_at_r=1.0, target_r=3.0, max_hold_bars=40, entry_ttl=3, cooldown_bars=4
    ),
}


@pytest.mark.parametrize("cfg", sorted(STRATEGY_CONFIGS))
@pytest.mark.parametrize("name", sorted(E.SETUPS))
def test_event_strategy_signals_prefix_invariance(bars5, cuts, name, cfg):
    st = E.EventStrategy(name, **SETUP_PARAMS.get(name, {}), **STRATEGY_CONFIGS[cfg])
    p = st.params()

    def fn(b):
        sig = st.signals(b, p, _ctx(b)).filled()
        return [sig.target, sig.stop, sig.take, sig.entry_kind, sig.entry_px]

    assert_prefix_invariant(fn, bars5, cuts, f"{name}/{cfg}")
    sig = st.signals(bars5, p, _ctx(bars5))
    assert np.count_nonzero(~np.isnan(sig.target)) > 5


# ----------------------------------------------------------------------------- the checker bites


def test_the_prefix_checker_catches_look_ahead(bars5, cuts):
    with pytest.raises(AssertionError):  # next bar's close leaks backwards
        assert_prefix_invariant(lambda b: np.append(b.mid_c[1:], np.nan), bars5, cuts)

    def unconfirmed_swing(b):  # a swing flagged on its own bar, before `right` bars exist
        h = b.mid_h
        out = np.zeros(len(h), bool)
        out[1:-1] = (h[1:-1] > h[:-2]) & (h[1:-1] > h[2:])
        return out

    with pytest.raises(AssertionError):
        assert_prefix_invariant(unconfirmed_swing, bars5, cuts)

    def whole_sample_normalisation(b):  # uses statistics of the full series
        return (b.mid_c - b.mid_c.mean()) / b.mid_c.std()

    with pytest.raises(AssertionError):
        assert_prefix_invariant(whole_sample_normalisation, bars5, cuts)


# ----------------------------------------------------------------------------- tiny inputs


@pytest.mark.parametrize("n", [1, 2, 3, 5, 40])
def test_tiny_inputs_do_not_crash_and_keep_lengths(bars5, n):
    b = bars5.slice(0, n)
    for name, fn in {**FEATURES, **MTF}.items():
        from tests.features.synth import flatten_arrays

        for path, arr in flatten_arrays(fn(b)):
            assert arr.shape[0] == n, (name, path)
    for name in E.SETUPS:
        st = E.EventStrategy(name, flat_hour=17.0, target_r=2.0)
        sig = st.signals(b, st.params(), _ctx(b))
        assert len(sig.target) == n


def test_empty_bars_give_empty_signals(bars5):
    b = bars5.slice(0, 0)
    for name in E.SETUPS:
        sig = E.EventStrategy(name).signals(b, E.EventStrategy(name).params(), _ctx(b))
        assert len(sig.target) == 0
