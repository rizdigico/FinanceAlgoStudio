"""CONFIRMATION (2021-01-01 .. 2024-06-30), each candidate exactly once, parameters frozen from discovery."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/m3-sessions")
from runlib import *

p = conf()
run_scan("CONF_weekday_overnight_mon_tue_L", "weekday_overnight", [{"days": "mon_tue"}], INDEX4, "15m", p, log="confirm_log.jsonl")
run_scan("CONF_tom_INDEX4_pre0_post2", "turn_of_month", [{"pre": 0, "post": 2}], INDEX4, "15m", p, log="confirm_log.jsonl")
run_scan("CONF_tom_gold_pre1_post3_L", "turn_of_month", [{"pre": 1, "post": 3}], ["XAUUSD"], "15m", p, log="confirm_log.jsonl")
run_scan("CONF_fx_drift_both_13", "fx_intraday_drift", [{"mode": "both", "eu_end": 13}], ["EURUSD"], "15m", p, log="confirm_log.jsonl")
