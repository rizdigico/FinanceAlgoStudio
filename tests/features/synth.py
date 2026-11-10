"""Synthetic gold-like bars for the toolkit tests (never real data)."""

from __future__ import annotations

import numpy as np

from rizalgo.core.types import FREQ_SECONDS, BarData

EPOCH_2020_03_01_2200 = 1583100000  # Sun 2020-03-01 22:00 UTC


def make_bars(
    n: int = 20_000,
    seed: int = 1,
    freq: str = "5m",
    start_sec: int = EPOCH_2020_03_01_2200,
    price0: float = 1500.0,
    spread: float = 0.3,
    vol: float = 4e-4,
    breaks: bool = True,
) -> BarData:
    """Random-walk bars with session-dependent volatility, jumps, a daily 22:00-23:00 UTC break
    and weekends closed (so there are realistic gaps in the timeline)."""
    rng = np.random.default_rng(seed)
    step = FREQ_SECONDS[freq]
    m = int(n * 1.6) + 100
    sec = start_sec + np.arange(m, dtype=np.int64) * step
    if breaks:
        day = sec // 86400
        sod = sec % 86400
        wd = (day + 3) % 7
        closed = ((wd == 4) & (sod >= 22 * 3600)) | (wd == 5) | ((wd == 6) & (sod < 22 * 3600))
        closed |= (sod >= 22 * 3600) & (sod < 23 * 3600)
        sec = sec[~closed]
    sec = sec[:n]
    n = len(sec)
    hour = (sec % 86400) / 3600.0
    seas = (
        0.6
        + 0.8 * np.exp(-0.5 * ((hour - 14.0) / 3.5) ** 2)
        + 0.4 * np.exp(-0.5 * ((hour - 8.0) / 2.0) ** 2)
    )
    slow = np.exp(0.35 * np.sin(np.arange(n) / 700.0))
    sig = vol * seas * slow * np.sqrt(step / 300.0)
    r = rng.normal(0.0, 1.0, n) * sig
    jump = rng.random(n) < 0.002
    r[jump] += rng.normal(0.0, 5.0, jump.sum()) * sig[jump]
    c = price0 * np.exp(np.cumsum(r))
    o = np.empty(n)
    o[0] = price0
    o[1:] = c[:-1]
    gap = np.zeros(n, bool)
    gap[1:] = np.diff(sec) > step
    o[gap] *= 1.0 + rng.normal(0.0, 2.0, gap.sum()) * vol
    h = np.maximum(o, c) + np.abs(rng.normal(0.0, 0.5, n)) * sig * c
    l = np.minimum(o, c) - np.abs(rng.normal(0.0, 0.5, n)) * sig * c
    vol_arr = rng.integers(10, 1000, n).astype(np.float64)
    return BarData.from_mid("XAUUSD", freq, sec * 10**9, o, h, l, c, volume=vol_arr, spread=spread)


def bars_from_ohlc(
    rows,
    freq: str = "5m",
    start_sec: int = 1583798400,  # Tue 2020-03-10 00:00 UTC
    spread: float = 0.0,
    ts: np.ndarray | None = None,
) -> BarData:
    """Hand-built bars from ``(open, high, low, close)`` rows on a contiguous clock (or ``ts``
    in nanoseconds). Prices are mids; ``spread`` is the full bid-ask spread."""
    a = np.asarray(rows, dtype=np.float64)
    n = len(a)
    if ts is None:
        ts = (start_sec + np.arange(n, dtype=np.int64) * FREQ_SECONDS[freq]) * 10**9
    return BarData.from_mid("XAUUSD", freq, ts, a[:, 0], a[:, 1], a[:, 2], a[:, 3], spread=spread)


def flatten_arrays(obj, path: str = "") -> list[tuple[str, np.ndarray]]:
    """Every array inside nested NamedTuples / tuples / lists / dicts / dataclasses."""
    if obj is None:
        return []
    if isinstance(obj, np.ndarray):
        return [(path, obj)]
    if hasattr(obj, "_fields"):
        out = []
        for f, v in zip(obj._fields, obj, strict=True):
            out += flatten_arrays(v, f"{path}.{f}")
        return out
    if isinstance(obj, tuple | list):
        out = []
        for k, v in enumerate(obj):
            out += flatten_arrays(v, f"{path}[{k}]")
        return out
    if isinstance(obj, dict):
        out = []
        for k, v in obj.items():
            out += flatten_arrays(v, f"{path}[{k}]")
        return out
    if hasattr(obj, "__dataclass_fields__"):
        out = []
        for f in obj.__dataclass_fields__:
            out += flatten_arrays(getattr(obj, f), f"{path}.{f}")
        return out
    return []


def assert_prefix_invariant(fn, bars: BarData, cuts, label: str = "") -> None:
    """``fn(bars)`` on the full series and on each truncation must agree on the common prefix
    (NaN-aware, exact). This is the causality guarantee."""
    full = flatten_arrays(fn(bars))
    assert full, f"{label}: function returned no arrays"
    for k in cuts:
        part = flatten_arrays(fn(bars.slice(0, int(k))))
        assert [p for p, _ in part] == [p for p, _ in full], label
        for (path, a), (_, b) in zip(full, part, strict=True):
            assert a.shape[0] == len(bars), f"{label}{path}: not a per-bar array"
            assert b.shape[0] == int(k), f"{label}{path}: truncated output has wrong length"
            same = np.array_equal(a[:k], b, equal_nan=a.dtype.kind == "f")
            if not same:
                bad = np.flatnonzero(
                    ~np.all(
                        (a[:k] == b) | (np.isnan(a[:k]) & np.isnan(b))
                        if a.dtype.kind == "f"
                        else a[:k] == b,
                        axis=tuple(range(1, a.ndim)) if a.ndim > 1 else None,
                    )
                )
                raise AssertionError(
                    f"{label}{path}: prefix of length {k} differs at {bad[:5].tolist()}"
                )
