"""H4: order blocks (toolkit definition), on the execution timeframe itself: 5m, 15m, 1h.
Base: swings 3/3, displacement k=1.5 with close in the top/bottom 25%, block = candle high-low, max age 12h/24h/2d,
stop beyond the block + 0.1 ATR, 2R target, intraday management."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

AGE = {"5m": 144, "15m": 96, "1h": 48}
for tf in ["5m", "15m", "1h"]:
    b = {"max_age": AGE[tf], "target_r": 2.0}
    cfgs = [
        {**b, "mode": "retest", "entry": "edge", "trend_align": True},
        {**b, "mode": "retest", "entry": "edge", "trend_align": False},
        {**b, "mode": "retest", "entry": "mid", "trend_align": True},
        {**b, "mode": "confirm", "trend_align": True},
        {**b, "mode": "confirm", "trend_align": False},
        {**b, "mode": "fail", "trend_align": False},
    ]
    scan("H4", "f2_ob", tf, cfgs, f"order block base grid {tf}")

# quality filters, one at a time, 15m and 1h; confirm (market entry) and canonical limit retest
FILT = [{"disp_k": 2.5}, {"min_size_atr": 0.5}, {"sig_session": "both"}, {"bias": "4h"}, {"vol_lo": 0.5}, {"struct": "1h"}]
for tf in ["15m", "1h"]:
    b = {"max_age": AGE[tf], "target_r": 2.0}
    scan("H4", "f2_ob", tf, [{**b, "mode": "confirm", "trend_align": True, **f} for f in FILT], f"OB filters confirm {tf}")
    scan("H4", "f2_ob", tf, [{**b, "mode": "retest", "entry": "edge", "trend_align": True, **f} for f in FILT], f"OB filters retest {tf}")
# swing size
for tf in ["15m", "1h"]:
    b = {"max_age": AGE[tf], "target_r": 2.0, "trend_align": True}
    scan("H4", "f2_ob", tf, [{**b, "mode": m, "left": n, "right": n} for m in ("confirm", "retest") for n in (5, 8)], f"OB swing size {tf}")
