"""G1: pseudo-holdout for the one rule that beat random.  The HAR-forecast / ATR gate has no fitted
parameters, so running it from mid-2015 shows how it behaved BEFORE 2017, the period in which it
was found and tuned (its neighbours were chosen from 2017-2021 results)."""
import runlib as R

gate = {"model": "rule", "rule_feat": "har_over_atrd", "rule_sign": 1.0, "pred_start": "2015-07-01"}
cfgs = [{**gate, "top_frac": 0.25, "flat_hour": 14.0}, {**gate, "top_frac": 1 / 3, "flat_hour": 14.0},
        {**gate, "top_frac": 1 / 3, "flat_hour": 16.5}]
rows = R.run_configs("G1_pseudo_holdout", cfgs)
for r in rows:
    print({k: r.get(k) for k in ("p_pre2017", "wf_all_from_pred_start", "trades")})
