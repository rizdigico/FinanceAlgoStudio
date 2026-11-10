"""Strategies for mission m2-crypto-funding. All signals are causal (see xsprovider.py)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from numba import njit

from rizalgo.core.types import FREQ_SECONDS, BarData, Signals
from rizalgo.strategies.base import Context, Strategy, positions_to_signals, vol_target_units

BAR_PHASE = 1  # 4h bars whose close coincides with a settlement have odd epoch index (04,12,20 UTC opens)


def _ffill(x: np.ndarray) -> np.ndarray:
    return pd.Series(x).ffill().to_numpy()


def _bar_index(bars: BarData) -> np.ndarray:
    return bars.ts // (FREQ_SECONDS[bars.freq] * 1_000_000_000)


def _xs_positions(bars: BarData, ctx: Context, rank_key: str, k: int, rebal: int, ann_vol: float,
                  n_key: str = "xs_n"):
    """Short rank<=k (best short candidates), long rank>n-k; refresh every ``rebal`` bars.

    Direction and size are both refreshed on rebalance bars and held in between (size is the
    vol-target size known at that bar's close).
    """
    rank = ctx.aux[rank_key]
    n = ctx.aux[n_key]
    units = vol_target_units(bars, ctx, ann_vol)
    d = np.zeros(len(rank))
    valid = np.isfinite(rank) & (n >= 2 * k)
    d[valid & (rank <= k)] = -1.0
    d[valid & (rank > n - k)] = 1.0
    reb = (_bar_index(bars) % rebal) == BAR_PHASE
    d_h = _ffill(np.where(reb, d, np.nan))
    u_h = _ffill(np.where(reb, units, np.nan))
    d_h = np.nan_to_num(d_h)
    u_h = np.nan_to_num(u_h)
    return d_h * u_h


class FundingCarryXS(Strategy):
    """Cross-sectional funding carry: short the highest-funding perps, long the lowest."""

    name = "m2_fundcarry_xs"
    defaults = {"k": 3, "rebal": 6, "smooth": 1, "ann_vol": 0.10}
    grid = {"k": [2, 4], "rebal": [2, 6, 18], "smooth": [1, 3]}
    tunable = None

    def signals(self, bars, params, ctx):
        pos = _xs_positions(bars, ctx, f"xs_rank{int(params['smooth'])}", int(params["k"]),
                            int(params["rebal"]), params["ann_vol"])
        return positions_to_signals(pos)


@njit(cache=True)
def _hold_after_trigger(trig, hold):
    n = len(trig)
    d = np.zeros(n)
    left = 0
    cur = 0.0
    for i in range(n):
        if trig[i] != 0.0:
            cur = trig[i]
            left = hold
        if left > 0:
            d[i] = cur
            left -= 1
        else:
            d[i] = 0.0
            cur = 0.0
    return d


class FundingZ(Strategy):
    """Own-coin crowding: z-score of the last settled funding vs its trailing window.

    sign=-1 fades extremes (short when funding is unusually high); sign=+1 follows them.
    A trigger holds the position for ``hold`` bars (re-trigger extends).
    """

    name = "m2_fundz"
    defaults = {"window": 180, "thr": 2.0, "sign": -1, "hold": 6, "ann_vol": 0.10}
    grid = {"window": [180, 540], "thr": [1.5, 2.5], "sign": [-1, 1]}
    tunable = ["window", "thr"]

    def signals(self, bars, params, ctx):
        f = pd.Series(ctx.aux["funding"])
        w = int(params["window"])
        mu = f.rolling(w, min_periods=w).mean()
        sd = f.rolling(w, min_periods=w).std().clip(lower=0.5e-4)  # floor: 0.5 bp
        z = ((f - mu) / sd).to_numpy()
        trig = np.zeros(len(z))
        thr = float(params["thr"])
        # sign=-1 (fade): z>thr -> short, z<-thr -> long; sign=+1 (follow) flips both
        trig[z > thr] = float(params["sign"])
        trig[z < -thr] = -float(params["sign"])
        d = _hold_after_trigger(trig, int(params["hold"]))
        units = vol_target_units(bars, ctx, params["ann_vol"])
        # size fixed at the trigger bar
        u_h = _ffill(np.where(np.r_[True, d[1:] != d[:-1]], units, np.nan))
        return positions_to_signals(d * np.nan_to_num(u_h))


class SettlementDrift(Strategy):
    """After a settlement with very high own funding, go long for ``hold`` bars (1h bars).

    The decision is taken at the close of the bar that ends at the settlement time; the rate
    is the one just settled (already in ``funding`` for that bar).
    """

    name = "m2_settle_drift"
    defaults = {"thr_bps": 10.0, "hold": 1, "ann_vol": 0.10}
    grid = {"thr_bps": [5.0, 10.0], "hold": [1, 4]}
    tunable = ["thr_bps"]

    def signals(self, bars, params, ctx):
        f = ctx.aux["funding"] * 1e4
        close_hour = ((bars.ts + FREQ_SECONDS[bars.freq] * 1_000_000_000) % 86_400_000_000_000) \
            // 3_600_000_000_000
        at_settle = (close_hour % 8) == 0
        trig = np.where(at_settle & np.isfinite(f) & (f >= params["thr_bps"]), 1.0, 0.0)
        d = _hold_after_trigger(trig, int(params["hold"]))
        units = vol_target_units(bars, ctx, params["ann_vol"])
        u_h = _ffill(np.where(np.r_[True, d[1:] != d[:-1]], units, np.nan))
        return positions_to_signals(d * np.nan_to_num(u_h))


class FundingMomXS(Strategy):
    """Cross-sectional blend of low funding (carry) and high momentum; w=99 is ~pure momentum."""

    name = "m2_fundmom_xs"
    defaults = {"k": 3, "rebal": 6, "L": 42, "w": 1.0, "ann_vol": 0.10}
    grid = {"L": [42, 180], "w": [0.5, 1.0, 99.0]}
    tunable = None

    def signals(self, bars, params, ctx):
        key = f"xs_comb_L{int(params['L'])}_w{float(params['w']):g}"
        pos = _xs_positions(bars, ctx, key, int(params["k"]), int(params["rebal"]), params["ann_vol"])
        return positions_to_signals(pos)


class FundingRelXS(Strategy):
    """Like FundingCarryXS but ranks funding RELATIVE to each coin's own trailing 30-day mean
    (removes the persistent coin-specific funding level, e.g. BNB's ~0 vs XRP's high)."""

    name = "m2_fundrel_xs"
    defaults = {"k": 3, "rebal": 18, "ann_vol": 0.10}
    grid = {"k": [2, 4], "rebal": [6, 18]}
    tunable = None

    def signals(self, bars, params, ctx):
        pos = _xs_positions(bars, ctx, "xs_rankrel", int(params["k"]), int(params["rebal"]),
                            params["ann_vol"], n_key="xs_n_rel")
        return positions_to_signals(pos)
