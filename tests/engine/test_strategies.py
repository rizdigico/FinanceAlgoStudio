import numpy as np
import pytest

from rizalgo.engine.backtest import run_backtest
from rizalgo.strategies import library
from rizalgo.strategies.base import Context


@pytest.mark.parametrize("name", sorted(library.REGISTRY))
def test_library_strategy_is_causal_and_sized(name, world_md):
    md = world_md
    st = library.get(name)
    p = st.params()
    full = st.signals(md.bars, p, Context(md.inst, md.q2a)).filled()
    k = len(md.bars) - 4321
    mk = md.truncated(k)
    part = st.signals(mk.bars, p, Context(mk.inst, mk.q2a)).filled()
    for f in ("target", "stop", "take", "entry_kind", "entry_px"):
        assert np.array_equal(getattr(full, f)[:k], getattr(part, f), equal_nan=True), f
    res = run_backtest(md.bars, st.signals(md.bars, p, Context(md.inst, md.q2a)), md.inst, md.costs)
    assert res.n_trades > 20 or name == "benchmark_long"  # the benchmark is one long trade
    # vol targeting keeps a single strategy's risk in a sane range around the 10% target
    ann_vol = res.daily.ret.std() * np.sqrt(365)
    assert 0.005 < ann_vol < 0.30
