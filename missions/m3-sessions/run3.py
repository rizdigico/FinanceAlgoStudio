"""Discovery scans, batch 3: gold, EURUSD, found-by-looking windows."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/m3-sessions")
from runlib import *

p = disc()
run_scan("b_goldfix", "gold_fix", None, ["XAUUSD"], "15m", p)
run_scan("b_goldasia", "gold_asia", None, ["XAUUSD"], "15m", p)
run_scan("d_fxdrift_EURUSD", "fx_intraday_drift", None, ["EURUSD"], "15m", p)
run_scan("d_quietmeanrev_EURUSD", "quiet_meanrev", None, ["EURUSD"], "15m", p)
run_scan("L_pre_eu_drift_INDEX3", "pre_eu_drift", None, INDEX3, "15m", p)
run_scan("L_post_fix_long_EURUSD", "post_fix_long", None, ["EURUSD"], "15m", p)
