"""Speed: every feature on 2,000,000 synthetic 1-minute bars after JIT warm-up.

The bounds are deliberately generous (CI machines vary); measured times are about 10-50x lower.
"""

import time

import numpy as np
import pytest

from rizalgo.core.types import Instrument
from rizalgo.features import levels as L
from rizalgo.features import sessions as S
from rizalgo.features import structure as T
from rizalgo.features.rolling import atr
from rizalgo.strategies import events as E
from rizalgo.strategies.base import Context
from tests.features.synth import make_bars

N = 2_000_000
PER_FEATURE_SECONDS = 10.0
PER_STRATEGY_SECONDS = 20.0


def _features(b):
    h, l, c, o = b.mid_h, b.mid_l, b.mid_c, b.mid_o
    a = atr(h, l, c, 14)
    sw = T.swings(h, l, 5, 5)
    prior_h = L.prior_high(h, 60)
    return {
        "local_clock": lambda: S.local_clock(b.ts, "America/New_York"),
        "trading_day/week/month": lambda: (
            S.trading_day(b.ts),
            S.trading_week(b.ts),
            S.trading_month(b.ts),
        ),
        "in_window": lambda: S.in_window(b.ts, "Europe/London", 8, 16.5),
        "session_stats": lambda: S.ASIA.stats(b),
        "prev_day/week/month": lambda: (
            L.prev_day_levels(b),
            L.prev_week_levels(b),
            L.prev_month_levels(b),
        ),
        "opening_range": lambda: L.opening_range(b, "America/New_York", 9.5, 30),
        "round_numbers": lambda: L.round_number_distances(c, 10.0),
        "pivots": lambda: L.pivots_from_prev_day(b),
        "level_interactions": lambda: L.level_interactions(h, l, c, prior_h),
        "swings": lambda: T.swings(h, l, 5, 5),
        "market_structure": lambda: T.market_structure(h, l, c, 5, 5),
        "displacement": lambda: T.displacement(o, h, l, c, a),
        "fair_value_gaps": lambda: T.fair_value_gaps(h, l, c, 0.0, 500, a, 0.2),
        "order_blocks": lambda: T.order_blocks(o, h, l, c, a, 5, 5),
        "liquidity_sweeps": lambda: T.liquidity_sweeps(h, l, c, prior_h, L.prior_low(l, 60), a),
        "equal_levels": lambda: T.equal_levels(sw, h, l, c, 0.0, a, 0.1),
        "vol_rank(500)": lambda: T.vol_rank(a, 500),
        "range_compression": lambda: T.range_compression(h, l, 30, 120),
        "trend_regime": lambda: T.trend_regime(c, a),
        "on_timeframe 1h fvg": lambda: T.on_timeframe(
            b, "1h", lambda x: T.fair_value_gaps(x.mid_h, x.mid_l, x.mid_c, 0.0, 200)
        ),
        "on_timeframe 1d structure": lambda: T.on_timeframe(
            b, "1d", lambda x: T.market_structure(x.mid_h, x.mid_l, x.mid_c, 2, 2)
        ),
    }


@pytest.fixture(scope="module")
def big():
    return make_bars(N, seed=3, freq="1m")


def test_features_are_fast_on_two_million_bars(big, capsys):
    warm = make_bars(4000, seed=4, freq="1m")
    for fn in _features(warm).values():  # JIT warm-up on the same dtypes
        fn()
    times = {}
    for name, fn in _features(big).items():
        t0 = time.perf_counter()
        fn()
        times[name] = time.perf_counter() - t0
    with capsys.disabled():
        print("\n2M-bar timings (s): " + ", ".join(f"{k} {v:.2f}" for k, v in times.items()))
        print(f"total {sum(times.values()):.2f}s")
    slow = {k: v for k, v in times.items() if v > PER_FEATURE_SECONDS}
    assert not slow, slow
    assert sum(times.values()) < 60.0


@pytest.mark.parametrize("name", sorted(E.SETUPS))
def test_event_strategy_is_fast_on_two_million_bars(big, name, capsys):
    inst = Instrument("XAUUSD", "metal", "x", "XAUUSD", tick_size=0.01)
    st = E.EventStrategy(name, target_r=2.0, flat_hour=17.0)
    p = st.params()
    warm = make_bars(4000, seed=4, freq="1m")
    st.signals(warm, p, Context(inst, np.ones(len(warm)), capital=1e5))
    ctx = Context(inst, np.ones(len(big)), capital=1e5)
    t0 = time.perf_counter()
    sig = st.signals(big, p, ctx)
    dt = time.perf_counter() - t0
    with capsys.disabled():
        print(
            f"\nEventStrategy[{name}] on 2M bars: {dt:.2f}s, {np.count_nonzero(~np.isnan(sig.target))} decisions"
        )
    assert dt < PER_STRATEGY_SECONDS
