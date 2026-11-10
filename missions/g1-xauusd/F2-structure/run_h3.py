"""H3: pre-declared gap quality filters, one at a time, on 15m and 1h gaps (execution 5m).
Primary vehicle: 'touch' (market entry at the next open after the first touch of the gap; no limit-fill
optimism or pessimism). Base = min size 0.3 ATR, 2R target, intraday management."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

FILT = [
    {"min_size_atr": 0.6}, {"min_size_atr": 1.0},
    {"need_disp": True},
    {"kz": "both"},
    {"sig_session": "both"},
    {"bias": "1h"}, {"bias": "4h"}, {"bias": "1d"}, {"bias": "dayopen_disc"}, {"bias": "dayopen_trend"},
    {"struct": "15m"}, {"struct": "1h"},
    {"first_touch_only": False},
    {"max_age": 6}, {"max_age": 96},
    {"vol_lo": 0.5},
]
for tf in ["15m", "1h"]:
    scan("H3", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "touch", "target_r": 2.0, **f} for f in FILT], f"filters on {tf} touch")
# the canonical limit retest with the six most commonly cited filters
KEY = [{"min_size_atr": 0.6}, {"need_disp": True}, {"kz": "both"}, {"bias": "1h"}, {"bias": "4h"}, {"struct": "1h"}]
for tf in ["15m", "1h"]:
    scan("H3", "f2_fvg", "5m", [{"gap_tf": tf, "target_r": 2.0, **f} for f in KEY], f"filters on {tf} limit retest")
