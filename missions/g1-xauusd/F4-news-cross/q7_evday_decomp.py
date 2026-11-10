"""Where in the release day does the tier-1 'announcement premium' of gold sit? For CPI (08:30 NY),
FOMC (14:00 NY) and NFP (08:30, placebo): mean log return (bps) of gold in four segments of the trading
day: 19:00 NY (evening before) to the release minus 1 bar, the release bar window (release to release+15
minutes), release+15m to 16:30, and the whole day 19:00-16:30; t-statistics clustered by event (independent
days); sub-period means. 15m bars, mid closes. Descriptive (discovery)."""
import sys, json
import numpy as np
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
from f4feat import clock
from rizalgo.features.sessions import trading_day

prov = F.provider()
md = prov.dev("XAUUSD", "15m")
b = md.bars
c = b.mid_c
bns = F.bar_ns("15m")
close_ts = b.ts + bns
ck = clock(b)
Lc, days, first = ck["Lc"], ck["days"], ck["first"]
last = np.append(first[1:], len(b)) - 1
out = {}
for grp in ("cpi", "fomc", "nfp", "cpi_fomc", "t2_0830", "alldays"):
    ev = F.event_ns(grp, int(b.ts[0]), int(close_ts[-1]))
    rows = []
    for E in ev:
        i_pre = int(np.searchsorted(close_ts, E))
        if i_pre >= len(b) or close_ts[i_pre] != E:
            continue
        td = int(trading_day(np.array([E], dtype=np.int64))[0])
        k = int(np.searchsorted(days, td))
        if k >= len(days) or days[k] != td:
            continue
        a, bb = int(first[k]), int(last[k])
        idx = np.arange(a, bb + 1)
        ent = idx[(Lc[idx] >= 19.0) & (Lc[idx] < 40.5)]
        ex = idx[Lc[idx] >= 40.5]
        if len(ent):
            ex = ex[ex > ent[0]]  # summer days start with 17:00-18:00 NY bars of linear hour > 40.5
        if len(ent) == 0 or len(ex) == 0:
            continue
        i0, i1 = int(ent[0]), int(ex[0])
        j_rel = i_pre + 1  # bar closing 15 minutes after the release
        if not (i0 < i_pre < j_rel < i1):
            continue
        r = lambda x, y: 1e4 * np.log(c[y] / c[x])
        rows.append((E, r(i0, i_pre), r(i_pre, j_rel), r(j_rel, i1), r(i0, i1)))
    arr = np.array([x[1:] for x in rows])
    t_ = np.array([x[0] for x in rows])
    d = {"n": len(rows)}
    for j, nm in enumerate(("evening_to_release", "release_15m", "after_release_to_1630", "whole_day")):
        v = arr[:, j]
        d[nm] = {"mean_bps": round(float(v.mean()), 2), "t": round(float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))), 2),
                 "share_positive": round(float((v > 0).mean()), 3)}
    sub = {}
    for nm, (a_, b_) in F.SUBPERIODS.items():
        m = (t_.astype("datetime64[ns]") >= np.datetime64(a_)) & (t_.astype("datetime64[ns]") <= np.datetime64(b_ + "T23:59"))
        sub[nm] = {"n": int(m.sum()), "whole_day": round(float(arr[m, 3].mean()), 1), "evening_to_release": round(float(arr[m, 0].mean()), 1),
                   "release_15m": round(float(arr[m, 1].mean()), 1), "after": round(float(arr[m, 2].mean()), 1)}
    d["sub"] = sub
    out[grp] = d
    if grp == "alldays":
        ALL = arr.copy()
        ALL_T = t_
    print(grp, json.dumps({k: v for k, v in d.items() if k != "sub"}))
json.dump(out, open(F.RESULTS / "q7_evday_decomp.json", "w"), indent=1)

# permutation: mean whole-day return of n random weekdays (same clock window) vs the observed event groups
rng = np.random.default_rng(7)
perm = {}
for grp in ("cpi", "fomc", "cpi_fomc", "nfp", "t2_0830"):
    n = out[grp]["n"]
    obs = out[grp]["whole_day"]["mean_bps"]
    draws = np.array([ALL[rng.choice(len(ALL), n, replace=False), 3].mean() for _ in range(20000)])
    perm[grp] = {"n": n, "observed_mean_bps": obs, "random_days_mean": round(float(draws.mean()), 2), "random_days_sd": round(float(draws.std()), 2),
                 "pct_of_random": round(float((draws < obs).mean()), 4)}
    print("permutation", grp, perm[grp])
out["permutation_vs_random_weekdays"] = perm
json.dump(out, open(F.RESULTS / "q7_evday_decomp.json", "w"), indent=1)
