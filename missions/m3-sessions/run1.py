"""Discovery scans, batch 1: idea (a) overnight vs cash, per-index defaults, weekday overnight (L)."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/m3-sessions")
from runlib import *

p = disc()
run_scan("a_overnight_INDEX4", "session_hold", None, INDEX4, "15m", p)
for sym in INDEX4:
    run_scan(f"a_overnight_{sym}", "session_hold", [{"window": "overnight", "skip_weekend": 0}], [sym], "15m", p)
run_scan("e_weekday_overnight_INDEX4_L", "weekday_overnight", None, INDEX4, "15m", p)
