"""Which features carry signal, if any?  Offline diagnostics on the break-event table (no P&L).

1. Univariate screen: Spearman correlation of each feature with the net outcome R, computed per
   calendar month and averaged (monthly clustering handles the strong within-day dependence), with
   the sub-period values.  58 features were screened, so |t| of about 3 is what noise gives.
2. Walk-forward LightGBM gain importance (lgbm_reg on net R, and lgbm_clf on R > 0), averaged over
   the quarterly refits, with the share of refits in which the feature is in the top 10.
Output: results/feature_screen.csv, results/feature_importance.csv
"""

from __future__ import annotations

import csv
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import f5lib as F  # noqa: E402
import runlib as R  # noqa: E402

warnings.filterwarnings("ignore")


def screen(E):
    ts = E.ts.astype("datetime64[ns]")
    mon = ts.astype("datetime64[M]").astype(int)
    yr = ts.astype("datetime64[Y]").astype(int) + 1970
    rows = []
    for j, nm in enumerate(F.ALL_FEATURES):
        if nm == "dir":
            continue
        x = E.X[:, j]
        ok = np.isfinite(x) & np.isfinite(E.R)
        rhos = []
        for m in np.unique(mon):
            s = ok & (mon == m)
            if s.sum() >= 15 and np.nanstd(x[s]) > 0:
                rhos.append(spearmanr(x[s], E.R[s])[0])
        rhos = np.array(rhos)
        t = rhos.mean() / rhos.std(ddof=1) * np.sqrt(len(rhos))
        sub = []
        for a, b in ((2015, 2016), (2017, 2018), (2019, 2019), (2020, 2021)):
            s = ok & (yr >= a) & (yr <= b)
            sub.append(spearmanr(x[s], E.R[s])[0] if np.nanstd(x[s]) > 0 else np.nan)
        same_sign = int(np.sum(np.sign(sub[1:]) == np.sign(rhos.mean())))
        rows.append({"feature": nm, "t_monthly": round(float(t), 2), "mean_rho": round(float(rhos.mean()), 4),
                     "rho_2015_16": round(sub[0], 3), "rho_2017_18": round(sub[1], 3),
                     "rho_2019": round(sub[2], 3), "rho_2020_21": round(sub[3], 3),
                     "same_sign_in_3_wf_periods": same_sign})
    rows.sort(key=lambda r: -abs(r["t_monthly"]))
    return rows


def importance(E, p, over):
    pp = {**p, **over}
    _, models = F.event_scores(E, pp, return_models=True)
    cols = F.feature_columns(pp["feat"], pp["drop_dir"])
    names = [F.ALL_FEATURES[c] for c in cols]
    gains, top10 = np.zeros(len(names)), np.zeros(len(names))
    for q, (mdl, n_tr) in models.items():
        g = mdl.booster_.feature_importance(importance_type="gain").astype(float)
        if g.sum() > 0:
            g = g / g.sum()
        gains += g
        top10[np.argsort(-g)[:10]] += 1
    k = max(1, len(models))
    return {nm: (gains[i] / k, top10[i] / k) for i, nm in enumerate(names)}, k


def main():
    E, md, p = R.get_event_set()
    rows = screen(E)
    with open(HERE / "results" / "feature_screen.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("top of the univariate screen (|t| about 3 expected from noise among 58):")
    for r in rows[:10]:
        print(r)
    out = []
    for lab_, over in (("lgbm_reg netR", {"model": "lgbm_reg"}), ("lgbm_clf R>0", {"model": "lgbm_clf"})):
        imp, k = importance(E, p, over)
        for nm, (g, t10) in imp.items():
            out.append({"model": lab_, "refits": k, "feature": nm, "mean_gain_share": round(g, 4),
                        "share_of_refits_in_top10": round(t10, 2)})
    with open(HERE / "results" / "feature_importance.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(sorted(out, key=lambda r: (r["model"], -r["mean_gain_share"])))
    for lab_ in ("lgbm_reg netR", "lgbm_clf R>0"):
        top = sorted([r for r in out if r["model"] == lab_], key=lambda r: -r["mean_gain_share"])[:8]
        print(lab_, [(r["feature"], r["mean_gain_share"]) for r in top])


if __name__ == "__main__":
    main()
