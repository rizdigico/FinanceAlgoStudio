"""Offline diagnostics for the event-selection configurations (plans A, C, E).  NOT a trading-rule
evaluation: the engine results are in all_runs.jsonl (through lab.scan).  Here, for every logged
``f5_meta2`` configuration we recompute its selection and

  * the event-level P&L proxy (validated against the engine: columns ``proxy`` vs ``engine``),
  * the random-selection null: the SAME number of events per calendar quarter chosen at random
    among that quarter's events, 300 draws, one-position-at-a-time and the same trade cap, giving
    the percentile of the configuration's Sharpe and of its mean R per trade,
  * rank correlation (Spearman) of the walk-forward score with the event outcome by sub-period,
    and, for classifiers, the AUC.

Output: results/null_percentiles.csv and results/null_percentiles.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import f5lib as F  # noqa: E402
import runlib as R  # noqa: E402


def main(n_draws: int = 300, only_flat: bool = False):
    rows = [r for r in R.load_rows() if r["setup"] == "f5_meta2"]
    if only_flat:  # configs with an earlier flat hour: the null must exclude events after it
        rows = [r for r in rows if r["overrides"].get("flat_hour", 16.5) < 16.5]
    out = []
    for r in rows:
        ov = r["overrides"]
        if ov.get("model") in ("cnn_meta", "gru_meta", "regime"):
            continue  # scores of the torch models / the regime switch are handled separately
        E, md, p = R.get_event_set(ov)
        pp = {**p, **ov}
        try:
            sc = F.event_scores(E, pp)
            tk = F.select_events(E, sc, pp)
        except Exception as e:  # noqa: BLE001
            print("skip", ov, e)
            continue
        mpd = int(pp["max_trades_per_day"])
        start = pp["pred_start"]
        flat = float(pp["flat_hour"])
        d, n, taken = R.proxy_daily(E, tk, md, mpd, start=start, flat=flat)
        sh_proxy = R.sharpe(d)
        mr = float(np.mean(E.R[taken])) if taken else 0.0
        sh, mrn, nt = R.random_null(E, tk, md, n_draws=n_draws, seed=1, max_per_day=mpd, start=start, flat=flat)
        rec = {
            "tag": r["tag"], "overrides": json.dumps(ov, sort_keys=True, default=str),
            "engine_wf_timing": r["wf_timing"], "proxy_sharpe": round(sh_proxy, 3), "trades": n,
            "meanR_trade": round(mr, 4),
            "null_sharpe_mean": round(float(sh.mean()), 3), "null_sharpe_sd": round(float(sh.std()), 3),
            "null_p95": round(float(np.percentile(sh, 95)), 3),
            "pct_sharpe": round(float((sh < sh_proxy).mean() * 100), 1),
            "pct_meanR": round(float((mrn < mr).mean() * 100), 1),
            "null_trades_mean": round(float(nt.mean()), 0),
        }
        if pp["model"] not in ("none", "rand"):
            dg = R.score_diag(E, sc)
            for k, v in dg.items():
                rec[f"rho_{k}"] = v["rho"]
                rec[f"top3_meanR_{k}"] = v["meanR_top3rd"]
        out.append(rec)
        print(rec["tag"], rec["overrides"][:90], "proxy", rec["proxy_sharpe"], "engine", rec["engine_wf_timing"],
              "pct", rec["pct_sharpe"], flush=True)
    import csv

    keys = sorted({k for r in out for k in r}, key=lambda k: (k not in ("tag", "overrides"), k))
    fn = "null_percentiles_flat_fixed.csv" if only_flat else "null_percentiles.csv"
    with open(HERE / "results" / fn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(out)
    return out


if __name__ == "__main__":
    main(only_flat="--flat" in sys.argv)
