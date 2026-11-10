"""G2: robustness surface of the HAR-forecast / ATR gate (pre-declared 3 x 3 grid, run from 2015-07
so the pre-2017 period is a pseudo-holdout).  The whole surface is reported, not its maximum."""
import runlib as R

gate = {"model": "rule", "rule_feat": "har_over_atrd", "rule_sign": 1.0, "pred_start": "2015-07-01"}
cfgs = [{**gate, "top_frac": tf, "flat_hour": fh} for tf in (0.2, 0.25, 0.3) for fh in (13.0, 14.0, 15.0)]
R.run_configs("G2_gate_surface", cfgs, quiet=True)
rows = {(r["overrides"]["top_frac"], r["overrides"]["flat_hour"]): r for r in R.load_rows()
        if r["overrides"].get("pred_start") == "2015-07-01" and r["overrides"].get("rule_feat") == "har_over_atrd"}
print("WF 2017-21 timing / pre-2017 timing / trades")
for tf in (0.2, 0.25, 0.3):
    print(tf, [(rows[(tf, fh)]["wf_timing"], rows[(tf, fh)]["p_pre2017"], rows[(tf, fh)]["trades"]) for fh in (13.0, 14.0, 15.0)])
