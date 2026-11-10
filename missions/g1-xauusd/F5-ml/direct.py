"""F5 direct-prediction strategy (plan B) and its feature builder.  Discovery data only.

``F5Direct``: a walk-forward model predicts the sign (or volatility-scaled size) of the return over
the next ``H`` bars; decisions sit on a fixed timestamp lattice every ``H`` bars (epoch aligned, so
truncation cannot move them); the position is held to the next decision; the model abstains unless
its confidence is in the top ``top_frac`` of the trailing confidences (threshold = quantile of the
|scores| of the previous ``hist_n`` decisions, all earlier).  Refits are on a calendar with a purge:
only rows whose label window ended before the refit are used.

Features (all trailing, signed, NOT aligned to any direction): multi-horizon vol-scaled returns,
volatility state (HAR forecast, rank, compression), time of day, prior day / week / month level
distances and range positions, round numbers, trend regimes, market structure, fair value gaps,
order blocks, displacement, sweeps, and EURUSD / US500 returns and correlation (aux arrays).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import f5lib as F  # noqa: E402

from rizalgo.core.types import FREQ_SECONDS, NS_PER_DAY, NS_PER_SEC, BarData, Signals  # noqa: E402
from rizalgo.features.levels import (  # noqa: E402
    prev_day_levels,
    prev_month_levels,
    prev_week_levels,
    round_number_distances,
)
from rizalgo.features.rolling import atr, log_returns, rolling_std, shift  # noqa: E402
from rizalgo.features.sessions import NY, local_clock, trading_day, weekday_of_day  # noqa: E402
from rizalgo.features.structure import (  # noqa: E402
    displacement,
    fair_value_gaps,
    liquidity_sweeps,
    market_structure,
    on_timeframe,
    order_blocks,
    range_compression,
    trend_regime,
    vol_rank,
)
from rizalgo.strategies.base import (  # noqa: E402
    Context,
    Strategy,
    hold_direction,
    positions_to_signals,
    vol_target_units,
)


def _rsum(x: np.ndarray, w: int) -> np.ndarray:
    """Trailing sum over w bars including i (NaN-safe: NaN counts as 0)."""
    cs = np.cumsum(np.concatenate([[0.0], np.nan_to_num(x.astype(float), nan=0.0)]))
    out = np.full(len(x), np.nan)
    out[w - 1 :] = cs[w:] - cs[:-w]
    return out


GROUPS = {
    "ret": ["r1", "r2", "r4", "r8", "r24", "r72", "r168", "r_day", "r_ovn"],
    "vol": ["har_over_atrd", "atr_over_atrd", "volrank", "compress", "day_rng_atrd", "pd_rng_atrd",
            "rv4_over_rv24", "atrd_bp"],
    "time": ["hour", "weekday", "hrs_since_open"],
    "level": ["d_pdh", "d_pdl", "pos_pd", "pos_pw", "pos_cw", "pos_pm", "d_pwh", "d_pwl",
              "dist_rn10_up", "dist_rn10_dn", "dist_rn50_up", "dist_rn50_dn"],
    "trend": ["trend_1h", "trend_4h", "trend_1d", "ms_trend", "ms_seq", "pd_dir", "pw_dir"],
    "smc": ["fvg_in_bull", "fvg_in_bear", "fvg_bull_dist", "fvg_bear_dist", "fvg_n_bull",
            "fvg_n_bear", "ob_in_bull", "ob_in_bear", "disp_last", "disp_cnt8", "sweep_hi4",
            "sweep_lo4"],
    "xasset": ["eur_1", "eur_4", "eur_day", "spx_1", "spx_4", "spx_day", "eur_corr"],
}
ALL = [f for g in GROUPS.values() for f in g]


def direct_features(bars: BarData, aux: dict) -> np.ndarray:
    """n x k trailing feature matrix (columns ``ALL``).  Row i uses bars 0..i and aux at i."""
    n = len(bars)
    ts = bars.ts
    bn = int(FREQ_SECONDS[bars.freq] * NS_PER_SEC)
    bpd = 86400 // FREQ_SECONDS[bars.freq]
    o, h, l, c = bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c
    a = atr(h, l, c, 14)
    pdl, pwl, pml = prev_day_levels(bars), prev_week_levels(bars), prev_month_levels(bars)
    td = trading_day(ts)
    atr_d, pd_rng = F.daily_atr(bars)
    har, _, _ = F.har_daily_vol(bars)
    r = log_returns(c)
    sd = rolling_std(r, bpd * 20)
    ho = local_clock(ts, NY)[0]
    cols: dict[str, np.ndarray] = {}
    with np.errstate(all="ignore"):
        for k in (1, 2, 4, 8, 24, 72, 168):
            cols[f"r{k}"] = F._lag_ret(c, k) / (sd * np.sqrt(k))
        cols["r_day"] = (c - pdl.cur_open) / atr_d
        cols["r_ovn"] = (c - pdl.prev_close) / atr_d
        cols["har_over_atrd"] = har * c / atr_d
        cols["atr_over_atrd"] = a / atr_d
        cols["volrank"] = vol_rank(a, bpd * 20)
        cols["compress"] = range_compression(h, l, 2, bpd * 4).astype(float)
        cols["day_rng_atrd"] = (pdl.cur_high - pdl.cur_low) / atr_d
        cols["pd_rng_atrd"] = pd_rng / atr_d
        cols["rv4_over_rv24"] = F._nan_rolling_std(r, 4) / F._nan_rolling_std(r, 24)
        cols["atrd_bp"] = atr_d / c * 1e4
        cols["hour"] = ho
        cols["weekday"] = weekday_of_day(td).astype(float)
        cols["hrs_since_open"] = np.where(ho >= 18, ho - 18, ho + 6)
        cols["d_pdh"] = (c - pdl.prev_high) / atr_d
        cols["d_pdl"] = (c - pdl.prev_low) / atr_d
        cols["pos_pd"] = (c - pdl.prev_low) / (pdl.prev_high - pdl.prev_low)
        cols["pos_pw"] = (c - pwl.prev_low) / (pwl.prev_high - pwl.prev_low)
        cols["pos_cw"] = (c - pwl.cur_low) / (pwl.cur_high - pwl.cur_low)
        cols["pos_pm"] = (c - pml.prev_low) / (pml.prev_high - pml.prev_low)
        cols["d_pwh"] = (c - pwl.prev_high) / atr_d
        cols["d_pwl"] = (c - pwl.prev_low) / atr_d
        r10, r50 = round_number_distances(c, 10.0), round_number_distances(c, 50.0)
        cols["dist_rn10_up"] = r10.dist_above / atr_d
        cols["dist_rn10_dn"] = r10.dist_below / atr_d
        cols["dist_rn50_up"] = r50.dist_above / atr_d
        cols["dist_rn50_dn"] = r50.dist_below / atr_d
        for nm, fq in (("trend_1h", "1h"), ("trend_4h", "4h"), ("trend_1d", "1d")):
            if FREQ_SECONDS[fq] < FREQ_SECONDS[bars.freq]:
                cols[nm] = np.full(n, np.nan)
                continue
            b = on_timeframe(bars, fq, lambda b_: trend_regime(
                b_.mid_c, atr(b_.mid_h, b_.mid_l, b_.mid_c, 14), 20, 5, 0.1))
            cols[nm] = b
        ms = market_structure(h, l, c, 3, 3)
        cols["ms_trend"] = ms.trend.astype(float)
        cols["ms_seq"] = ms.seq_trend.astype(float)
        cols["pd_dir"] = np.sign(pdl.prev_close - pdl.prev_open)
        cols["pw_dir"] = np.sign(pwl.prev_close - pwl.prev_open)
        fv = fair_value_gaps(h, l, c, 0.0, 200, a, 0.0)
        cols["fvg_in_bull"] = fv.in_bull.astype(float)
        cols["fvg_in_bear"] = fv.in_bear.astype(float)
        cols["fvg_bull_dist"] = (c - fv.bull_top) / a
        cols["fvg_bear_dist"] = (fv.bear_bottom - c) / a
        cols["fvg_n_bull"] = fv.n_bull.astype(float)
        cols["fvg_n_bear"] = fv.n_bear.astype(float)
        ob = order_blocks(o, h, l, c, a)
        cols["ob_in_bull"] = ob.in_bull.astype(float)
        cols["ob_in_bear"] = ob.in_bear.astype(float)
        dsp = displacement(o, h, l, c, a)
        cols["disp_last"] = dsp.astype(float)
        cols["disp_cnt8"] = _rsum(dsp.astype(float), 8)
        sw = liquidity_sweeps(h, l, c, pdl.prev_high, pdl.prev_low, a)
        cols["sweep_hi4"] = _rsum(sw.sweep_high.astype(float), 4)
        cols["sweep_lo4"] = _rsum(sw.sweep_low.astype(float), 4)
        for nm, key in (("eur", "eur_c"), ("spx", "spx_c")):
            xc = F._ffill(np.asarray(aux[key], float))
            x1 = np.nan_to_num(F._lag_ret(xc, 1), nan=0.0)
            xsd = rolling_std(x1, bpd * 20)
            cols[f"{nm}_1"] = F._lag_ret(xc, 1) / xsd
            cols[f"{nm}_4"] = F._lag_ret(xc, 4) / (xsd * 2.0)
            first = F._group_first(xc, td)
            cols[f"{nm}_day"] = np.log(xc / first) / (xsd * np.sqrt(bpd))
        cols["eur_corr"] = F._rolling_corr(r, np.nan_to_num(F._lag_ret(
            F._ffill(np.asarray(aux["eur_c"], float)), 1), nan=0.0), bpd * 5)
    X = np.column_stack([np.asarray(cols[k], float) for k in ALL])
    X[~np.isfinite(X)] = np.nan
    return X


_FEAT_CACHE: dict = {}
_SIG_CACHE: dict = {}


def get_features(bars, aux):
    key = F._bars_key(bars)
    if key not in _FEAT_CACHE:
        _FEAT_CACHE.clear()
        _FEAT_CACHE[key] = direct_features(bars, aux)
    return _FEAT_CACHE[key]


def make_model(p):
    kind = p["model"]
    seed = int(p["seed"])
    if kind in ("lgbm_clf", "lgbm_reg"):
        from lightgbm import LGBMClassifier, LGBMRegressor

        cls = LGBMClassifier if kind == "lgbm_clf" else LGBMRegressor
        return cls(
            n_estimators=int(p["n_est"]), learning_rate=float(p["lr"]), num_leaves=int(p["leaves"]),
            min_child_samples=int(p["min_child"]), subsample=0.7, subsample_freq=1,
            colsample_bytree=float(p["colsample"]), reg_lambda=float(p["reg_lambda"]),
            random_state=seed, n_jobs=2, deterministic=True, force_row_wise=True, verbose=-1,
        )  # fmt: skip
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    est = Ridge(alpha=float(p["alpha"])) if kind == "ridge" else LogisticRegression(
        C=1.0 / float(p["alpha"]), max_iter=500)
    return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                         StandardScaler(), est)


class F5Direct(Strategy):
    name = "f5_direct"
    fitted = True
    defaults = {
        "H": 4,  # decision lattice and hold, in bars
        "model": "lgbm_clf",  # lgbm_clf | lgbm_reg | ridge | logit
        "feat": ["ret", "vol", "time", "level", "trend", "smc", "xasset"],
        "top_frac": 0.2,  # trade the most confident share of decisions
        "hist_n": 600,
        "min_hist": 100,
        "gate": None,  # None | "har": additionally require a high HAR-forecast / ATR ratio
        "gate_frac": 0.5,
        "train_stride": 1,
        "retrain_months": 3,
        "min_train": 3000,
        "max_train": 0,
        "pred_start": "2017-01-01",
        "n_est": 120, "lr": 0.03, "leaves": 4, "min_child": 200, "colsample": 0.7,
        "reg_lambda": 10.0, "alpha": 300.0, "seed": 7,
        "ann_vol": 0.10,
        "shuffle_seed": None,
        "long_only": False,
    }  # fmt: skip
    grid = None
    tunable: list[str] = []

    # --------------------------------------------------------------------- core
    def decisions(self, bars: BarData, aux: dict, p: dict):
        """Decision indices, out-of-sample scores, and side (-1/0/+1) per decision."""
        n = len(bars)
        H = int(p["H"])
        X_all = get_features(bars, aux)
        cols = [ALL.index(f) for g in p["feat"] for f in GROUPS[g]]
        X = X_all[:, cols]
        bn = int(FREQ_SECONDS[bars.freq] * NS_PER_SEC)
        lo = np.log(bars.mid_o)
        r = log_returns(bars.mid_c)
        bpd = 86400 // FREQ_SECONDS[bars.freq]
        sd = rolling_std(r, bpd * 20)
        # decision lattice
        slot = bars.ts // (H * bn)
        first = np.ones(n, bool)
        first[1:] = slot[1:] != slot[:-1]
        dec = np.flatnonzero(first)
        # training rows (stride), labels from the next open to the open H bars later
        stride = max(1, int(p["train_stride"]))
        rows = np.arange(0, n, stride)
        end = rows + 1 + H
        known = end < n
        rows, end = rows[known], end[known]
        with np.errstate(all="ignore"):
            ret = lo[end] - lo[rows + 1]
            vsr = np.clip(ret / (sd[rows] * np.sqrt(H)), -3.0, 3.0)
        is_clf = p["model"] in ("lgbm_clf", "logit")
        y = (ret > 0).astype(float) if is_clf else vsr
        ok = np.isfinite(y) & np.isfinite(sd[rows])
        rows, end, y = rows[ok], end[ok], y[ok]
        row_ts_end = bars.ts[end] + bn
        months = int(p["retrain_months"])
        pid = F._period_id(bars.ts[dec], months)
        start_ns = int(np.datetime64(p["pred_start"], "ns").astype(np.int64))
        score = np.full(len(dec), np.nan)
        for q_ in np.unique(pid):
            t_fit = F._period_start_ns(int(q_), months)
            if t_fit < start_ns - months * 31 * NS_PER_DAY:
                continue
            tr = np.flatnonzero(row_ts_end < t_fit)
            if len(tr) < int(p["min_train"]):
                continue
            if int(p["max_train"]) > 0:
                tr = tr[-int(p["max_train"]) :]
            yt = y[tr]
            if p["shuffle_seed"] is not None:
                yt = np.random.default_rng([int(p["shuffle_seed"]), int(q_)]).permutation(yt)
            if is_clf and yt.min() == yt.max():
                continue
            mdl = make_model(p)
            mdl.fit(X[rows[tr]], yt)
            use = np.flatnonzero(pid == q_)
            Xu = X[dec[use]]
            score[use] = (mdl.predict_proba(Xu)[:, 1] - 0.5) if is_clf else mdl.predict(Xu)
        # selection by trailing confidence quantile
        take = np.zeros(len(dec), bool)
        hist: list[float] = []
        ghist: list[float] = []
        tf = float(p["top_frac"])
        hn, mh = int(p["hist_n"]), int(p["min_hist"])
        gv = X_all[dec, ALL.index("har_over_atrd")] if p["gate"] == "har" else None
        in_pred = bars.ts[dec] >= start_ns
        for k in range(len(dec)):
            s = score[k]
            if not np.isfinite(s):
                continue
            gate_ok = True
            if gv is not None:
                if not np.isfinite(gv[k]):
                    continue
                gate_ok = len(ghist) >= mh and gv[k] >= np.quantile(ghist[-hn:], 1 - float(p["gate_frac"]))
                ghist.append(float(gv[k]))
            if gate_ok:
                if len(hist) >= mh and in_pred[k] and abs(s) >= np.quantile(hist[-hn:], 1 - tf):
                    take[k] = True
                hist.append(abs(float(s)))
        side = np.where(take, np.sign(score), 0.0)
        if p["long_only"]:
            side = np.maximum(side, 0.0)
        return dec, score, side

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        n = len(bars)
        key = (F._bars_key(bars), json.dumps(params, sort_keys=True, default=str))
        if key not in _SIG_CACHE:
            if len(_SIG_CACHE) > 200:
                _SIG_CACHE.clear()
            _SIG_CACHE[key] = self.decisions(bars, ctx.aux, params)
        dec, score, side = _SIG_CACHE[key]
        # no new decision may take effect when the next open is in the hour after the 17:00 roll
        bn = int(FREQ_SECONDS[bars.freq] * NS_PER_SEC)
        nxt = local_clock(bars.ts + bn, NY)[0]
        blocked = (nxt >= 17.0) & (nxt < 19.0)
        s_dec = side.copy()
        s_dec[blocked[dec]] = np.nan
        d = np.full(n, np.nan)
        d[dec] = s_dec
        # carry the last decision forward (a blocked decision keeps the previous side)
        idx = np.where(np.isfinite(d), np.arange(n), -1)
        np.maximum.accumulate(idx, out=idx)
        d = np.where(idx >= 0, d[np.maximum(idx, 0)], 0.0)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))
