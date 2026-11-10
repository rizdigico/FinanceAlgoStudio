"""Round 1 (post-hoc, from the descriptive release-day table): long gold held through the whole trading
day of a tier-1 release (CPI / FOMC / both / all tier 1), entering at 19:00 NY the evening before, 03:00 or
08:00 NY on the day, flat at 16:30 NY. 15m bars. Post-hoc: the hypothesis came from looking at q7_descriptive.py."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

rel = S.STRATEGIES["f4_release3"]
cfgs = [{"mode": "evday", "ev": ev, "start_L": sl, "side": 1} for ev in ("cpi", "fomc", "cpi_fomc", "t1") for sl in (19.0, 27.0, 32.0)]
rows = F.run_scan("Q7", 1, rel, cfgs, "15m", cost_mults=(0.0, 0.5, 1.0, 3.0), note="release-day long (post-hoc)")
F.show(rows)
