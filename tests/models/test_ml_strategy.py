import numpy as np

from rizalgo.core.types import BarData, CostModel, Instrument
from rizalgo.engine.backtest import run_backtest
from rizalgo.models.ml_strategy import WalkForwardML
from rizalgo.strategies.base import Context


def hourly_world(n=14_000, seed=3, ar=0.0):
    rng = np.random.default_rng(seed)
    e = rng.normal(0, 1.5e-3, n)
    r = np.empty(n)
    r[0] = e[0]
    for i in range(1, n):
        r[i] = ar * r[i - 1] + e[i]
    c = 100 * np.exp(np.cumsum(r))
    o = np.roll(c, 1)
    o[0] = c[0]
    ts = (1420070400 * 10**9 + np.arange(n) * 3600 * 10**9).astype(np.int64)
    bars = BarData.from_mid(
        "ML", "1h", ts, o, np.maximum(o, c) * 1.0004, np.minimum(o, c) * 0.9996, c, spread=0.01
    )
    return bars, Instrument("ML", "fx", "x", "ML", tick_size=0.01)


PARAMS = {
    "horizon": 6,
    "retrain_days": 60,
    "min_train": 300,
    "max_train": 5000,
    "threshold": 0.02,
    "ann_vol": 0.10,
    "seed": 7,
}


def test_walk_forward_ml_is_causal_and_deterministic():
    bars, inst = hourly_world()
    st = WalkForwardML()
    ctx = Context(inst, np.ones(len(bars)))
    a = st.signals(bars, PARAMS, ctx).filled()
    b = st.signals(bars, PARAMS, ctx).filled()
    assert np.array_equal(a.target, b.target, equal_nan=True)
    k = len(bars) - 1777
    part = st.signals(bars.slice(0, k), PARAMS, Context(inst, np.ones(k))).filled()
    assert np.array_equal(a.target[:k], part.target, equal_nan=True)
    assert np.isfinite(a.target).sum() > 50  # it trades


def test_walk_forward_ml_finds_a_planted_pattern_and_not_noise():
    st = WalkForwardML()
    out = {}
    for name, ar in (("noise", 0.0), ("momentum", 0.25)):
        bars, inst = hourly_world(ar=ar)
        res = run_backtest(
            bars, st.signals(bars, PARAMS, Context(inst, np.ones(len(bars)))), inst, CostModel()
        )
        d = res.daily.ret
        out[name] = d.mean() / d.std() * np.sqrt(365)
    assert out["momentum"] > 0.8  # serial dependence is learned, net of costs
    assert out["momentum"] > out["noise"] + 1.5
