"""C1: volatility-timed continuation: gates from a HAR-type rule or a learned range forecast,
two-stage models, stop width and target."""
import runlib as R

T = 1 / 3
cfgs = []
for tf in (0.2, 0.5):
    cfgs.append({"model": "rule", "rule_feat": "har_over_atrd", "rule_sign": 1.0, "top_frac": tf})
for mdl, tf in (("range_lgbm", T), ("range_ridge", T), ("range_lgbm", 0.5), ("range_lgbm", 0.2)):
    cfgs.append({"model": mdl, "top_frac": tf})
cfgs += [{"model": "lgbm_reg", "gate_feat": "har_over_atrd", "gate_frac": 0.5, "top_frac": 0.5},
         {"model": "lgbm_clf", "gate_feat": "har_over_atrd", "gate_frac": 0.5, "top_frac": 0.5}]
rb = {"model": "range_lgbm", "top_frac": T}
for sk in (0.5, 1.5, 2.5):
    cfgs.append({**rb, "stop_k": sk})
for tr in (1.0, 2.0, 4.0):
    cfgs.append({**rb, "target_r": tr})
R.run_configs("C1_voltimed", cfgs)
