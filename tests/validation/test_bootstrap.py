"""Tests for rizalgo.validation.bootstrap.

No published numerical tables are used here: every expectation is hand-derived from the
definition of the stationary bootstrap (Politis & Romano 1994) or checked against
``arch.bootstrap.optimal_block_length`` (Patton, Politis & White 2009 implementation).
"""

from __future__ import annotations

import time

import numpy as np
import pytest

from rizalgo.validation import bootstrap as B


def _ar1(n: int, phi: float, seed: int, scale: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    e = rng.normal(size=n)
    x = np.empty(n)
    x[0] = e[0]
    for t in range(1, n):
        x[t] = phi * x[t - 1] + e[t]
    return scale * x


def _mean_block_length(idx: np.ndarray, n: int) -> float:
    """Average run length of consecutive (wrap-around) indices."""
    breaks = np.count_nonzero(idx[1:] != (idx[:-1] + 1) % n)
    return idx.size / (breaks + 1)


# --------------------------------------------------------------------------------------
# index generation
# --------------------------------------------------------------------------------------


class TestIndices:
    @pytest.mark.parametrize("mean_block", [2, 10, 25])
    def test_mean_block_length_matches_request(self, mean_block):
        n = 5000
        idx = B.stationary_bootstrap_indices(
            n, 400_000, mean_block, np.random.default_rng(mean_block)
        )
        assert idx.shape == (400_000,)
        assert idx.min() >= 0
        assert idx.max() < n
        # geometric block lengths with mean `mean_block` (a restart that happens to land
        # on the next index is invisible: bias of order 1/n)
        assert _mean_block_length(idx, n) == pytest.approx(mean_block, rel=0.03)

    def test_block_lengths_are_geometric(self):
        n, mean_block = 100_000, 8
        idx = B.stationary_bootstrap_indices(n, 300_000, mean_block, np.random.default_rng(0))
        breaks = np.nonzero(idx[1:] != (idx[:-1] + 1) % n)[0]
        lengths = np.diff(breaks)
        p = 1 / mean_block
        assert lengths.mean() == pytest.approx(1 / p, rel=0.03)
        assert lengths.var() == pytest.approx((1 - p) / p**2, rel=0.08)
        assert np.mean(lengths == 1) == pytest.approx(p, rel=0.05)

    def test_mean_block_one_is_iid(self):
        n = 1000
        idx = B.stationary_bootstrap_indices(n, 200_000, 1, np.random.default_rng(1))
        assert _mean_block_length(idx, n) == pytest.approx(1.0, abs=0.01)
        counts = np.bincount(idx, minlength=n)
        assert counts.std() == pytest.approx(np.sqrt(200_000 / n), rel=0.15)

    def test_blocks_wrap_around_the_end(self):
        n = 50
        idx = B.stationary_bootstrap_indices(n, 20_000, 30, np.random.default_rng(2))
        wraps = (idx[:-1] == n - 1) & (idx[1:] == 0)
        assert wraps.sum() > 100

    def test_start_positions_are_uniform(self):
        n = 20
        idx = B.stationary_bootstrap_indices(n, 400_000, 5, np.random.default_rng(3))
        freq = np.bincount(idx, minlength=n) / idx.size
        np.testing.assert_allclose(freq, 1 / n, atol=0.004)

    def test_size_can_exceed_sample(self):
        idx = B.stationary_bootstrap_indices(10, 500, 4, np.random.default_rng(4))
        assert idx.shape == (500,)
        assert set(idx.tolist()) <= set(range(10))

    def test_validation(self):
        rng = np.random.default_rng(0)
        with pytest.raises(ValueError):
            B.stationary_bootstrap_indices(0, 10, 5, rng)
        with pytest.raises(ValueError):
            B.stationary_bootstrap_indices(10, 0, 5, rng)
        with pytest.raises(ValueError):
            B.stationary_bootstrap_indices(10, 10, 0.5, rng)


# --------------------------------------------------------------------------------------
# resampling
# --------------------------------------------------------------------------------------


class TestStationaryBootstrap:
    def test_shapes_and_determinism(self):
        x = np.random.default_rng(0).normal(size=300)
        a = B.stationary_bootstrap(x, 50, seed=7)
        assert a.shape == (50, 300)
        np.testing.assert_array_equal(a, B.stationary_bootstrap(x, 50, seed=7))
        assert not np.array_equal(a, B.stationary_bootstrap(x, 50, seed=8))
        assert B.stationary_bootstrap(x, 5, size=40).shape == (5, 40)
        assert np.isin(a, x).all()

    def test_preserves_sample_mean_in_expectation(self):
        x = _ar1(500, 0.3, seed=1) * 0.01 + 0.002
        paths = B.stationary_bootstrap(x, 10_000, mean_block=10, seed=0)
        path_means = paths.mean(axis=1)
        se = path_means.std(ddof=1) / np.sqrt(path_means.size)
        assert abs(path_means.mean() - x.mean()) < 4 * se
        # and the marginal distribution is preserved too
        assert paths.std() == pytest.approx(x.std(), rel=0.01)

    def test_two_dimensional_input_resamples_rows_jointly(self):
        rng = np.random.default_rng(2)
        a = rng.normal(size=200)
        x = np.column_stack([a, 2 * a + 1, np.arange(200)])
        paths = B.stationary_bootstrap(x, 30, size=120, mean_block=6, seed=3)
        assert paths.shape == (30, 120, 3)
        np.testing.assert_allclose(paths[..., 1], 2 * paths[..., 0] + 1)
        rows = paths[..., 2].astype(int)
        np.testing.assert_array_equal(paths[..., 0], a[rows])

    def test_blocks_preserve_autocorrelation_iid_destroys_it(self):
        x = _ar1(3000, 0.6, seed=4)

        def lag1(p):
            return np.mean([np.corrcoef(r[1:], r[:-1])[0, 1] for r in p])

        blocked = B.stationary_bootstrap(x, 200, mean_block=40, seed=5)
        iid = B.stationary_bootstrap(x, 200, mean_block=1, seed=5)
        assert lag1(blocked) == pytest.approx(0.6, abs=0.06)
        assert abs(lag1(iid)) < 0.02

    def test_rejects_higher_dimensions(self):
        with pytest.raises(ValueError):
            B.stationary_bootstrap(np.zeros((4, 3, 2)), 2)

    def test_ten_thousand_paths_of_500_days_is_fast(self):
        x = np.random.default_rng(6).normal(size=500)
        B.stationary_bootstrap(x, 10, seed=0)  # compile / warm up
        start = time.perf_counter()
        paths = B.stationary_bootstrap(x, 10_000, mean_block=10, seed=1)
        elapsed = time.perf_counter() - start
        assert paths.shape == (10_000, 500)
        assert elapsed < 3.0  # typically ~0.1 s


# --------------------------------------------------------------------------------------
# block length
# --------------------------------------------------------------------------------------


class TestOptimalBlockLength:
    def test_longer_blocks_for_more_persistent_series(self):
        white = B.optimal_block_length(np.random.default_rng(0).normal(size=2000))
        mild = B.optimal_block_length(_ar1(2000, 0.3, seed=1))
        strong = B.optimal_block_length(_ar1(2000, 0.9, seed=2))
        assert 1.0 <= white < mild < strong
        assert white < 3
        assert strong > 20

    @pytest.mark.parametrize(("phi", "n"), [(0.3, 1000), (0.6, 2000), (0.9, 3000), (-0.4, 800)])
    def test_fallback_matches_arch(self, phi, n):
        arch_bootstrap = pytest.importorskip("arch.bootstrap")
        x = _ar1(n, phi, seed=int(abs(phi) * 10))
        reference = float(arch_bootstrap.optimal_block_length(x)["stationary"].iloc[0])
        assert B._politis_white(x) == pytest.approx(reference, rel=1e-9)
        assert B.optimal_block_length(x) == pytest.approx(max(reference, 1.0), rel=1e-12)

    def test_degenerate_and_2d_inputs(self):
        assert B.optimal_block_length(np.ones(100)) == 1.0
        assert B.optimal_block_length(np.array([0.1, 0.2])) == 1.0
        assert B._politis_white(np.ones(100)) == 1.0
        x = np.column_stack([_ar1(1500, 0.2, 3), _ar1(1500, 0.8, 4)])
        both = B.optimal_block_length(x)
        single = [B.optimal_block_length(x[:, j]) for j in range(2)]
        assert both == pytest.approx(np.mean(single))


# --------------------------------------------------------------------------------------
# confidence intervals
# --------------------------------------------------------------------------------------


class TestBootstrapCI:
    def test_interval_brackets_the_estimate(self):
        x = np.random.default_rng(0).normal(0.1, 1.0, size=800)
        lo, hi = B.bootstrap_ci(x, np.mean, n_paths=1000, mean_block=5, alpha=0.10, seed=1)
        assert lo < x.mean() < hi
        # 90% interval for the mean of IID data: about +/- 1.645 * s / sqrt(n)
        assert (hi - lo) / 2 == pytest.approx(1.645 * x.std() / np.sqrt(x.size), rel=0.15)

    def test_coverage_of_iid_mean(self):
        rng = np.random.default_rng(1)
        hits = 0
        for i in range(120):
            x = rng.normal(0.0, 1.0, size=200)
            lo, hi = B.bootstrap_ci(x, np.mean, n_paths=300, mean_block=3, alpha=0.10, seed=i)
            hits += lo <= 0.0 <= hi
        assert 0.80 <= hits / 120 <= 0.97

    def test_blocks_widen_interval_for_autocorrelated_data(self):
        x = _ar1(2000, 0.6, seed=2)
        lo_b, hi_b = B.bootstrap_ci(x, np.mean, n_paths=1000, mean_block=40, seed=3)
        lo_i, hi_i = B.bootstrap_ci(x, np.mean, n_paths=1000, mean_block=1, seed=3)
        assert (hi_b - lo_b) > 1.5 * (hi_i - lo_i)

    def test_narrower_alpha_gives_wider_interval(self):
        x = np.random.default_rng(4).normal(size=400)
        lo90, hi90 = B.bootstrap_ci(x, np.median, alpha=0.10, n_paths=800)
        lo50, hi50 = B.bootstrap_ci(x, np.median, alpha=0.50, n_paths=800)
        assert lo90 < lo50 < hi50 < hi90


# --------------------------------------------------------------------------------------
# drawdowns
# --------------------------------------------------------------------------------------


class TestDrawdown:
    def test_max_drawdown_hand_examples(self):
        assert B.max_drawdown([0.1, -0.1, 0.05, -0.25, 0.5]) == pytest.approx(0.35)
        assert B.max_drawdown([0.1, 0.2, 0.3]) == 0.0
        assert B.max_drawdown([-0.1, -0.3]) == pytest.approx(0.3)  # peak is the 0 start
        assert B.max_drawdown([]) == 0.0
        r = np.array([0.02, -0.01, -0.03, 0.05, -0.02])
        assert B.max_drawdown(np.cumsum(r)) == pytest.approx(0.04)

    def test_envelope_keys_and_ordering(self):
        r = np.random.default_rng(0).normal(0.0005, 0.01, size=1000)
        env = B.drawdown_envelope(r, 250, n_paths=2000, seed=1)
        assert list(env) == [0.5, 0.95, 0.99]
        assert 0.0 < env[0.5] < env[0.95] < env[0.99]
        assert env == B.drawdown_envelope(r, 250, n_paths=2000, seed=1)
        custom = B.drawdown_envelope(r, 100, quantiles=(0.9,), n_paths=500)
        assert list(custom) == [0.9]

    def test_envelope_matches_direct_simulation_for_iid_normal(self):
        # Hand-derived check: for IID data the envelope must agree with simulating the
        # same normal distribution directly.
        rng = np.random.default_rng(1)
        r = rng.normal(0.0, 0.01, size=20_000)
        env = B.drawdown_envelope(r, 250, n_paths=5000, mean_block=1, seed=2)
        sim = rng.normal(0.0, 0.01, size=(5000, 250)).cumsum(axis=1)
        dd = (np.maximum.accumulate(np.maximum(sim, 0.0), axis=1) - sim).max(axis=1)
        for q in (0.5, 0.95, 0.99):
            assert env[q] == pytest.approx(np.quantile(dd, q), rel=0.08)

    def test_longer_horizon_means_deeper_drawdowns(self):
        r = np.random.default_rng(2).normal(0.0, 0.01, size=2000)
        short = B.drawdown_envelope(r, 60, n_paths=2000)
        long = B.drawdown_envelope(r, 500, n_paths=2000)
        assert all(long[q] > short[q] for q in short)

    def test_autocorrelated_series_has_wider_drawdowns_than_iid_resampling(self):
        # Positive autocorrelation makes losses cluster; block resampling keeps that,
        # IID resampling (mean_block = 1) destroys it and understates drawdown risk.
        x = _ar1(4000, 0.5, seed=3, scale=0.01)
        blocked = B.drawdown_envelope(x, 250, n_paths=4000, mean_block=20, seed=4)
        iid = B.drawdown_envelope(x, 250, n_paths=4000, mean_block=1, seed=4)
        for q in (0.5, 0.95, 0.99):
            assert blocked[q] > 1.25 * iid[q]
        # long-run volatility ratio of an AR(1) with phi = 0.5 is sqrt(3) ~ 1.73
        assert blocked[0.95] / iid[0.95] == pytest.approx(np.sqrt(3), rel=0.2)

    def test_envelope_validation(self):
        with pytest.raises(ValueError):
            B.drawdown_envelope(np.array([]), 10)
