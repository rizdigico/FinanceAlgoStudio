import numpy as np
import pytest

from rizalgo.core.types import BarData, CostModel, Instrument
from rizalgo.validation.evaluate import MarketData

NAN = np.nan


@pytest.fixture
def inst():
    return Instrument("TEST", "fx", "x", "TEST", tick_size=0.01)


@pytest.fixture
def bars6():
    """Six 1-minute bars: mid open 100..105, high +1, low -1, close +0.5, spread 0.2."""
    ts = (np.arange(6) * 60 * 10**9).astype(np.int64)
    o = np.array([100, 101, 102, 103, 104, 105.0])
    return BarData.from_mid("TEST", "1m", ts, o, o + 1, o - 1, o + 0.5, spread=0.2)


def make_world(n=120_000, seed=5, drift=0.0, freq="15m", symbol="SYN"):
    """A random-walk market with slowly varying volatility, as 15-minute bid/ask bars."""
    rng = np.random.default_rng(seed)
    vol = 4e-4 * np.exp(0.5 * np.sin(np.arange(n) / 3000))
    r = rng.normal(drift, 1, n) * vol
    c = 1.1 * np.exp(np.cumsum(r))
    o = np.roll(c, 1)
    o[0] = c[0]
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 1.5e-4, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 1.5e-4, n)))
    ts = (1420070400 * 10**9 + np.arange(n) * 900 * 10**9).astype(np.int64)
    bars = BarData.from_mid(symbol, freq, ts, o, h, l, c, spread=0.00008)
    inst = Instrument(symbol, "fx", "x", symbol, tick_size=0.00001)
    costs = CostModel(commission_bps=0.35, slippage_ticks=2, swap_long_bps_day=0.5,
                      swap_short_bps_day=0.5)
    return MarketData(bars, inst, costs, np.ones(n))


@pytest.fixture(scope="session")
def world_md():
    return make_world()
