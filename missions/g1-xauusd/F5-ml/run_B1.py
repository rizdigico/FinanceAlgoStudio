"""B1: direct prediction of the next H hours (1h bars; two 15m variants), most-confident decisions only."""
import runlib as R
import direct as D

S = D.F5Direct()
cfgs = []
for H in (2, 4, 8):
    for m in ("lgbm_clf", "lgbm_reg", "ridge", "logit"):
        cfgs.append({"H": H, "model": m, "top_frac": 0.2})
for H, tf in ((4, 0.1), (4, 0.4), (8, 0.1), (8, 0.4)):
    cfgs.append({"H": H, "model": "lgbm_clf", "top_frac": tf})
G = ["ret", "vol", "time", "level", "trend", "smc", "xasset"]
for feat in ([g for g in G if g != "smc"], [g for g in G if g != "xasset"], ["ret", "vol", "time"]):
    cfgs.append({"H": 4, "model": "lgbm_clf", "top_frac": 0.2, "feat": feat})
cfgs.append({"H": 4, "model": "lgbm_clf", "top_frac": 0.4, "gate": "har", "gate_frac": 0.5})
cfgs.append({"H": 4, "model": "lgbm_clf", "top_frac": 0.2, "long_only": True})
R.run_configs("B1_direct_1h", cfgs, setup="f5_direct", freq="1h", strategy=S)
R.run_configs("B1_direct_15m", [{"H": 16, "model": "lgbm_clf", "top_frac": 0.2, "train_stride": 4},
                                {"H": 8, "model": "lgbm_clf", "top_frac": 0.2, "train_stride": 2}],
              setup="f5_direct", freq="15m", strategy=S)
