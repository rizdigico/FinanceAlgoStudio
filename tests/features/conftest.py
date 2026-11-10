import numpy as np
import pytest

from rizalgo.core.types import Instrument
from rizalgo.strategies.base import Context
from tests.features.synth import make_bars


@pytest.fixture(scope="session")
def bars5():
    """20,000 synthetic 5-minute bars (about 100 days, covering the 2020 US and UK DST changes)."""
    return make_bars(20_000, seed=1, freq="5m")


@pytest.fixture(scope="session")
def inst():
    return Instrument("XAUUSD", "metal", "x", "XAUUSD", tick_size=0.01)


@pytest.fixture
def make_ctx(inst):
    def _make(bars, capital=100_000.0, q2a=1.0):
        return Context(inst, np.full(len(bars), q2a), capital=capital)

    return _make


@pytest.fixture(scope="session")
def cuts():
    rng = np.random.default_rng(12345)
    return sorted({int(x) for x in rng.integers(1500, 19_900, 4)} | {7777})
