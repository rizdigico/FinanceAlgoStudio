"""Perpetual-futures funding as point-in-time inputs and as real cash flows.

Funding is paid by longs to shorts when the rate is positive, at fixed timestamps (every eight
hours on Binance). Everything here respects the lockbox: without an unlock token no funding
observation from the sealed period is returned.
"""

from __future__ import annotations

import numpy as np

from rizalgo.core.types import FREQ_SECONDS, BarData
from rizalgo.data.binance import load_funding
from rizalgo.data.lockbox import lockbox_start_ns, validate


def funding_series(symbol: str, unlock: str | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(timestamps ns, rates) for ``symbol``; empty arrays if there is no funding history."""
    df = load_funding(symbol)
    if df.height == 0:
        return np.empty(0, np.int64), np.empty(0)
    ts = df["ts"].dt.epoch("ns").to_numpy().astype(np.int64)
    rate = df["rate"].to_numpy().astype(np.float64)
    if unlock is None:
        keep = ts < lockbox_start_ns()
        ts, rate = ts[keep], rate[keep]
    else:
        validate(unlock, symbol)
    order = np.argsort(ts, kind="stable")
    return ts[order], rate[order]


def asof(bars: BarData, symbol: str, unlock: str | None = None) -> np.ndarray:
    """Per bar, the most recent funding rate settled by the bar's CLOSE (NaN before the first).

    Safe to use in a signal for bar i: the settlement happened no later than that bar's close.
    """
    ts, rate = funding_series(symbol, unlock)
    out = np.full(len(bars), np.nan)
    if len(ts) == 0 or len(bars) == 0:
        return out
    close_ns = bars.ts + FREQ_SECONDS[bars.freq] * 1_000_000_000
    idx = np.searchsorted(ts, close_ns, side="right") - 1
    ok = idx >= 0
    out[ok] = rate[idx[ok]]
    return out


def carry(bars: BarData, symbol: str, unlock: str | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Funding cash flows in the engine's carry format (price units per unit of position).

    A settlement at time t is charged to the position carried into the bar that contains t.
    With bars of eight hours or less every settlement falls on a bar open, which is exact. On
    longer bars a position opened at a bar's open is not charged for settlements later in that
    bar and one closed at the open still is; over multi-bar holds the two errors offset.
    """
    n = len(bars)
    cl = np.zeros(n)
    ts, rate = funding_series(symbol, unlock)
    if len(ts) == 0 or n == 0:
        return cl, cl.copy()
    bar_ns = FREQ_SECONDS[bars.freq] * 1_000_000_000
    j = np.searchsorted(bars.ts, ts, side="right") - 1
    inside = (j >= 0) & (ts - bars.ts[np.clip(j, 0, n - 1)] < bar_ns)
    # a settlement that falls in a gap is charged to the next bar that exists
    j = np.where(inside, j, j + 1)
    ok = (j >= 0) & (j < n)
    px = 0.5 * (bars.bid_o + bars.ask_o)
    np.add.at(cl, j[ok], rate[ok] * px[j[ok]])
    return cl, -cl
