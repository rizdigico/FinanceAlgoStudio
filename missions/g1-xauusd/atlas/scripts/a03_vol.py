"""Topic 3: volatility. Clustering, intraday seasonality (and a DST clock check), out-of-sample
predictability of next-day and next-session realised volatility from trailing volatility, range
expansion after compression, and the Asian range versus the rest of the day."""

from __future__ import annotations

import numpy as np
import pandas as pd

import common as C

m = C.minute_frame()
d = C.daily_table(m)
f5 = C.tf_frame("XAUUSD", "5m")
f15 = C.tf_frame("XAUUSD", "15m")
f1h = C.tf_frame("XAUUSD", "1h")
rv = C.daily_rv(f5)
d["rv"] = rv.reindex(d.index)
dfull = d[d["full"] & d["rv"].notna()].copy()
dfull["lrv"] = np.log(dfull["rv"])
dfull["lrng"] = np.log(dfull["rng"])
dfull["labs"] = np.log(dfull["ret"].abs().clip(lower=1e-5))

# --------------------------------------------------------------------------- 1. clustering
rows = []
series = {"log realised variance (5m)": dfull["lrv"], "log daily range": dfull["lrng"], "|daily return|": dfull["ret"].abs(),
          "squared daily return": dfull["ret"] ** 2}
for nm, s in series.items():
    for k in (1, 2, 3, 5, 10, 20, 60):
        row = {"series": nm, "lag_days": k}
        for lab_ in ["all"] + C.PLABELS:
            sel = np.ones(len(s), bool) if lab_ == "all" else dfull["period"].values == lab_
            n, rho, t = C.acf_robust(s.values[sel], k)
            key = "" if lab_ == "all" else f"_{lab_}"
            row[f"n{key}"], row[f"rho{key}"], row[f"t{key}"] = n, rho, t
        rows.append(row)
VC = pd.DataFrame(rows)
C.save_table(VC, "t03_vol_clustering_daily", title="Volatility clustering: autocorrelation of daily volatility proxies (robust t)",
             K=[len(VC), 3 * len(VC)], note="Complete trading days; consecutive rows (holiday gaps ignored). Squared returns are dominated by few days, "
             "so their ACF is the least reliable.")
# AR(1) of log RV and half-life
b, t, r2 = C.ols_nw(dfull["lrv"].values[1:], dfull["lrv"].values[:-1], lags=10)
ar1 = b[1]
half = np.log(0.5) / np.log(b[1])

# intraday: seasonally adjusted |15m return| autocorrelation
f15 = f15.copy()
f15["slot"] = f15["ny_min"] // 15
f15["abs"] = f15["ret"].abs()
f15["abs_adj"] = f15["abs"] / f15.groupby("slot")["abs"].transform("mean")
rows = []
for k in (1, 2, 4, 8, 16, 92):
    row = {"lag_15m_bars": k, "approx_lag": f"{k*15} min"}
    for lab_ in ["all"] + C.PLABELS:
        sel = np.ones(len(f15), bool) if lab_ == "all" else f15["period"].values == lab_
        n, rho, t_ = C.acf_robust(f15["abs_adj"].values[sel], k)
        key = "" if lab_ == "all" else f"_{lab_}"
        row[f"n{key}"], row[f"rho{key}"], row[f"t{key}"] = n, rho, t_
    rows.append(row)
VI = pd.DataFrame(rows)
C.save_table(VI, "t03_vol_clustering_intraday", title="Intraday volatility clustering: autocorrelation of seasonally adjusted |15-minute return|",
             K=[len(VI), 3 * len(VI)], note="Absolute return divided by its mean for the same New York 15-minute slot. Lag 92 is about one trading day. "
             "Lags that straddle a market closure pair with NaN-free neighbours only when the chain of bars is complete in the raw index (approximate).")

# --------------------------------------------------------------------------- 2. intraday seasonality, 30-minute slots
f5s = f5[f5["tday"].isin(d.index[d["full"]])].copy()
f5s["slot"] = f5s["ny_min"] // 30
f5s["r2"] = f5s["ret"] ** 2
sl = f5s.groupby(["tday", "slot"])["r2"].sum().unstack("slot")
sl = sl.drop(columns=[c for c in sl.columns if c == 34], errors="ignore")  # 17:00-17:30 NY, closed
share = sl.div(sl.sum(axis=1), axis=0)
nslot = share.shape[1]
rel = share * nslot
month = pd.DatetimeIndex(rel.index).to_period("M").astype(str)
per = C.period_labels(rel.index)
rows = []
for c in rel.columns:
    hh, mm_ = divmod(c * 30, 60)
    row = {"slot_NY": f"{hh:02d}:{mm_:02d}"}
    n_, mu, se, t = C.cluster_mean_t(rel[c].values - 1.0, month.values)
    row["n_days"] = n_
    row["rel_variance_share"] = 1 + mu
    row["t_vs_flat"] = t
    for lab_ in C.PLABELS:
        row[f"rel_{lab_}"] = rel.loc[per == lab_, c].mean()
    # London clock label of the same slot in standard weeks (+5h)
    rows.append(row)
SE_ = pd.DataFrame(rows)
C.save_table(SE_, "t03_intraday_variance_profile",
             title="Intraday variance profile: share of the day's realised variance by New York 30-minute slot (1.0 = flat share)",
             K=[nslot, 3 * nslot],
             note="Slots start at 18:00 NY. The profile is very stable across sub-periods (see rel_* columns).")
prof = np.array([[rel.loc[per == lab_, c].mean() for c in rel.columns] for lab_ in C.PLABELS])
corr_prof = np.corrcoef(prof)

# DST clock check: US data hour 08:30 NY across weeks with 4h vs 5h NY-London offset
noon = m[(m["ny_h"] == 12) & (m["ny_min"] == 12 * 60)].copy()
off = ((noon["ldn_min"] - noon["ny_min"]) % 1440) // 60
offday = pd.Series(off.values, index=pd.DatetimeIndex(noon["tday"].values))
offday = offday[~offday.index.duplicated()]
mis = offday[offday == 4].index
rows = []
for nm, days in [("NY-London offset 5h (usual)", offday[offday == 5].index), ("offset 4h (US on summer time, UK not)", mis)]:
    sub = rel.loc[rel.index.isin(days)]
    rows.append({"days": nm, "n_days": len(sub), "rel_share_NY_08:30": sub[17].mean(), "rel_share_NY_09:30": sub[19].mean(),
                 "rel_share_NY_07:30": sub[15].mean(),
                 "ratio_0830_over_0930": sub[17].mean() / sub[19].mean()})
DST = pd.DataFrame(rows)
C.save_table(DST, "t03_dst_clock_check", title="Clock check: the US-data spike sits at 08:30 New York time whether or not London is 4h or 5h ahead",
             note="If vendor timestamps followed a fixed UTC offset the spike would move one hour against the New York clock in the offset-4h weeks.")

# --------------------------------------------------------------------------- 3. forecasting realised volatility out of sample
dd = dfull.copy().reset_index()
n = len(dd)
lrv = dd["lrv"].values
ex = dd["rv"].values
lam = 0.94
ewma = np.zeros(n)
ewma[0] = ex[0]
for i in range(1, n):
    ewma[i] = lam * ewma[i - 1] + (1 - lam) * ex[i]
rv5 = pd.Series(ex).rolling(5, min_periods=5).mean().values
rv22 = pd.Series(ex).rolling(22, min_periods=22).mean().values
lr5 = np.log(rv5)
lr22 = np.log(rv22)
lrng = dd["lrng"].values
y = np.r_[lrv[1:], np.nan]  # target: next full day's log RV
origin_date = dd["tday"].values
feat = {"naive_1d": lrv, "ewma094": np.log(ewma), "mean_5d": lr5, "mean_22d": lr22}
X_har = np.column_stack([lrv, lr5, lr22])
X_har2 = np.column_stack([lrv, lr5, lr22, lrng])
start = int(np.searchsorted(origin_date, np.datetime64("2017-01-01")))
fc = {k: np.full(n, np.nan) for k in ["expanding_mean", "naive_1d", "ewma094", "mean_5d", "mean_22d", "HAR", "HAR+range"]}
coef = None
for t0 in range(start, n - 1):
    # forecast origin t0: targets known for rows <= t0-1 (their target day is <= t0)
    tr = np.arange(22, t0)  # rows with valid 22d mean
    fc["expanding_mean"][t0] = np.nanmean(y[:t0])
    for k, v in feat.items():
        fc[k][t0] = v[t0]
    if (t0 - start) % 21 == 0 or coef is None:
        Z = np.column_stack([np.ones(len(tr)), X_har[tr]])
        coef = np.linalg.lstsq(Z, y[tr], rcond=None)[0]
        Z2 = np.column_stack([np.ones(len(tr)), X_har2[tr]])
        coef2 = np.linalg.lstsq(Z2, y[tr], rcond=None)[0]
    fc["HAR"][t0] = coef[0] + X_har[t0] @ coef[1:]
    fc["HAR+range"][t0] = coef2[0] + X_har2[t0] @ coef2[1:]
eval_idx = np.arange(start, n - 1)
yt = y[eval_idx]
base_e = yt - fc["expanding_mean"][eval_idx]
yper = C.period_labels(pd.DatetimeIndex(origin_date[eval_idx]))
# in this table "naive"/"mean" forecasts are in log-RV level but biased (log of mean > mean of logs): also report bias-corrected
rows = []
for k in ["expanding_mean", "naive_1d", "ewma094", "mean_5d", "mean_22d", "HAR", "HAR+range"]:
    f = fc[k][eval_idx]
    # level-calibrated version: add the mean in-sample bias from the first half of the evaluation window? keep raw and also
    # a calibrated variant that regresses y on the forecast with expanding OLS (Mincer-Zarnowitz) - raw only here
    e = yt - f
    row = {"model": k}
    for lab_ in ["all", "2017", "2018-19", "2020-21"]:
        if lab_ == "all":
            sel = np.ones(len(yt), bool)
        elif lab_ == "2017":
            sel = pd.DatetimeIndex(origin_date[eval_idx]).year == 2017
        else:
            sel = yper == lab_
        r2 = 1 - np.sum(e[sel] ** 2) / np.sum(base_e[sel] ** 2)
        key = "" if lab_ == "all" else f"_{lab_}"
        row[f"n{key}"] = int(sel.sum())
        row[f"R2_oos{key}"] = r2
        if k != "expanding_mean":
            dl = base_e[sel] ** 2 - e[sel] ** 2
            row[f"t_DM{key}"] = C.nw_mean_t(dl, lags=10)[3]
    rows.append(row)
FV = pd.DataFrame(rows)
C.save_table(FV, "t03_forecast_next_day_vol", title="Out-of-sample forecast of next trading day's log realised variance (benchmark: expanding mean of log RV)",
             K=[len(FV) - 1, 3 * (len(FV) - 1)],
             note="R2_oos = 1 - SSE(model)/SSE(expanding mean). Origins 2017-01 .. 2021-12 (training window grows from 2015; HAR coefficients refit every 21 days). "
             "t_DM = Diebold-Mariano style t of the squared-error difference vs the benchmark (Newey-West, 10 lags). Raw log forecasts of "
             "naive/EWMA/trailing means carry a level bias, which lowers their R2; HAR re-estimates the level.")
pd.DataFrame({"tday": pd.DatetimeIndex(origin_date[eval_idx]), "pred_log_rv_next_day": fc["HAR"][eval_idx], "actual_log_rv_next_day": yt,
              "next_day_tday": pd.DatetimeIndex(origin_date[eval_idx + 1])}).to_csv(C.TABLES / "har_oos_forecast.csv", index=False)
# R2 in variance levels for HAR vs naive
lev = np.exp(fc["HAR"][eval_idx]) * np.mean(np.exp(yt - fc["HAR"][eval_idx]))
act = np.exp(yt)
benchlev = np.exp(fc["expanding_mean"][eval_idx]) * np.mean(np.exp(yt - fc["expanding_mean"][eval_idx]))
r2_lev = 1 - np.sum((act - lev) ** 2) / np.sum((act - benchlev) ** 2)
mz_b, mz_t, mz_r2 = C.ols_nw(yt, fc["HAR"][eval_idx], lags=10)

# next-session
f5s2 = f5s[f5s["sess"].isin(C.SESSIONS)].copy()
f5s2["r2"] = f5s2["ret"] ** 2
f5s2["ok"] = f5s2["ret"].notna()
sg = f5s2.groupby(["tday", "sess"], observed=True).agg(rv=("r2", "sum"), cnt=("ok", "sum")).reset_index()
exp_cnt = {"roll": 24, "asia": 70, "london": 55, "overlap": 48, "nypm": 60}
sg = sg[sg.apply(lambda r: r["cnt"] >= 0.8 * (12 * {"roll": 2, "asia": 5.5, "london": 4.5, "overlap": 4, "nypm": 5}[r["sess"]]), axis=1)]
SV = sg.pivot(index="tday", columns="sess", values="rv").reindex(dd["tday"])
SV.index = pd.DatetimeIndex(SV.index)
lSV = np.log(SV)
prev_day_lrv = pd.Series(lrv, index=SV.index).shift(1)
prev_sess = {"asia": "roll", "london": "asia", "overlap": "london", "nypm": "overlap"}
rows = []
for s_ in ["asia", "london", "overlap", "nypm"]:
    ys = lSV[s_].values
    x_prev_day = prev_day_lrv.values
    x_same_5 = np.log(SV[s_].shift(1).rolling(5, min_periods=3).mean()).values
    x_same_1 = lSV[s_].shift(1).values
    x_pre = lSV[prev_sess[s_]].values
    X = np.column_stack([x_prev_day, x_same_5, x_pre])
    pred = {k: np.full(n, np.nan) for k in ["seasonal_mean", "same_session_yesterday", "same_session_5d_mean", "OLS(prev day, same session 5d, preceding session)"]}
    coef = None
    for t0 in range(start, n):
        tr = np.where(np.isfinite(ys[:t0]) & np.all(np.isfinite(X[:t0]), axis=1))[0]
        if len(tr) < 300:
            continue
        pred["seasonal_mean"][t0] = np.nanmean(ys[:t0])
        pred["same_session_yesterday"][t0] = x_same_1[t0]
        pred["same_session_5d_mean"][t0] = x_same_5[t0]
        if (t0 - start) % 21 == 0 or coef is None:
            Z = np.column_stack([np.ones(len(tr)), X[tr]])
            coef = np.linalg.lstsq(Z, ys[tr], rcond=None)[0]
        if np.all(np.isfinite(X[t0])):
            pred["OLS(prev day, same session 5d, preceding session)"][t0] = coef[0] + X[t0] @ coef[1:]
    idx = np.arange(start, n)
    ok = np.isfinite(ys[idx])
    for k in pred:
        ok &= np.isfinite(pred[k][idx])
    idx = idx[ok]
    ytt = ys[idx]
    be = ytt - pred["seasonal_mean"][idx]
    per_i = C.period_labels(pd.DatetimeIndex(dd["tday"].values[idx]))
    yr_i = pd.DatetimeIndex(dd["tday"].values[idx]).year
    for k in pred:
        e = ytt - pred[k][idx]
        row = {"session": s_, "model": k}
        for lab_ in ["all", "2017", "2018-19", "2020-21"]:
            sel = np.ones(len(idx), bool) if lab_ == "all" else (yr_i == 2017 if lab_ == "2017" else per_i == lab_)
            key = "" if lab_ == "all" else f"_{lab_}"
            row[f"n{key}"] = int(sel.sum())
            row[f"R2_oos{key}"] = 1 - np.sum(e[sel] ** 2) / np.sum(be[sel] ** 2)
            if k != "seasonal_mean":
                row[f"t_DM{key}"] = C.nw_mean_t(be[sel] ** 2 - e[sel] ** 2, lags=10)[3]
        rows.append(row)
FS = pd.DataFrame(rows)
C.save_table(FS, "t03_forecast_next_session_vol", title="Out-of-sample forecast of a session's log realised variance, information set = start of that session",
             K=[int((FS["model"] != "seasonal_mean").sum()), 3 * int((FS["model"] != "seasonal_mean").sum())],
             note="Benchmark: expanding mean of that session's log RV (a pure seasonal constant). 'preceding session' = the session just before on the same day "
             "(roll->asia, asia->london, london->overlap, overlap->nypm). Origins 2017-2021.")

# --------------------------------------------------------------------------- 4. range expansion after compression
dr = dfull[["rng", "period"]].copy()
dr["rng_bps"] = 1e4 * dr["rng"]
dr["ma20_prev"] = dr["rng_bps"].shift(1).rolling(20, min_periods=15).mean()  # excludes today
dr["ratio"] = dr["rng_bps"] / dr["ma20_prev"]
dr["ma20_incl"] = dr["rng_bps"].rolling(20, min_periods=15).mean()
dr["next_ratio"] = dr["rng_bps"].shift(-1) / dr["ma20_incl"]
dr["next_rng"] = dr["rng_bps"].shift(-1)
dr["nr7"] = dr["rng_bps"] == dr["rng_bps"].rolling(7).min()
dr["comp60"] = dr["ratio"] <= 0.6
dr["comp"] = np.where(dr["comp60"], "range <= 60% of 20d avg", "other days")
dr["month"] = dr.index.to_period("M").astype(str)
rows = []
for nm, flag in [("NR7 (narrowest range of last 7 days)", dr["nr7"]), ("range <= 60% of previous 20-day average", dr["comp60"])]:
    for lab_ in ["all"] + C.PLABELS:
        sel = np.ones(len(dr), bool) if lab_ == "all" else dr["period"].values == lab_
        a = dr.loc[sel & flag.values & dr["next_ratio"].notna().values, "next_ratio"]
        b_ = dr.loc[sel & ~flag.values & dr["next_ratio"].notna().values, "next_ratio"]
        diff = a.mean() - b_.mean()
        se = np.sqrt(a.var(ddof=1) / len(a) + b_.var(ddof=1) / len(b_)) if len(a) > 2 else np.nan
        rows.append({"compression": nm, "period": lab_, "n_events": len(a), "next_range_over_20d_avg_after": a.mean(),
                     "same_after_other_days": b_.mean(), "diff": diff, "t_diff": diff / se,
                     "P(next range > 20d avg) after": (a > 1).mean(), "P(...) other days": (b_ > 1).mean()})
RC = pd.DataFrame(rows)
C.save_table(RC, "t03_range_expansion", title="Range expansion after compression: next day's range relative to the 20-day average range",
             K=[len(RC) // 4 * 2, len(RC)],
             note="Compression is defined from the day's own range (fixed rules, not tuned). Whether compression carries information beyond ordinary "
             "volatility persistence is tested next (regression table).")
# regression: log next range on log range, log ma20 and the compression dummies
sub = dr.dropna(subset=["next_rng", "ma20_prev", "ma20_incl"]).copy()
Xreg = np.column_stack([np.log(sub["rng_bps"]), np.log(sub["ma20_incl"]), sub["nr7"].astype(float), sub["comp60"].astype(float)])
b, t, r2 = C.ols_nw(np.log(sub["next_rng"].values), Xreg, lags=5)
RG = pd.DataFrame({"term": ["const", "log range today", "log 20d avg range", "NR7 dummy", "range<=60% dummy"], "coef": b, "t_NW": t})
RG["note"] = f"dependent: log next-day range; n={len(sub)}; R2={r2:.3f}"
C.save_table(RG, "t03_range_expansion_regression", title="Does compression add information beyond volatility persistence? (log next-day range regression)", K=2)

# intraday: three quiet hours then next hour
h1 = f1h[f1h["tday"].isin(d.index[d["full"]]) & (f1h["sess"] != "close")].copy()
h1["rng_bps"] = 1e4 * (h1["h"] - h1["l"]) / h1["c"]
h1["seas"] = h1.groupby("ny_h")["rng_bps"].transform(lambda x: x.shift(1).rolling(60, min_periods=30).mean())
h1["rel"] = h1["rng_bps"] / h1["seas"]
dtm = np.diff(h1.index.asi8, prepend=0) / 3.6e12
contig = pd.Series(dtm == 1.0, index=h1.index)
h1["quiet3"] = h1["rel"].rolling(3).mean().shift(1)
h1["chain_ok"] = contig.rolling(3).sum().shift(1) == 3
h1["month"] = h1.index.to_period("M").astype(str)
x = h1.dropna(subset=["rel", "quiet3"])
x = x[x["chain_ok"]]
rows = []
for lab_ in ["all"] + C.PLABELS:
    s_ = x if lab_ == "all" else x[x["period"] == lab_]
    q = s_[s_["quiet3"] < 0.8]["rel"]
    o = s_[s_["quiet3"] >= 0.8]["rel"]
    diff = q.mean() - o.mean()
    se = np.sqrt(q.var(ddof=1) / len(q) + o.var(ddof=1) / len(o))
    rows.append({"period": lab_, "n_after_quiet": len(q), "next_hour_range_vs_seasonal_after_quiet": q.mean(), "after_other_hours": o.mean(),
                 "diff": diff, "t_diff": diff / se})
RH = pd.DataFrame(rows)
C.save_table(RH, "t03_range_expansion_hourly", title="Hourly: next hour's range (relative to its seasonal mean) after three consecutive quiet hours (mean relative range < 0.8)",
             K=[1, 4], note="t_diff treats hours as independent (overstates significance: volatility clusters); read it as an upper bound.")

# --------------------------------------------------------------------------- 5. Asian range vs the rest of the day
mm = m[m["tday"].isin(d.index[d["full"]])].copy()
mm["asia_win"] = (mm["mins"] >= 120) & (mm["mins"] < 540)  # 20:00 - 03:00 NY
mm["rest"] = mm["mins"] >= 540
ga = mm[mm["asia_win"]].groupby("tday").agg(ah=("h", "max"), al=("l", "min"), ao=("o", "first"), ac=("c", "last"))
gr = mm[mm["rest"]].groupby("tday").agg(rh=("h", "max"), rl=("l", "min"), rc=("c", "last"), ro=("o", "first"))
A = ga.join(gr, how="inner").join(d[["atr14", "atr14_bps", "c", "period", "o", "h", "l"]], how="left")
A["asia_rng"] = A["ah"] - A["al"]
A["rest_rng"] = A["rh"] - A["rl"]
A["asia_atr"] = A["asia_rng"] / A["atr14"]
A["rest_atr"] = A["rest_rng"] / A["atr14"]
A["broke_high"] = A["rh"] > A["ah"]
A["broke_low"] = A["rl"] < A["al"]
A["broke_both"] = A["broke_high"] & A["broke_low"]
A["broke_none"] = ~A["broke_high"] & ~A["broke_low"]
A["close_above"] = A["rc"] > A["ah"]
A["close_below"] = A["rc"] < A["al"]
A = A.dropna(subset=["atr14", "asia_atr", "rest_atr"])
A = A[A["asia_rng"] > 0]
A["q"] = pd.qcut(A["asia_atr"], 5, labels=False)
rows = []
for q in range(5):
    s_ = A[A["q"] == q]
    row = {"asia_range_quintile": q + 1, "n": len(s_), "asia_range_over_ATR14": s_["asia_atr"].mean(),
           "rest_of_day_range_over_ATR14": s_["rest_atr"].mean(), "rest_over_asia_range": (s_["rest_rng"] / s_["asia_rng"]).median(),
           "P(breaks Asian high or low)": 1 - s_["broke_none"].mean(), "P(breaks both)": s_["broke_both"].mean(),
           "P(closes above Asian high)": s_["close_above"].mean(), "P(closes below Asian low)": s_["close_below"].mean()}
    n_, mu, se, t = C.cluster_mean_t(s_["rest_atr"].values - A["rest_atr"].mean(), s_.index.to_period("M").astype(str).values)
    row["t_rest_vs_all"] = t
    for lab_ in C.PLABELS:
        row[f"rest_ATR_{lab_}"] = s_.loc[s_["period"] == lab_, "rest_atr"].mean()
    rows.append(row)
AQ = pd.DataFrame(rows)
C.save_table(AQ, "t03_asia_range_quintiles", title="Asian range (20:00-03:00 NY, fixed) in ATR units and the rest of the trading day (03:00-17:00 NY)",
             K=5, note="Quintiles of Asian range / ATR14 (cut points from the whole discovery sample, a descriptive split). ATR14 = mean daily true range "
             "of the previous 14 completed days (causal). t_rest_vs_all compares rest-of-day range/ATR with the all-days mean (month-clustered).")
Ay = np.log(A["rest_atr"].values)
rows = []
for lab_ in ["all"] + C.PLABELS:
    s_ = A if lab_ == "all" else A[A["period"] == lab_]
    Xr = np.column_stack([np.log(s_["asia_atr"].values), np.log(s_["atr14_bps"].values)])
    b, t, r2 = C.ols_nw(np.log(s_["rest_atr"].values), Xr[:, 0], lags=5)
    b2, t2, r22 = C.ols_nw(np.log(s_["rest_atr"].values), Xr, lags=5)
    cr = np.corrcoef(np.log(s_["asia_atr"].values), np.log(s_["rest_atr"].values))[0, 1]
    rows.append({"period": lab_, "n": len(s_), "corr(log asia range, log rest-of-day range)": cr, "slope_simple": b[1], "t_simple": t[1],
                 "R2_simple": r2, "slope_controlling_ATR": b2[1], "t_controlling_ATR": t2[1]})
AR = pd.DataFrame(rows)
C.save_table(AR, "t03_asia_range_regression", title="log(rest-of-day range / ATR14) on log(Asian range / ATR14), with and without log ATR14 in bps", K=[1, 4])
# direction: does the Asian move predict the day's direction after Asia?
A["asia_move"] = np.log(A["ac"] / A["ao"])
A["rest_move"] = np.log(A["rc"] / A["ro"])
u, v = A["asia_move"].values - A["asia_move"].mean(), A["rest_move"].values - A["rest_move"].mean()
den = np.sqrt(np.sum(u * u) * np.sum(v * v))
dir_corr = np.sum(u * v) / den
dir_t = dir_corr / (np.sqrt(np.sum(u * u * v * v)) / den)
A.to_csv(C.TABLES / "asia_range_by_day.csv")

summ = pd.DataFrame([
    {"stat": "AR(1) coefficient of daily log RV", "value": ar1},
    {"stat": "half-life of a log-RV shock (days), AR(1)", "value": half},
    {"stat": "HAR forecast: R2 in variance levels (OOS, vs expanding mean)", "value": r2_lev},
    {"stat": "HAR forecast: Mincer-Zarnowitz slope (OOS)", "value": mz_b[1]},
    {"stat": "HAR forecast: Mincer-Zarnowitz R2 (OOS, log)", "value": mz_r2},
    {"stat": "corr(Asia move 20-03 NY, rest-of-day move 03-17 NY)", "value": dir_corr},
    {"stat": "  robust t of that correlation", "value": dir_t},
    {"stat": "corr of variance profile 2015-17 vs 2018-19", "value": corr_prof[0, 1]},
    {"stat": "corr of variance profile 2015-17 vs 2020-21", "value": corr_prof[0, 2]},
    {"stat": "corr of variance profile 2018-19 vs 2020-21", "value": corr_prof[1, 2]},
])
C.save_table(summ, "t03_summary_stats", title="Volatility: summary statistics quoted in the text")
print("a03 done")
for nm_, df_ in [("VC", VC), ("VI", VI), ("DST", DST), ("FV", FV), ("FS", FS), ("RC", RC), ("RG", RG), ("RH", RH), ("AQ", AQ), ("AR", AR), ("summ", summ)]:
    print(nm_)
    print(df_.round(3).to_string())
print(SE_.round(2).to_string())
