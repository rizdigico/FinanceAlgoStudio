"""Round 1, question 5: residual of gold against its rolling EURUSD beta (1h bars): fade after a
large 6-12 hour residual (the only pattern in q5_descriptive.py: 8h, z >= 2.5, 4h forward, negative in
all three sub-periods), and the momentum alternative at 2-4 hours."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

rs = S.STRATEGIES["f4_resid"]
cfgs = ([{"lb": lb, "thr": thr, "mode": "rev", "hold": h} for lb in (8, 12) for thr in (2.0, 2.5) for h in (4, 8)]
        + [{"lb": 8, "thr": 2.5, "mode": "rev", "hold": h} for h in (2, 6)]
        + [{"lb": 6, "thr": 2.5, "mode": "rev", "hold": 4}, {"lb": 8, "thr": 3.0, "mode": "rev", "hold": 4}]
        + [{"lb": lb, "thr": 2.5, "mode": "mom", "hold": 2} for lb in (2, 4)])
rows = F.run_scan("Q5", 1, rs, cfgs, "1h", cost_mults=(0.0, 0.5, 1.0), note="residual")
F.show(rows)
