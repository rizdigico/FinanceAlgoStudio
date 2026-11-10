"""A walk-forward machine-learning strategy scaffold.

The model is retrained on a fixed calendar schedule using only labels that were fully known at
the retraining time (a purge of one label horizon), and each prediction is made by the most
recent model trained before it. That makes the whole signal path out-of-sample and causal, so
it passes gate G1 like any rule-based strategy and its backtest is the as-traded record.

Subclass and override ``features`` (and ``make_model``) to build real models; the defaults are
a small generic feature set and a LightGBM classifier that runs comfortably on CPU.
"""

from __future__ import annotations

import numpy as np

from rizalgo.core.types import NS_PER_DAY, BarData, Signals
from rizalgo.features.rolling import log_returns, rolling_mean, rolling_std, zscore
from rizalgo.strategies.base import (
    Context,
    Strategy,
    hold_direction,
    positions_to_signals,
    vol_target_units,
)


class WalkForwardML(Strategy):
    name = "wf_ml"
    fitted = True
    defaults = {
        "horizon": 24,  # bars each decision is held, and the label horizon
        "retrain_days": 90,  # calendar days between refits
        "min_train": 3000,  # decisions needed before the first model
        "max_train": 40_000,  # most recent decisions used for a fit
        "threshold": 0.03,  # act only when |p(up) - 0.5| exceeds this
        "ann_vol": 0.10,
        "seed": 7,
    }
    grid = {"horizon": [12, 24, 48], "threshold": [0.02, 0.04]}
    tunable = ["threshold"]

    # ------------------------------------------------------------------ override points
    def features(self, bars: BarData, ctx: Context) -> np.ndarray:
        """n x k matrix; row i may use bars 0..i only."""
        c = bars.mid_c
        r = log_returns(c)
        cols = []
        for w in (1, 2, 4, 12, 24, 72, 168):
            sd = rolling_std(r, max(w, 8))
            with np.errstate(divide="ignore", invalid="ignore"):
                cols.append(rolling_mean(r, w) / sd)  # scaled momentum
        cols.append(zscore(c, 48))
        cols.append(zscore(c, 240))
        with np.errstate(divide="ignore", invalid="ignore"):
            cols.append(rolling_std(r, 24) / rolling_std(r, 240))  # volatility regime
            cols.append((bars.mid_h - bars.mid_l) / c / rolling_std(r, 72))  # range shock
        hour = (bars.ts % NS_PER_DAY) / NS_PER_DAY * 2 * np.pi
        cols += [np.sin(hour), np.cos(hour)]
        X = np.column_stack(cols)
        X[~np.isfinite(X)] = np.nan
        return X

    def make_model(self, params: dict):
        from lightgbm import LGBMClassifier

        return LGBMClassifier(
            # deliberately small and heavily regularised: market signals are weak, and a
            # flexible model fits noise long before it finds them
            n_estimators=80, learning_rate=0.03, num_leaves=6, min_child_samples=150,
            subsample=0.7, subsample_freq=1, colsample_bytree=0.7, reg_lambda=5.0,
            random_state=int(params["seed"]), n_jobs=1, deterministic=True, force_row_wise=True,
            verbose=-1,
        )  # fmt: skip

    # ------------------------------------------------------------------ machinery
    def predict_up(
        self, bars: BarData, params: dict, ctx: Context
    ) -> tuple[np.ndarray, np.ndarray]:
        """Decision bar indices and the out-of-sample probability of an up move at each."""
        n = len(bars)
        H = int(params["horizon"])
        X = self.features(bars, ctx)
        lo = np.log(bars.mid_o)
        # decision points sit on a fixed timestamp lattice, so truncation cannot move them
        bar_ns = int(np.median(np.diff(bars.ts[: min(n, 5000)]))) if n > 1 else 1
        slot = bars.ts // (H * bar_ns)
        first = np.ones(n, dtype=bool)
        first[1:] = slot[1:] != slot[:-1]
        dec = np.flatnonzero(first)
        # label for decision i: direction from the next bar's open to the open H bars later
        end = dec + 1 + H
        known = end < n
        y = np.full(len(dec), np.nan)
        y[known] = (lo[end[known]] > lo[dec[known] + 1]).astype(float)
        label_ts = np.full(len(dec), np.iinfo(np.int64).max)
        label_ts[known] = bars.ts[end[known]]

        proba = np.full(len(dec), np.nan)
        retrain_ns = int(params["retrain_days"]) * NS_PER_DAY
        period = bars.ts[dec] // retrain_ns
        for p in np.unique(period):
            t_fit = p * retrain_ns  # the model for this period is fitted at its start
            train = np.flatnonzero((label_ts < t_fit) & ~np.isnan(y))
            if len(train) < int(params["min_train"]):
                continue
            train = train[-int(params["max_train"]) :]
            ytr = y[train]
            if ytr.min() == ytr.max():
                continue
            model = self.make_model(params)
            model.fit(X[dec[train]], ytr)
            use = np.flatnonzero(period == p)
            proba[use] = model.predict_proba(X[dec[use]])[:, 1]
        return dec, proba

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        n = len(bars)
        dec, proba = self.predict_up(bars, params, ctx)
        thr = float(params["threshold"])
        side = np.where(proba > 0.5 + thr, 1.0, np.where(proba < 0.5 - thr, -1.0, 0.0))
        side[np.isnan(proba)] = 0.0
        d = np.zeros(n)
        if len(dec):
            idx = np.searchsorted(dec, np.arange(n), side="right") - 1
            ok = idx >= 0
            d[ok] = side[idx[ok]]
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))
