"""Mission m4-momentum-ml: slow trend rules and a pooled walk-forward ML model.

Every signal at bar i uses bars 0..i only. Anything that comes from outside the symbol's own
bars arrives through ``ctx.aux`` and is built point-in-time by ``providers.MissionProvider``:

  aux["funding"]      most recent funding rate settled by the bar's close (library helper)
  aux["ref_c"]        close of a reference instrument (BTC for crypto, US500 for FX/CFD) of the
                      latest reference bar that had CLOSED by this bar's close
  aux["mkt_ret"]      crypto only: mean log return of the 12 coins over this bar (known at close)
  aux["xs_rank_L"]    crypto only: rank (1 = strongest) of this coin's trailing L-week return among
                      the coins that have L weeks of history, using closes up to this bar
  aux["xs_n"]         number of coins ranked at this bar
  aux["panel"]        the training pool of the ML model (all instruments of the universe). It is
                      only ever read through label_end_ts < refit time, see ``PanelML``.
"""

from __future__ import annotations

import numpy as np
from numba import njit

from rizalgo.core.types import FREQ_SECONDS, NS_PER_DAY, BarData, Signals
from rizalgo.features.rolling import (
    log_returns,
    rolling_max,
    rolling_mean,
    rolling_min,
    rolling_std,
)
from rizalgo.models.ml_strategy import WalkForwardML
from rizalgo.strategies.base import (
    Context,
    Strategy,
    hold_direction,
    positions_to_signals,
    vol_target_units,
)

NS_PER_WEEK = 7 * NS_PER_DAY


def bars_per_day(freq: str) -> int:
    return max(1, 86_400 // FREQ_SECONDS[freq])


def days_per_week(ctx: Context) -> int:
    return 7 if ctx.instrument.asset_class == "crypto" else 5


def bars_per_week(bars: BarData, ctx: Context) -> int:
    # depends on the bar size and the asset class only, never on the sample length
    return bars_per_day(bars.freq) * days_per_week(ctx)


def trailing_log_return(c: np.ndarray, L: int) -> np.ndarray:
    out = np.full(len(c), np.nan)
    if len(c) > L:
        out[L:] = np.log(c[L:] / c[:-L])
    return out


# ============================================================================ Stage A rules
class TSMomentum(Strategy):
    """Sign of the trailing return over ``weeks`` weeks, volatility targeted."""

    name = "ts_mom"
    defaults = {"weeks": 4, "ann_vol": 0.10}
    grid = {"weeks": [1, 2, 4, 8, 12]}
    tunable = ["weeks"]

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        L = max(1, int(round(params["weeks"] * bars_per_week(bars, ctx))))
        mom = trailing_log_return(bars.mid_c, L)
        d = np.sign(np.nan_to_num(mom, nan=0.0))
        side = params.get("side", "both")  # diagnostic only: long-only / short-only legs
        if side == "long":
            d = np.maximum(d, 0.0)
        elif side == "short":
            d = np.minimum(d, 0.0)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


class BuyHold(Strategy):
    """Baseline: always long, volatility targeted, re-sized every 4 weeks. Shows beta, not skill."""

    name = "buy_hold"
    defaults = {"ann_vol": 0.10}
    grid = None
    tunable: list[str] = []

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        n = len(bars)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        slot = bars.ts // (4 * NS_PER_WEEK)  # 28-day epoch-aligned lattice
        first = np.ones(n, dtype=bool)
        first[1:] = slot[1:] != slot[:-1]
        idx = np.where(first, np.arange(n), 0)
        np.maximum.accumulate(idx, out=idx)
        pos = units[idx]
        pos[units[idx] <= 0] = 0.0
        return positions_to_signals(pos)


@njit(cache=True)
def _hysteresis(t, thr_in, thr_out):
    n = t.shape[0]
    d = np.zeros(n)
    state = 0.0
    for i in range(n):
        ti = t[i]
        if np.isnan(ti):
            state = 0.0
        elif state == 0.0:
            if ti > thr_in:
                state = 1.0
            elif ti < -thr_in:
                state = -1.0
        elif state > 0.0:
            if ti < -thr_in:
                state = -1.0
            elif ti < thr_out:
                state = 0.0
        else:
            if ti > thr_in:
                state = 1.0
            elif ti > -thr_out:
                state = 0.0
        d[i] = state
    return d


class TrendFilter(Strategy):
    """Trend only when the trailing move is large relative to noise.

    t = trailing L-week log return / (60-day bar volatility * sqrt(L bars)). Enter when
    |t| > thr_in, leave when t falls back inside thr_in / 3 (hysteresis), flip on a strong
    opposite move. Fewer, bigger trades than the plain sign rule.
    """

    name = "trend_filter"
    defaults = {"weeks": 4, "thr_in": 1.5, "ann_vol": 0.10}
    grid = {"weeks": [2, 4, 8, 12], "thr_in": [0.75, 1.5, 2.5]}
    tunable = ["weeks", "thr_in"]

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        bpd = bars_per_day(bars.freq)
        L = max(1, int(round(params["weeks"] * bars_per_week(bars, ctx))))
        c = bars.mid_c
        sd = rolling_std(log_returns(c), max(20, 60 * bpd))
        mom = trailing_log_return(c, L)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = mom / (sd * np.sqrt(L))
        t[~np.isfinite(t)] = np.nan
        thr = float(params["thr_in"])
        d = _hysteresis(t, thr, thr / 3.0)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


class XSMomentum(Strategy):
    """Crypto cross-sectional momentum: long the k strongest, short the k weakest, weekly."""

    name = "xs_mom"
    defaults = {"weeks": 2, "k": 3, "ann_vol": 0.10}
    grid = {"weeks": [1, 2, 3, 4], "k": [2, 3]}
    tunable: list[str] = []  # aux ranks exist only for the declared lookbacks

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        n = len(bars)
        rank = ctx.aux[f"xs_rank_{int(params['weeks'])}"]
        n_ok = ctx.aux["xs_n"]
        k = int(params["k"])
        slot = bars.ts // NS_PER_WEEK  # fixed weekly lattice (epoch-aligned)
        first = np.ones(n, dtype=bool)
        first[1:] = slot[1:] != slot[:-1]
        dec = np.flatnonzero(first)
        r, m = rank[dec], n_ok[dec]
        w = np.zeros(len(dec))
        ok = np.isfinite(r) & (m >= 2 * k)
        w[ok & (r <= k)] = 1.0
        w[ok & (r > m - k)] = -1.0
        d = np.zeros(n)
        if len(dec):
            idx = np.searchsorted(dec, np.arange(n), side="right") - 1
            good = idx >= 0
            d[good] = w[idx[good]]
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


# ============================================================================ Stage B: features
def build_features(bars: BarData, aux: dict) -> tuple[np.ndarray, list[str]]:
    """Trailing features. Row i uses bars 0..i, aux values at i (point-in-time) and nothing later."""
    bpd = bars_per_day(bars.freq)
    c = bars.mid_c
    r = log_returns(c)
    sd = rolling_std(r, max(20, 60 * bpd))  # 60-day per-bar volatility
    cols: list[np.ndarray] = []
    names: list[str] = []

    def add(name, v):
        v = np.asarray(v, dtype=np.float64).copy()
        v[~np.isfinite(v)] = np.nan
        cols.append(v)
        names.append(name)

    with np.errstate(divide="ignore", invalid="ignore"):
        for w in (1, 3, 7, 14, 28, 56, 84):
            wb = w * bpd
            add(f"mom_{w}d", trailing_log_return(c, wb) / (sd * np.sqrt(wb)))
        add("vol_ratio_7_60", rolling_std(r, 7 * bpd) / sd)
        add("vol_level_28d", np.log(rolling_std(r, 28 * bpd) * np.sqrt(bpd)))
        rng = (bars.mid_h - bars.mid_l) / c
        add("range_7d", rolling_mean(rng, 7 * bpd) / sd)
        for w in (28, 84):
            wb = w * bpd
            add(f"dist_hi_{w}d", np.log(c / rolling_max(c, wb)) / (sd * np.sqrt(wb)))
            add(f"dist_lo_{w}d", np.log(c / rolling_min(c, wb)) / (sd * np.sqrt(wb)))
        dow = ((bars.ts // NS_PER_DAY) % 7) / 7.0 * 2 * np.pi
        add("dow_sin", np.sin(dow))
        add("dow_cos", np.cos(dow))
        if bpd > 1:
            hr = (bars.ts % NS_PER_DAY) / NS_PER_DAY * 2 * np.pi
            add("hour_sin", np.sin(hr))
            add("hour_cos", np.cos(hr))
        if "funding" in aux:
            f = np.nan_to_num(np.asarray(aux["funding"], dtype=np.float64), nan=0.0)
            fm7 = rolling_mean(f, 7 * bpd)
            add("funding_now_bps", f * 1e4)
            add("funding_7d_bps", fm7 * 1e4)
            add("funding_7d_minus_60d_bps", (fm7 - rolling_mean(f, 60 * bpd)) * 1e4)
        if "ref_c" in aux:
            ref = np.asarray(aux["ref_c"], dtype=np.float64)
            rr = log_returns(np.where(np.isfinite(ref), ref, np.nan))
            rr[~np.isfinite(rr)] = 0.0
            sdr = rolling_std(rr, max(20, 60 * bpd))
            for w in (7, 28):
                wb = w * bpd
                rm = trailing_log_return(ref, wb) / (sdr * np.sqrt(wb))
                add(f"ref_mom_{w}d", rm)
                if w == 28:
                    add("rel_strength_28d", cols[names.index("mom_28d")] - rm)
        if "mkt_ret" in aux:
            mk = np.nan_to_num(np.asarray(aux["mkt_ret"], dtype=np.float64), nan=0.0)
            sdm = rolling_std(mk, max(20, 60 * bpd))
            for w in (7, 28):
                wb = w * bpd
                add(f"mkt_mom_{w}d", rolling_mean(mk, wb) * wb / (sdm * np.sqrt(wb)))
    return np.column_stack(cols), names


# ============================================================================ Stage B: models
class PanelML(WalkForwardML):
    """Walk-forward ML pooled over the instruments of a universe.

    One model per refit period is fitted on rows from ALL instruments of the panel whose label
    was complete (label end timestamp < refit time), so every prediction on every instrument is
    out of sample and causal. Per-instrument training sets are far too small at 4h/1d bars, which
    is why the scaffold's per-symbol fit is not used. Decisions sit on a fixed timestamp lattice
    every ``horizon`` bars, positions are held to the next decision, and the model abstains
    (flat) when its score is within ``threshold`` of neutral.

    model  lgbm (classifier, scaffold hyper-parameters) | logit | lgbm_reg
    label  dir (direction of the next-open to open+H return) | vsr (that return scaled by trailing
           volatility, clipped to +-3; used with lgbm_reg)
    """

    name = "panel_ml"
    defaults = {
        "horizon": 5,
        "retrain_days": 90,
        "min_train": 1500,
        "max_train": 60_000,
        "threshold": 0.02,
        "ann_vol": 0.10,
        "seed": 7,
        "model": "lgbm",
        "label": "dir",
        "train_stride": 1,
    }
    grid = {"horizon": [2, 5, 10], "threshold": [0.02, 0.05]}
    tunable = ["threshold"]

    # ------------------------------------------------------------------ overrides
    def features(self, bars: BarData, ctx: Context) -> np.ndarray:
        X, names = build_features(bars, ctx.aux)
        self.feature_names = names
        return X

    def make_model(self, params: dict):
        kind = params["model"]
        seed = int(params["seed"])
        if kind in ("lgbm", "lgbm_reg"):
            from lightgbm import LGBMClassifier, LGBMRegressor

            cls = LGBMClassifier if kind == "lgbm" else LGBMRegressor
            return cls(
                n_estimators=80, learning_rate=0.03, num_leaves=6, min_child_samples=150,
                subsample=0.7, subsample_freq=1, colsample_bytree=0.7, reg_lambda=5.0,
                random_state=seed, n_jobs=1, deterministic=True, force_row_wise=True, verbose=-1,
            )  # fmt: skip
        if kind == "logit":
            from sklearn.impute import SimpleImputer
            from sklearn.linear_model import LogisticRegression
            from sklearn.pipeline import make_pipeline
            from sklearn.preprocessing import StandardScaler

            return make_pipeline(
                SimpleImputer(strategy="median", keep_empty_features=True),
                StandardScaler(),
                LogisticRegression(C=0.05, max_iter=300),
            )
        raise ValueError(f"unknown model {kind!r}")

    # ------------------------------------------------------------------ panel machinery
    @staticmethod
    def _score(model, X: np.ndarray, params: dict) -> np.ndarray:
        if params["model"] == "lgbm_reg":
            return model.predict(X)
        return model.predict_proba(X)[:, 1] - 0.5

    def _rows(self, panel, params: dict, freq: str):
        """Training pool: features, labels, decision time and label-completion time per row."""
        H, label, stride = int(params["horizon"]), params["label"], int(params["train_stride"])
        key = ("rows", freq, H, label, stride)
        if key in panel.cache:
            return panel.cache[key]
        bpd = bars_per_day(freq)
        Xs, ys, dts, lts = [], [], [], []
        for sym in sorted(panel.members):
            md = panel.members[sym]
            b = md.bars
            n = len(b)
            if n < H + 3:
                continue
            X = self.features(b, Context(md.inst, md.q2a, aux=md.aux))
            lo = np.log(b.mid_o)
            i = np.arange(0, n - 1 - H, stride)
            end = i + 1 + H
            ret = lo[end] - lo[i + 1]
            if label == "dir":
                y = (ret > 0).astype(np.float64)
            else:
                sd = rolling_std(log_returns(b.mid_c), max(20, 60 * bpd))[i]
                with np.errstate(divide="ignore", invalid="ignore"):
                    y = np.clip(ret / (sd * np.sqrt(H)), -3.0, 3.0)
                y[~np.isfinite(y)] = np.nan
            Xs.append(X[i])
            ys.append(y)
            dts.append(b.ts[i])
            lts.append(b.ts[end])
        X = np.vstack(Xs)
        y = np.concatenate(ys)
        dt = np.concatenate(dts)
        lt = np.concatenate(lts)
        order = np.argsort(dt, kind="stable")
        out = (X[order], y[order], dt[order], lt[order])
        panel.cache[key] = out
        return out

    def _model_for(self, panel, params: dict, freq: str, period: int):
        pkey = tuple(
            params[k]
            for k in ("horizon", "retrain_days", "min_train", "max_train", "seed", "model",
                      "label", "train_stride")
        )  # fmt: skip
        key = ("model", freq, pkey, period)
        if key in panel.cache:
            return panel.cache[key]
        X, y, dt, lt = self._rows(panel, params, freq)
        t_fit = period * int(params["retrain_days"]) * NS_PER_DAY
        ok = (lt < t_fit) & np.isfinite(y)
        idx = np.flatnonzero(ok)
        model = None
        if len(idx) >= int(params["min_train"]):
            idx = idx[-int(params["max_train"]) :]
            ytr = y[idx]
            if params["label"] != "dir" or ytr.min() != ytr.max():
                model = self.make_model(params)
                model.fit(X[idx], ytr)
        panel.cache[key] = model
        panel.cache.setdefault(("fitted", freq, pkey), []).append((period, model, len(idx)))
        return model

    def ml_side(self, bars: BarData, params: dict, ctx: Context) -> np.ndarray:
        """Per-bar model side in {-1, 0, +1}, carried from the decision lattice."""
        n = len(bars)
        panel = ctx.aux["panel"]
        H = int(params["horizon"])
        bar_ns = FREQ_SECONDS[bars.freq] * 1_000_000_000
        slot = bars.ts // (H * bar_ns)  # fixed lattice: truncation cannot move decision points
        first = np.ones(n, dtype=bool)
        first[1:] = slot[1:] != slot[:-1]
        dec = np.flatnonzero(first)
        X = self.features(bars, ctx)
        retrain_ns = int(params["retrain_days"]) * NS_PER_DAY
        period = bars.ts[dec] // retrain_ns
        score = np.full(len(dec), np.nan)
        for p in np.unique(period):
            model = self._model_for(panel, params, bars.freq, int(p))
            if model is None:
                continue
            use = np.flatnonzero(period == p)
            score[use] = self._score(model, X[dec[use]], params)
        thr = float(params["threshold"])
        side = np.where(score > thr, 1.0, np.where(score < -thr, -1.0, 0.0))
        side[np.isnan(score)] = 0.0
        d = np.zeros(n)
        if len(dec):
            idx = np.searchsorted(dec, np.arange(n), side="right") - 1
            ok = idx >= 0
            d[ok] = side[idx[ok]]
        return d

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        d = self.ml_side(bars, params, ctx)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


class MLFilterTrend(PanelML):
    """Stage A time-series momentum, taken only when the ML model agrees with its side."""

    name = "ml_filter_trend"
    defaults = {**PanelML.defaults, "weeks": 4, "threshold": 0.0}
    grid = {"threshold": [0.0, 0.02]}
    tunable = ["threshold"]

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        L = max(1, int(round(params["weeks"] * bars_per_week(bars, ctx))))
        rule = np.sign(np.nan_to_num(trailing_log_return(bars.mid_c, L), nan=0.0))
        ml = self.ml_side(bars, params, ctx)
        d = np.where(rule == ml, rule, 0.0)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))
