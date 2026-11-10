"""Topic 4: behaviour around causal reference levels, against a MATCHED BASELINE.

Levels: previous trading day high / low / close (PDH, PDL, PDC), previous week high / low (PWH, PWL),
Asian range high / low (ASH, ASL; fixed window 20:00-03:00 NY, valid from 03:00 NY), and round numbers
($50 multiples R50, $10 multiples that are not $50 multiples R10, and the placebo offsets $x3/$x7 ROFF).

Event (identical for real levels and for the baseline)
------------------------------------------------------
Work on 5-minute bars.  A level is "armed" from the start of its group (trading day; trading week for
PW levels; 03:00 NY for Asian levels).  Bars inside the first 30 minutes after arming are a dead zone: a
level already inside the running range at the end of the dead zone counts as touched early and gives no
event.  Otherwise the first 5m bar whose running range reaches the level is the FIRST TOUCH.  The touch
bar is classified by its own close: closed beyond the level ("break") or back on the original side
("sweep": pierced and closed back inside).  Forward returns run from that bar's close to +15m, +1h, +4h
and the end of the trading day, signed by the approach direction (positive = continued through the
level, negative = reversed away), in daily-ATR14 units and in bps.

Matched baseline
----------------
For every bar of the same hour of day, trading-day ATR quintile and sub-period, and for the same
signed distance bin (distance from the previous close to the level, in ATR), a PSEUDO level is placed at
that distance from the previous close.  The identical first-touch rule (running range of the group
reaches the pseudo level for the first time on this bar, outside the dead zone) and the identical
touch-bar classification are applied.  The baseline for a real event is the mean outcome of the pseudo
events in its own stratum and the same class (break / sweep).  Real minus baseline isolates what is
special about the level rather than about hour, volatility, distance or the touch geometry.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import common as C

rng = np.random.default_rng(C.SEED)
m = C.minute_frame()
d = C.daily_table(m)
f5 = C.tf_frame("XAUUSD", "5m")
f5 = f5[f5["sess"] != "close"].copy()
n = len(f5)
ts = f5.index.asi8
o, h, l, c = (f5[k].values for k in ["o", "h", "l", "c"])
tday = pd.DatetimeIndex(f5["tday"].values)
dpos = d.index.get_indexer(tday)
atr = d["atr14"].values[dpos]
atr_bps = d["atr14_bps"].values[dpos]
full = d["full"].values[dpos]
mins = f5["mins"].values
nyh = f5["ny_h"].values
sess = f5["sess"].astype(str).values
per_lab = f5["period"].values
per_code = np.array([C.PLABELS.index(p) if p in C.PLABELS else -1 for p in per_lab])
gid_day = dpos
wk = (d.index - pd.to_timedelta(d.index.dayofweek, unit="D"))
wk_codes = pd.factorize(wk)[0]
gid_week = wk_codes[dpos]
valid_atr = np.isfinite(atr) & (atr > 0) & full

q_edges = np.nanpercentile(d["atr14_bps"].values[d["full"].values], [20, 40, 60, 80])
aq = np.digitize(atr_bps, q_edges)  # 0..4

# forward price differences from each bar's close
H = {"15m": 3, "1h": 12, "4h": 48}
Fw = {}
for nm, k in H.items():
    j = np.arange(n) + k
    ok = j < n
    jj = np.minimum(j, n - 1)
    ok &= (ts[jj] - ts == k * 300 * 10**9) & (gid_day[jj] == gid_day)
    F = np.where(ok, c[jj] - c, np.nan)
    Fw[nm] = F
last_idx = pd.Series(np.arange(n)).groupby(gid_day).transform("max").values
FRD = c[last_idx] - c
FRD[last_idx == np.arange(n)] = np.nan
Fw["RD"] = FRD
HOR = ["15m", "1h", "4h", "RD"]

# ---------------------------------------------------------------- running ranges per family anchor
bar_rank = pd.Series(np.arange(n)).groupby(gid_day).cumcount().values


def running(gid, active):
    """Running max of high / min of low within each group counting only bars where `active`."""
    hh = np.where(active, h, -np.inf)
    ll = np.where(active, l, np.inf)
    rmax = pd.Series(hh).groupby(gid).cummax().values
    rmin = pd.Series(ll).groupby(gid).cummin().values
    return rmax, rmin


def pos_since_anchor(gid, active):
    s = pd.Series(active.astype(int))
    return s.groupby(gid).cumsum().values - 1  # 0 at the first active bar


ANCH = {
    "day": dict(gid=gid_day, active=np.ones(n, bool)),
    "week": dict(gid=gid_week, active=np.ones(n, bool)),
    "asia03": dict(gid=gid_day, active=(mins >= 540)),
}
for k_, a_ in ANCH.items():
    a_["rmax"], a_["rmin"] = running(a_["gid"], a_["active"])
    a_["pos"] = np.where(a_["active"], pos_since_anchor(a_["gid"], a_["active"]), -1)
    # running extreme strictly before this bar (within group)
    a_["pmax"] = pd.Series(np.where(a_["pos"] >= 0, a_["rmax"], -np.inf)).groupby(a_["gid"]).shift(1).values
    a_["pmin"] = pd.Series(np.where(a_["pos"] >= 0, a_["rmin"], np.inf)).groupby(a_["gid"]).shift(1).values
    a_["pc"] = pd.Series(c).groupby(a_["gid"]).shift(1).values  # previous close in the group

# ---------------------------------------------------------------- levels per day / week
dd = d.copy()
dd["pdh"] = dd["h"].shift(1)
dd["pdl"] = dd["l"].shift(1)
dd["pdc"] = dd["c"].shift(1)
wkdf = pd.DataFrame({"wk": wk_codes, "h": d["h"].values, "l": d["l"].values}, index=d.index).groupby("wk").agg(h=("h", "max"), l=("l", "min"))
wkdf["pwh"] = wkdf["h"].shift(1)
wkdf["pwl"] = wkdf["l"].shift(1)
dd["pwh"] = wkdf["pwh"].reindex(wk_codes).values
dd["pwl"] = wkdf["pwl"].reindex(wk_codes).values
# Asian range 20:00-03:00 NY
asia = m[(m["mins"] >= 120) & (m["mins"] < 540)].groupby("tday").agg(ah=("h", "max"), al=("l", "min"), an=("c", "size"))
dd = dd.join(asia)
dd.loc[dd["an"] < 300, ["ah", "al"]] = np.nan  # window has 420 minutes
FAMILIES = {
    "PDH": ("day", "pdh"), "PDL": ("day", "pdl"), "PDC": ("day", "pdc"),
    "PWH": ("week", "pwh"), "PWL": ("week", "pwl"),
    "ASH": ("asia03", "ah"), "ASL": ("asia03", "al"),
    "R50": ("day", None), "R10": ("day", None), "ROFF": ("day", None),
}

# group slices (contiguous because bars are time ordered)
def slices(gid):
    ch = np.flatnonzero(np.diff(gid) != 0) + 1
    st = np.r_[0, ch]
    en = np.r_[ch, len(gid)]
    return {int(gid[s]): (s, e) for s, e in zip(st, en)}


SL_day = slices(gid_day)
SL_week = slices(gid_week)


def round_levels(lo, hi, fam):
    k0, k1 = int(np.ceil(lo / 10)), int(np.floor(hi / 10))
    base = np.arange(k0, k1 + 1) * 10.0
    if fam == "R50":
        return base[np.isclose(base % 50, 0)]
    if fam == "R10":
        return base[~np.isclose(base % 50, 0)]
    # ROFF: $3 and $7 above each multiple of 10
    cand = np.concatenate([base - 7, base + 3, base - 3, base + 7])
    cand = cand[(cand >= lo) & (cand <= hi)]
    return np.unique(cand[np.isclose(cand % 10, 3) | np.isclose(cand % 10, 7)])


events = []
levels_info = []  # one row per level: eligibility for the touch-frequency table
for fam, (anc, col) in FAMILIES.items():
    A = ANCH[anc]
    SL = SL_week if anc == "week" else SL_day
    gids = np.unique(A["gid"])
    day_of_group = {}
    for g in gids:
        s, e = SL[int(g)]
        idx = np.arange(s, e)
        act = idx[A["pos"][idx] >= 0]
        if len(act) < 12:
            continue
        a0 = act[0]
        # day-level info: for a week group take the first day's row for ATR (events use each bar's own ATR)
        dpi = dpos[a0]
        if anc == "week":
            # levels are fixed for the week
            Lv = np.array([dd.iloc[dpi][col]])
        elif col is not None:
            Lv = np.array([dd.iloc[dpi][col]])
        else:
            lo, hi = l[act].min(), h[act].max()
            Lv = round_levels(lo, hi, fam)
        Lv = Lv[np.isfinite(Lv)]
        if len(Lv) == 0:
            continue
        rmax = A["rmax"][act]
        rmin = A["rmin"][act]
        top, bot = rmax[5], rmin[5]
        c_anchor = c[act[5]]
        ATR0 = atr[act[5]]
        for Lval in Lv:
            rec = {"fam": fam, "g": int(g), "L": Lval, "atr": ATR0, "x": (Lval - c_anchor) / ATR0 if ATR0 > 0 else np.nan,
                   "tday": tday[a0], "early": False, "touched": False, "eligible": False}
            if Lval > top:
                k = np.searchsorted(rmax, Lval, side="left")
                dirn = 1
            elif Lval < bot:
                k = np.searchsorted(-rmin, -Lval, side="left")
                dirn = -1
            else:
                rec["early"] = True
                levels_info.append(rec)
                continue
            rec["eligible"] = True
            rec["side"] = dirn
            if k >= len(rmax):
                levels_info.append(rec)
                continue
            rec["touched"] = True
            levels_info.append(rec)
            i = act[k]
            pre = c[i - 1]
            events.append((fam, i, Lval, dirn, abs(Lval - pre) / atr[i] if atr[i] > 0 else np.nan))

ev = pd.DataFrame(events, columns=["fam", "i", "L", "dir", "d"])
ev = ev[valid_atr[ev["i"].values] & np.isfinite(ev["d"]) & (ev["d"] > 0)].copy()
ii = ev["i"].values
ev["class"] = np.where(ev["dir"] * (c[ii] - ev["L"]) > 0, "break", "sweep")
ev["hour"] = nyh[ii]
ev["aq"] = aq[ii]
ev["per"] = per_code[ii]
ev["tday"] = tday[ii]
ev["sess"] = sess[ii]
print("events:", ev.groupby("fam").size().to_dict())


def outcomes(idx, dirn):
    out = {}
    for hz in HOR:
        F = Fw[hz][idx]
        out[f"R_{hz}"] = dirn * F / atr[idx]
        out[f"B_{hz}"] = dirn * F / c[idx] * 1e4
    return out


for k_, v_ in outcomes(ii, ev["dir"].values).items():
    ev[k_] = v_

# ---------------------------------------------------------------- baseline pseudo events
NB = 16
MINCNT = 15
results = []
pseudo_all = {}
for fam, (anc, col) in FAMILIES.items():
    A = ANCH[anc]
    e_f = ev[ev["fam"] == fam]
    if len(e_f) < 50:
        continue
    qs = np.quantile(e_f["d"].values, np.linspace(0, 1, NB + 1))
    qs[0], qs[-1] = 0.0, np.inf
    qs = np.unique(qs)
    nb = len(qs) - 1
    bin_e = np.clip(np.digitize(e_f["d"].values, qs[1:-1]), 0, nb - 1)
    reps = np.array([np.median(e_f["d"].values[bin_e == b]) for b in range(nb)])
    e_f = e_f.copy()
    e_f["bin"] = bin_e
    elig = (A["pos"] >= 6) & valid_atr & np.isfinite(A["pc"]) & np.isfinite(A["pmax"]) & np.isfinite(A["pmin"])
    jj = np.flatnonzero(elig)
    pieces = []
    for b in range(nb):
        for dirn in (1, -1):
            Lp = A["pc"][jj] + dirn * reps[b] * atr[jj]
            if dirn == 1:
                hit = (Lp > A["pmax"][jj]) & (h[jj] >= Lp)
                cls_break = c[jj] > Lp
            else:
                hit = (Lp < A["pmin"][jj]) & (l[jj] <= Lp)
                cls_break = c[jj] < Lp
            sel = jj[hit]
            if len(sel) == 0:
                continue
            blk = {"hour": nyh[sel], "aq": aq[sel], "per": per_code[sel], "bin": np.full(len(sel), b), "dir": np.full(len(sel), dirn),
                   "class": np.where(cls_break[hit], "break", "sweep")}
            blk.update(outcomes(sel, np.full(len(sel), float(dirn))))
            pieces.append(pd.DataFrame(blk))
    ps = pd.concat(pieces, ignore_index=True)
    pseudo_all[fam] = ps
    ps["hb"] = ps["hour"] // 3
    e_f["hb"] = e_f["hour"] // 3
    for hz in HOR:
        ps[f"P_{hz}"] = (ps[f"R_{hz}"] > 0).astype(float).where(ps[f"R_{hz}"].notna())
    aggd = {"cnt": ("hour", "size")}
    for hz in HOR:
        aggd[f"R_{hz}"] = (f"R_{hz}", "mean")
        aggd[f"B_{hz}"] = (f"B_{hz}", "mean")
        aggd[f"P_{hz}"] = (f"P_{hz}", "mean")
    # hierarchical matching: finest stratum with at least MINCNT pseudo events; level 0 = hour, ATR quintile, sub-period,
    # distance bin, direction, class; the last levels drop ATR, then the period, then coarsen the hour to a 3-hour block.
    LEVELS = [["hour", "aq", "per", "bin", "dir"], ["hour", "per", "bin", "dir"], ["hour", "bin", "dir"], ["hb", "bin", "dir"], ["bin", "dir"]]
    e_m = e_f.copy()
    e_m["match_level"] = -1
    bcols = ["b_cnt"] + [f"b_{x}_{hz}" for hz in HOR for x in "RBP"]
    for cname in bcols + ["p_sweep_base"]:
        e_m[cname] = np.nan
    for lvl, kk in enumerate(LEVELS):
        keys = kk + ["class"]
        bt = ps.groupby(keys).agg(**aggd).reset_index()
        bt = bt.rename(columns={c_: "b_" + c_ for c_ in bt.columns if c_ not in keys})
        cn = ps.groupby(kk + ["class"]).size().unstack("class").fillna(0)
        for cl in ("break", "sweep"):
            if cl not in cn.columns:
                cn[cl] = 0.0
        cn["p_sweep_base"] = cn["sweep"] / (cn["sweep"] + cn["break"])
        cn = cn[["p_sweep_base"]].reset_index()
        mg = e_f[keys].merge(bt, on=keys, how="left")
        mg2 = e_f[kk].merge(cn, on=kk, how="left")
        need = (e_m["match_level"] < 0).values & (mg["b_cnt"].fillna(0) >= MINCNT).values
        for cname in bcols:
            e_m.loc[need, cname] = mg.loc[need, cname].values
        e_m.loc[need, "p_sweep_base"] = mg2.loc[need, "p_sweep_base"].values
        e_m.loc[need, "match_level"] = lvl
    e_m["fam"] = fam
    results.append(e_m)
EV = pd.concat(results, ignore_index=True)
EV["ok_base"] = EV["match_level"] >= 0
print("events with baseline:", EV.groupby("fam")["ok_base"].mean().round(3).to_dict())
print(EV.groupby(["fam", "match_level"]).size().unstack().fillna(0).astype(int))
EV[["fam", "match_level"]].groupby(["fam", "match_level"]).size().unstack().fillna(0).astype(int).reset_index().to_csv(C.TABLES / "t04_baseline_match_levels.csv", index=False)

# ---------------------------------------------------------------- summary tables
rows = []
for fam in FAMILIES:
    ef = EV[(EV["fam"] == fam) & EV["ok_base"]]
    if len(ef) == 0:
        continue
    for cls in ["break", "sweep", "all"]:
        ec = ef if cls == "all" else ef[ef["class"] == cls]
        for hz in HOR:
            for lab_ in ["all"] + C.PLABELS:
                es = ec if lab_ == "all" else ec[ec["per"] == C.PLABELS.index(lab_)]
                es = es[es[f"R_{hz}"].notna() & es[f"b_R_{hz}"].notna()]
                if len(es) < 10:
                    continue
                dR = es[f"R_{hz}"] - es[f"b_R_{hz}"]
                dB = es[f"B_{hz}"] - es[f"b_B_{hz}"]
                dP = (es[f"R_{hz}"] > 0).astype(float) - es[f"b_P_{hz}"]
                g_ = es["tday"].values
                nn, muR, seR, tR = C.cluster_mean_t(dR.values, g_)
                _, muB, seB, tB = C.cluster_mean_t(dB.values, g_)
                _, muP, seP, tP = C.cluster_mean_t(dP.values, g_)
                _, ev_t_R, _, t_ev = C.cluster_mean_t(es[f"R_{hz}"].values, g_)
                rows.append({"family": fam, "class": cls, "horizon": hz, "period": lab_, "n": nn,
                             "event_mean_R_atr": es[f"R_{hz}"].mean(), "baseline_mean_R_atr": es[f"b_R_{hz}"].mean(),
                             "diff_R_atr": muR, "t_diff_R": tR,
                             "event_mean_bps": es[f"B_{hz}"].mean(), "baseline_mean_bps": es[f"b_B_{hz}"].mean(),
                             "diff_bps": muB, "t_diff_bps": tB,
                             "event_P_continue": (es[f"R_{hz}"] > 0).mean(), "baseline_P_continue": es[f"b_P_{hz}"].mean(),
                             "diff_P": muP, "t_diff_P": tP, "t_event_vs_zero": t_ev})
SUM = pd.DataFrame(rows)
SUM.to_csv(C.TABLES / "t04_level_events_full.csv", index=False)

# compact table: break / sweep x horizon, t by sub-period
comp = []
for (fam, cls, hz), g_ in SUM[SUM["class"].isin(["break", "sweep"])].groupby(["family", "class", "horizon"]):
    ga = g_[g_["period"] == "all"]
    if len(ga) == 0:
        continue
    r = ga.iloc[0]
    row = {"family": fam, "class": cls, "horizon": hz, "n": int(r["n"]), "event_bps": r["event_mean_bps"], "baseline_bps": r["baseline_mean_bps"],
           "diff_bps": r["diff_bps"], "t_diff": r["t_diff_bps"], "P_cont_event": r["event_P_continue"], "P_cont_base": r["baseline_P_continue"]}
    for lab_ in C.PLABELS:
        gp = g_[g_["period"] == lab_]
        row[f"diff_bps_{lab_}"] = gp["diff_bps"].iloc[0] if len(gp) else np.nan
        row[f"t_{lab_}"] = gp["t_diff_bps"].iloc[0] if len(gp) else np.nan
    # sign agreement across sub-periods
    sgn = [np.sign(row[f"diff_bps_{p}"]) for p in C.PLABELS if np.isfinite(row[f"diff_bps_{p}"])]
    row["same_sign_3_periods"] = bool(len(sgn) == 3 and abs(sum(sgn)) == 3)
    comp.append(row)
COMP = pd.DataFrame(comp)
order = {f: i for i, f in enumerate(FAMILIES)}
COMP["o"] = COMP["family"].map(order)
COMP["hz_o"] = COMP["horizon"].map({h_: i for i, h_ in enumerate(HOR)})
COMP = COMP.sort_values(["o", "class", "hz_o"]).drop(columns=["o", "hz_o"])
nfam = COMP["family"].nunique()
Kc = len(COMP)
C.save_table(COMP, "t04_level_events_compact",
             title="First touch of a level: signed forward return (bps; positive = continued in the approach direction) vs the matched baseline",
             K=[Kc, 3 * Kc],
             note="diff_bps = real event minus matched baseline mean (event strata: hour, ATR quintile, sub-period, distance bin, direction, class); t_diff clusters by "
             "trading day. Horizons are strongly overlapping, so the effective number of independent cells is well below K. The baseline's own "
             "sampling error is not included in t_diff (strata hold many pseudo events). R_atr versions are in t04_level_events_full.csv.")

# sweep frequency
rows = []
for fam in FAMILIES:
    ef = EV[(EV["fam"] == fam) & EV["ok_base"] & EV["p_sweep_base"].notna()]
    if len(ef) == 0:
        continue
    for lab_ in ["all"] + C.PLABELS:
        es = ef if lab_ == "all" else ef[ef["per"] == C.PLABELS.index(lab_)]
        isw = (es["class"] == "sweep").astype(float)
        diff = isw - es["p_sweep_base"]
        nn, mu, se, t = C.cluster_mean_t(diff.values, es["tday"].values)
        rows.append({"family": fam, "period": lab_, "n_events": nn, "P(sweep | first touch) real": isw.mean(),
                     "P(sweep) matched baseline": es["p_sweep_base"].mean(), "diff": mu, "t": t,
                     "share_dir_up": (es["dir"] == 1).mean()})
SW = pd.DataFrame(rows)
SWc = SW.pivot(index="family", columns="period", values=["P(sweep | first touch) real", "P(sweep) matched baseline", "diff", "t", "n_events"])
SWc.columns = [f"{a}|{b}" for a, b in SWc.columns]
SW.to_csv(C.TABLES / "t04_sweep_rate_long.csv", index=False)
SW_out = SW[SW["period"] == "all"].drop(columns="period").copy()
for lab_ in C.PLABELS:
    x = SW[SW["period"] == lab_].set_index("family")
    SW_out[f"diff_{lab_}"] = SW_out["family"].map(x["diff"])
    SW_out[f"t_{lab_}"] = SW_out["family"].map(x["t"])
C.save_table(SW_out, "t04_sweep_rate", title="How often is the first touch a sweep (pierced, closed back inside) vs a matched baseline of pseudo levels",
             K=[len(SW_out), 3 * len(SW_out)])

# magnitude: |forward return| after touch vs baseline (does a touch change volatility?)
rows = []
for fam in FAMILIES:
    ef = EV[(EV["fam"] == fam) & EV["ok_base"]]
    if len(ef) == 0:
        continue
    ps = pseudo_all[fam]
    for hz in ["1h", "RD"]:
        keys = ["hour", "aq", "per", "bin", "dir", "class"]
        pm = ps.assign(a=ps[f"B_{hz}"].abs()).groupby(keys)["a"].mean().rename("b_abs").reset_index()
        e2 = ef.merge(pm, on=keys, how="left")
        e2 = e2[e2[f"B_{hz}"].notna() & e2["b_abs"].notna()]
        diff = e2[f"B_{hz}"].abs() - e2["b_abs"]
        nn, mu, se, t = C.cluster_mean_t(diff.values, e2["tday"].values)
        rows.append({"family": fam, "horizon": hz, "n": nn, "mean_abs_move_bps_event": e2[f"B_{hz}"].abs().mean(), "baseline": e2["b_abs"].mean(),
                     "diff_bps": mu, "t": t})
MAG = pd.DataFrame(rows)
C.save_table(MAG, "t04_post_touch_magnitude", title="Size of the move after a first touch (|signed forward return|, bps) vs matched baseline", K=len(MAG))

# ---------------------------------------------------------------- touch frequency vs distance-matched placebo
LI = pd.DataFrame(levels_info)
LI = LI[np.isfinite(LI["x"]) & (LI["atr"] > 0)]
# placebo reach probability: for each group, pseudo level at +-x bins from the close at the end of the dead zone
xb = np.array([0, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0, 1.5, 2.5])
xrep = 0.5 * (xb[:-1] + xb[1:])
reach = {}  # (anchor, period) -> array [side, bin] of probability
reach_n = {}
for anc in ["day", "week", "asia03"]:
    A = ANCH[anc]
    SL = SL_week if anc == "week" else SL_day
    store = {p: {(s_, b): [] for s_ in (1, -1) for b in range(len(xrep))} for p in range(3)}
    for g in np.unique(A["gid"]):
        s, e = SL[int(g)]
        idx = np.arange(s, e)
        act = idx[A["pos"][idx] >= 0]
        if len(act) < 12 or not valid_atr[act[5]]:
            continue
        pc = per_code[act[5]]
        if pc < 0:
            continue
        rmax, rmin = A["rmax"][act], A["rmin"][act]
        top, bot, ca, a_ = rmax[5], rmin[5], c[act[5]], atr[act[5]]
        for b, xr in enumerate(xrep):
            Lu, Ld = ca + xr * a_, ca - xr * a_
            if Lu > top:
                store[pc][(1, b)].append(float(rmax[-1] >= Lu))
            if Ld < bot:
                store[pc][(-1, b)].append(float(rmin[-1] <= Ld))
    for p in range(3):
        for key, v in store[p].items():
            reach[(anc, p, key)] = float(np.mean(v)) if len(v) >= 5 else np.nan
            reach_n[(anc, p, key)] = len(v)
LI = LI[LI["eligible"]].copy()
LI["period"] = C.period_labels(LI["tday"])
LI["pc"] = LI["period"].map({p: i for i, p in enumerate(C.PLABELS)})
LI["bin"] = np.digitize(LI["x"].abs().values, xb[1:-1])
LI = LI[(LI["x"].abs() < xb[-1]) & (LI["x"].abs() > 0)]
LI["anc"] = LI["fam"].map({f: a for f, (a, _) in FAMILIES.items()})
LI["p_placebo"] = [reach.get((a, int(p), (int(s_), int(b))), np.nan) for a, p, s_, b in zip(LI["anc"], LI["pc"], LI["side"], LI["bin"])]
LI["touched_f"] = LI["touched"].astype(float)
LI = LI[LI["p_placebo"].notna() & ~LI["fam"].isin(["R50", "R10", "ROFF"])]  # round levels are enumerated from the realised range: no touch placebo
rows = []
for fam in FAMILIES:
    lf = LI[LI["fam"] == fam]
    for lab_ in ["all"] + C.PLABELS:
        ls = lf if lab_ == "all" else lf[lf["period"] == lab_]
        if len(ls) < 10:
            continue
        diff = ls["touched_f"] - ls["p_placebo"]
        nn, mu, se, t = C.cluster_mean_t(diff.values, ls["g"].values)
        rows.append({"family": fam, "period": lab_, "n_levels": nn, "P(touched) real": ls["touched_f"].mean(), "P(touched) distance-matched placebo": ls["p_placebo"].mean(),
                     "diff": mu, "t": t, "mean_abs_distance_ATR": ls["x"].abs().mean()})
TF = pd.DataFrame(rows)
TF.to_csv(C.TABLES / "t04_touch_frequency_long.csv", index=False)
# overview with counts of early / eligible
ov = []
LIall = pd.DataFrame(levels_info)
for fam in FAMILIES:
    lf = LIall[LIall["fam"] == fam]
    ef = EV[EV["fam"] == fam]
    ngroups = lf["g"].nunique()
    row = {"family": fam, "groups": ngroups, "levels": len(lf), "touched_in_first_30min (no event)": int(lf["early"].sum()),
           "eligible": int(lf["eligible"].sum()), "first touches (events)": int(lf["touched"].sum()),
           "events per group": lf["touched"].sum() / max(ngroups, 1),
           "median_touch_hour_NY": float(ef["hour"].median()) if len(ef) else np.nan}
    t_all = TF[(TF["family"] == fam) & (TF["period"] == "all")]
    if len(t_all):
        row.update({"P(touch) real": t_all["P(touched) real"].iloc[0], "P(touch) matched placebo": t_all["P(touched) distance-matched placebo"].iloc[0],
                    "diff": t_all["diff"].iloc[0], "t": t_all["t"].iloc[0]})
    for lab_ in C.PLABELS:
        t_p = TF[(TF["family"] == fam) & (TF["period"] == lab_)]
        row[f"diff_{lab_}"] = t_p["diff"].iloc[0] if len(t_p) else np.nan
        row[f"t_{lab_}"] = t_p["t"].iloc[0] if len(t_p) else np.nan
    ov.append(row)
OV = pd.DataFrame(ov)
C.save_table(OV, "t04_touch_frequency", title="Frequency of first touches per level family, and touch probability vs a distance-matched placebo",
             K=[len(OV), 3 * len(OV)],
             note="Groups = trading days (trading weeks for PWH/PWL; days from 03:00 NY for ASH/ASL). 'diff' = P(touched before the group ends) minus the "
             "probability that a pseudo level at the same signed distance (ATR units, from the close at the end of the 30-minute dead zone) is reached.")
# event hour-of-day distribution (NY) of first touches
hrs = EV.groupby(["fam", "sess"]).size().unstack("sess").reindex(columns=C.SESSIONS).fillna(0)
hrs = hrs.div(hrs.sum(axis=1), axis=0).reset_index().rename(columns={"fam": "family"})
C.save_table(hrs, "t04_touch_by_session", title="Share of first touches by session (where in the day levels get hit)")


# ---------------------------------------------------------------- distribution of forward returns in ATR units (event vs pooled pseudo-event baseline)
rows = []
QS = [0.1, 0.25, 0.5, 0.75, 0.9]
for fam in FAMILIES:
    ef = EV[(EV["fam"] == fam) & EV["ok_base"]]
    ps = pseudo_all.get(fam)
    if ps is None:
        continue
    for cls in ["break", "sweep"]:
        for hz in HOR:
            x = ef.loc[ef["class"] == cls, f"R_{hz}"].dropna()
            b = ps.loc[ps["class"] == cls, f"R_{hz}"].dropna()
            if len(x) < 20 or len(b) < 100:
                continue
            row = {"family": fam, "class": cls, "horizon": hz, "n_events": len(x), "n_baseline_pseudo_events": len(b)}
            for qq, vv in zip(QS, np.quantile(x, QS)):
                row[f"event_p{int(qq * 100)}"] = vv
            for qq, vv in zip(QS, np.quantile(b, QS)):
                row[f"baseline_p{int(qq * 100)}"] = vv
            row["event P(R>+0.25 ATR)"] = (x > 0.25).mean()
            row["baseline P(R>+0.25 ATR)"] = (b > 0.25).mean()
            row["event P(R<-0.25 ATR)"] = (x < -0.25).mean()
            row["baseline P(R<-0.25 ATR)"] = (b < -0.25).mean()
            rows.append(row)
DIST = pd.DataFrame(rows)
C.save_table(DIST, "t04_forward_distribution", title="Distribution of the signed forward return after a first touch, in daily-ATR14 units (positive = continued through the level)",
             note="Event quantiles vs pooled pseudo-event baseline quantiles (the pooled baseline is not re-weighted to the events' strata, so it only shows the scale and shape of the "
             "distribution; the matched comparison is the table above). 0.25 ATR is about 30 bps.")
print("a04 done")
print(COMP.round(2).to_string())
print(SW_out.round(3).to_string())
print(MAG.round(3).to_string())
print(OV.round(3).to_string())
