"""Question 5 (descriptive): after gold has moved much more or less than its rolling beta to EURUSD
implies over the last lb hours (residual z, 1h bars), what does gold do over the next 1, 2, 4 hours?
Signed continuation = sign(z) * forward gold return (positive = the residual keeps going, negative =
it is given back). Non-overlapping sampling is not imposed; the t-statistic clusters by trading day
(daily sums of signed returns). Beta = 20-trading-day rolling regression slope of gold on EURUSD
1-bar returns (NaN-safe), residual scale = trailing sd of the 1-bar residual * sqrt(lb)."""
import sys, json
import numpy as np
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
from f4feat import bars_per_day, clock, log_ret, nan_roll_corr_beta, nan_roll_std

prov = F.provider()
md = prov.dev("XAUUSD", "1h")
b = md.bars
c = b.mid_c
eur = md.aux["eur_c"]
bpd = bars_per_day("1h")
ck = clock(b)
rg, re_ = log_ret(c, 1), log_ret(eur, 1)
rho, beta = nan_roll_corr_beta(re_, rg, 20 * bpd)
res1 = rg - beta * re_
sd = nan_roll_std(res1, 20 * bpd)
out = []
print("lb thr horizon | n | mean signed fwd bps | t(day-clustered) | by period (n, mean)")
for lb in (2, 4, 8):
    gk, ek = log_ret(c, lb), log_ret(eur, lb)
    ok_lag = F.lag_valid(b.ts, lb, F.bar_ns("1h"))
    z = (gk - beta * ek) / (sd * np.sqrt(lb))
    z[~ok_lag] = np.nan
    for thr in (1.5, 2.5):
        for h in (1, 2, 4):
            fwd = np.full(len(c), np.nan)
            fwd[:-h] = np.log(c[h:] / c[:-h])  # from this bar's close to the close h bars later
            # execution in the next bar's open is ignored here (descriptive)
            ev = np.isfinite(z) & (np.abs(z) >= thr) & np.isfinite(fwd)
            # first bar of a run only (fresh cross)
            prev = np.concatenate([[False], (np.abs(np.nan_to_num(z)) >= thr)[:-1]])
            ev &= ~prev
            ev &= (ck["Lc"] >= 19.0) & (ck["Lc"] < 40.0 - h * 0)  # not around the roll
            s = np.sign(z[ev]) * fwd[ev] * 1e4
            td = ck["td"][ev]
            u, inv = np.unique(td, return_inverse=True)
            dsum = np.bincount(inv, weights=s)
            t = dsum.mean() / (dsum.std(ddof=1) / np.sqrt(len(dsum))) if len(dsum) > 3 else np.nan
            per = {}
            for nm, (a, bb) in F.SUBPERIODS.items():
                m = (b.ts[ev].astype("datetime64[ns]") >= np.datetime64(a)) & (b.ts[ev].astype("datetime64[ns]") <= np.datetime64(bb + "T23:59"))
                per[nm] = (int(m.sum()), round(float(s[m].mean()), 2) if m.sum() else None)
            print(f"{lb}h thr{thr} fwd{h}h | {len(s):5d} | {s.mean():6.2f} | {t:5.2f} | {per}")
            out.append({"lb": lb, "thr": thr, "h": h, "n": int(len(s)), "mean_bps": round(float(s.mean()), 3), "t": round(float(t), 2), "per": per})
json.dump(out, open(F.RESULTS / "q5_descriptive.json", "w"), indent=1)
