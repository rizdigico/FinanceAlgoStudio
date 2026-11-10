"""A2: meta-labelling models on the pooled break-continuation events (pre-specified grid)."""
import runlib as R

T = 1 / 3
base = {"model": "lgbm_reg", "top_frac": T}
cfgs = []
# model family and fraction kept
for tf in (0.2, T, 0.5):
    cfgs.append({"model": "lgbm_reg", "top_frac": tf})
cfgs += [{"model": "lgbm_clf", "top_frac": T}, {"model": "ridge", "top_frac": T},
         {"model": "logit", "top_frac": T}, {"model": "lgbm_reg", "label": "rankR", "top_frac": T}]
# feature ablations (lgbm_reg, a third kept)
G = ["break", "flags", "time", "vol", "level", "trend", "xasset", "hist"]
for name, feat in (("no_xasset", [g for g in G if g != "xasset"]),
                   ("no_hist", [g for g in G if g != "hist"]),
                   ("min_break_vol_time", ["break", "flags", "time", "vol"]),
                   ("vol_time", ["time", "vol"])):
    cfgs.append({**base, "feat": feat})
# event pool variants
cfgs += [{**base, "families": ["pd", "pw", "pm", "orb"]},
         {**base, "families": ["rn10", "rn20", "rn50", "rn100"]},
         {**base, "sess_lo": 3.0, "sess_hi": 5.5},
         {**base, "max_prior": 0, "families": ["pd", "pw", "pm", "rn10", "rn20", "rn50", "rn100"]}]
# stop width, refit and window
cfgs += [{**base, "stop_k": 0.5}, {**base, "stop_k": 2.0}, {**base, "retrain_months": 6},
         {**base, "max_train": 3000}]
R.run_configs("A2_ml", cfgs)
