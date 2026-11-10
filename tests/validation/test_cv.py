"""Tests for rizalgo.validation.cv (purged k-fold, CPCV, walk-forward).

The CPCV counts (15 splits and 5 paths for 6 groups / 2 test groups) are the worked
example of Lopez de Prado (2018), Advances in Financial Machine Learning, section 12.4.1
(quoted from memory of the book, not fetched); everything else is hand-derived from the
definitions.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from rizalgo.validation import cv


def _blocks(idx: np.ndarray) -> list[tuple[int, int]]:
    """Contiguous runs of a sorted index array as half-open (start, stop) pairs."""
    cuts = np.nonzero(np.diff(idx) != 1)[0] + 1
    return [(int(part[0]), int(part[-1]) + 1) for part in np.split(idx, cuts)]


def _assert_no_leak(train, test, n, purge, embargo):
    train_set = set(train.tolist())
    assert not train_set & set(test.tolist())
    for start, stop in _blocks(np.sort(test)):
        before = set(range(max(0, start - purge), start))
        after = set(range(stop, min(n, stop + purge + embargo)))
        assert not train_set & before, "training sample inside the purge zone"
        assert not train_set & after, "training sample inside the purge/embargo zone"


# --------------------------------------------------------------------------------------
# purged k-fold
# --------------------------------------------------------------------------------------


class TestPurgedKFold:
    def test_test_blocks_partition_the_sample(self):
        splits = cv.purged_kfold(103, 5)
        assert len(splits) == 5
        np.testing.assert_array_equal(np.concatenate([te for _, te in splits]), np.arange(103))
        sizes = [te.size for _, te in splits]
        assert max(sizes) - min(sizes) <= 1

    def test_without_purge_train_is_the_complement(self):
        for train, test in cv.purged_kfold(50, 5):
            assert train.size + test.size == 50
            assert np.intersect1d(train, test).size == 0

    def test_hand_worked_purge_and_embargo(self):
        # n = 20, 4 folds of 5; middle fold tests 5..9. purge 2, embargo 1:
        # removed before: 3, 4; removed after: 10, 11 (purge) and 12 (embargo).
        splits = cv.purged_kfold(20, 4, purge=2, embargo=1)
        train, test = splits[1]
        np.testing.assert_array_equal(test, [5, 6, 7, 8, 9])
        np.testing.assert_array_equal(train, [0, 1, 2, 13, 14, 15, 16, 17, 18, 19])
        first_train, first_test = splits[0]
        np.testing.assert_array_equal(first_test, [0, 1, 2, 3, 4])
        np.testing.assert_array_equal(first_train, np.arange(8, 20))
        last_train, _ = splits[3]
        np.testing.assert_array_equal(last_train, np.arange(0, 13))

    def test_validation(self):
        with pytest.raises(ValueError):
            cv.purged_kfold(10, 1)
        with pytest.raises(ValueError):
            cv.purged_kfold(10, 11)
        with pytest.raises(ValueError):
            cv.purged_kfold(10, 2, purge=-1)

    @settings(deadline=None, max_examples=150)
    @given(
        n=st.integers(10, 400),
        k=st.integers(2, 10),
        purge=st.integers(0, 15),
        embargo=st.integers(0, 15),
    )
    def test_property_no_leak_and_full_coverage(self, n, k, purge, embargo):
        splits = cv.purged_kfold(n, k, purge, embargo)
        assert len(splits) == k
        np.testing.assert_array_equal(np.concatenate([te for _, te in splits]), np.arange(n))
        for train, test in splits:
            _assert_no_leak(train, test, n, purge, embargo)
            # nothing is dropped beyond the purge/embargo zone
            assert train.size >= n - test.size - 2 * purge - embargo


# --------------------------------------------------------------------------------------
# combinatorial purged cross-validation
# --------------------------------------------------------------------------------------


class TestCPCV:
    N, GROUPS, K, PURGE, EMBARGO = 600, 6, 2, 5, 7

    def test_six_groups_two_test_gives_15_splits_and_5_paths(self):
        splits = cv.cpcv_splits(self.N, self.GROUPS, self.K)
        assert len(splits) == 15 == math.comb(6, 2)
        assert cv.cpcv_n_paths(6, 2) == 5
        assert cv.cpcv_paths(6, 2).shape == (5, 6)

    def test_every_observation_is_tested_exactly_five_times(self):
        splits = cv.cpcv_splits(self.N, self.GROUPS, self.K, self.PURGE, self.EMBARGO)
        counts = np.zeros(self.N, dtype=int)
        for _, test, _ in splits:
            counts[test] += 1
        assert (counts == math.comb(5, 1)).all()

    def test_no_training_index_in_purge_or_embargo_zone(self):
        splits = cv.cpcv_splits(self.N, self.GROUPS, self.K, self.PURGE, self.EMBARGO)
        for train, test, _ in splits:
            _assert_no_leak(train, test, self.N, self.PURGE, self.EMBARGO)
            assert train.size > 0

    def test_purging_applies_around_every_test_group_boundary(self):
        # groups of 100; test groups 1 and 4 -> blocks [100, 200) and [400, 500).
        splits = cv.cpcv_splits(self.N, self.GROUPS, self.K, self.PURGE, self.EMBARGO)
        train, test, groups = next(s for s in splits if s[2] == (1, 4))
        np.testing.assert_array_equal(
            test, np.concatenate([np.arange(100, 200), np.arange(400, 500)])
        )
        expected = np.concatenate([np.arange(0, 95), np.arange(212, 395), np.arange(512, 600)])
        np.testing.assert_array_equal(train, expected)

    def test_adjacent_test_groups_are_one_block(self):
        splits = cv.cpcv_splits(self.N, self.GROUPS, self.K, self.PURGE, self.EMBARGO)
        train, test, groups = next(s for s in splits if s[2] == (2, 3))
        np.testing.assert_array_equal(test, np.arange(200, 400))
        np.testing.assert_array_equal(
            train, np.concatenate([np.arange(0, 195), np.arange(412, 600)])
        )

    def test_test_group_ids_match_test_indices(self):
        bounds = np.linspace(0, self.N, self.GROUPS + 1).astype(int)
        for _, test, groups in cv.cpcv_splits(self.N, self.GROUPS, self.K):
            expected = np.concatenate([np.arange(bounds[g], bounds[g + 1]) for g in groups])
            np.testing.assert_array_equal(test, expected)

    @pytest.mark.parametrize(("n_groups", "k"), [(6, 2), (10, 2), (8, 3), (5, 1), (7, 6)])
    def test_n_paths_formula(self, n_groups, k):
        expected = math.comb(n_groups, k) * k // n_groups
        assert cv.cpcv_n_paths(n_groups, k) == expected == math.comb(n_groups - 1, k - 1)
        assert cv.cpcv_paths(n_groups, k).shape == (expected, n_groups)

    @pytest.mark.parametrize(("n_groups", "k"), [(6, 2), (8, 3), (5, 1), (7, 4)])
    def test_paths_use_every_split_group_pair_exactly_once(self, n_groups, k):
        splits = cv.cpcv_splits(n_groups * 10, n_groups, k)
        paths = cv.cpcv_paths(n_groups, k)
        used = Counter()
        for path in paths:
            for g, split in enumerate(path):
                assert g in splits[split][2], "split does not test this group"
                used[(int(split), g)] += 1
        assert set(used.values()) == {1}
        assert len(used) == len(splits) * k

    def test_paths_assemble_into_complete_backtests(self):
        # Give every (split, observation) a distinct out-of-sample "prediction" and check
        # each path is a complete, non-overlapping backtest over all observations.
        n, n_groups, k = 120, 6, 2
        splits = cv.cpcv_splits(n, n_groups, k, purge=2, embargo=3)
        bounds = np.linspace(0, n, n_groups + 1).astype(int)
        oos = np.full((len(splits), n), np.nan)
        for i, (_, test, _) in enumerate(splits):
            oos[i, test] = i * 1000 + test
        paths = cv.cpcv_paths(n_groups, k)
        assembled = np.full((paths.shape[0], n), np.nan)
        for p, path in enumerate(paths):
            for g, split in enumerate(path):
                sl = slice(bounds[g], bounds[g + 1])
                assembled[p, sl] = oos[split, sl]
        assert np.isfinite(assembled).all()
        np.testing.assert_array_equal(assembled % 1000, np.tile(np.arange(n), (5, 1)))
        # across paths, each observation is supplied by 5 different splits
        assert all(np.unique(assembled[:, j] // 1000).size == 5 for j in range(n))

    def test_first_path_of_the_book_example(self):
        # AFML figure 12.1: path 1 takes groups 1 and 2 from split 1, group 3 from split 2,
        # group 4 from split 3, group 5 from split 4 and group 6 from split 5 (1-based).
        np.testing.assert_array_equal(cv.cpcv_paths(6, 2)[0], [0, 0, 1, 2, 3, 4])

    def test_validation(self):
        with pytest.raises(ValueError):
            cv.cpcv_splits(100, 6, 6)
        with pytest.raises(ValueError):
            cv.cpcv_splits(100, 6, 0)
        with pytest.raises(ValueError):
            cv.cpcv_n_paths(4, 4)

    @settings(deadline=None, max_examples=60)
    @given(
        n_groups=st.integers(2, 8),
        data=st.data(),
        purge=st.integers(0, 6),
        embargo=st.integers(0, 6),
    )
    def test_property_no_leak(self, n_groups, data, purge, embargo):
        k = data.draw(st.integers(1, n_groups - 1))
        n = data.draw(st.integers(n_groups, 200))
        splits = cv.cpcv_splits(n, n_groups, k, purge, embargo)
        assert len(splits) == math.comb(n_groups, k)
        counts = np.zeros(n, dtype=int)
        for train, test, _ in splits:
            _assert_no_leak(train, test, n, purge, embargo)
            counts[test] += 1
        assert (counts == math.comb(n_groups - 1, k - 1)).all()


# --------------------------------------------------------------------------------------
# walk-forward
# --------------------------------------------------------------------------------------


class TestWalkForward:
    def test_rolling_windows(self):
        splits = cv.walk_forward(100, train=40, test=20)
        assert len(splits) == 3
        np.testing.assert_array_equal(splits[0][0], np.arange(0, 40))
        np.testing.assert_array_equal(splits[0][1], np.arange(40, 60))
        np.testing.assert_array_equal(splits[1][0], np.arange(20, 60))
        np.testing.assert_array_equal(splits[2][1], np.arange(80, 100))
        # default step = test: test windows tile the remainder without overlap
        np.testing.assert_array_equal(np.concatenate([te for _, te in splits]), np.arange(40, 100))

    def test_anchored_windows_expand(self):
        splits = cv.walk_forward(100, train=40, test=20, anchored=True)
        assert [tr.size for tr, _ in splits] == [40, 60, 80]
        assert all(tr[0] == 0 for tr, _ in splits)

    def test_purge_leaves_a_gap(self):
        for anchored in (False, True):
            splits = cv.walk_forward(100, train=30, test=10, purge=5, anchored=anchored)
            assert splits[0][1][0] == 35
            for train, test in splits:
                assert test[0] - train[-1] == 6
                assert train.max() < test.min()

    def test_step_and_partial_last_window(self):
        splits = cv.walk_forward(55, train=20, test=10, step=5)
        starts = [te[0] for _, te in splits]
        assert starts == [20, 25, 30, 35, 40, 45, 50]
        assert splits[-1][1].size == 5  # truncated at the end of the sample
        assert all(tr.size == 20 for tr, _ in splits)

    def test_too_short_sample_gives_no_split(self):
        assert cv.walk_forward(10, train=10, test=5) == []

    def test_validation(self):
        with pytest.raises(ValueError):
            cv.walk_forward(10, 0, 5)
        with pytest.raises(ValueError):
            cv.walk_forward(10, 5, 5, step=0)
        with pytest.raises(ValueError):
            cv.walk_forward(10, 5, 5, purge=-1)

    @settings(deadline=None, max_examples=100)
    @given(
        n=st.integers(1, 300),
        train=st.integers(1, 80),
        test=st.integers(1, 40),
        purge=st.integers(0, 10),
        anchored=st.booleans(),
    )
    def test_property_train_precedes_test(self, n, train, test, purge, anchored):
        for tr, te in cv.walk_forward(n, train, test, anchored=anchored, purge=purge):
            assert te.size >= 1
            assert te.max() < n
            assert tr.size >= train
            assert tr.max() + purge < te.min()
