"""Discovery scans, batch 2: turn of month, intraday momentum, gap fade, ORB."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/m3-sessions")
from runlib import *

p = disc()
run_scan("e_tom_INDEX4", "turn_of_month", None, INDEX4, "15m", p)
run_scan("e_tom_US2", "turn_of_month", None, US2, "15m", p)
run_scan("e_tom_gold_L", "turn_of_month", [{"pre": 1, "post": 3}], ["XAUUSD"], "15m", p)
run_scan("c_momentum_INDEX4", "intraday_momentum", None, INDEX4, "15m", p)
run_scan("f_gapfade_INDEX4", "gap_fade", None, INDEX4, "15m", p)
run_scan("c_orb_INDEX4", "orb_local", None, INDEX4, "5m", p)
