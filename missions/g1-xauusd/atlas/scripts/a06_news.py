"""Topic 6: large hourly moves, US data hours (08:30 and 14:00 New York), London fixes (10:30 and 15:00 London).

Large moves: a 1h bar (open to close) whose return exceeds k trailing standard deviations, where the standard deviation is the
root mean square of the same NY hour's returns over the previous 20 trading days (hour-matched, so intraday seasonality does not
manufacture "large" moves at 08:00-10:00), or, as a robustness variant, the plain standard deviation of the previous 120 hourly bars.
Forward returns from the close of the large bar over the next 1, 4 and 23 bars (about 1h, 4h, 1 trading day), signed so that
continuation is positive, against a matched baseline of ORDINARY hourly moves (0.5 <= |z| <= 1.5) in the same NY hour, ATR quintile
and sub-period, signed by their own direction.

US data hours: the 5-minute move from 08:30 (and 14:00) NY, forward returns after it, and the volatility profile in minutes
around the release.  Baseline: ordinary 5-minute windows 07:00-16:00 NY away from the main release times, with the same
|move| (decile of the real windows, in daily ATR units), same ATR quintile and sub-period.  FOMC (14:00) and NFP / CPI (08:30)
days cannot be identified without a calendar, so those hours mix release and no-release days.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import common as C

m = C.minute_frame()
d = C.daily_table(m)
full_days = d.index[d["full"]]
dfull = d[d["full"]]
q_atr = np.nanpercentile(dfull["atr14_bps"].values, [20, 40, 60, 80])

# =============================================================================== A. large hourly moves
h1 = C.add_time(C.bars("XAUUSD", "1h"))
h1 = h1[h1["sess"] != "close"].copy()
n = len(h1)
ts = h1.index.asi8
c = h1["c"].values
h1["r"] = np.log(h1["c"] / h1["o"])
h1["r2"] = h1["r"] ** 2
h1["sig_hm"] = np.sqrt(h1.groupby("ny_h")["r2"].transform(lambda x: x.shift(1).rolling(20, min_periods=15).mean()))
h1["sig_plain"] = h1["r"].shift(1).rolling(120, min_periods=80).std()
h1["z_hm"] = h1["r"] / h1["sig_hm"]
h1["z_plain"] = h1["r"] / h1["sig_plain"]
dp = d.index.get_indexer(pd.DatetimeIndex(h1["tday"].values))
h1["aq"] = np.digitize(d["atr14_bps"].values[dp], q_atr)
h1["full"] = d["full"].values[dp]
h1["per"] = [C.PLABELS.index(p) if p in C.PLABELS else -1 for p in h1["period"].values]
for k in (1, 4, 23):
    j = np.minimum(np.arange(n) + k, n - 1)
    ok = (np.arange(n) + k < n) & (ts[j] - ts < 6 * 86400 * 10**9)
    h1[f"f{k}"] = np.where(ok, np.log(c[j] / c) * 1e4, np.nan)  # bps
h1["dir"] = np.sign(h1["r"]).astype(int)
for k in (1, 4, 23):
    h1[f"S{k}"] = h1["dir"] * h1[f"f{k}"]
h1["tday_s"] = pd.DatetimeIndex(h1["tday"].values)

rows = []
for variant, zc in [("hour-matched sd (main)", "z_hm"), ("plain trailing 120h sd (unadjusted)", "z_plain")]:
    base_mask = h1["full"] & (h1[zc].abs() >= 0.5) & (h1[zc].abs() <= 1.5) & (h1["per"] >= 0)
    pool = h1[base_mask]
    for thr in (2, 3):
        for dname, dsel in [("up (z>k)", h1[zc] > thr), ("down (z<-k)", h1[zc] < -thr), ("both (continuation +)", h1[zc].abs() > thr)]:
            ev = h1[h1["full"] & (h1["per"] >= 0) & dsel].copy()
            if dname.startswith("both"):
                pass
            for k, lab_k in [(1, "next 1h"), (4, "next 4h"), (23, "next ~1 day")]:
                col = f"S{k}"
                ev_ok = ev[ev[col].notna()]
                keys = [["ny_h", "aq", "per", "dir"], ["ny_h", "per", "dir"], ["ny_h", "dir"], ["dir"]]
                ev2 = ev_ok.rename(columns={"ny_h": "ny_h"})
                bm = C.hier_match(ev2, pool, keys, [col])
                for lab_ in ["all"] + C.PLABELS:
                    sel = np.ones(len(ev2), bool) if lab_ == "all" else ev2["per"].values == C.PLABELS.index(lab_)
                    e = ev2[sel]
                    b = bm.loc[e.index, col]
                    ok = b.notna()
                    e, b = e[ok], b[ok]
                    if len(e) < 8:
                        continue
                    g_ = e["tday_s"].values
                    s0 = C.cluster_mean_t(e[col].values, g_)
                    s1 = C.cluster_mean_t(e[col].values - b.values, g_)
                    rows.append({"variant": variant, "threshold_sd": thr, "move": dname, "horizon": lab_k, "period": lab_, "n": len(e),
                                 "mean_continuation_bps": s0[1], "t_vs_zero": s0[3], "baseline_ordinary_moves_bps": b.mean(),
                                 "diff_bps": s1[1], "t_diff": s1[3], "P_continue": (e[col] > 0).mean(),
                                 "mean_abs_trigger_move_bps": 1e4 * e["r"].abs().mean()})
LM = pd.DataFrame(rows)
LM.to_csv(C.TABLES / "t06_large_moves_long.csv", index=False)
cmp_rows = []
for (variant, thr, mv, hz), g_ in LM.groupby(["variant", "threshold_sd", "move", "horizon"], sort=False):
    ga = g_[g_["period"] == "all"]
    if len(ga) == 0:
        continue
    r = ga.iloc[0]
    row = {"variant": variant, "k_sd": thr, "move": mv, "horizon": hz, "n": int(r["n"]), "trigger_bps": r["mean_abs_trigger_move_bps"],
           "cont_bps": r["mean_continuation_bps"], "t": r["t_vs_zero"], "baseline_bps": r["baseline_ordinary_moves_bps"], "diff_bps": r["diff_bps"],
           "t_diff": r["t_diff"], "P_continue": r["P_continue"]}
    for lab_ in C.PLABELS:
        gp = g_[g_["period"] == lab_]
        row[f"diff_{lab_}"] = gp["diff_bps"].iloc[0] if len(gp) else np.nan
        row[f"t_{lab_}"] = gp["t_diff"].iloc[0] if len(gp) else np.nan
    cmp_rows.append(row)
LMc = pd.DataFrame(cmp_rows)
order_move = {"up (z>k)": 0, "down (z<-k)": 1, "both (continuation +)": 2}
LMc["o"] = LMc["move"].map(order_move)
LMc = LMc.sort_values(["variant", "k_sd", "o"], kind="stable").drop(columns="o")
C.save_table(LMc, "t06_large_moves", title="After a 1-hour move larger than 2 or 3 trailing standard deviations: signed forward return (continuation positive) vs ordinary hourly moves",
             K=[len(LMc), 3 * len(LMc)],
             note="Forward windows start at the close of the large bar. 'both' signs each event by its own direction. diff = event minus matched baseline "
             "(same NY hour, ATR quintile, sub-period, direction; baseline = hourly moves with 0.5<=|z|<=1.5). t clusters by trading day. Events cluster in time "
             "(volatility bursts), so effective sample sizes are smaller than n.")
# frequency of large moves
fr_rows = []
for thr in (2, 3):
    for lab_ in ["all"] + C.PLABELS:
        x = h1[h1["full"] & h1["z_hm"].notna()]
        x = x if lab_ == "all" else x[x["period"] == lab_]
        fr_rows.append({"threshold_sd": thr, "period": lab_, "hours": len(x), "share_up": (x["z_hm"] > thr).mean(), "share_down": (x["z_hm"] < -thr).mean(),
                        "normal_expectation_each_side": float(1 - __import__("scipy.stats", fromlist=["norm"]).norm.cdf(thr))})
C.save_table(pd.DataFrame(fr_rows), "t06_large_move_frequency", title="How often a 1h move exceeds k trailing hour-matched standard deviations (fat tails vs normal)")

# =============================================================================== B/C. pivots for window work
mf = m[m["tday"].isin(full_days)].copy()


def pv(col, how, key):
    s = mf.groupby(["tday", key])[col].agg(how).unstack(key)
    return s.reindex(columns=range(1440))


NYO, NYC = pv("o", "first", "ny_min"), pv("c", "last", "ny_min")
LDO, LDC = pv("o", "first", "ldn_min"), pv("c", "last", "ldn_min")
R1NY = mf.assign(a=mf["r1"].abs()).groupby(["tday", "ny_min"])["a"].mean().unstack("ny_min").reindex(columns=range(1440))
R1LD = mf.assign(a=mf["r1"].abs()).groupby(["tday", "ldn_min"])["a"].mean().unstack("ldn_min").reindex(columns=range(1440))
days = NYO.index
per_day = np.array([C.PLABELS.index(p) if p in C.PLABELS else -1 for p in C.period_labels(days)])
aq_day = np.digitize(d["atr14_bps"].reindex(days).values, q_atr)
atr_bps_day = d["atr14_bps"].reindex(days).values


def wret(O, Cc, a, b):
    """log return in bps from the open of minute a to the close of minute b-1 (clock minutes)."""
    return 1e4 * np.log(Cc[b - 1].values / O[a].values)


# ---- volatility profile around releases (5-minute buckets of mean |1m return|, relative to a pre-release reference)
def vol_profile(R1, t0, label, groups):
    rows = []
    ref_cols = range(t0 - 60, t0 - 30)
    for gname, gmask in groups.items():
        sub = R1.loc[gmask]
        ref = np.nanmean(sub[list(ref_cols)].values)
        for b0 in range(-30, 65, 5):
            cols = list(range(t0 + b0, t0 + b0 + 5))
            v = np.nanmean(sub[cols].values)
            row = {"release": label, "days_group": gname, "minutes_from_release": f"{b0:+d}..{b0+5:+d}", "n_days": int(len(sub)),
                   "mean_abs_1m_bps": v * 1e4, "ratio_to_pre": v / ref}
            for p_i, p_ in enumerate(C.PLABELS):
                s2 = sub[per_day[gmask.values if hasattr(gmask, 'values') else gmask] == p_i]
                row[f"ratio_{p_}"] = np.nanmean(s2[cols].values) / np.nanmean(s2[list(ref_cols)].values)
            rows.append(row)
    return rows


dts = pd.DatetimeIndex(days)
first_fri = (dts.dayofweek == 4) & (dts.day <= 7)
allm = pd.Series(True, index=days)
groups_us = {"all days": allm, "first Friday of month (NFP proxy)": pd.Series(first_fri, index=days),
             "Thursday (jobless claims)": pd.Series(dts.dayofweek == 3, index=days),
             "Tue/Wed (no weekly regular)": pd.Series(np.isin(dts.dayofweek, [1, 2]), index=days)}
vp = vol_profile(R1NY, 510, "08:30 NY", groups_us)
vp += vol_profile(R1NY, 600, "10:00 NY", {"all days": allm})
vp += vol_profile(R1NY, 840, "14:00 NY", {"all days": allm})
vp += vol_profile(R1NY, 570, "09:30 NY (US equity open)", {"all days": allm})
vp += vol_profile(R1LD, 10 * 60 + 30, "10:30 London (AM fix)", {"all days": allm})
vp += vol_profile(R1LD, 15 * 60, "15:00 London (PM fix)", {"all days": allm})
VP = pd.DataFrame(vp)
VP.to_csv(C.TABLES / "t06_vol_profile_long.csv", index=False)
# compact: ratio in the first 5 minutes and 5-10, 10-30, by release
comp = []
for (rel, g_), x in VP.groupby(["release", "days_group"], sort=False):
    x = x.set_index("minutes_from_release")
    row = {"release": rel, "days": g_, "n_days": int(x["n_days"].iloc[0]), "ratio_-30..-5": x.loc[["-30..-25", "-25..-20", "-20..-15", "-15..-10", "-10..-5"], "ratio_to_pre"].mean(),
           "ratio_-5..0": x.loc["-5..+0", "ratio_to_pre"], "ratio_0..5": x.loc["+0..+5", "ratio_to_pre"], "ratio_5..10": x.loc["+5..+10", "ratio_to_pre"],
           "ratio_10..30": x.loc[["+10..+15", "+15..+20", "+20..+25", "+25..+30"], "ratio_to_pre"].mean(), "ratio_30..60": x.loc[["+30..+35", "+35..+40", "+40..+45", "+45..+50", "+50..+55", "+55..+60"], "ratio_to_pre"].mean(),
           "mean_abs_1m_bps_at_0..5": x.loc["+0..+5", "mean_abs_1m_bps"]}
    for p_ in C.PLABELS:
        row[f"ratio_0..5_{p_}"] = x.loc["+0..+5", f"ratio_{p_}"]
    comp.append(row)
VPc = pd.DataFrame(comp)
C.save_table(VPc, "t06_release_vol", title="Volatility around scheduled releases and fixes: mean |1-minute return| relative to the quiet reference window (-60..-30 min)",
             note="08:30 NY = US data; 10:00 NY = second-tier data and the 15:00 London PM fix in standard weeks; 14:00 NY mixes FOMC and no-FOMC days (cannot be separated without a calendar). "
             "London fixes use London local time. Ratio of 1 = same as the reference window.")

# ---- reaction after the first 5 minutes of a release vs ordinary 5-minute windows
slots_all = list(range(420, 960, 5))  # 07:00 .. 15:55 NY window starts
excl = set()
for t in (510, 570, 600, 840):
    for s in range(t - 10, t + 10, 5):
        excl.add(s)
ordinary = [s for s in slots_all if s not in excl]
HZ = {"25m": 30, "85m": 90, "rest of day": None}


def windows(starts):
    out = []
    for s in starts:
        m5 = wret(NYO, NYC, s, s + 5)
        fw = {}
        for nm, off in HZ.items():
            end = off + s if off is not None else 1020
            if end <= s + 5:
                fw[nm] = np.full(len(days), np.nan)
            else:
                fw[nm] = wret(NYO, NYC, s + 5, end)
        out.append(pd.DataFrame({"tday": days, "slot": s, "m5": m5, **{f"F_{k}": v for k, v in fw.items()}, "per": per_day, "aq": aq_day,
                                 "atr_bps": atr_bps_day}))
    return pd.concat(out, ignore_index=True)


OW = windows(ordinary)
OW["z"] = OW["m5"].abs() / OW["atr_bps"]
OW["dir"] = np.sign(OW["m5"]).fillna(0).astype(int)
OW = OW.dropna(subset=["m5", "z"])
rows = []
for label, slot in [("08:30 NY", 510), ("14:00 NY", 840), ("10:00 NY", 600), ("09:30 NY", 570)]:
    EW = windows([slot])
    EW["z"] = EW["m5"].abs() / EW["atr_bps"]
    EW["dir"] = np.sign(EW["m5"]).fillna(0).astype(int)
    EW = EW[EW["per"] >= 0].dropna(subset=["m5", "z"])
    EW = EW[EW["dir"] != 0]
    # size classes of the release move: all days, and the biggest 20% of |move| (unknown ex ante, descriptive)
    zq = np.quantile(EW["z"].values, [0.5, 0.8])
    for cls, mask in [("all days", np.ones(len(EW), bool)), ("top 20% by |move|", EW["z"].values >= zq[1])]:
        E = EW[mask].copy()
        edges = np.quantile(E["z"].values, np.linspace(0, 1, 7))[1:-1]
        E["mbin"] = np.digitize(E["z"].values, edges)
        pool = OW[(OW["per"] >= 0) & (OW["z"] >= E["z"].min()) & (OW["dir"] != 0)].copy()
        pool["mbin"] = np.digitize(pool["z"].values, edges)
        for hz in HZ:
            col = f"F_{hz}"
            Es = E.copy()
            Es["S"] = Es["dir"] * Es[col]
            pool["S"] = pool["dir"] * pool[col]
            Es = Es[Es["S"].notna()]
            bm = C.hier_match(Es, pool, [["mbin", "aq", "per", "dir"], ["mbin", "per", "dir"], ["mbin", "dir"], ["dir"]], ["S"])
            for lab_ in ["all"] + C.PLABELS:
                sel = np.ones(len(Es), bool) if lab_ == "all" else Es["per"].values == C.PLABELS.index(lab_)
                e = Es[sel]
                b = bm.loc[e.index, "S"]
                ok = b.notna()
                e, b = e[ok], b[ok]
                if len(e) < 8:
                    continue
                s0 = C.cluster_mean_t(e["S"].values)
                s1 = C.cluster_mean_t(e["S"].values - b.values)
                rows.append({"release": label, "days": cls, "horizon_after_first_5min": hz, "period": lab_, "n": len(e),
                             "mean_first5_move_bps": e["m5"].abs().mean(), "mean_continuation_bps": s0[1], "t_vs_zero": s0[3],
                             "baseline_bps": b.mean(), "diff_bps": s1[1], "t_diff": s1[3], "P_continue": (e["S"] > 0).mean()})
NW = pd.DataFrame(rows)
NW.to_csv(C.TABLES / "t06_release_reaction_long.csv", index=False)
cmp_rows = []
for (rel, cls, hz), g_ in NW.groupby(["release", "days", "horizon_after_first_5min"], sort=False):
    ga = g_[g_["period"] == "all"]
    if len(ga) == 0:
        continue
    r = ga.iloc[0]
    row = {"release": rel, "days": cls, "horizon": hz, "n": int(r["n"]), "first5_move_bps": r["mean_first5_move_bps"], "cont_bps": r["mean_continuation_bps"], "t": r["t_vs_zero"],
           "baseline_bps": r["baseline_bps"], "diff_bps": r["diff_bps"], "t_diff": r["t_diff"], "P_continue": r["P_continue"]}
    for lab_ in C.PLABELS:
        gp = g_[g_["period"] == lab_]
        row[f"diff_{lab_}"] = gp["diff_bps"].iloc[0] if len(gp) else np.nan
        row[f"t_{lab_}"] = gp["t_diff"].iloc[0] if len(gp) else np.nan
    cmp_rows.append(row)
NWc = pd.DataFrame(cmp_rows)
C.save_table(NWc, "t06_release_reaction", title="After the first 5 minutes of the 08:30 / 14:00 / 10:00 / 09:30 NY hours: continuation (positive) or reversal (negative) of that move",
             K=[len(NWc), 3 * len(NWc)],
             note="First-5-minute move measured from the open of the release minute; forward windows start after it. Baseline = ordinary 5-minute windows (07:00-16:00 NY, away from the "
             "main release times) matched on |move| (sextiles of the real windows, in daily-ATR units), ATR quintile, sub-period and direction. 'top 20%' is chosen ex post by size "
             "(descriptive, not tradable as stated). FOMC / NFP days are not identified.")

# ---- tails at 14:00 / 08:30
rows = []
for label, slot in [("08:30 NY", 510), ("14:00 NY", 840)]:
    EW = windows([slot]).dropna(subset=["m5"])
    ref = OW[OW["z"].notna()]
    ref_q = np.nanmedian(np.abs(ref["m5"].values))
    for thr in (3, 5):
        x = EW["m5"].abs() / ref_q
        row = {"release": label, "threshold": f"|first 5m move| > {thr} x median ordinary 5m |move| ({ref_q:.1f} bps)", "days": len(EW),
               "share_of_days": (x > thr).mean(), "days_count": int((x > thr).sum()),
               "share_ordinary_windows": (np.abs(ref["m5"].values) / ref_q > thr).mean(), "per_year": float((x > thr).sum()) / 7.0}
        for lab_ in C.PLABELS:
            sel = EW["per"].values == C.PLABELS.index(lab_)
            row[f"share_{lab_}"] = (x[sel] > thr).mean()
        rows.append(row)
TL = pd.DataFrame(rows)
C.save_table(TL, "t06_release_tails", title="How often is the release window extreme (spike days)?",
             note="FOMC meetings are about 8 per year (about 3% of days): a spike share of that order at 14:00 is consistent with FOMC days dominating the tail but cannot "
             "be confirmed without a calendar.")

# =============================================================================== D. London fixes
rows = []
for label, fix in [("10:30 London (AM fix)", 10 * 60 + 30), ("15:00 London (PM fix)", 15 * 60)]:
    pre = wret(LDO, LDC, fix - 60, fix)
    at = wret(LDO, LDC, fix, fix + 5)
    post = wret(LDO, LDC, fix + 5, fix + 65)
    df_ = pd.DataFrame({"pre": pre, "fix5": at, "post": post}, index=days)
    df_["per"] = per_day
    # ordinary same-length windows 09:00-16:00 London excluding fixes +-10 min
    ord_abs = []
    for s in range(9 * 60, 16 * 60, 5):
        if abs(s - 630) <= 10 or abs(s - 900) <= 10:
            continue
        ord_abs.append(np.abs(wret(LDO, LDC, s, s + 5)))
    ord_mean = np.nanmean(np.array(ord_abs))
    for wname in ["pre", "fix5", "post"]:
        for lab_ in ["all"] + C.PLABELS:
            x = df_ if lab_ == "all" else df_[df_["per"] == C.PLABELS.index(lab_)]
            s0 = C.cluster_mean_t(x[wname].values)
            rows.append({"fix": label, "window": {"pre": "60 min before fix", "fix5": "fix 5 minutes", "post": "60 min after fix (from +5)"}[wname], "period": lab_,
                         "n": s0[0], "mean_bps": s0[1], "t": s0[3], "mean_abs_bps": np.nanmean(np.abs(x[wname].values)),
                         "abs_over_ordinary_5m_abs": (np.nanmean(np.abs(x[wname].values)) / ord_mean) if wname == "fix5" else np.nan})
    # reversal: post on pre
    for lab_ in ["all"] + C.PLABELS:
        x = df_.dropna() if lab_ == "all" else df_[df_["per"] == C.PLABELS.index(lab_)].dropna()
        u, v = x["pre"].values - x["pre"].mean(), x["post"].values - x["post"].mean()
        den = np.sqrt(np.sum(u * u) * np.sum(v * v))
        rho = np.sum(u * v) / den
        se = np.sqrt(np.sum(u * u * v * v)) / den
        rows.append({"fix": label, "window": "corr(pre, post)", "period": lab_, "n": len(x), "mean_bps": rho, "t": rho / se, "mean_abs_bps": np.nan, "abs_over_ordinary_5m_abs": np.nan})
FX = pd.DataFrame(rows)
FXw = FX.pivot_table(index=["fix", "window"], columns="period", values=["n", "mean_bps", "t"], sort=False)
FXw.columns = [f"{a}_{b}" for a, b in FXw.columns]
FXw = FXw.reset_index()
FXw = FXw[["fix", "window"] + [f"{a}_{b}" for b in ["all"] + C.PLABELS for a in ["n", "mean_bps", "t"]]]
fixabs = FX[(FX["window"] == "fix 5 minutes") & (FX["period"] == "all")][["fix", "abs_over_ordinary_5m_abs", "mean_abs_bps"]]
C.save_table(FXw, "t06_london_fixes", title="Returns around the London fixes (bps): 60 minutes before, the 5-minute fix window, 60 minutes after; and pre-to-post correlation",
             K=[8, 24],
             note="Times are London local time. For corr(pre, post) the 'mean_bps' columns hold the correlation. Fix-window |move| vs ordinary 5-minute windows (09:00-16:00 London, "
             "excluding the fixes): " + "; ".join(f"{r.fix}: {r.abs_over_ordinary_5m_abs:.2f}x ({r.mean_abs_bps:.1f} bps)" for r in fixabs.itertuples()) + ".")

# ---- is the 15:00 London spike a fix effect or the 10:00 NY data hour? (weeks when London is 4h vs 5h ahead of New York)
noon = mf[mf["ny_min"] == 12 * 60]
offs = pd.Series(((noon["ldn_min"] - noon["ny_min"]) % 1440).values // 60, index=pd.DatetimeIndex(noon["tday"].values))
offs = offs[~offs.index.duplicated()].reindex(days)
a_ldn15 = np.abs(wret(LDO, LDC, 900, 905))
a_ny10 = np.abs(wret(NYO, NYC, 600, 605))
a_ny0830 = np.abs(wret(NYO, NYC, 510, 515))
a_ldn1030 = np.abs(wret(LDO, LDC, 630, 635))
ordv = np.nanmean(np.array([np.abs(wret(LDO, LDC, s_, s_ + 5)) for s_ in range(9 * 60, 16 * 60, 5) if abs(s_ - 630) > 10 and abs(s_ - 900) > 10]))
rows = []
for nm, sel in [("5h offset (usual weeks)", offs.values == 5), ("4h offset (US summer time, UK not)", offs.values == 4)]:
    rows.append({"weeks": nm, "days": int(sel.sum()), "ordinary 5m |move| (bps)": ordv, "|move| 15:00 London": np.nanmean(a_ldn15[sel]), "|move| 10:00 NY": np.nanmean(a_ny10[sel]),
                 "|move| 10:30 London": np.nanmean(a_ldn1030[sel]), "|move| 08:30 NY": np.nanmean(a_ny0830[sel])})
PM = pd.DataFrame(rows)
C.save_table(PM, "t06_pm_fix_vs_us_data", title="Separating the London PM fix (15:00 London) from the 10:00 NY data hour: mean |5-minute move| (bps) in weeks with a 5h vs 4h London-New York offset",
             note="In 4h-offset weeks 15:00 London falls at 11:00 NY and 10:00 NY falls at 14:00 London. If the spike follows the NY clock it is US data; if it follows the London clock it is the fix.")
print(PM.round(2).to_string())
print("a06 done")
print(LMc.round(2).to_string())
print(VPc.round(2).to_string())
print(NWc.round(2).to_string())
print(TL.round(3).to_string())
print(FXw.round(2).to_string())
