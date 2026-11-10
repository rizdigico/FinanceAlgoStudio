"""Topic 5: three-candle fair value gaps (FVG) on 5m, 15m, 1h and 1d bars.

Bullish FVG completes at bar i when low[i] > high[i-2] (zone = [high[i-2], low[i]]); bearish when
high[i] < low[i-2] (zone = [high[i], low[i-2]]).  Intraday gaps need three consecutive bars inside one trading day and
every later bar used (fill window, forward returns) must lie in the same trading day (so probabilities are
'before the trading day ends, within W bars').  Daily gaps use consecutive complete trading days.

Quantities: frequency and size; probability and time to ENTER the zone (price trades back to the near edge) and to FILL it
(trades through the far edge); forward returns after formation (from the close of bar i) and after the first entry (from the
close of the entering bar), signed in the direction of the gap.

Two matched baselines, both built from bars that did NOT complete a gap:
  B1 random times: same NY hour, trading-day ATR quintile, sub-period, and (for fills) a pseudo zone at the same distance
     below / above the close as the real zone's near / far edge;
  B2 displacement-matched: bars with the same 3-bar displacement (decile of the real gaps' displacement), direction, session
     and sub-period, but no gap, with the same pseudo-zone distances.  B2 asks what the GAP adds beyond the move that made it.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import common as C

rng = np.random.default_rng(C.SEED)
m = C.minute_frame()
d = C.daily_table(m)
dfull = d[d["full"]]
SESS_CODE = {s: i for i, s in enumerate(C.SESSIONS)}
Hs = [1, 4, 16]
NBD = 8   # displacement bins
NBZ = 5   # zone-distance bins
POOL_MAX = 150_000


def make_frame(tf: str):
    if tf == "1d":
        x = dfull.copy()
        fr = pd.DataFrame({"o": x["o"].values, "h": x["h"].values, "l": x["l"].values, "c": x["c"].values}, index=x.index)
        fr["tday"] = x.index
        fr["ny_h"] = 0
        fr["sess"] = "day"
        fr["period"] = x["period"].values
        fr["atr"] = x["atr14"].values
        fr["atr_bps"] = x["atr14_bps"].values
        fr["gid"] = 0
        fr["ts"] = np.arange(len(fr)) * 86400 * 10**9
        step = 86400 * 10**9
    else:
        f = C.tf_frame("XAUUSD", tf)
        f = f[(f["sess"] != "close") & f["tday"].isin(dfull.index)].copy()
        dp = dfull.index.get_indexer(pd.DatetimeIndex(f["tday"].values))
        fr = f[["o", "h", "l", "c", "tday", "ny_h", "sess", "period"]].copy()
        fr["atr"] = dfull["atr14"].values[dp]
        fr["atr_bps"] = dfull["atr14_bps"].values[dp]
        fr["gid"] = dp
        fr["ts"] = f.index.asi8
        step = {"5m": 5, "15m": 15, "1h": 60}[tf] * 60 * 10**9
        fr["sess"] = fr["sess"].astype(str)
    return fr, step


def excursions(h, l, c, atr, gid, W):
    n = len(c)
    idx = np.arange(n)
    DN = np.full((n, W), -1.0)
    UP = np.full((n, W), -1.0)
    rmin, rmax = c.copy(), c.copy()
    anyv = np.zeros(n, bool)
    for k in range(1, W + 1):
        j = np.minimum(idx + k, n - 1)
        ok = (idx + k < n) & (gid[j] == gid)
        rmin = np.where(ok, np.minimum(rmin, l[j]), rmin)
        rmax = np.where(ok, np.maximum(rmax, h[j]), rmax)
        anyv |= ok
        DN[:, k - 1] = np.where(anyv, (c - rmin) / atr, -1.0)
        UP[:, k - 1] = np.where(anyv, (rmax - c) / atr, -1.0)
    return DN, UP


def tau_first(M, thr):
    """First column k (1-based) with M[:,k-1] >= thr, 0 if never."""
    cond = M >= thr[:, None]
    anyc = cond.any(axis=1)
    return np.where(anyc, cond.argmax(axis=1) + 1, 0)


def taub(t):
    return np.select([t == 1, t <= 3, t <= 12], [0, 1, 2], default=3)


def run_tf(tf: str, W: int):
    fr, step = make_frame(tf)
    n = len(fr)
    o, h, l, c = (fr[k].values for k in "ohlc")
    atr = fr["atr"].values
    gid = fr["gid"].values
    ts = fr["ts"].values
    ok_atr = np.isfinite(atr) & (atr > 0)
    idx = np.arange(n)
    i2 = np.maximum(idx - 2, 0)
    trip = (idx >= 2) & (gid[i2] == gid) & (ts - ts[i2] == 2 * step) & ok_atr
    if tf == "1d":
        trip = (idx >= 2) & ok_atr
    bull = trip & (l > h[i2])
    bear = trip & (h < l[i2])
    evmask = bull | bear
    dirn = np.where(bull, 1, np.where(bear, -1, 0))
    hour = fr["ny_h"].values
    sess = np.array([SESS_CODE.get(s, 0) for s in fr["sess"].values])
    per = np.array([C.PLABELS.index(p) if p in C.PLABELS else -1 for p in fr["period"].values])
    q = np.nanpercentile(dfull["atr14_bps"].values, [20, 40, 60, 80])
    aq = np.digitize(fr["atr_bps"].values, q)
    tday = pd.DatetimeIndex(fr["tday"].values)
    # forward price differences within the same group
    FW = {}
    for k in Hs:
        j = np.minimum(idx + k, n - 1)
        okk = (idx + k < n) & (gid[j] == gid)
        FW[k] = np.where(okk, c[j] - c, np.nan)
    DN, UP = excursions(h, l, c, atr, gid, W)

    # ---- real events
    ei = np.flatnonzero(evmask & (per >= 0))
    ev = pd.DataFrame({"i": ei, "dir": dirn[ei]})
    bu = ev["dir"].values == 1
    top = np.where(bu, l[ei], h[ei])  # near edge
    far = np.where(bu, h[i2[ei]], l[i2[ei]])
    ev["dt"] = np.abs(c[ei] - top) / atr[ei]
    ev["dfar"] = np.abs(c[ei] - far) / atr[ei]
    ev["gap_bps"] = np.abs(top - far) / c[ei] * 1e4
    ev["gap_atr"] = np.abs(top - far) / atr[ei]
    ev["disp"] = ev["dir"].values * (c[ei] - o[i2[ei]]) / atr[ei]
    ev["hour"], ev["sess"], ev["aq"], ev["per"] = hour[ei], sess[ei], aq[ei], per[ei]
    ev["tday"] = tday[ei]
    Mev = np.where(bu[:, None], DN[ei], UP[ei])
    ev["tau_e"] = tau_first(Mev, ev["dt"].values)
    ev["tau_f"] = tau_first(Mev, ev["dfar"].values)
    for k in Hs:
        ev[f"R{k}"] = ev["dir"].values * FW[k][ei] / atr[ei]
        ev[f"B{k}"] = ev["dir"].values * FW[k][ei] / c[ei] * 1e4
    mi = np.minimum(ei + ev["tau_e"].values, n - 1)
    entered = ev["tau_e"].values > 0
    for k in Hs:
        fwm = FW[k][mi]
        ev[f"ER{k}"] = np.where(entered, ev["dir"].values * fwm / atr[ei], np.nan)
        ev[f"EB{k}"] = np.where(entered, ev["dir"].values * fwm / c[mi] * 1e4, np.nan)
    ev["taub"] = taub(ev["tau_e"].values)
    ev["size_terc"] = pd.qcut(ev["gap_bps"], 3, labels=False)

    # ---- bins from events
    dedges = np.quantile(ev["disp"].values, np.linspace(0, 1, NBD + 1))[1:-1]
    ev["dbin"] = np.digitize(ev["disp"].values, dedges)
    zq = np.quantile(ev["dt"].values, np.linspace(0, 1, NBZ + 1))[1:-1]
    ev["zbin"] = np.digitize(ev["dt"].values, zq)
    zreps = np.array([np.median(ev["dt"].values[ev["zbin"].values == b]) for b in range(NBZ)])
    fq = np.quantile(ev["dfar"].values, np.linspace(0, 1, NBZ + 1))[1:-1]
    ev["fbin"] = np.digitize(ev["dfar"].values, fq)
    freps = np.array([np.median(ev["dfar"].values[ev["fbin"].values == b]) for b in range(NBZ)])

    # ---- pools
    nonev = trip & ~evmask & (per >= 0)
    cand = np.flatnonzero(nonev)
    disp_nat = (c - o[i2]) / atr
    dmin = ev["disp"].min()
    # B1: random times, both directions
    b1 = rng.choice(cand, size=min(POOL_MAX, len(cand)), replace=False)
    pool1 = pd.DataFrame({"j": np.r_[b1, b1], "dir": np.r_[np.ones(len(b1), int), -np.ones(len(b1), int)]})
    # B2: natural direction, displacement at least the smallest real gap displacement
    b2c = cand[np.abs(disp_nat[cand]) >= dmin]
    b2 = rng.choice(b2c, size=min(POOL_MAX, len(b2c)), replace=False)
    pool2 = pd.DataFrame({"j": b2, "dir": np.where(disp_nat[b2] > 0, 1, -1)})
    pool2["disp"] = np.abs(disp_nat[b2])
    pool2 = pool2[pool2["disp"] >= dmin]
    pool2["dbin"] = np.digitize(pool2["disp"].values, dedges)
    for P in (pool1, pool2):
        j = P["j"].values
        P["hour"], P["sess"], P["aq"], P["per"] = hour[j], sess[j], aq[j], per[j]
        for k in Hs:
            P[f"R{k}"] = P["dir"].values * FW[k][j] / atr[j]
            P[f"B{k}"] = P["dir"].values * FW[k][j] / c[j] * 1e4

    def pseudo(P, reps, tag):
        """Expand pool rows over zone-distance bins; first-reach time tau (0 = not within W)."""
        j = P["j"].values
        dr = P["dir"].values
        Mp = np.where((dr == 1)[:, None], DN[j], UP[j])
        parts = []
        for b, rep in enumerate(reps):
            tau = tau_first(Mp, np.full(len(j), rep))
            X = P.drop(columns=[c_ for c_ in P.columns if c_.startswith(("R", "B")) and c_[1:].isdigit()]).copy()
            X[f"{tag}bin"] = b
            X["tau"] = tau
            for k in (1, 3, 12, W):
                X[f"in{k}"] = ((tau >= 1) & (tau <= k)).astype(float)
            mm_ = np.minimum(j + tau, n - 1)
            for k in Hs:
                fwm = FW[k][mm_]
                X[f"ER{k}"] = np.where(tau > 0, dr * fwm / atr[j], np.nan)
                X[f"EB{k}"] = np.where(tau > 0, dr * fwm / c[mm_] * 1e4, np.nan)
            X["taub"] = taub(tau)
            parts.append(X)
        return pd.concat(parts, ignore_index=True)

    PE1, PE2 = pseudo(pool1, zreps, "z"), pseudo(pool2, zreps, "z")
    PF1, PF2 = pseudo(pool1, freps, "f"), pseudo(pool2, freps, "f")

    lv1 = lambda extra: [["hour", "aq", "per", "dir"] + extra, ["hour", "per", "dir"] + extra, ["hour", "dir"] + extra, ["dir"] + extra]  # noqa: E731
    lv2 = lambda extra: [["sess", "per", "dir", "dbin"] + extra, ["sess", "dir", "dbin"] + extra, ["dir", "dbin"] + extra]  # noqa: E731
    Ks = [1, 3, 12, W]
    res = {}
    for nm, P1, P2, binc, evbin in [("entry", PE1, PE2, "zbin", "zbin"), ("fill", PF1, PF2, "fbin", "fbin")]:
        P1 = P1.rename(columns={"zbin": "bin", "fbin": "bin"})
        P2 = P2.rename(columns={"zbin": "bin", "fbin": "bin"})
        evk = ev.rename(columns={evbin: "bin"})
        vc = [f"in{k}" for k in Ks]
        b1m = C.hier_match(evk, P1, lv1(["bin"]), vc)
        b2m = C.hier_match(evk, P2, lv2(["bin"]), vc)
        res[nm] = (b1m, b2m)
    # post-entry outcomes
    entered_ev = ev[ev["tau_e"] > 0].copy()
    evk = entered_ev.rename(columns={"zbin": "bin"})
    P1 = PE1[PE1["tau"] > 0].rename(columns={"zbin": "bin"})
    P2 = PE2[PE2["tau"] > 0].rename(columns={"zbin": "bin"})
    oc = [f"E{x}{k}" for x in "RB" for k in Hs]
    e1 = C.hier_match(evk, P1, [["sess", "per", "dir", "bin", "taub"], ["sess", "dir", "bin", "taub"], ["dir", "bin", "taub"]], oc)
    e2 = C.hier_match(evk, P2, [["sess", "per", "dir", "dbin", "bin", "taub"], ["sess", "dir", "dbin", "bin", "taub"], ["dir", "dbin", "bin", "taub"]], oc)
    # formation outcomes
    fo = [f"{x}{k}" for x in "RB" for k in Hs]
    f1 = C.hier_match(ev, pool1, lv1([]), fo)
    f2 = C.hier_match(ev, pool2, lv2([]), fo)
    return dict(fr=fr, ev=ev, entered=entered_ev, fill=res, entry_oc=(e1, e2), form_oc=(f1, f2), W=W, Ks=Ks, n=n, trip=trip,
                bull=bull, bear=bear, step=step)


CFG = {"5m": 48, "15m": 32, "1h": 24, "1d": 20}
OUT = {tf: run_tf(tf, W) for tf, W in CFG.items()}
print("run done", {tf: len(o["ev"]) for tf, o in OUT.items()})

# ------------------------------------------------------------------- frequency table
rows = []
for tf, o in OUT.items():
    ev, fr = o["ev"], o["fr"]
    nbar = int(o["trip"].sum())
    mins = {"5m": 5, "15m": 15, "1h": 60, "1d": 1440}[tf]
    ndays = fr["tday"].nunique()
    row = {"tf": tf, "bars_eligible": nbar, "bullish": int((ev["dir"] == 1).sum()), "bearish": int((ev["dir"] == -1).sum()),
           "share_of_bars_forming_gap": len(ev) / nbar, "gaps_per_trading_day": len(ev) / ndays,
           "median_size_bps": ev["gap_bps"].median(), "mean_size_bps": ev["gap_bps"].mean(), "p90_size_bps": ev["gap_bps"].quantile(0.9),
           "median_size_ATR14": ev["gap_atr"].median(), "share_size_gt_4bp": (ev["gap_bps"] > 4).mean(), "share_size_gt_2bp": (ev["gap_bps"] > 2).mean()}
    for lab_ in C.PLABELS:
        row[f"share_forming_{lab_}"] = (ev["per"] == C.PLABELS.index(lab_)).sum() / max(int(o["trip"][(fr["period"].values == lab_)].sum()), 1)
    rows.append(row)
FQ = pd.DataFrame(rows)
C.save_table(FQ, "t05_fvg_frequency", title="Fair value gaps: frequency and size by timeframe",
             note="Size = distance between the two zone edges. Eligible bars: three consecutive bars inside one trading day (daily: three consecutive complete days).")

# ------------------------------------------------------------------- fill table
rows = []
for tf, o in OUT.items():
    ev, W, Ks = o["ev"], o["W"], o["Ks"]
    b1e, b2e = o["fill"]["entry"]
    b1f, b2f = o["fill"]["fill"]
    for dname, dsel in [("all", np.ones(len(ev), bool)), ("bullish", ev["dir"].values == 1), ("bearish", ev["dir"].values == -1)]:
        for lab_ in ["all"] + C.PLABELS:
            sel = dsel & (np.ones(len(ev), bool) if lab_ == "all" else ev["per"].values == C.PLABELS.index(lab_))
            e = ev[sel]
            if len(e) < 15:
                continue
            g_ = e["tday"].values
            row = {"tf": tf, "dir": dname, "period": lab_, "n_gaps": len(e), "W_bars": W}
            for k in Ks:
                real = ((e["tau_e"] >= 1) & (e["tau_e"] <= k)).astype(float).values
                row[f"P_enter_{k}"] = real.mean()
                if k in (Ks[-1], 12):
                    bb1 = b1e.loc[e.index, f"in{k}"].values
                    bb2 = b2e.loc[e.index, f"in{k}"].values
                    row[f"P_enter_{k}_B1"] = np.nanmean(bb1)
                    row[f"P_enter_{k}_B2"] = np.nanmean(bb2)
                    row[f"diff_vs_B2_{k}"], row[f"t_vs_B2_{k}"] = C.cluster_mean_t(real - bb2, g_)[1], C.cluster_mean_t(real - bb2, g_)[3]
                    row[f"diff_vs_B1_{k}"], row[f"t_vs_B1_{k}"] = C.cluster_mean_t(real - bb1, g_)[1], C.cluster_mean_t(real - bb1, g_)[3]
            for k in (12, Ks[-1]):
                realf = ((e["tau_f"] >= 1) & (e["tau_f"] <= k)).astype(float).values
                row[f"P_fill_{k}"] = realf.mean()
                bb1 = b1f.loc[e.index, f"in{k}"].values
                bb2 = b2f.loc[e.index, f"in{k}"].values
                row[f"P_fill_{k}_B1"] = np.nanmean(bb1)
                row[f"P_fill_{k}_B2"] = np.nanmean(bb2)
                r2_ = C.cluster_mean_t(realf - bb2, g_)
                r1_ = C.cluster_mean_t(realf - bb1, g_)
                row[f"fdiff_vs_B2_{k}"], row[f"ft_vs_B2_{k}"] = r2_[1], r2_[3]
                row[f"fdiff_vs_B1_{k}"], row[f"ft_vs_B1_{k}"] = r1_[1], r1_[3]
            te = e.loc[e["tau_e"] > 0, "tau_e"]
            row["median_bars_to_enter_(entered)"] = te.median() if len(te) else np.nan
            row["median_minutes_to_enter"] = te.median() * (o["step"] / 6e10) if len(te) else np.nan
            tfill = e.loc[e["tau_f"] > 0, "tau_f"]
            row["median_minutes_to_fill"] = tfill.median() * (o["step"] / 6e10) if len(tfill) else np.nan
            rows.append(row)
FL = pd.DataFrame(rows)
FL.to_csv(C.TABLES / "t05_fvg_fill_long.csv", index=False)
main = FL[(FL["dir"] == "all") & (FL["period"] == "all")].copy()
keep = ["tf", "n_gaps", "W_bars", "P_enter_1", "P_enter_12", "P_enter_12_B1", "P_enter_12_B2", "t_vs_B2_12", "P_enter_%d", "median_minutes_to_enter"]
rows = []
for tf in CFG:
    r = FL[(FL["tf"] == tf) & (FL["dir"] == "all") & (FL["period"] == "all")].iloc[0]
    W = CFG[tf]
    row = {"tf": tf, "n_gaps": int(r["n_gaps"]), "W_bars": W, "P(enter within 1 bar)": r["P_enter_1"], "P(enter within W)": r[f"P_enter_{W}"],
           "B1 random times": r[f"P_enter_{W}_B1"], "B2 displacement matched": r[f"P_enter_{W}_B2"], "diff vs B2": r[f"diff_vs_B2_{W}"], "t vs B2": r[f"t_vs_B2_{W}"],
           "P(fill within W)": r[f"P_fill_{W}"], "fill B1": r[f"P_fill_{W}_B1"], "fill B2": r[f"P_fill_{W}_B2"], "fill diff vs B2": r[f"fdiff_vs_B2_{W}"],
           "fill t vs B2": r[f"ft_vs_B2_{W}"], "median minutes to enter": r["median_minutes_to_enter"],
           "median minutes to fill": r["median_minutes_to_fill"]}
    for lab_ in C.PLABELS:
        rp = FL[(FL["tf"] == tf) & (FL["dir"] == "all") & (FL["period"] == lab_)]
        row[f"t_enter_vs_B2_{lab_}"] = rp[f"t_vs_B2_{W}"].iloc[0] if len(rp) else np.nan
        row[f"t_fill_vs_B2_{lab_}"] = rp[f"ft_vs_B2_{W}"].iloc[0] if len(rp) else np.nan
    rows.append(row)
FLM = pd.DataFrame(rows)
C.save_table(FLM, "t05_fvg_fill", title="Does price return into a fair value gap, and does it fill it? Real gaps vs two matched baselines (window of W bars, same trading day)",
             K=[8, 24],
             note="Entry = price trades back to the near edge of the zone; fill = trades through the far edge. B1 = random times (same hour, ATR quintile, sub-period) with a "
             "pseudo zone at the same distances; B2 = same 3-bar displacement, direction, session, sub-period but no gap. t clusters by trading day. Daily gaps are few, "
             "so sub-period t's are weak.")

# fill by size tercile (all tf except 1d)
rows = []
for tf, o in OUT.items():
    ev, W = o["ev"], o["W"]
    b1e, b2e = o["fill"]["entry"]
    b1f, b2f = o["fill"]["fill"]
    for st in range(3):
        e = ev[ev["size_terc"] == st]
        if len(e) < 15:
            continue
        g_ = e["tday"].values
        re = ((e["tau_e"] >= 1) & (e["tau_e"] <= W)).astype(float).values
        rf = ((e["tau_f"] >= 1) & (e["tau_f"] <= W)).astype(float).values
        be = b2e.loc[e.index, f"in{W}"].values
        bf = b2f.loc[e.index, f"in{W}"].values
        rows.append({"tf": tf, "size_tercile": ["small", "medium", "large"][st], "n": len(e), "mean_size_bps": e["gap_bps"].mean(),
                     "P(enter)": re.mean(), "B2 enter": np.nanmean(be), "t_enter_vs_B2": C.cluster_mean_t(re - be, g_)[3],
                     "P(fill)": rf.mean(), "B2 fill": np.nanmean(bf), "t_fill_vs_B2": C.cluster_mean_t(rf - bf, g_)[3]})
FS = pd.DataFrame(rows)
C.save_table(FS, "t05_fvg_fill_by_size", title="Fill probability by gap size tercile (within W bars), real vs displacement-matched baseline", K=len(FS))

# ------------------------------------------------------------------- forward returns
def fwd_rows(stage: str):
    rows = []
    for tf, o in OUT.items():
        ev = o["ev"] if stage == "formation" else o["entered"]
        b1, b2 = (o["form_oc"] if stage == "formation" else o["entry_oc"])
        pre = "" if stage == "formation" else "E"
        for k in Hs:
            for dname, dsel in [("all (signed)", np.ones(len(ev), bool)), ("bullish", ev["dir"].values == 1), ("bearish", ev["dir"].values == -1)]:
                for lab_ in ["all"] + C.PLABELS:
                    sel = dsel & (np.ones(len(ev), bool) if lab_ == "all" else ev["per"].values == C.PLABELS.index(lab_))
                    e = ev[sel]
                    valid = e[f"{pre}B{k}"].notna() & b1.loc[e.index, f"{pre}B{k}"].notna() & b2.loc[e.index, f"{pre}B{k}"].notna()
                    e = e[valid]
                    if len(e) < 20:
                        continue
                    g_ = e["tday"].values
                    x = e[f"{pre}B{k}"].values
                    bb1 = b1.loc[e.index, f"{pre}B{k}"].values
                    bb2 = b2.loc[e.index, f"{pre}B{k}"].values
                    rA = e[f"{pre}R{k}"].values
                    ba1 = b1.loc[e.index, f"{pre}R{k}"].values
                    ba2 = b2.loc[e.index, f"{pre}R{k}"].values
                    s2 = C.cluster_mean_t(x - bb2, g_)
                    s1 = C.cluster_mean_t(x - bb1, g_)
                    s0 = C.cluster_mean_t(x, g_)
                    rows.append({"stage": stage, "tf": tf, "horizon_bars": k, "dir": dname, "period": lab_, "n": len(e),
                                 "mean_bps": s0[1], "t_vs_zero": s0[3], "B1_bps": bb1.mean(), "B2_bps": bb2.mean(),
                                 "diff_B2_bps": s2[1], "t_diff_B2": s2[3], "diff_B1_bps": s1[1], "t_diff_B1": s1[3],
                                 "mean_R_atr": rA.mean(), "diff_B2_R_atr": np.mean(rA - ba2), "P_continue": (rA > 0).mean()})
    return pd.DataFrame(rows)


FF = pd.concat([fwd_rows("formation"), fwd_rows("entry")], ignore_index=True)
FF.to_csv(C.TABLES / "t05_fvg_forward_long.csv", index=False)
comp = []
for (stage, tf, k), g_ in FF[(FF["dir"] == "all (signed)")].groupby(["stage", "tf", "horizon_bars"], sort=False):
    ga = g_[g_["period"] == "all"]
    if len(ga) == 0:
        continue
    r = ga.iloc[0]
    row = {"stage": stage, "tf": tf, "horizon_bars": k, "n": int(r["n"]), "mean_bps": r["mean_bps"], "B1_bps": r["B1_bps"], "B2_bps": r["B2_bps"],
           "diff_vs_B2_bps": r["diff_B2_bps"], "t_vs_B2": r["t_diff_B2"], "diff_vs_B1_bps": r["diff_B1_bps"], "t_vs_B1": r["t_diff_B1"], "P_continue": r["P_continue"]}
    for lab_ in C.PLABELS:
        gp = g_[g_["period"] == lab_]
        row[f"diffB2_{lab_}"] = gp["diff_B2_bps"].iloc[0] if len(gp) else np.nan
        row[f"t_{lab_}"] = gp["t_diff_B2"].iloc[0] if len(gp) else np.nan
    comp.append(row)
FC = pd.DataFrame(comp)
C.save_table(FC, "t05_fvg_forward", title="Forward return in the direction of the gap (bps): after formation (from the close of the completing bar) and after the first return into the zone",
             K=[len(FC), 3 * len(FC)],
             note="horizon_bars: 1, 4, 16 bars of the timeframe (e.g. 5m: 5m, 20m, 80m; 1h: 1h, 4h, 16h). Signed: bullish gaps count +, bearish gaps count -. diff = real minus "
             "matched baseline (B1 random times, B2 displacement matched, hierarchical strata). t clusters by trading day (daily gaps: by day).")
print("a05 done")
print(FQ.round(3).to_string())
print(FLM.round(3).to_string())
print(FS.round(3).to_string())
print(FC.round(2).to_string())
