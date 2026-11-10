"""Where does the crypto edge live? Beta to the vol-targeted equal-weight long basket, by year.

Uses the full-development daily paths at 1x costs: the three gauntlet runs (saved npz) and one
extra benchmark trial (buy_hold on the full development period, logged with _window=fulldev).
"""
import json

import numpy as np

import common as C
import providers as P
import strategies as S
from rizalgo import lab
from rizalgo.engine.metrics import summary

prov = P.MissionProvider("dev")
ev, _ = lab.trial(C.MISSION, S.BuyHold(), {"_window": "fulldev"}, P.CRYPTO12, "1d", provider=prov)
series = {"buy_hold": (ev.daily.day, ev.daily.ret)}
for name, f in {"ts_mom_w2": "ts_mom-w2-crypto12-1d", "xs_mom_w3k3": "xs_mom-w3k3-crypto12-1d",
                "ml_h2": "panel_ml-h2-crypto12-1d"}.items():
    z = np.load(C.HERE / "verdicts" / f"{f}.npz")
    series[name] = (z["day"], z["ret"])
days = series["buy_hold"][0]
for k, (d, r) in series.items():
    assert np.array_equal(d, days), k
yr = (days.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970)
bh = series["buy_hold"][1]
out = {}
print("year   " + "  ".join(f"{k:>12s}" for k in series))
for y in sorted(set(yr)):
    m = yr == y
    print(f"{y}   " + "  ".join(f"{summary(r[m], days[m])['sharpe']:12.2f}" for _, r in series.values()))
print("all    " + "  ".join(f"{summary(r, days)['sharpe']:12.2f}" for _, r in series.values()))
print()
for k, (d, r) in series.items():
    if k == "buy_hold":
        continue
    X = np.column_stack([np.ones(len(bh)), bh])
    beta_hat, *_ = np.linalg.lstsq(X, r, rcond=None)
    res = r - X @ beta_hat
    n = len(r)
    s2 = res.var(ddof=2)
    cov = s2 * np.linalg.inv(X.T @ X)
    t_alpha = beta_hat[0] / np.sqrt(cov[0, 0])
    ann = 365.25
    row = dict(alpha_ann=float(beta_hat[0] * ann), beta=float(beta_hat[1]), t_alpha=float(t_alpha),
               corr_bh=float(np.corrcoef(r, bh)[0, 1]),
               resid_sharpe=float(beta_hat[0] / res.std(ddof=1) * np.sqrt(ann)),
               sharpe=float(r.mean() / r.std(ddof=1) * np.sqrt(ann)))
    out[k] = row
    print(f"{k:12s} Sharpe {row['sharpe']:5.2f}  beta {row['beta']:5.2f}  corr {row['corr_bh']:5.2f}  "
          f"alpha {row['alpha_ann']*100:5.1f}%/yr (t {row['t_alpha']:4.1f})  residual Sharpe {row['resid_sharpe']:5.2f}")
out["buy_hold_sharpe"] = float(bh.mean() / bh.std(ddof=1) * np.sqrt(365.25))
json.dump(out, open(C.RESULTS / "analysis_beta_crypto.json", "w"), indent=1)

# discovery / confirmation slices of the same full-development paths (1x costs, warm indicators)
cut = C.day_number("2023-01-01")
print()
sl = {}
for k, (d, r) in series.items():
    a, b = d < cut, d >= cut
    sl[k] = {"disc": float(summary(r[a], d[a])["sharpe"]), "conf": float(summary(r[b], d[b])["sharpe"])}
    print(f"{k:12s} Sharpe 2020-2022 {sl[k]['disc']:5.2f}   2023-2024H1 {sl[k]['conf']:5.2f}")
out["slices"] = sl
json.dump(out, open(C.RESULTS / "analysis_beta_crypto.json", "w"), indent=1)
