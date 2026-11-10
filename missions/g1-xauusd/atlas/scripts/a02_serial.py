"""Topic 2: serial dependence across horizons.

ACF of returns at 1m..1d, heteroskedasticity-robust variance ratios from minutes to a month,
month-block-bootstrap Hurst-style scaling exponents by scale band, sign persistence by session and
volatility regime, and session-to-session predictability."""

from __future__ import annotations

import numpy as np
import pandas as pd

import common as C

rng = np.random.default_rng(C.SEED)
m = C.minute_frame()
d = C.daily_table(m)
f5 = C.tf_frame("XAUUSD", "5m")
f15 = C.tf_frame("XAUUSD", "15m")
f1h = C.tf_frame("XAUUSD", "1h")

# 4h bars anchored at the trading-day start (18:00 NY): bins of 240 minutes since day start
m4 = m.assign(b4=(m["mins"] // 240).astype(int))
g4 = m4.groupby(["tday", "b4"])
f4 = g4.agg(o=("o", "first"), c=("c", "last"), h=("h", "max"), l=("l", "min"), n=("c", "size")).reset_index()
f4 = f4[f4["n"] >= 100].copy()
f4["ret"] = np.log(f4["c"] / f4["o"])
f4["period"] = C.period_labels(f4["tday"])
f4["prev_ok"] = (f4["tday"] == f4["tday"].shift(1)) & (f4["b4"] == f4["b4"].shift(1) + 1)

dfull = d[d["full"] & d["ret"].notna()].copy()


def acf_rows(x: np.ndarray, periods: np.ndarray, name: str, lags=(1, 2, 3, 4, 5)):
    rows = []
    for k in lags:
        row = {"horizon": name, "lag": k}
        for lab_ in ["all"] + C.PLABELS:
            sel = np.ones(len(x), bool) if lab_ == "all" else periods == lab_
            n, rho, t = C.acf_robust(x[sel], k)
            key = "" if lab_ == "all" else f"_{lab_}"
            row[f"n{key}"], row[f"rho{key}"], row[f"t{key}"] = n, rho, t
        rows.append(row)
    return rows


rows = []
rows += acf_rows(m["r1"].values, m["period"].values, "1m")
rows += acf_rows(f5["ret"].values, f5["period"].values, "5m")
rows += acf_rows(f15["ret"].values, f15["period"].values, "15m")
rows += acf_rows(f1h["ret"].values, f1h["period"].values, "1h")
# 4h: only pair bars inside the same trading day; implemented by NaN-ing returns whose predecessor is not adjacent
sep_rows = []
for k in (1, 2, 3, 4, 5):
    row = {"horizon": "4h (within trading day)", "lag": k}
    for lab_ in ["all"] + C.PLABELS:
        sel = f4 if lab_ == "all" else f4[f4["period"] == lab_]
        a_list, b_list = [], []
        for _, gdf in sel.groupby("tday"):
            v = gdf["ret"].values
            if len(v) > k:
                a_list.append(v[k:])
                b_list.append(v[:-k])
        a = np.concatenate(a_list)
        b = np.concatenate(b_list)
        mu = sel["ret"].mean()
        a = a - mu
        b = b - mu
        rho = np.sum(a * b) / np.sum(a * a)
        se = np.sqrt(np.sum(a * a * b * b)) / np.sum(a * a)
        key = "" if lab_ == "all" else f"_{lab_}"
        row[f"n{key}"], row[f"rho{key}"], row[f"t{key}"] = len(a), rho, rho / se
    sep_rows.append(row)
rows += sep_rows
# 1d: trading-day close-to-close returns, consecutive trading days
x1d = np.where(d["full"] & d["ret"].notna(), d["ret"], np.nan)
rows += acf_rows(x1d, d["period"].values, "1d")
A = pd.DataFrame(rows)
ncells = len(A)
C.save_table(A, "t02_acf", title="Autocorrelation of returns by horizon and lag, heteroskedasticity-robust t (White), by sub-period",
             K=[ncells, 3 * ncells],
             note="1m/5m/15m/1h/1d returns: close-to-close, NaN across gaps. 4h: open-to-close of 240-minute bars anchored at the 18:00 NY "
             "trading-day start, paired only inside a trading day. Daily: close-to-close trading days, complete days only.")


# --------------------------------------------------------------------------- variance ratios
def vr_stats(x: np.ndarray, qs):
    """Lo-MacKinlay VR(q) with heteroskedasticity-robust z* (overlapping windows). x: base-period returns."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)] if np.isnan(x).any() else x
    n = len(x)
    mu = x.mean()
    xd = x - mu
    x2 = xd**2
    s2 = x2.mean()
    denom = x2.sum() ** 2
    cs = np.concatenate([[0.0], np.cumsum(xd)])
    out = {}
    for q in qs:
        S = cs[q:] - cs[:-q]
        vr = np.mean(S**2) / q / s2
        theta = 0.0
        for j in range(1, q):
            dj = np.dot(x2[j:], x2[:-j]) / denom
            theta += (2.0 * (q - j) / q) ** 2 * dj
        out[q] = (n, vr, (vr - 1.0) / np.sqrt(theta))
    return out


x1 = np.nan_to_num(m["r1"].values, nan=0.0)  # trading time: gap returns dropped
x5 = np.nan_to_num(f5["ret"].values, nan=0.0)
xh = np.nan_to_num(f1h["ret"].values, nan=0.0)
xd_ = np.nan_to_num(x1d, nan=0.0)
bases = [
    ("1m", x1, m["period"].values, [(5, "5m"), (15, "15m"), (30, "30m"), (60, "1h")]),
    ("5m", x5, f5["period"].values, [(3, "15m"), (12, "1h"), (48, "4h"), (276, "1d (23h)")]),
    ("1h", xh, f1h["period"].values, [(4, "4h"), (23, "1d (23h)"), (115, "1w (5d)")]),
    ("1d", xd_, d["period"].values, [(2, "2d"), (5, "1w"), (10, "2w"), (21, "1mo")]),
]
rows = []
for bname, x, per, qlist in bases:
    qs = [q for q, _ in qlist]
    res = {"all": vr_stats(x, qs)}
    for lab_ in C.PLABELS:
        res[lab_] = vr_stats(x[per == lab_], qs)
    for q, ql in qlist:
        row = {"base": bname, "q": q, "horizon": ql}
        for lab_ in ["all"] + C.PLABELS:
            n, vr, z = res[lab_][q]
            key = "" if lab_ == "all" else f"_{lab_}"
            row[f"VR{key}"] = vr
            row[f"z{key}"] = z
        row["n_base"] = res["all"][q][0]
        rows.append(row)
VR = pd.DataFrame(rows)
nv = len(VR)
C.save_table(VR, "t02_variance_ratios", title="Variance ratios VR(q) = Var(q-period return) / (q x Var(base return)), robust z* (Lo-MacKinlay, heteroskedasticity-robust)",
             K=[nv, 3 * nv],
             note="VR<1: mean reversion at that scale relative to the base scale; VR>1: trending. z* tests VR=1. Trading-time series "
             "(roll / weekend gap returns removed) for 1m/5m/1h bases; the 1d base is true close-to-close and includes gaps. "
             "Overlapping windows; z* is robust to heteroskedasticity but NOT to the heavy tails of 2020.")

# --------------------------------------------------------------------------- Hurst-style scaling by band (month-block bootstrap)
y = np.cumsum(x1)
mon = pd.PeriodIndex(m["tday"], freq="M").astype(str).values
mon_codes, mon_labels = pd.factorize(mon)
Q = np.array([1, 2, 5, 10, 15, 30, 60, 120, 240, 480, 1380, 2760, 6900])
nmon = len(mon_labels)
SS = np.zeros((nmon, len(Q)))
NN = np.zeros((nmon, len(Q)))
starts = np.searchsorted(mon_codes, np.arange(nmon))  # mon_codes is non-decreasing
ends = np.append(starts[1:], len(mon_codes))
for mi in range(nmon):
    a, b = starts[mi], ends[mi]
    for qi, q in enumerate(Q):
        idx = np.arange(a, b - q, q)
        if len(idx) == 0:
            continue
        dy = y[idx + q] - y[idx]
        SS[mi, qi] = np.sum(dy**2)
        NN[mi, qi] = len(idx)
mon_period = np.array([C.period_labels(pd.DatetimeIndex([pd.Timestamp(s + "-15")]))[0] for s in mon_labels])
bands = [(1, 5), (5, 15), (15, 60), (60, 240), (240, 1380), (1380, 6900)]
band_names = ["1m-5m", "5m-15m", "15m-1h", "1h-4h", "4h-1d", "1d-1w"]


def hurst_band(ss, nn, q1, q2):
    i1, i2 = list(Q).index(q1), list(Q).index(q2)
    ms1 = ss[:, i1].sum() / nn[:, i1].sum()
    ms2 = ss[:, i2].sum() / nn[:, i2].sum()
    return 0.5 * np.log(ms2 / ms1) / np.log(q2 / q1)


B = 2000
rows = []
for lab_ in ["all"] + C.PLABELS:
    idxm = np.arange(nmon) if lab_ == "all" else np.where(mon_period == lab_)[0]
    for (q1, q2), bn in zip(bands, band_names):
        h0 = hurst_band(SS[idxm], NN[idxm], q1, q2)
        bs = []
        for _ in range(B):
            samp = rng.choice(idxm, size=len(idxm), replace=True)
            bs.append(hurst_band(SS[samp], NN[samp], q1, q2))
        lo, hi = np.percentile(bs, [2.5, 97.5])
        rows.append({"band": bn, "period": lab_, "H": h0, "ci_lo": lo, "ci_hi": hi, "n_months": len(idxm),
                     "excludes_0.5": bool(lo > 0.5 or hi < 0.5)})
Hdf = pd.DataFrame(rows)
wide = Hdf.pivot(index="band", columns="period", values=["H", "ci_lo", "ci_hi"])
wide.columns = [f"{a}_{b}" for a, b in wide.columns]
wide = wide.reindex(band_names).reset_index()
cols = ["band"]
for lab_ in ["all"] + C.PLABELS:
    cols += [f"H_{lab_}", f"ci_lo_{lab_}", f"ci_hi_{lab_}"]
wide = wide[cols]
C.save_table(wide, "t02_hurst_bands", title="Local scaling exponent H between scales (0.5 = random walk, >0.5 trending, <0.5 mean-reverting); 95% month-block bootstrap CI",
             K=[len(band_names), 3 * len(band_names)],
             note="H = 0.5 * d log E[r^2(q)] / d log q on non-overlapping q-minute returns in trading time. 2,000 bootstrap draws over calendar "
             "months (84 blocks; 24-36 per sub-period). Intraday volatility seasonality inflates H between scales that straddle session changes "
             "(e.g. 1h-4h), so H>0.5 there is partly a clock effect, not trending.")
Hdf.to_csv(C.TABLES / "t02_hurst_long.csv", index=False)

# --------------------------------------------------------------------------- sign persistence by session and volatility regime
rv = C.daily_rv(f5)
reg = C.causal_regime(rv)
f15 = f15.join(reg.rename("regime"), on="tday")
f15["ret_prev"] = f15["ret"].shift(1)
f15["prev_ok"] = f15["ret_prev"].notna() & f15["ret"].notna() & (f15["sess"] == f15["sess"].shift(1))
rows = []
for s_ in C.SESSIONS:
    for rg in ["low", "mid", "high", "all"]:
        sel = f15[(f15["sess"] == s_) & f15["prev_ok"]]
        if rg != "all":
            sel = sel[sel["regime"] == rg]
        row = {"session": s_, "regime": rg}
        for lab_ in ["all"] + C.PLABELS:
            ss = sel if lab_ == "all" else sel[sel["period"] == lab_]
            a, b = ss["ret"].values, ss["ret_prev"].values
            mu = f15["ret"].mean()
            a = a - mu
            b = b - mu
            den = np.sum(a * a)
            rho = np.sum(a * b) / den if den > 0 else np.nan
            se = np.sqrt(np.sum(a * a * b * b)) / den if den > 0 else np.nan
            same = np.mean(np.sign(ss["ret"].values) == np.sign(ss["ret_prev"].values)) if len(ss) else np.nan
            key = "" if lab_ == "all" else f"_{lab_}"
            row[f"n{key}"] = len(ss)
            row[f"rho1{key}"] = rho
            row[f"t{key}"] = rho / se if se else np.nan
            if lab_ == "all":
                row["p_same_sign"] = same
        rows.append(row)
SP = pd.DataFrame(rows)
nc = int((SP["regime"] != "all").sum())
C.save_table(SP, "t02_sign_persistence_15m", title="Lag-1 autocorrelation of 15-minute returns by session and trailing volatility regime (consecutive bars inside one session)",
             K=[nc, 3 * nc],
             note="Regime = tercile of the previous 5 days' realised variance ranked against the previous 250 days (causal). p_same_sign = share of consecutive 15m bars "
             "with equal sign (50% = none). The row regime='all' is a summary and is excluded from the cell count.")

# 1m and 1h lag-1 by session as well (microstructure vs persistence)
rows = []
for tf, fr in [("1m", m.assign(ret=m["r1"])), ("5m", f5), ("1h", f1h)]:
    fr = fr.copy()
    fr["ret_prev"] = fr["ret"].shift(1)
    fr["ok"] = fr["ret_prev"].notna() & fr["ret"].notna() & (fr["sess"] == fr["sess"].shift(1))
    for s_ in C.SESSIONS:
        ss = fr[(fr["sess"] == s_) & fr["ok"]]
        row = {"tf": tf, "session": s_}
        for lab_ in ["all"] + C.PLABELS:
            sp_ = ss if lab_ == "all" else ss[ss["period"] == lab_]
            mu = fr["ret"].mean()
            a, b = sp_["ret"].values - mu, sp_["ret_prev"].values - mu
            den = np.sum(a * a)
            rho = np.sum(a * b) / den
            se = np.sqrt(np.sum(a * a * b * b)) / den
            key = "" if lab_ == "all" else f"_{lab_}"
            row[f"n{key}"] = len(sp_)
            row[f"rho1{key}"] = rho
            row[f"t{key}"] = rho / se
        rows.append(row)
SS_ = pd.DataFrame(rows)
SS_ = SS_[SS_["n"] > 0]
C.save_table(SS_, "t02_acf_by_session", title="Lag-1 return autocorrelation by session at 1m, 5m, 1h",
             K=[len(SS_), 3 * len(SS_)], note="Consecutive bars inside the same session only.")

# --------------------------------------------------------------------------- session-to-session predictability
S = pd.read_csv(C.TABLES / "session_returns_by_day.csv", parse_dates=["tday"])
piv = S.pivot(index="tday", columns="sess", values="ret_bps")
piv = piv[C.SESSIONS]
piv["day_prev"] = 1e4 * d["ret"].shift(1).reindex(piv.index)
pairs = [("roll", "asia"), ("asia", "london"), ("london", "overlap"), ("overlap", "nypm"), ("roll", "london"), ("asia", "overlap"),
         ("london", "nypm"), ("day_prev", "roll"), ("day_prev", "asia"), ("day_prev", "london")]
rows = []
for a_, b_ in pairs:
    xx = piv[[a_, b_]].dropna()
    row = {"predictor": a_, "target": b_}
    for lab_ in ["all"] + C.PLABELS:
        xs = xx if lab_ == "all" else xx[C.period_labels(xx.index) == lab_]
        u, v = xs[a_].values - xs[a_].mean(), xs[b_].values - xs[b_].mean()
        den = np.sqrt(np.sum(u * u) * np.sum(v * v))
        rho = np.sum(u * v) / den
        se = np.sqrt(np.sum(u * u * v * v)) / den  # robust se of the correlation
        key = "" if lab_ == "all" else f"_{lab_}"
        row[f"n{key}"] = len(xs)
        row[f"corr{key}"] = rho
        row[f"t{key}"] = rho / se
        if lab_ == "all":
            beta = np.sum(u * v) / np.sum(u * u)
            row["beta_bps_per_bp"] = beta
    rows.append(row)
SSP = pd.DataFrame(rows)
C.save_table(SSP, "t02_session_to_session", title="Does one session's return predict the next session's return (same trading day)? correlation, robust t",
             K=[len(SSP), 3 * len(SSP)],
             note="day_prev = previous trading day's close-to-close return. Returns in bps; robust (White-type) se for the correlation.")

# --------------------------------------------------------------------------- daily ACF of returns beyond lag 5 (trend persistence in days)
rows = []
for k in (1, 2, 3, 4, 5, 10, 20):
    row = {"lag_days": k}
    for lab_ in ["all"] + C.PLABELS:
        sel = np.ones(len(d), bool) if lab_ == "all" else d["period"].values == lab_
        n, rho, t = C.acf_robust(x1d[sel], k)
        key = "" if lab_ == "all" else f"_{lab_}"
        row[f"n{key}"], row[f"rho{key}"], row[f"t{key}"] = n, rho, t
    rows.append(row)
DA = pd.DataFrame(rows)
C.save_table(DA, "t02_daily_acf", title="Daily return autocorrelation, lags 1-20 trading days", K=[len(DA), 3 * len(DA)])
print("a02 done")
print(A[["horizon", "lag", "n", "rho", "t", "rho_2015-17", "t_2015-17", "rho_2018-19", "t_2018-19", "rho_2020-21", "t_2020-21"]].round(3).to_string())
print(VR.round(3).to_string())
print(wide.round(3).to_string())
print(SP.round(3).to_string())
print(SS_.round(3).to_string())
print(SSP.round(3).to_string())
print(DA.round(3).to_string())
