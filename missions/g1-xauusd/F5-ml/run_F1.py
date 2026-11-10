"""F1: controls and neighbours.
 - label-shuffle control: lgbm_reg trained on permuted labels (3 seeds)
 - hyper-parameter and seed neighbours of the lgbm_reg meta-model
 - neighbours of the one rule that beat random (HAR forecast / ATR gate) and its opposite"""
import runlib as R

T = 1 / 3
base = {"model": "lgbm_reg", "top_frac": T}
cfgs = [{**base, "shuffle_seed": s} for s in (1, 2, 3)]
cfgs += [{**base, "n_est": 40, "leaves": 2, "min_child": 200},
         {**base, "n_est": 300, "leaves": 8, "min_child": 30},
         {**base, "seed": 11}]
gate = {"model": "rule", "rule_feat": "har_over_atrd", "rule_sign": 1.0, "flat_hour": 14.0}
cfgs += [{**gate, "top_frac": 0.25}, {**gate, "top_frac": 0.4}, {**gate, "top_frac": T, "rule_sign": -1.0}]
R.run_configs("F1_controls", cfgs)
