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
    seas = 0.6 + 0.8 * np.exp(-0.5 * ((hour - 14.0) / 3.5) ** 2) + 0.4 * np.exp(
        -0.5 * ((hour - 8.0) / 2.0) ** 2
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
    return BarData.from_mid(
        "XAUUSD", freq, sec * 10**9, o, h, l, c, volume=vol_arr, spread=spread
    )
