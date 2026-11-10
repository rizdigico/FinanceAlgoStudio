"""Whole-day (19:00 NY the evening before to 16:30 NY) gold return on the trading day of EACH scheduled
event type, so the CPI / FOMC result is seen in the context of every type tested (13 types, all tiers
except sparse JOLTS / UMich): mean bps, t (events are independent days), permutation percentile against
random weekdays with the same clock window, mean by sub-period. 15m bars, discovery only."""
import sys, json
import numpy as np
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
from f4feat import clock
from rizalgo.features.sessions import trading_day
from rizalgo.data.calendar import load_events

prov = F.provider()
md = prov.dev("XAUUSD", "15m")
b = md.bars
c = b.mid_c
ck = clock(b)
Lc, days, first = ck["Lc"], ck["days"], ck["first"]
last = np.append(first[1:], len(b)) - 1
day_ret = {}
for k in range(len(days)):
    a, bb = int(first[k]), int(last[k])
    idx = np.arange(a, bb + 1)
    ent = idx[(Lc[idx] >= 19.0) & (Lc[idx] < 40.5)]
    ex = idx[Lc[idx] >= 40.5]
    if len(ent):
        ex = ex[ex > ent[0]]  # summer days start with 17:00-18:00 NY bars of linear hour > 40.5
    if len(ent) and len(ex):
        day_ret[int(days[k])] = 1e4 * np.log(c[int(ex[0])] / c[int(ent[0])])
all_days = np.array(list(day_ret.keys()))
all_r = np.array([day_ret[d] for d in all_days])
dates = all_days.astype("datetime64[D]")
df = load_events(3)
names = sorted(set(df["event"].to_list()) - {"JOLTS", "UMICH_PRELIM", "UMICH_FINAL", "FOMC_UNSCHED"})
rng = np.random.default_rng(5)
out = {}
print(f"{'event':14s} {'n':>4s} {'mean bps':>9s} {'t':>6s} {'pct vs random weekdays':>23s}  by sub-period (n, mean)")
for nm in names:
    ev = df.filter(df["event"] == nm)["ts_utc"].dt.epoch("ns").to_numpy().astype(np.int64)
    ev = ev[(ev >= b.ts[0]) & (ev <= b.ts[-1])]
    tds = np.unique(trading_day(ev))
    m = np.isin(all_days, tds)
    r = all_r[m]
    n = int(m.sum())
    if n < 20:
        continue
    t = r.mean() / (r.std(ddof=1) / np.sqrt(n))
    draws = np.array([all_r[rng.choice(len(all_r), n, replace=False)].mean() for _ in range(10000)])
    sub = {}
    for sp, (a_, b_) in F.SUBPERIODS.items():
        mm = m & (dates >= np.datetime64(a_)) & (dates <= np.datetime64(b_))
        sub[sp] = (int(mm.sum()), round(float(all_r[mm].mean()), 1))
    out[nm] = {"n": n, "mean_bps": round(float(r.mean()), 2), "t": round(float(t), 2), "pct_random": round(float((draws < r.mean()).mean()), 4), "sub": sub}
    print(f"{nm:14s} {n:4d} {r.mean():9.1f} {t:6.2f} {out[nm]['pct_random']:23.4f}  {sub}")
out["_all_days_mean_bps"] = round(float(all_r.mean()), 2)
out["_n_event_types_tested"] = len(out) - 1
json.dump(out, open(F.RESULTS / "q7_eventtypes.json", "w"), indent=1)
