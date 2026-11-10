"""Economic-size tables used in the ranking: volatility-forecast economics, reversal by move size at 1m/5m/15m,
and the decomposition of gold's average daily drift into the gap and the five sessions."""

from __future__ import annotations

import numpy as np
import pandas as pd

import common as C

m = C.minute_frame()
d = C.daily_table(m)

# ---- 1. volatility forecast economics (HAR out-of-sample forecasts written by a03)
fc = pd.read_csv(C.TABLES / "har_oos_forecast.csv", parse_dates=["tday", "next_day_tday"])
fc = fc.set_index("next_day_tday")
fc["range_bps"] = 1e4 * d["rng"].reindex(fc.index).values
fc["absret_bps"] = 1e4 * d["ret"].abs().reindex(fc.index).values
fc["period"] = C.period_labels(fc.index)
fc["pred_vol_bps"] = 1e4 * np.sqrt(np.exp(fc["pred_log_rv_next_day"]))
fc["q"] = pd.qcut(fc["pred_log_rv_next_day"], 5, labels=False) + 1
rows = []
for q in range(1, 6):
    x = fc[fc["q"] == q]
    row = {"forecast quintile": q, "n_days": len(x), "forecast daily vol (bps)": x["pred_vol_bps"].mean(), "realised daily range (bps)": x["range_bps"].mean(),
           "realised |daily return| (bps)": x["absret_bps"].mean(), "range / 4 bp cost": x["range_bps"].mean() / C.COST_LAB_BPS}
    for lab_ in C.PLABELS:
        row[f"range_bps_{lab_}"] = x.loc[x["period"] == lab_, "range_bps"].mean()
    rows.append(row)
VF = pd.DataFrame(rows)
r1 = fc[fc["q"] == 1]["range_bps"]
r5 = fc[fc["q"] == 5]["range_bps"]
C.save_table(VF, "t09_vol_forecast_economics", title="Out-of-sample HAR forecast of next-day volatility, sorted into quintiles: what realised range follows (bps)",
             note=f"Top-quintile forecast days have a realised range {r5.mean()/r1.mean():.1f}x that of bottom-quintile days (forecasts made with data to the previous close; 2017-2021).")

# ---- 2. reversal by size of the last move
rows = []
f5 = C.tf_frame("XAUUSD", "5m")
f15 = C.tf_frame("XAUUSD", "15m")
for tf, fr in [("1m", m.assign(ret=m["r1"])), ("5m", f5), ("15m", f15)]:
    fr = fr[["ret", "tday", "period"]].copy() if "period" in fr else fr
    fr["next"] = fr["ret"].shift(-1)
    fr["ok"] = fr["ret"].notna() & fr["next"].notna()
    x = fr[fr["ok"]].copy()
    x["r_bps"] = 1e4 * x["ret"]
    x["n_bps"] = 1e4 * x["next"]
    edges = np.quantile(x["r_bps"], [0.01, 0.1, 0.5, 0.9, 0.99])
    bins = [("bottom 1% (largest falls)", x["r_bps"] <= edges[0]), ("bottom 10%", x["r_bps"] <= edges[1]), ("middle 80%", (x["r_bps"] > edges[1]) & (x["r_bps"] < edges[3])),
            ("top 10%", x["r_bps"] >= edges[3]), ("top 1% (largest rises)", x["r_bps"] >= edges[4])]
    for nm, sel in bins:
        s = x[sel]
        n_, mu, se, t = C.cluster_mean_t(s["n_bps"].values, pd.DatetimeIndex(s["tday"].values))
        row = {"bar": tf, "last bar return": nm, "n": n_, "mean last bar (bps)": s["r_bps"].mean(), "mean NEXT bar return (bps)": mu, "t": t,
               "reversal per unit of last move": -mu / s["r_bps"].mean() if s["r_bps"].mean() != 0 else np.nan}
        for lab_ in C.PLABELS:
            sp = s[s["period"] == lab_]
            row[f"next_{lab_}"] = sp["n_bps"].mean()
        rows.append(row)
RV = pd.DataFrame(rows)
C.save_table(RV, "t09_reversal_by_move_size", title="Mean return of the NEXT bar after a small / large bar return (bps): sub-hour reversal in numbers",
             K=len(RV), note="Compare the 'mean NEXT bar return' column with a round-trip cost of 2-4 bps. Next-bar returns after large moves are signed (a positive number after a "
             "fall means a bounce). t clusters by trading day.")

# ---- 3. decomposition of the average daily return
S = pd.read_csv(C.TABLES / "session_returns_by_day.csv", parse_dates=["tday"])
piv = S.pivot(index="tday", columns="sess", values="ret_bps")[C.SESSIONS]
dd = d[d["full"]].copy()
piv["gap"] = 1e4 * dd["gap"].reindex(piv.index)
piv["day (close-to-close)"] = 1e4 * dd["ret"].reindex(piv.index)
piv = piv.dropna()
piv["gap+roll"] = piv["gap"] + piv["roll"]
piv["period"] = C.period_labels(piv.index)
rows = []
for comp in ["gap", "roll", "gap+roll", "asia", "london", "overlap", "nypm", "day (close-to-close)"]:
    n_, mu, se, t = C.cluster_mean_t(piv[comp].values)
    row = {"component": {"gap": "gap (17:00 -> 18:00 NY, incl. weekend)", "roll": "roll session 18-20 NY", "gap+roll": "gap + roll session (17:00 to 20:00 NY)"}.get(comp, comp), "n_days": n_, "mean_bps_per_day": mu, "t": t,
           "share_of_total_drift": mu / piv["day (close-to-close)"].mean()}
    for lab_ in C.PLABELS:
        row[f"mean_{lab_}"] = piv.loc[piv["period"] == lab_, comp].mean()
        row[f"t_{lab_}"] = C.cluster_mean_t(piv.loc[piv["period"] == lab_, comp].values)[3]
    rows.append(row)
DR = pd.DataFrame(rows)
C.save_table(DR, "t09_drift_decomposition", title="Where does gold's average daily drift accrue? Gap and sessions, bps per trading day (complete days)", K=[6, 18],
             note="gap+roll is a sum of two rows above it, not an extra cell. Components add up to the close-to-close day return. The configured swap on a long gold position is 1.0 bp per night (configs/costs.yaml), "
             "which a position held through the 17:00 NY roll pays; the lab's primary metric judges timing net of average exposure, so a long bias earns no credit.")
print(VF.round(2).to_string()); print(RV.round(3).to_string()); print(DR.round(3).to_string())
