"""Question 7 (descriptive): month-end / turn-of-month, quiet-day behaviour and release-week structure.
Daily gold returns (trading day, 17:00 NY to 17:00 NY, from 1h mid closes at the roll) by position in
the month and by day type; t-statistics cluster by calendar month. No ledger: descriptive only."""
import sys, json
import numpy as np
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
from f4feat import clock
from rizalgo.features.sessions import weekday_of_day

prov = F.provider()
md = prov.dev("XAUUSD", "1h")
b = md.bars
ck = clock(b)
c = b.mid_c
first, days = ck["first"], ck["days"]
last = np.append(first[1:], len(b)) - 1
close = c[last]
ret = np.full(len(days), np.nan)
ret[1:] = np.log(close[1:] / close[:-1]) * 1e4
full = (last - first + 1) >= 20
ret[~full] = np.nan
dates = days.astype("datetime64[D]")
ym = dates.astype("datetime64[M]")
# trading-day index within month counted from the start and from the end
idx_from_start = np.zeros(len(days), int)
idx_from_end = np.zeros(len(days), int)
for m in np.unique(ym):
    ii = np.flatnonzero(ym == m)
    idx_from_start[ii] = np.arange(1, len(ii) + 1)
    idx_from_end[ii] = np.arange(len(ii), 0, -1)
dt = F.day_type_of_td(days)
out = {}
def stat(mask, label):
    r = ret[mask & np.isfinite(ret)]
    # cluster by calendar month: monthly sums of masked returns
    m_ = ym[mask & np.isfinite(ret)]
    u, inv = np.unique(m_, return_inverse=True)
    s = np.bincount(inv, weights=ret[mask & np.isfinite(ret)])
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 3 else np.nan
    ok = np.isfinite(ret)
    d = {"n_days": int(len(r)), "mean_bps": round(float(r.mean()), 2), "t_month_clustered": round(float(t), 2),
         "mean_bps_other_days": round(float(ret[ok & ~mask].mean()), 2)}
    out[label] = d
    print(f"{label:34s} {d}")
stat(np.ones(len(days), bool), "all days")
for k in (1, 2, 3):
    stat(idx_from_start == k, f"trading day {k} of month")
for k in (1, 2, 3):
    stat(idx_from_end == k, f"trading day {k} from month end")
stat((idx_from_end <= 2) | (idx_from_start <= 2), "turn of month (last 2 + first 2)")
stat(dt == 1, "tier-1 release day"); stat(dt == 2, "tier-2 release day (no tier 1)"); stat(dt == 0, "no tier-1/2 release")
wd = weekday_of_day(days)
nxt = np.zeros(len(days), bool); nxt[1:] = dt[:-1] == 1
stat(nxt, "day after a tier-1 release day")
prv = np.zeros(len(days), bool); prv[:-1] = dt[1:] == 1
stat(prv, "day before a tier-1 release day")
# absolute return (volatility) by day type, for context
for code, nm in ((1, "tier-1"), (2, "tier-2"), (0, "none")):
    m = (dt == code) & np.isfinite(ret)
    print(f"mean |daily return| bps {nm:7s}: {np.abs(ret[m]).mean():.1f}  (n={m.sum()})")
    out[f"abs_{nm}"] = round(float(np.abs(ret[m]).mean()), 1)
json.dump(out, open(F.RESULTS / "q7_descriptive.json", "w"), indent=1)

# ---- release-day drift by event type and sub-period (descriptive follow-up of the tier-1 day result)
from rizalgo.features.sessions import trading_day
print("\nrelease-day mean return (bps, trading day 17:00-17:00 NY) by event and sub-period; t clustered by month")
res2 = {}
for grp in ("nfp", "cpi", "fomc", "t1", "t2_0830", "fomc_minutes_like"):
    if grp == "fomc_minutes_like":
        continue
    evt = F.event_ns(grp, int(b.ts[0]), int(b.ts[-1]))
    td_ev = trading_day(evt)
    m = np.isin(days, td_ev)
    row = {}
    for nm, (a, bb) in list(F.SUBPERIODS.items()) + [("all", ("2015-01-01", "2021-12-31"))]:
        pm = (dates >= np.datetime64(a)) & (dates <= np.datetime64(bb))
        mm = m & pm & np.isfinite(ret)
        r = ret[mm]
        mo = ym[mm]
        u, inv = np.unique(mo, return_inverse=True)
        s = np.bincount(inv, weights=r)
        t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 3 else float("nan")
        others = pm & ~m & np.isfinite(ret)
        row[nm] = {"n": int(mm.sum()), "mean": round(float(r.mean()), 1), "other_days_mean": round(float(ret[others].mean()), 1), "t": round(float(t), 2)}
    res2[grp] = row
    print(grp, row)
out["release_day_by_event"] = res2
json.dump(out, open(F.RESULTS / "q7_descriptive.json", "w"), indent=1)
