"""E1: original ideas from the atlas.
 - regime switch on the realised performance of the last N completed events (continue vs fade),
   and performance chasing (take events only while recent continuation has been profitable)
 - a two-stage model (range forecast x efficiency forecast) against the one-stage "cont" label
 - alternative labels: a strong continuation (> 0.5 ATR_d to flat time) and the raw move
 - earlier flat times for the one volatility gate that worked in A1/C1"""
import runlib as R

T = 1 / 3
cfgs = []
for N in (30, 100):
    cfgs.append({"model": "regime", "perf_n": N, "rule_sign": 1.0})
    cfgs.append({"model": "trail_perf", "perf_n": N, "rule_sign": 1.0, "top_frac": 0.5})
cfgs += [{"model": "lgbm_clf", "label": "bigC", "top_frac": T},
         {"model": "lgbm_reg", "label": "cont", "top_frac": T}]
cfgs += [{"model": "twostage_lgbm", "top_frac": T}, {"model": "twostage_ridge", "top_frac": T}]
gate = {"model": "rule", "rule_feat": "har_over_atrd", "rule_sign": 1.0, "top_frac": T}
for fh in (12.0, 14.0):
    cfgs.append({**gate, "flat_hour": fh})
R.run_configs("E1_original", cfgs)
