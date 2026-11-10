"""Causal rolling features. Output at index i uses inputs 0..i only."""

from __future__ import annotations

import numpy as np
from numba import njit


@njit(cache=True)
def ema(x: np.ndarray, span: float) -> np.ndarray:
    n = x.shape[0]
    out = np.empty(n)
    a = 2.0 / (span + 1.0)
    acc = np.nan
    for i in range(n):
        v = x[i]
        if np.isnan(acc):
            acc = v
        elif not np.isnan(v):
            acc = a * v + (1.0 - a) * acc
        out[i] = acc
    return out


@njit(cache=True)
def rolling_mean(x: np.ndarray, w: int) -> np.ndarray:
    n = x.shape[0]
    out = np.full(n, np.nan)
    s = 0.0
    for i in range(n):
        s += x[i]
        if i >= w:
            s -= x[i - w]
        if i >= w - 1:
            out[i] = s / w
    return out


@njit(cache=True)
def rolling_std(x: np.ndarray, w: int) -> np.ndarray:
    n = x.shape[0]
    out = np.full(n, np.nan)
    s = 0.0
    s2 = 0.0
    for i in range(n):
        s += x[i]
        s2 += x[i] * x[i]
        if i >= w:
            s -= x[i - w]
            s2 -= x[i - w] * x[i - w]
        if i >= w - 1:
            m = s / w
            v = s2 / w - m * m
            out[i] = np.sqrt(v) if v > 0 else 0.0
    return out


@njit(cache=True)
def rolling_max(x: np.ndarray, w: int) -> np.ndarray:
    """Max over the window ending at i (inclusive). Monotonic deque, O(n)."""
    n = x.shape[0]
    out = np.full(n, np.nan)
    dq = np.empty(n, np.int64)
    head = 0
    tail = 0
    for i in range(n):
        while tail > head and x[dq[tail - 1]] <= x[i]:
            tail -= 1
        dq[tail] = i
        tail += 1
        if dq[head] <= i - w:
            head += 1
        if i >= w - 1:
            out[i] = x[dq[head]]
    return out


@njit(cache=True)
def rolling_min(x: np.ndarray, w: int) -> np.ndarray:
    n = x.shape[0]
    out = np.full(n, np.nan)
    dq = np.empty(n, np.int64)
    head = 0
    tail = 0
    for i in range(n):
        while tail > head and x[dq[tail - 1]] >= x[i]:
            tail -= 1
        dq[tail] = i
        tail += 1
        if dq[head] <= i - w:
            head += 1
        if i >= w - 1:
            out[i] = x[dq[head]]
    return out


def shift(x: np.ndarray, k: int, fill: float = np.nan) -> np.ndarray:
    """Shift forward in time by k bars (value at i becomes the value from i-k)."""
    out = np.full(x.shape, fill, dtype=np.float64)
    if k <= 0:
        return x.astype(np.float64, copy=True)
    out[k:] = x[:-k]
    return out


def log_returns(c: np.ndarray) -> np.ndarray:
    r = np.zeros(len(c))
    r[1:] = np.log(c[1:] / c[:-1])
    return r


def atr(h: np.ndarray, l: np.ndarray, c: np.ndarray, w: int) -> np.ndarray:
    pc = shift(c, 1)
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    tr[0] = h[0] - l[0]
    return rolling_mean(tr, w)


def zscore(x: np.ndarray, w: int) -> np.ndarray:
    m = rolling_mean(x, w)
    s = rolling_std(x, w)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = (x - m) / s
    z[~np.isfinite(z)] = np.nan
    return z
