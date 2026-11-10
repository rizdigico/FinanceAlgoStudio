"""Stage B (ML) on DISCOVERY data. Usage: run_stage_b.py crypto|fx [b1 b2 b3 b4 b5]"""
import sys

import common as C
import providers as P
import strategies as S

uni = sys.argv[1]
prov = P.MissionProvider("disc", panel=True, xs=False)
only = sys.argv[2:] or ["b1", "b2", "b3", "b4", "b5"]
best_rule_weeks = 2 if uni == "crypto" else 12  # best A1 rule on discovery (by 0.25x and 1x Sharpe)

if "b1" in only:
    g = [{"horizon": h, "threshold": t} for h in (2, 5, 10) for t in (0.02, 0.05)]
    rows = C.run_scan(f"B1_lgbm_dir_1d_{uni}", S.PanelML(), g, uni, "1d", prov)
    C.show_per_symbol(rows, top=1)
if "b2" in only:
    g = [{"horizon": 5, "model": "logit", "threshold": t} for t in (0.02, 0.05)]
    rows = C.run_scan(f"B2_logit_dir_1d_{uni}", S.PanelML(), g, uni, "1d", prov)
if "b3" in only:
    g = [{"horizon": 5, "model": "lgbm_reg", "label": "vsr", "threshold": t} for t in (0.05, 0.10)]
    rows = C.run_scan(f"B3_lgbm_vsr_1d_{uni}", S.PanelML(), g, uni, "1d", prov)
if "b4" in only:
    g = [{"horizon": h, "threshold": 0.03, "train_stride": 3} for h in (6, 18)]
    rows = C.run_scan(f"B4_lgbm_dir_4h_{uni}", S.PanelML(), g, uni, "4h", prov)
if "b5" in only:
    g = [{"weeks": best_rule_weeks, "horizon": 5, "threshold": t} for t in (0.0, 0.02)]
    rows = C.run_scan(f"B5_ml_filter_trend_1d_{uni}", S.MLFilterTrend(), g, uni, "1d", prov)
    C.show_per_symbol(rows, top=1)
