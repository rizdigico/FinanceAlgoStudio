"""Topic 1: return, volatility, range and activity by time (hour NY / London, session, weekday,
day of month, month of year), roll-gap behaviour, and where a constant-spread assumption fails."""

from __future__ import annotations

import numpy as np
import pandas as pd

import common as C

m = C.minute_frame()
d = C.daily_table(m)
full_days = d.index[d["full"]]
dfull = d[d["full"]].copy()
dfull["month"] = dfull.index.to_period("M").astype(str)
dfull["ret_bps"] = 1e4 * dfull["ret"]
dfull["rng_bps"] = 1e4 * dfull["rng"]
dfull["tick_min"] = dfull["v"] / dfull["n"]
dfull["abs_bps"] = dfull["ret_bps"].abs()
dfull = dfull[dfull["ret"].notna()]

# --------------------------------------------------------------------------- hourly (1h bars)
h1 = C.add_time(C.bars("XAUUSD", "1h"))
h1 = h1[(h1["sess"] != "close") & h1["tday"].isin(full_days)].copy()
h1["ret_bps"] = 1e4 * np.log(h1["c"] / h1["o"])
h1["abs_bps"] = h1["ret_bps"].abs()
h1["rng_bps"] = 1e4 * (h1["h"] - h1["l"]) / h1["c"]
h1["month"] = pd.DatetimeIndex(h1["tday"]).to_period("M").astype(str)
for col in ["abs_bps", "rng_bps", "v"]:
    dm = h1.groupby("tday")[col].transform("mean")
    h1["rel_" + col] = h1[col] / dm
# bars per hour are 60 minutes except at reopen; ticks per minute
nmin = m.groupby(m.index.floor("1h")).size()
h1["nmin"] = nmin.reindex(h1.index).values
h1["tpm"] = h1["v"] / h1["nmin"]
h1 = h1[h1["nmin"] >= 30]  # drop broken hours (holiday stubs)


def hour_tables(hcol: str, tag: str, label: str):
    rows_r, rows_v = [], []
    hours = sorted(h1[hcol].unique())
    drift = {}
    for lab_ in C.PLABELS:
        drift[lab_] = h1.loc[h1["period"] == lab_, "ret_bps"].mean()
    for h in hours:
        s = h1[h1[hcol] == h]
        if len(s) < 50:
            continue
        ps = C.period_stats(s["ret_bps"], s["period"])
        row = {"hour": int(h), **C.flatten_period_stats(ps)}
        row["sd_bps"] = s["ret_bps"].std()
        row["up_share"] = (s["ret_bps"] > 0).mean()
        rows_r.append(row)
        # volatility / activity table
        v = {"hour": int(h), "n": len(s), "mean_abs_bps": s["abs_bps"].mean(), "range_bps": s["rng_bps"].mean(),
             "abs_over_4bp_cost": s["abs_bps"].mean() / C.COST_LAB_BPS, "ticks_per_min": s["tpm"].mean()}
        for col, nm in [("rel_abs_bps", "rel_abs"), ("rel_rng_bps", "rel_range"), ("rel_v", "rel_ticks")]:
            n_, mu, se, t = C.cluster_mean_t(s[col].values - 1.0, s["month"].values)
            v[nm] = 1.0 + mu
            if nm == "rel_range":
                v["t_range"] = t
            if nm == "rel_ticks":
                v["t_ticks"] = t
        for lab_ in C.PLABELS:
            sp = s[s["period"] == lab_]
            v[f"rel_range_{lab_}"] = sp["rel_rng_bps"].mean()
        for lab_ in C.PLABELS:
            sp = s[s["period"] == lab_]
            v[f"rel_ticks_{lab_}"] = sp["rel_v"].mean()
        rows_v.append(v)
    R = pd.DataFrame(rows_r)
    V = pd.DataFrame(rows_v)
    K = len(R)
    C.save_table(
        R, f"t01_ret_hour_{tag}",
        title=f"Mean 1h return (open to close, bps) by {label} hour of day, t-stat (one obs per day), by sub-period",
        K=[K, 3 * K],
        note=(f"Average 1h drift per sub-period (bps/hour): " + ", ".join(f"{k}: {v:.3f}" for k, v in drift.items())
              + ". Only complete trading days (>=1300 minutes)."),
    )
    C.save_table(
        V, f"t01_vol_hour_{tag}",
        title=f"Volatility, range and activity by {label} hour: level relative to the same day's average hour (1.0 = average)",
        K=[K],
        note="rel_* = mean over days of (hourly value / that day's mean over hours); t_* tests rel=1 with month-clustered errors. "
        "ticks_per_min = vendor tick count per minute (activity proxy, not volume). abs_over_4bp_cost = mean |1h return| / 4 bps.",
    )
    return R, V


R_ny, V_ny = hour_tables("ny_h", "ny", "New York")
R_ld, V_ld = hour_tables("ldn_h", "ldn", "London")

# --------------------------------------------------------------------------- sessions
g = m[m["tday"].isin(full_days)].groupby(["tday", "sess"], observed=True)
S = g.agg(o=("o", "first"), c=("c", "last"), h=("h", "max"), l=("l", "min"), v=("v", "sum"), n=("c", "size"))
S["rv"] = g["r1"].apply(lambda x: np.nansum(x.values ** 2))
S = S.reset_index()
S["ret_bps"] = 1e4 * np.log(S["c"] / S["o"])
S["rng_bps"] = 1e4 * (S["h"] - S["l"]) / S["c"]
S["period"] = C.period_labels(S["tday"])
S["tpm"] = S["v"] / S["n"]
S["hours"] = S["n"] / 60.0
S["vol_per_sqrt_h"] = 1e4 * np.sqrt(S["rv"]) / np.sqrt(S["hours"])
S["month"] = pd.DatetimeIndex(S["tday"]).to_period("M").astype(str)
S = S[S["sess"] != "close"]
rows = []
for s_ in C.SESSIONS:
    x = S[S["sess"] == s_]
    ps = C.period_stats(x["ret_bps"], x["period"])
    row = {"session": s_, **C.flatten_period_stats(ps)}
    row.update(sd_bps=x["ret_bps"].std(), mean_hours=x["hours"].mean(), mean_range_bps=x["rng_bps"].mean(),
               rv_bps=1e4 * np.sqrt(x["rv"].mean()), vol_per_sqrt_hour_bps=x["vol_per_sqrt_h"].mean(),
               ticks_per_min=x["tpm"].mean())
    for lab_ in C.PLABELS:
        row[f"vol_per_sqrt_h_{lab_}"] = x.loc[x["period"] == lab_, "vol_per_sqrt_h"].mean()
    rows.append(row)
T_sess = pd.DataFrame(rows)
C.save_table(
    T_sess, "t01_session",
    title="Session return (first open to last close, bps), volatility per sqrt(hour), range and ticks",
    K=[5, 15],
    note="Sessions: roll 18-20 NY; asia 20 NY to 08 London; london 08 London to 08 NY; overlap 08-12 NY; nypm 12-17 NY. "
    "Complete trading days only.",
)
S.to_csv(C.TABLES / "session_returns_by_day.csv", index=False)

# --------------------------------------------------------------------------- gaps
dg = d[d["gap"].notna() & (d["n"] >= 300)].copy()
dg["gap_bps"] = 1e4 * dg["gap"]
dg["gap_kind"] = np.where(dg["wd"] == 0, "weekend (Fri close -> Sun 18:00 NY open)", "daily (17:00 -> 18:00 NY)")
rows = []
for kind, x in dg.groupby("gap_kind"):
    ps = C.period_stats(x["gap_bps"], x["period"])
    row = {"gap": kind, **C.flatten_period_stats(ps)}
    row.update(sd_bps=x["gap_bps"].std(), mean_abs_bps=x["gap_bps"].abs().mean(),
               share_abs_gt_4bp=(x["gap_bps"].abs() > 4).mean(), share_abs_gt_10bp=(x["gap_bps"].abs() > 10).mean())
    rows.append(row)
T_gap = pd.DataFrame(rows)
C.save_table(T_gap, "t01_roll_gap", title="Gap between the last close before the 17:00 NY roll / weekend and the next open (bps)",
             K=[2, 6], note="The gap is not part of any intraday bar return above; a strategy holding through the roll earns it.")

# post-roll first-hour profile
mm = m[(m["mins"] >= 0) & (m["mins"] < 180) & m["tday"].isin(full_days)].copy()
mm["rng_bps_1m"] = 1e4 * (mm["h"] - mm["l"]) / mm["c"]
mm["kind"] = np.where(mm["wd"] == 0, "Sunday open", "Mon-Thu evening reopen")
mm["bucket"] = (mm["mins"] // 5) * 5
ref = mm[(mm["mins"] >= 120) & (mm["mins"] < 180)].groupby("kind")[["rng_bps_1m", "v"]].mean()
rows = []
for (kind, b), x in mm[mm["mins"] < 60].groupby(["kind", "bucket"]):
    rows.append({"open": kind, "minutes_after_18:00NY": f"{b}-{b+5}", "n_minutes": len(x),
                 "ticks_per_min": x["v"].mean(), "range_1m_bps": x["rng_bps_1m"].mean(),
                 "range_vs_20-21NY": x["rng_bps_1m"].mean() / ref.loc[kind, "rng_bps_1m"],
                 "ticks_vs_20-21NY": x["v"].mean() / ref.loc[kind, "v"]})
T_roll = pd.DataFrame(rows)
C.save_table(T_roll, "t01_postroll_profile", title="First hour after the 18:00 NY reopen: activity and 1-minute range in 5-minute buckets",
             note="Relative columns divide by the same statistic for 20:00-21:00 NY (hour 2-3 of the trading day).")

# --------------------------------------------------------------------------- weekday / dom / month (daily level)
dfull["wk"] = (dfull.index - pd.to_timedelta(dfull["wd"], unit="D")).astype(str)
wk_ok = dfull.groupby("wk")["n"].transform("size") == 5
for col in ["rng_bps", "tick_min"]:
    dfull["rel_" + col] = np.nan
    dfull.loc[wk_ok, "rel_" + col] = dfull.loc[wk_ok, col] / dfull.loc[wk_ok].groupby("wk")[col].transform("mean")


def day_group_table(key: pd.Series, labels: list, relcols: dict, name: str, title: str, K, note: str, keyname: str):
    rows = []
    for lab_ in labels:
        sel = dfull[key == lab_]
        if len(sel) < 10:
            continue
        ps = C.period_stats(sel["ret_bps"], sel["period"])
        row = {keyname: lab_, **C.flatten_period_stats(ps)}
        row["sd_bps"] = sel["ret_bps"].std()
        row["mean_abs_bps"] = sel["abs_bps"].mean()
        row["range_bps"] = sel["rng_bps"].mean()
        for col, nm in relcols.items():
            ok = sel[col].notna()
            n_, mu, se, t = C.cluster_mean_t(sel.loc[ok, col].values - 1.0, sel.loc[ok, "month"].values)
            row[f"rel_{nm}"] = 1 + mu
            row[f"t_{nm}"] = t
        rows.append(row)
    T = pd.DataFrame(rows)
    C.save_table(T, name, title=title, K=K, note=note)
    return T


T_wd = day_group_table(
    dfull["wd"], list(range(5)), {"rel_rng_bps": "range", "rel_tick_min": "ticks"}, "t01_weekday",
    "Trading-day close-to-close return (bps), range and ticks by weekday of the trading day (Mon day starts Sunday 18:00 NY)",
    [5, 15], "rel_* relative to the average day of the same complete week; wd 0=Mon .. 4=Fri.", "wd")

dfull["dom"] = dfull.index.day
mon_ok = dfull.groupby("month")["n"].transform("size") >= 15
for col in ["rng_bps", "tick_min"]:
    dfull["relm_" + col] = np.nan
    dfull.loc[mon_ok, "relm_" + col] = dfull.loc[mon_ok, col] / dfull.loc[mon_ok].groupby("month")[col].transform("mean")
T_dom = day_group_table(
    dfull["dom"], list(range(1, 32)), {"relm_rng_bps": "range", "relm_tick_min": "ticks"}, "t01_day_of_month",
    "Trading-day return (bps), range and ticks by calendar day of month (31 cells, about 55-60 days each)",
    [31, 93], "rel_* relative to the average day of the same calendar month. About 7 independent observations per year per cell; "
    "day-of-month cells 29-31 are thin.", "day")

# month of year: monthly return and realised vol, 7 years -> t with df=6, plus sign counts
dfull["moy"] = dfull.index.month
dfull["yr"] = dfull.index.year
mret = dfull.groupby(["yr", "moy"]).agg(ret=("ret_bps", "sum"), rv=("ret_bps", lambda x: np.sqrt(np.mean(x**2))),
                                          rngm=("rng_bps", "mean"), tpm=("tick_min", "mean"), nd=("n", "size")).reset_index()
mret = mret[mret["nd"] >= 15]
mret["rel_rv"] = mret["rv"] / mret.groupby("yr")["rv"].transform("mean")
mret["rel_rng"] = mret["rngm"] / mret.groupby("yr")["rngm"].transform("mean")
mret["rel_tpm"] = mret["tpm"] / mret.groupby("yr")["tpm"].transform("mean")
rows = []
for mo in range(1, 13):
    x = mret[mret["moy"] == mo]
    n_, mu, se, t = C.cluster_mean_t(x["ret"].values)
    row = {"month": mo, "n_years": n_, "mean_monthly_bps": mu, "t": t, "years_positive": int((x["ret"] > 0).sum())}
    for lab_, a, b in C.PERIODS:
        xs = x[(x["yr"] >= a.year) & (x["yr"] <= b.year)]
        row[f"mean_{lab_}"] = xs["ret"].mean()
        row[f"pos_{lab_}"] = f"{int((xs['ret'] > 0).sum())}/{len(xs)}"
    for col, nm in [("rel_rv", "vol"), ("rel_rng", "range"), ("rel_tpm", "ticks")]:
        n_, mu2, se2, t2 = C.cluster_mean_t(x[col].values - 1.0)
        row[f"rel_{nm}"] = 1 + mu2
        row[f"t_{nm}"] = t2
    rows.append(row)
T_moy = pd.DataFrame(rows)
C.save_table(T_moy, "t01_month_of_year", title="Calendar month: monthly return (bps), and volatility/range/ticks relative to the year's average month",
             K=12, note="Only 7 observations per cell (one per year): t has about 6 degrees of freedom (5% critical value 2.45), "
             "so read years_positive and the sub-period means rather than t. Sub-period columns hold 2-3 years each.")

# --------------------------------------------------------------------------- constant-spread flags by NY hour
mh = m[m["tday"].isin(full_days)].copy()
mh["rng_bps_1m"] = 1e4 * (mh["h"] - mh["l"]) / mh["c"]
mh["flat"] = (mh["h"] == mh["l"]).astype(float)
grp = mh.groupby("ny_h")
F = pd.DataFrame({
    "ny_hour": grp.size().index,
    "minutes": grp.size().values,
    "ticks_per_min_median": grp["v"].median().values,
    "median_1m_range_bps": grp["rng_bps_1m"].median().values,
    "flat_minute_share": grp["flat"].mean().values,
})
F = F[F["minutes"] > 5000].copy()
overall_med_ticks = mh["v"].median()
F["ticks_vs_overall_median"] = F["ticks_per_min_median"] / overall_med_ticks
F["range_1m_over_3bp_spread"] = F["median_1m_range_bps"] / C.MODEL_SPREAD_BPS
# noise ratio from minute data: (sum of 1m returns over the hour)^2 / sum of squared 1m returns
hh = mh.groupby(["tday", "ny_h"]).agg(sr=("r1", lambda x: np.nansum(x.values)), ssq=("r1", lambda x: np.nansum(x.values ** 2)))
hh = hh.reset_index()
nr = hh.groupby("ny_h").apply(lambda x: x["sr"].pow(2).mean() / x["ssq"].mean(), include_groups=False)
F["var_ratio_1h_over_1m"] = F["ny_hour"].map(nr)
F["mean_abs_1h_bps"] = F["ny_hour"].map(V_ny.set_index("hour")["mean_abs_bps"])
F["abs1h_over_4bp"] = F["mean_abs_1h_bps"] / C.COST_LAB_BPS
flag = []
for _, r in F.iterrows():
    f = []
    if r["ny_hour"] in (18, 19):
        f.append("post-roll reopen")
    if r["ticks_vs_overall_median"] < 0.6:
        f.append("thin quotes: real spread likely wider than modelled 3 bps")
    if r["range_1m_over_3bp_spread"] < 1.0:
        f.append("median 1m range below the modelled spread")
    if r["abs1h_over_4bp"] < 1.5:
        f.append("typical 1h move under 1.5x round-trip cost")
    flag.append("; ".join(f))
F["flags"] = flag
C.save_table(F, "t01_spread_flags", title="Hours where a constant 3 bps spread is likely misleading (activity proxies; real spread is not observed in mid data)",
             note="Quote tick counts are an activity proxy: a thin hour usually carries a wider real spread. "
             "var_ratio_1h_over_1m below 1 means 1-minute returns reverse inside the hour (noise / stale quotes).")

# basic numbers used in the text
extra = pd.DataFrame([
    {"stat": "trading days (full)", "value": int(d["full"].sum())},
    {"stat": "trading days (partial, excluded)", "value": int((~d["full"]).sum())},
    {"stat": "overall median ticks per minute", "value": overall_med_ticks},
    {"stat": "mean daily return bps", "value": dfull["ret_bps"].mean()},
    {"stat": "sd daily return bps", "value": dfull["ret_bps"].std()},
    {"stat": "mean daily range bps", "value": dfull["rng_bps"].mean()},
])
C.save_table(extra, "t01_basics", title="Basic sample facts")
print("a01 done")
print(R_ny.round(2).to_string())
print(V_ny.round(2).to_string())
print(T_sess.round(2).to_string())
