"""Round 2 (post-hoc follow-up of the release-day premium): neighbours and placebos of 'long CPI + FOMC days,
19:00 NY the evening before to 16:30 NY'. Placebo event sets: NFP days, tier-2 08:30 days, every weekday."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

rel = S.STRATEGIES["f4_release3"]
cfgs = ([{"mode": "evday", "ev": ev, "start_L": 19.0, "side": 1} for ev in ("nfp", "t2_0830", "alldays")]
        + [{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "end_L": e, "side": 1} for e in (32.0, 36.0)]
        + [{"mode": "evday", "ev": "cpi_fomc", "start_L": 24.0, "side": 1}])
rows = F.run_scan("Q7", 2, rel, cfgs, "15m", cost_mults=(0.0, 0.5, 1.0, 3.0), note="release-day long: placebos and neighbours (post-hoc)")
F.show(rows)
