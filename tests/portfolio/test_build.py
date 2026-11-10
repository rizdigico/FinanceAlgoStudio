import numpy as np
import pytest

from rizalgo.core.types import Daily
from rizalgo.portfolio.build import (
    Component,
    build,
    clusters,
    correlation,
    loss_stress_factor,
    marginal,
)


def comp(name, ret, sr=1.0):
    d = np.arange(len(ret), dtype=np.int64)
    return Component(name, Daily(d, ret, np.minimum(ret, 0), np.maximum(ret, 0)), sr)


def test_equal_risk_and_vol_target():
    rng = np.random.default_rng(0)
    comps = [comp(f"c{i}", rng.normal(0.0003, s, 3000)) for i, s in enumerate((0.002, 0.01, 0.05))]
    p = build(comps, target_ann_vol=0.10, tilt_by_sharpe=False, max_cluster_share=1.0)
    assert p.risk_weights == pytest.approx([1 / 3] * 3)
    assert p.stats["ann_vol"] == pytest.approx(0.10, rel=1e-6)
    # each component contributes the same volatility after scaling
    contrib = [np.std(c.daily.ret * m) for c, m in zip(comps, p.multipliers, strict=True)]
    assert max(contrib) / min(contrib) == pytest.approx(1.0, rel=0.02)


def test_clones_form_one_cluster_and_are_capped():
    rng = np.random.default_rng(1)
    a = rng.normal(0, 0.01, 2000)
    comps = [comp(f"clone{i}", a + rng.normal(0, 0.001, 2000)) for i in range(4)]
    comps += [comp("other1", rng.normal(0, 0.01, 2000)), comp("other2", rng.normal(0, 0.01, 2000))]
    p = build(comps, tilt_by_sharpe=False, max_cluster_share=0.40)
    assert len(set(p.clusters[:4])) == 1 and len(set(p.clusters)) == 3
    assert p.risk_weights[:4].sum() == pytest.approx(0.40, abs=1e-6)


def test_stress_factor_and_marginal():
    rng = np.random.default_rng(2)
    comps = [comp(f"c{i}", rng.normal(0.0004, 0.01, 2500), 1.0) for i in range(4)]
    _, R = __import__("rizalgo.portfolio.build", fromlist=["align"]).align(comps)
    C = correlation(R)
    assert len(set(clusters(C))) == 4
    f = loss_stress_factor(np.full(4, 0.25), C)
    assert f == pytest.approx(np.sqrt((0.25 + 0.75 * 0.5) / 0.25), rel=0.1)
    m = marginal(comps[:3], comps[3])
    assert m["improves"] and abs(m["corr_to_book"]) < 0.1
    clone = comp("clone", comps[0].daily.ret, 1.0)
    assert marginal(comps[:3], clone)["planning_sharpe_after"] < m["planning_sharpe_after"]
