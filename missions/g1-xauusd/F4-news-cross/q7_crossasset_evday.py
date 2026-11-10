"""Mechanism check for the CPI / FOMC day result: is gold's move on those days a dollar move or an equity
move? Same 19:00 NY -> 16:30 NY window, returns of EURUSD and US500 (aux arrays at the gold bars, inputs only)
on CPI+FOMC days and on random weekdays (permutation percentile), plus the correlation with gold's move.
Descriptive (discovery)."""
import sys, json
import numpy as np
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
from f4feat import clock
from rizalgo.features.sessions import trading_day

prov = F.provider()
md = prov.dev("XAUUSD", "15m")
b = md.bars
ck = clock(b)
Lc, days, first = ck["Lc"], ck["days"], ck["first"]
last = np.append(first[1:], len(b)) - 1
series = {"gold": b.mid_c, "EURUSD": md.aux["eur_c"], "US500": md.aux["us_c"]}
R = {k: {} for k in series}
for k in range(len(days)):
    a, bb = int(first[k]), int(last[k])
    idx = np.arange(a, bb + 1)
    ent = idx[(Lc[idx] >= 19.0) & (Lc[idx] < 40.5)]
    ex = idx[Lc[idx] >= 40.5]
    if len(ent):
        ex = ex[ex > ent[0]]  # summer days start with 17:00-18:00 NY bars of linear hour > 40.5
    if len(ent) and len(ex):
        for nm, x in series.items():
            R[nm][int(days[k])] = 1e4 * np.log(x[int(ex[0])] / x[int(ent[0])]) if np.isfinite(x[int(ex[0])]) and np.isfinite(x[int(ent[0])]) else np.nan
dd = np.array(sorted(R["gold"]))
rng = np.random.default_rng(9)
out = {}
for grp in ("cpi_fomc", "cpi", "fomc", "nfp"):
    ev = F.event_ns(grp, int(b.ts[0]), int(b.ts[-1]))
    tds = np.unique(trading_day(ev))
    m = np.isin(dd, tds)
    row = {}
    for nm in series:
        x = np.array([R[nm][d] for d in dd])
        ok = np.isfinite(x)
        sel = x[m & ok]
        draws = np.array([x[ok][rng.choice(ok.sum(), len(sel), replace=False)].mean() for _ in range(10000)])
        row[nm] = {"n": int(len(sel)), "mean_bps": round(float(sel.mean()), 1), "random_weekdays_mean": round(float(draws.mean()), 1),
                   "pct_of_random": round(float((draws < sel.mean()).mean()), 4)}
    g = np.array([R["gold"][d] for d in dd]); e = np.array([R["EURUSD"][d] for d in dd]); u = np.array([R["US500"][d] for d in dd])
    ok = m & np.isfinite(g) & np.isfinite(e) & np.isfinite(u)
    row["corr_gold_EURUSD"] = round(float(np.corrcoef(g[ok], e[ok])[0, 1]), 2)
    row["corr_gold_US500"] = round(float(np.corrcoef(g[ok], u[ok])[0, 1]), 2)
    out[grp] = row
    print(grp, json.dumps(row))
json.dump(out, open(F.RESULTS / "q7_crossasset_evday.json", "w"), indent=1)
