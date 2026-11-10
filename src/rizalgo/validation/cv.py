"""Leakage-aware cross-validation splitters for time-ordered samples.

All functions work on positions ``0 .. n-1`` of a time-ordered sample and return integer
index arrays. ``purge`` removes training observations whose labels/features overlap the
test block (use the label horizon or the longest feature look-back); ``embargo`` removes
additional training observations right AFTER a test block, where serial correlation leaks
test information into training.

Source: Lopez de Prado (2018), *Advances in Financial Machine Learning*, ch. 7 (purged
k-fold, embargo) and ch. 12 (combinatorial purged cross-validation and backtest paths).
"""

from __future__ import annotations

import itertools
import math

import numpy as np

__all__ = [
    "cpcv_n_paths",
    "cpcv_paths",
    "cpcv_splits",
    "purged_kfold",
    "walk_forward",
]


def _check(n: int, purge: int, embargo: int) -> None:
    if n < 1:
        raise ValueError("n must be positive")
    if purge < 0 or embargo < 0:
        raise ValueError("purge and embargo must be non-negative")


def _group_bounds(n: int, n_groups: int) -> list[tuple[int, int]]:
    """Half-open ``(start, stop)`` bounds of ``n_groups`` contiguous, near-equal groups."""
    if not 1 <= n_groups <= n:
        raise ValueError("need 1 <= n_groups <= n")
    edges = [(i * n) // n_groups for i in range(n_groups + 1)]
    return [(edges[i], edges[i + 1]) for i in range(n_groups)]


def _train_mask(n: int, test_blocks: list[tuple[int, int]], purge: int, embargo: int) -> np.ndarray:
    keep = np.ones(n, dtype=bool)
    for start, stop in test_blocks:
        keep[max(0, start - purge) : min(n, stop + purge + embargo)] = False
    return keep


def purged_kfold(
    n: int, n_splits: int, purge: int = 0, embargo: int = 0
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Purged k-fold: ``n_splits`` contiguous test blocks; training samples within ``purge``
    observations before a test block, or within ``purge + embargo`` after it, are removed.

    Source: Lopez de Prado (2018), AFML section 7.4 (purging and embargo). Returns a list
    of ``(train_idx, test_idx)``.
    """
    _check(n, purge, embargo)
    if n_splits < 2:
        raise ValueError("n_splits must be at least 2")
    idx = np.arange(n)
    out = []
    for start, stop in _group_bounds(n, n_splits):
        keep = _train_mask(n, [(start, stop)], purge, embargo)
        out.append((idx[keep], idx[start:stop]))
    return out


def cpcv_splits(
    n: int, n_groups: int, k_test: int, purge: int = 0, embargo: int = 0
) -> list[tuple[np.ndarray, np.ndarray, tuple[int, ...]]]:
    """Combinatorial purged cross-validation: one split per way of choosing ``k_test`` of
    ``n_groups`` contiguous groups as the test set, with purging (both sides) and embargo
    (after) applied around every test group.

    Source: Lopez de Prado (2018), AFML section 12.4. Returns a list of
    ``(train_idx, test_idx, test_group_ids)`` in ``itertools.combinations`` order, which is
    the split numbering used by :func:`cpcv_paths`.
    """
    _check(n, purge, embargo)
    if not 1 <= k_test < n_groups:
        raise ValueError("need 1 <= k_test < n_groups")
    bounds = _group_bounds(n, n_groups)
    idx = np.arange(n)
    out = []
    for combo in itertools.combinations(range(n_groups), k_test):
        blocks = [bounds[g] for g in combo]
        keep = _train_mask(n, blocks, purge, embargo)
        test = np.concatenate([idx[a:b] for a, b in blocks])
        out.append((idx[keep], test, tuple(combo)))
    return out


def cpcv_n_paths(n_groups: int, k_test: int) -> int:
    """Number of complete backtest paths of CPCV, ``C(N, k) * k / N = C(N - 1, k - 1)``.

    Source: Lopez de Prado (2018), AFML section 12.4.1.
    """
    if not 1 <= k_test < n_groups:
        raise ValueError("need 1 <= k_test < n_groups")
    return math.comb(n_groups, k_test) * k_test // n_groups


def cpcv_paths(n_groups: int, k_test: int) -> np.ndarray:
    """Assignment of CPCV splits to backtest paths.

    Returns an int array of shape ``(cpcv_n_paths, n_groups)``; entry ``[p, g]`` is the
    index (in :func:`cpcv_splits` order) of the split whose out-of-sample output supplies
    group ``g`` on path ``p``. Each group is tested in ``C(N-1, k-1)`` splits; path ``p``
    takes the ``p``-th of them, so every (split, test group) pair is used exactly once and
    each path covers the whole sample out-of-sample.

    Source: Lopez de Prado (2018), AFML section 12.4.1 (figure 12.1).
    """
    n_paths = cpcv_n_paths(n_groups, k_test)
    paths = np.empty((n_paths, n_groups), dtype=np.int64)
    filled = np.zeros(n_groups, dtype=np.int64)
    for split, combo in enumerate(itertools.combinations(range(n_groups), k_test)):
        for g in combo:
            paths[filled[g], g] = split
            filled[g] += 1
    return paths


def walk_forward(
    n: int,
    train: int,
    test: int,
    step: int | None = None,
    anchored: bool = False,
    purge: int = 0,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Walk-forward splits: train on ``train`` observations, skip ``purge``, test on the
    next ``test`` observations, then advance by ``step`` (default ``test``).

    With ``anchored=True`` the training window always starts at 0 (expanding window),
    otherwise it rolls with fixed length ``train``. The last test window may be shorter
    than ``test`` so the tail of the sample is not wasted. Source: standard walk-forward
    analysis (Pardo 1992/2008); purging as in AFML ch. 7.
    """
    if train < 1 or test < 1:
        raise ValueError("train and test must be positive")
    if purge < 0:
        raise ValueError("purge must be non-negative")
    step = test if step is None else step
    if step < 1:
        raise ValueError("step must be positive")
    idx = np.arange(n)
    out = []
    test_start = train + purge
    while test_start < n:
        train_stop = test_start - purge
        train_start = 0 if anchored else train_stop - train
        out.append((idx[train_start:train_stop], idx[test_start : min(n, test_start + test)]))
        test_start += step
    return out
