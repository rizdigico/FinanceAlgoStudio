"""Topic 7: cross-asset links at 15-minute, 1-hour and daily resolution.

Gold (XAUUSD) against EURUSD (dollar proxy) and US500.  Cross-correlations at several lags with robust confidence bands, whether
a lead survives after controlling for gold's own lags (joint Wald test of the other asset's lags in a regression with the target's own
lags), and how the contemporaneous correlation changes by year, session, volatility regime and the size of the equity move.
Convention: lag k > 0 means the OTHER asset leads gold by k bars (corr of gold_t with x_{t-k}); k < 0 means gold leads.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

import common as C

m = C.minute_frame()
d = C.daily_table(m)
f5 = C.tf_frame("XAUUSD", "5m")
rv = C.daily_rv(f5)
reg = C.causal_regime(rv)

FR = {}
for freq in ("15m", "1h"):
    for sym in ("XAUUSD", "EURUSD", "US500"):
        FR[(sym, freq)] = C.tf_frame(sym, freq)


def grid_returns(freq: str):
    step = {"15m": "15min", "1h": "1h"}[freq]
    g = FR[("XAUUSD", freq)]
    idx = pd.date_range(g.index.min(), g.index.max(), freq=step, tz="UTC")
    out = pd.DataFrame(index=idx)
    for sym, nm in (("XAUUSD", "gold"), ("EURUSD", "eur"), ("US500", "us")):
        f = FR[(sym, freq)]
        out[nm] = f["ret"].reindex(idx)
    sess = FR[("XAUUSD", freq)]["sess"].astype(str).reindex(idx)
    out["sess"] = sess.values
    out["tday"] = FR[("XAUUSD", freq)]["tday"].reindex(idx).values
    out["period"] = C.period_labels(pd.DatetimeIndex(out["tday"].fillna(pd.Timestamp("2015-06-01")).values))
    return out


G15, G1H = grid_returns("15m"), grid_returns("1h")

# daily returns from the last close of each trading day
def daily_close(sym):
    f = C.tf_frame(sym, "15m")
    f = f[f["tday"].isin(d.index[d["full"]])]
    return f.groupby("tday")["c"].last()


dcl = pd.DataFrame({"gold": daily_close("XAUUSD"), "eur": daily_close("EURUSD"), "us": daily_close("US500")})
GD = np.log(dcl).diff()
GD["period"] = C.period_labels(GD.index)
GD["sess"] = "day"
GD["tday"] = GD.index
tfs = {"15m": (G15, 8), "1h": (G1H, 8), "1d": (GD, 5)}


def xcorr(y, x, k):
    """robust corr of y_t with x_{t-k}; returns (n, rho, t)."""
    xs = x.shift(k)
    ok = y.notna() & xs.notna()
    a = y[ok].values
    b = xs[ok].values
    a = a - a.mean()
    b = b - b.mean()
    den = np.sqrt(np.sum(a * a) * np.sum(b * b))
    rho = np.sum(a * b) / den
    se = np.sqrt(np.sum(a * a * b * b)) / den
    return len(a), rho, rho / se


rows = []
for tfn, (G, L) in tfs.items():
    for other, onm in (("eur", "EURUSD"), ("us", "US500")):
        for k in range(-L, L + 1):
            if tfn != "1d" and abs(k) > 4 and abs(k) not in (8,):
                continue
            row = {"pair": f"gold vs {onm}", "tf": tfn, "lag": k}
            for lab_ in ["all"] + C.PLABELS:
                Gs = G if lab_ == "all" else G[G["period"] == lab_]
                # shifting inside the sub-period slice keeps time alignment because the grid is regular
                n_, rho, t = xcorr(Gs["gold"], Gs[other], k)
                key = "" if lab_ == "all" else f"_{lab_}"
                row[f"n{key}"], row[f"rho{key}"], row[f"t{key}"] = n_, rho, t
            rows.append(row)
XC = pd.DataFrame(rows)
XC.to_csv(C.TABLES / "t07_crosscorr_long.csv", index=False)
show = XC[((XC["tf"] != "1d") & XC["lag"].isin([-4, -3, -2, -1, 0, 1, 2, 3, 4])) | ((XC["tf"] == "1d") & XC["lag"].isin([-3, -2, -1, 0, 1, 2, 3]))].copy()
show = show.assign(band95=1.96 / np.sqrt(show["n"]))
Kx = len(show)
C.save_table(show[["pair", "tf", "lag", "n", "rho", "t", "rho_2015-17", "t_2015-17", "rho_2018-19", "t_2018-19", "rho_2020-21", "t_2020-21"]],
             "t07_crosscorr", title="Cross-correlation of gold returns with EURUSD and US500 returns at lags (positive lag = the other asset leads gold)",
             K=[Kx, 3 * Kx],
             note="Robust t (White) for each lag; about 1.96 is the 5% band. 15m/1h lags are in bars of that size. Lag 0 is the contemporaneous correlation. "
             "US500 is a bid-only CFD with a corrected vendor clock: do not read anything finer than 15 minutes into it.")


# --- does a lead survive controlling for own lags?
def ols_full(y, X, lags=4):
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    y, X = y[ok], X[ok]
    Z = np.column_stack([np.ones(len(y)), X])
    ZtZi = np.linalg.inv(Z.T @ Z)
    b = ZtZi @ Z.T @ y
    e = y - Z @ b
    Gm = Z * e[:, None]
    S = Gm.T @ Gm
    for l in range(1, lags + 1):
        w = 1 - l / (lags + 1.0)
        Gl = Gm[l:].T @ Gm[:-l]
        S += w * (Gl + Gl.T)
    V = ZtZi @ S @ ZtZi
    r2 = 1 - np.sum(e**2) / np.sum((y - y.mean()) ** 2)
    return b, V, r2, len(y)


rows = []
NL = 4
for tfn, (G, L) in tfs.items():
    for other, onm in (("eur", "EURUSD"), ("us", "US500")):
        for target, tnm, src, snm in [("gold", "gold", other, onm), (other, onm, "gold", "gold")]:
            row = {"tf": tfn, "target": tnm, "other asset's lags": snm}
            for lab_ in ["all"] + C.PLABELS:
                Gs = G if lab_ == "all" else G[G["period"] == lab_]
                y = Gs[target].values
                own = np.column_stack([Gs[target].shift(k).values for k in range(1, NL + 1)])
                oth = np.column_stack([Gs[src].shift(k).values for k in range(1, NL + 1)])
                bF, VF, r2F, n_ = ols_full(y, np.column_stack([own, oth]))
                bR, VR, r2R, _ = ols_full(y, own)
                bx = bF[1 + NL:]
                Vxx = VF[1 + NL:, 1 + NL:]
                wald = float(bx @ np.linalg.solve(Vxx, bx))
                p = float(1 - stats.chi2.cdf(wald, NL))
                key = "" if lab_ == "all" else f"_{lab_}"
                row[f"n{key}"] = n_
                row[f"sum_coef{key}"] = float(bx.sum())
                row[f"dR2_pct{key}"] = 100 * (r2F - r2R)
                row[f"wald_p{key}"] = p
                if lab_ == "all":
                    row["first-lag t"] = float(bx[0] / np.sqrt(Vxx[0, 0]))
                    # economic size: one-sd move of the other asset's last bar -> expected target move, in bps
                    sd_src = np.nanstd(G[src].values)
                    row["bps_per_1sd_move_of_lag1"] = float(bx[0] * sd_src * 1e4)
            row["pair"] = f"gold & {onm}"
            rows.append(row)
LE = pd.DataFrame(rows)
LE = LE[["pair", "tf", "target", "other asset's lags", "n", "sum_coef", "first-lag t", "bps_per_1sd_move_of_lag1", "dR2_pct", "wald_p", "wald_p_2015-17", "wald_p_2018-19", "wald_p_2020-21",
         "dR2_pct_2015-17", "dR2_pct_2018-19", "dR2_pct_2020-21"]]
C.save_table(LE, "t07_lead_after_own_lags", title="Do the other asset's last 4 returns predict the target after the target's own last 4 returns? (joint Wald test, Newey-West)",
             K=[len(LE), 3 * len(LE)],
             note="dR2_pct = increase in R-squared (percentage points) from adding the other asset's 4 lags. wald_p tests all 4 lag coefficients = 0. "
             "bps_per_1sd_move_of_lag1 = coefficient on lag 1 times one standard deviation of the other asset's bar return, in bps of the target.")

# --- contemporaneous correlation by regime
reg_d = reg.reindex(d.index)
rows = []


def corr_robust(a, b):
    ok = a.notna() & b.notna()
    a, b = a[ok].values, b[ok].values
    if len(a) < 50:
        return len(a), np.nan, np.nan
    a, b = a - a.mean(), b - b.mean()
    den = np.sqrt(np.sum(a * a) * np.sum(b * b))
    return len(a), np.sum(a * b) / den, (np.sum(a * b) / den) / (np.sqrt(np.sum(a * a * b * b)) / den)


for tfn, G in [("1h", G1H), ("1d", GD)]:
    for other, onm in (("eur", "EURUSD"), ("us", "US500")):
        year = pd.DatetimeIndex(G["tday"].fillna(pd.Timestamp("2015-06-01")).values).year
        for yr in range(2015, 2022):
            n_, r, t = corr_robust(G.loc[year == yr, "gold"], G.loc[year == yr, other])
            rows.append({"pair": f"gold vs {onm}", "tf": tfn, "regime": "year", "value": str(yr), "n": n_, "corr": r, "t_vs_0": t})
        if tfn == "1h":
            for s_ in C.SESSIONS:
                sel = G["sess"] == s_
                n_, r, t = corr_robust(G.loc[sel, "gold"], G.loc[sel, other])
                rows.append({"pair": f"gold vs {onm}", "tf": tfn, "regime": "session", "value": s_, "n": n_, "corr": r, "t_vs_0": t})
        rg = pd.Series(reg_d.reindex(pd.DatetimeIndex(G["tday"].fillna(pd.NaT).values)).values, index=G.index)
        for lev in ["low", "mid", "high"]:
            sel = rg == lev
            n_, r, t = corr_robust(G.loc[sel, "gold"], G.loc[sel, other])
            rows.append({"pair": f"gold vs {onm}", "tf": tfn, "regime": "gold vol regime (causal tercile)", "value": lev, "n": n_, "corr": r, "t_vs_0": t})
        usd = GD["us"].reindex(pd.DatetimeIndex(G["tday"].fillna(pd.NaT).values)).values
        usd = pd.Series(usd, index=G.index)
        for nm_, sel in [("US500 day < -1%", usd < -0.01), ("US500 day > +1%", usd > 0.01), ("US500 day within +-1%", usd.abs() <= 0.01)]:
            n_, r, t = corr_robust(G.loc[sel, "gold"], G.loc[sel, other])
            rows.append({"pair": f"gold vs {onm}", "tf": tfn, "regime": "equity day type (ex post)", "value": nm_, "n": n_, "corr": r, "t_vs_0": t})
RG = pd.DataFrame(rows)
RGp = RG.pivot_table(index=["pair", "regime", "value"], columns="tf", values=["n", "corr", "t_vs_0"], sort=False)
RGp.columns = [f"{a}_{b}" for a, b in RGp.columns]
RGp = RGp.reset_index()
RGp = RGp[["pair", "regime", "value", "n_1h", "corr_1h", "t_vs_0_1h", "n_1d", "corr_1d", "t_vs_0_1d"]]
C.save_table(RGp, "t07_corr_by_regime", title="Contemporaneous correlation of gold with EURUSD and US500 by year, session, gold volatility regime and equity day type",
             K=len(RGp) * 2,
             note="1h correlations use hourly bar returns; 1d use trading-day close-to-close. The equity day type is defined from the same day's US500 move (ex post, descriptive). "
             "Session rows exist only for 1h (daily rows are blank).")

# --- US500 clock QA (15m): mean |return| by New York slot, by year, and in the weeks when London and New York are 4h (not 5h) apart
us = FR[("US500", "15m")].copy()
us["a"] = us["ret"].abs() * 1e4
us["yr"] = pd.DatetimeIndex(us["tday"]).year
off = ((us["ldn_min"] - us["ny_min"]) % 1440) // 60
us["off4"] = off.values == 4
slots = {"08:30": 510, "09:15": 555, "09:30": 570, "09:45": 585, "10:30": 630}
rows = []
for nm, sel in [(str(y), us["yr"] == y) for y in range(2015, 2022)] + [("weeks with 5h offset (all years)", ~us["off4"]), ("weeks with 4h offset (all years)", us["off4"])]:
    x = us[sel]
    row = {"sample": nm, "bars": len(x)}
    for sl, mn in slots.items():
        row[f"|r|_{sl}"] = x.loc[x["ny_min"] == mn, "a"].mean()
    row["ratio_0930_over_0915"] = row["|r|_09:30"] / row["|r|_09:15"]
    row["ratio_0830_over_0815"] = row["|r|_08:30"] / x.loc[x["ny_min"] == 495, "a"].mean()
    rows.append(row)
QA = pd.DataFrame(rows)
C.save_table(QA, "t07_us500_clock_check", title="US500 clock check: mean |15-minute return| (bps) around the 09:30 NY equity open, by year and in the weeks when London is 4h vs 5h ahead of New York",
             note="A vendor clock off by an hour in part of the year would flatten the 09:30/09:15 ratio (about 2-3 when aligned) in that part.")
print("a07 done")
print(show[["pair", "tf", "lag", "n", "rho", "t", "rho_2015-17", "rho_2018-19", "rho_2020-21"]].round(3).to_string())
print(LE.round(4).to_string())
print(RGp.round(3).to_string())
print(QA.round(3).to_string())
