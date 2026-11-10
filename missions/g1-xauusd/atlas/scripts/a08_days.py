"""Topic 8: day-level regimes.

Day = trading day (18:00 NY to 17:00 NY).  Efficiency = |close - open| / (high - low).  PRE-DEFINED classes (fixed before looking):
  trend day   efficiency >= 0.50
  range day   efficiency <= 0.25
  mixed       otherwise
A robustness split with 0.60 / 0.20 is reported for the base rates only.  Information sets: end of the Asian window (03:00 NY; Asian
range = 20:00-03:00 NY) and anything known at the previous close (prior day's type, volatility regime, weekday, opening gap).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

import common as C

rng = np.random.default_rng(C.SEED)
m = C.minute_frame()
d = C.daily_table(m)
f5 = C.tf_frame("XAUUSD", "5m")
rv = C.daily_rv(f5)
reg = C.causal_regime(rv)

D = d[d["full"]].copy()
D["rng_p"] = D["h"] - D["l"]
D["eff"] = (D["c"] - D["o"]).abs() / D["rng_p"]
D["dir"] = np.sign(D["c"] - D["o"])
D["type"] = np.where(D["eff"] >= 0.5, "trend", np.where(D["eff"] <= 0.25, "range", "mixed"))
D["type_alt"] = np.where(D["eff"] >= 0.6, "trend", np.where(D["eff"] <= 0.2, "range", "mixed"))
D["rng_atr"] = D["rng_p"] / D["atr14"]
D["regime"] = reg.reindex(D.index)
# Asian window information (known at 03:00 NY)
mm = m[m["tday"].isin(D.index)]
asia = mm[(mm["mins"] >= 120) & (mm["mins"] < 540)].groupby("tday").agg(ah=("h", "max"), al=("l", "min"), ao=("o", "first"), ac=("c", "last"), an=("c", "size"))
onr = mm[mm["mins"] < 540].groupby("tday").agg(oh=("h", "max"), ol=("l", "min"))
D = D.join(asia).join(onr)
D = D[D["an"] >= 300]
D["asia_rng_atr"] = (D["ah"] - D["al"]) / D["atr14"]
D["on_rng_atr"] = (D["oh"] - D["ol"]) / D["atr14"]
D["asia_move_atr"] = (D["ac"] - D["ao"]) / D["atr14"]
D["asia_eff"] = (D["ac"] - D["ao"]).abs() / (D["ah"] - D["al"])
D["gap_bps"] = 1e4 * D["gap"]
D["prev_type"] = D["type"].shift(1)
D["prev_eff"] = D["eff"].shift(1)
D["prev_rng_atr"] = D["rng_atr"].shift(1)
D["prev_dir"] = D["dir"].shift(1)
D["asia_close_vs_open_to_day_dir"] = np.sign(D["ac"] - D["o"])
D = D.dropna(subset=["atr14", "asia_rng_atr", "prev_eff"])
D["trend"] = (D["type"] == "trend").astype(float)
D["rangeday"] = (D["type"] == "range").astype(float)
D["month"] = D.index.to_period("M").astype(str)

# ------------------------------------------------------------------------ base rates
rows = []
for lab_ in ["all"] + C.PLABELS:
    x = D if lab_ == "all" else D[D["period"] == lab_]
    row = {"period": lab_, "days": len(x)}
    for t_ in ["trend", "mixed", "range"]:
        row[f"P({t_})"] = (x["type"] == t_).mean()
    for t_ in ["trend", "mixed", "range"]:
        row[f"P({t_}) alt 0.6/0.2"] = (x["type_alt"] == t_).mean()
    row["mean_efficiency"] = x["eff"].mean()
    row["mean_range_over_ATR14"] = x["rng_atr"].mean()
    row["P(trend day closes up | trend)"] = (x.loc[x["type"] == "trend", "dir"] > 0).mean()
    rows.append(row)
# random-walk references: driftless Gaussian walks with 276 five-minute steps a day, 20,000 simulated days; (a) constant volatility,
# (b) volatility following the empirical intraday variance profile (30-minute NY slots from t03, ordered from the 18:00 NY start)
prof = pd.read_csv(C.TABLES / "t03_intraday_variance_profile.csv")
mins_of = prof["slot_NY"].str.slice(0, 2).astype(int) * 60 + prof["slot_NY"].str.slice(3, 5).astype(int)
prof = prof.assign(order=(mins_of - 18 * 60) % 1440).sort_values("order")
step_var = np.repeat(prof["rel_variance_share"].values / 6.0, 6)[:276]
step_var = step_var / step_var.mean()
for nm_, sv in [("random-walk reference (constant volatility)", np.ones(276)), ("random-walk reference (empirical intraday volatility profile)", step_var)]:
    walk = np.cumsum(rng.standard_normal((20000, 276)) * np.sqrt(sv), axis=1)
    walk = np.concatenate([np.zeros((20000, 1)), walk], axis=1)
    eff_rw = np.abs(walk[:, -1]) / (walk.max(axis=1) - walk.min(axis=1))
    rows.append({"period": nm_, "days": 20000, "P(trend)": (eff_rw >= 0.5).mean(), "P(mixed)": ((eff_rw > 0.25) & (eff_rw < 0.5)).mean(),
                 "P(range)": (eff_rw <= 0.25).mean(), "P(trend) alt 0.6/0.2": (eff_rw >= 0.6).mean(), "P(mixed) alt 0.6/0.2": ((eff_rw > 0.2) & (eff_rw < 0.6)).mean(),
                 "P(range) alt 0.6/0.2": (eff_rw <= 0.2).mean(), "mean_efficiency": eff_rw.mean()})
BR = pd.DataFrame(rows)
C.save_table(BR, "t08_base_rates", title="Day types: base rates (trend: efficiency >= 0.5, range: <= 0.25; alt split 0.6 / 0.2)",
             note="The last two rows simulate driftless Gaussian random walks (276 five-minute steps a day) to show what these classes would give by chance, with constant volatility and with gold's intraday volatility profile.")

# ------------------------------------------------------------------------ predictors
p0 = D["trend"].mean()
q0 = D["rangeday"].mean()


def qbins(s, nb=5):
    return pd.qcut(s, nb, labels=[f"Q{i+1}" for i in range(nb)])


D["q_asia_rng"] = qbins(D["asia_rng_atr"])
D["q_on_rng"] = qbins(D["on_rng_atr"])
D["q_asia_abs_move"] = qbins(D["asia_move_atr"].abs())
D["q_asia_eff"] = qbins(D["asia_eff"], 3)
D["q_prev_eff"] = qbins(D["prev_eff"], 3)
D["q_prev_rng"] = qbins(D["prev_rng_atr"])
D["q_gap"] = qbins(D["gap_bps"].abs(), 5)
D["wdn"] = D["wd"].map({0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri"})
D["regime_s"] = D["regime"].astype(object)
preds = [("Asian range / ATR14 (20-03 NY)", "q_asia_rng"), ("Overnight range 18-03 NY / ATR14", "q_on_rng"), ("|Asian net move| / ATR14", "q_asia_abs_move"),
         ("Asian efficiency |net|/range", "q_asia_eff"), ("prior day type", "prev_type"), ("prior day efficiency", "q_prev_eff"), ("prior day range / ATR14", "q_prev_rng"),
         ("trailing vol regime (causal)", "regime_s"), ("weekday", "wdn"), ("|opening gap| after the roll", "q_gap")]
rows = []
for pname, col in preds:
    levels = sorted([v for v in D[col].dropna().unique()], key=lambda v: str(v))
    if col == "wdn":
        levels = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    if col == "regime_s":
        levels = ["low", "mid", "high"]
    for lv in levels:
        x = D[D[col] == lv]
        if len(x) < 30:
            continue
        z = (x["trend"].mean() - p0) / np.sqrt(p0 * (1 - p0) / len(x))
        zr = (x["rangeday"].mean() - q0) / np.sqrt(q0 * (1 - q0) / len(x))
        row = {"predictor": pname, "bin": str(lv), "n": len(x), "P(trend)": x["trend"].mean(), "z_trend": z, "P(range)": x["rangeday"].mean(), "z_range": zr,
               "mean_eff": x["eff"].mean(), "mean_range_ATR": x["rng_atr"].mean()}
        for lab_ in C.PLABELS:
            xs = x[x["period"] == lab_]
            p0s = D.loc[D["period"] == lab_, "trend"].mean()
            row[f"P(trend)_{lab_}"] = xs["trend"].mean() if len(xs) else np.nan
            row[f"z_{lab_}"] = (xs["trend"].mean() - p0s) / np.sqrt(p0s * (1 - p0s) / len(xs)) if len(xs) > 10 else np.nan
        rows.append(row)
PR = pd.DataFrame(rows)
Kp = len(PR)
C.save_table(PR, "t08_day_type_predictors", title="What known by 03:00 NY (or the previous close) changes the probability of a trend day / range day?",
             K=[Kp, 3 * Kp],
             note=f"Base rates (all days): P(trend)={p0:.3f}, P(range)={q0:.3f}. z = (bin rate - base rate)/sqrt(base(1-base)/n) (binomial; days treated as independent). "
             "Quintile/tercile cut points are taken from the whole discovery sample (a descriptive split). Bins of one predictor are not independent cells.")

# transition matrix
rows = []
for lab_ in ["all"] + C.PLABELS:
    x = D if lab_ == "all" else D[D["period"] == lab_]
    ct = pd.crosstab(x["prev_type"], x["type"], normalize="index")
    cnt = pd.crosstab(x["prev_type"], x["type"])
    chi2, p, dof, _ = stats.chi2_contingency(cnt)
    for pt in ["trend", "mixed", "range"]:
        rows.append({"period": lab_, "prior day": pt, "n": int(cnt.loc[pt].sum()), "P(trend today)": ct.loc[pt, "trend"], "P(mixed today)": ct.loc[pt, "mixed"],
                     "P(range today)": ct.loc[pt, "range"], "chi2_p_all_rows": p})
TM = pd.DataFrame(rows)
C.save_table(TM, "t08_type_transitions", title="Does today's type depend on yesterday's type? (transition probabilities; chi-square p for independence)", K=[1, 4])

# direction: does the Asian move predict the day's direction?
rows = []
D["asia_dir"] = np.sign(D["asia_move_atr"])
D["day_dir_after_asia"] = np.sign(D["c"] - D["ac"])
for lv in ["Q1", "Q2", "Q3", "Q4", "Q5"]:
    x = D[D["q_asia_abs_move"] == lv]
    same = (x["asia_dir"] == x["day_dir_after_asia"]).astype(float)
    n_, mu, se, t = C.cluster_mean_t(same.values - 0.5)
    ret_after = 1e4 * np.log(x["c"] / x["ac"]) * x["asia_dir"]
    n2, mu2, se2, t2 = C.cluster_mean_t(ret_after.values)
    row = {"|Asian move| quintile": lv, "n": len(x), "mean_|asian move|_ATR": x["asia_move_atr"].abs().mean(), "P(rest of day moves with Asia)": 0.5 + mu, "t_vs_50%": t,
           "mean rest-of-day return in Asian direction (bps)": mu2, "t": t2}
    for lab_ in C.PLABELS:
        xs = x[x["period"] == lab_]
        row[f"P_same_{lab_}"] = (xs["asia_dir"] == xs["day_dir_after_asia"]).mean()
        row[f"bps_{lab_}"] = (1e4 * np.log(xs["c"] / xs["ac"]) * xs["asia_dir"]).mean()
    rows.append(row)
DR = pd.DataFrame(rows)
C.save_table(DR, "t08_asia_direction", title="Does the direction of the Asian-session move (20:00-03:00 NY) predict the direction of 03:00-17:00 NY?", K=[5, 15])

# ------------------------------------------------------------------------ out-of-sample predictability of day type
feat_cols = ["lasia", "lon", "abs_asia", "asia_eff", "prev_eff", "lprev_rng", "regime_num", "gapabs"]
X = pd.DataFrame(index=D.index)
X["lasia"] = np.log(D["asia_rng_atr"])
X["lon"] = np.log(D["on_rng_atr"])
X["abs_asia"] = D["asia_move_atr"].abs()
X["asia_eff"] = D["asia_eff"]
X["prev_eff"] = D["prev_eff"]
X["lprev_rng"] = np.log(D["prev_rng_atr"])
X["regime_num"] = D["regime"].map({"low": 0, "mid": 1, "high": 2}).astype(float)
X["gapabs"] = D["gap_bps"].abs()
for w in range(4):
    X[f"wd{w}"] = (D["wd"] == w).astype(float)
X = X.dropna()
Dx = D.loc[X.index]
yrs = X.index.year
rows = []
pred_store = {}
for target, col in [("trend day", "trend"), ("range day", "rangeday")]:
    y = Dx[col].values
    p_oos = np.full(len(X), np.nan)
    base_p = np.full(len(X), np.nan)
    for yr in range(2017, 2022):
        tr = yrs < yr
        te = yrs == yr
        mu, sd = X[tr].mean(), X[tr].std().replace(0, 1)
        clf = LogisticRegression(C=0.5, max_iter=500)
        clf.fit(((X[tr] - mu) / sd).values, y[tr])
        p_oos[te] = clf.predict_proba(((X[te] - mu) / sd).values)[:, 1]
        base_p[te] = y[tr].mean()
    pred_store[target] = (p_oos, base_p, y)
    for lab_, sel in [("2017-21 (all OOS)", yrs >= 2017), ("2017", yrs == 2017), ("2018-19", (yrs >= 2018) & (yrs <= 2019)), ("2020-21", yrs >= 2020)]:
        s = sel & np.isfinite(p_oos)
        auc = roc_auc_score(y[s], p_oos[s])
        # bootstrap CI for the AUC
        idx = np.flatnonzero(s)
        bs = []
        for _ in range(400):
            r = rng.choice(idx, size=len(idx), replace=True)
            if y[r].min() == y[r].max():
                continue
            bs.append(roc_auc_score(y[r], p_oos[r]))
        lo, hi = np.percentile(bs, [2.5, 97.5])
        brier = np.mean((p_oos[s] - y[s]) ** 2)
        brier0 = np.mean((base_p[s] - y[s]) ** 2)
        top = np.quantile(p_oos[s], 0.8)
        rows.append({"target": target, "OOS sample": lab_, "n_days": int(s.sum()), "base rate": y[s].mean(), "AUC": auc, "AUC_ci_lo": lo, "AUC_ci_hi": hi,
                     "Brier skill vs base rate": 1 - brier / brier0, "P(event | top-20% forecast)": y[s][p_oos[s] >= top].mean(),
                     "P(event | bottom-20% forecast)": y[s][p_oos[s] <= np.quantile(p_oos[s], 0.2)].mean()})
OOS = pd.DataFrame(rows)
C.save_table(OOS, "t08_day_type_oos", title="Out-of-sample forecast of trend / range days from information known at 03:00 NY (expanding-window logistic regression, refit each year)",
             K=[len(OOS), len(OOS)],
             note="Features: Asian range and overnight range (log, ATR units), |Asian move|, Asian efficiency, prior-day efficiency and range, volatility regime rank, opening gap, weekday dummies. "
             "AUC 0.5 = no skill. 95% interval from 400 day-resampling bootstraps (ignores serial dependence).")
# range / ATR OOS R2
y_r = np.log(Dx["rng_atr"].values)
pred = np.full(len(X), np.nan)
base = np.full(len(X), np.nan)
for yr in range(2017, 2022):
    tr = yrs < yr
    te = yrs == yr
    mu, sd = X[tr].mean(), X[tr].std().replace(0, 1)
    Z = np.column_stack([np.ones(tr.sum()), ((X[tr] - mu) / sd).values])
    b = np.linalg.lstsq(Z, y_r[tr], rcond=None)[0]
    pred[te] = np.column_stack([np.ones(te.sum()), ((X[te] - mu) / sd).values]) @ b
    base[te] = y_r[tr].mean()
rr = []
for lab_, sel in [("2017-21 (all OOS)", yrs >= 2017), ("2017", yrs == 2017), ("2018-19", (yrs >= 2018) & (yrs <= 2019)), ("2020-21", yrs >= 2020)]:
    s = sel & np.isfinite(pred)
    e1 = y_r[s] - pred[s]
    e0 = y_r[s] - base[s]
    rr.append({"OOS sample": lab_, "n_days": int(s.sum()), "R2_oos log(range/ATR14)": 1 - np.sum(e1**2) / np.sum(e0**2),
               "t_DM": C.nw_mean_t(e0**2 - e1**2, lags=5)[3]})
RR = pd.DataFrame(rr)
C.save_table(RR, "t08_day_range_oos", title="Out-of-sample R-squared for log(day range / ATR14) from the same 03:00 NY information set", K=[1, 3])

# export day table for later missions (all causal fields are known at the stated times)
export = D[["o", "h", "l", "c", "atr14", "eff", "type", "dir", "rng_atr", "asia_rng_atr", "on_rng_atr", "asia_move_atr", "asia_eff", "gap_bps", "prev_type", "regime", "wd", "period"]].copy()
export.to_csv(C.TABLES / "day_features.csv")
print("a08 done")
print(BR.round(3).to_string())
print(PR.round(3).to_string())
print(TM.round(3).to_string())
print(DR.round(3).to_string())
print(OOS.round(3).to_string())
print(RR.round(3).to_string())
