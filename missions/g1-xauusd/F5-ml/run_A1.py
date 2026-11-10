"""A1: baselines for the meta-labelling question (all through lab.scan).
 - all events (no selection), one and two trades a day
 - random selection of a third of the events, 12 seeds (engine-run null)
 - simple one-feature rules (F1/F3-style filters) keeping the top third"""
import runlib as R

cfgs = [{"model": "none", "max_trades_per_day": 2}, {"model": "none", "max_trades_per_day": 1}]
cfgs += [{"model": "rand", "seed": s, "top_frac": 1 / 3} for s in range(1, 13)]
for f, sg in (("pd_range_atrd", 1.0), ("volrank_20d", 1.0), ("har_over_atrd", 1.0), ("exc_max", 1.0)):
    cfgs.append({"model": "rule", "rule_feat": f, "rule_sign": sg, "top_frac": 1 / 3})
R.run_configs("A1_baselines", cfgs)
