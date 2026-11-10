"""H1: the opposite sign of the two one-feature rules that were significantly WORSE than random in A1
(volatility rank and break excursion).  Post hoc: the sign is chosen after seeing A1, so these two
count as selection and are reported as such."""
import runlib as R

cfgs = [{"model": "rule", "rule_feat": "volrank_20d", "rule_sign": -1.0, "top_frac": 1 / 3},
        {"model": "rule", "rule_feat": "exc_max", "rule_sign": -1.0, "top_frac": 1 / 3}]
R.run_configs("H1_posthoc_sign", cfgs)
