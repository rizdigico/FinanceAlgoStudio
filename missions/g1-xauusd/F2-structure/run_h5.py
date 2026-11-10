"""H5: break of structure (continuation) and change of character (reversal) as stand-alone signals.
Market entry at the next open, stop beyond the opposite confirmed swing (skipped if > 4 ATR away) or 1.5 ATR,
2R target, intraday management (4h: swing management, hold up to 12 bars). Swing size n = left = right."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

for tf in ["5m", "15m", "1h"]:
    cfgs = [{"kind": k, "left": n, "right": n, "stop_mode": s, "target_r": 2.0}
            for k in ("bos", "choch") for n in (3, 5, 10) for s in ("swing", "atr")]
    scan("H5", "f2_bos", tf, cfgs, f"BOS/CHoCH grid {tf}")
sw4 = {"flat_hour": None, "max_hold_bars": 12}
scan("H5", "f2_bos", "4h", [{"kind": k, "left": n, "right": n, "stop_mode": "swing", "target_r": 2.0, **sw4}
                            for k in ("bos", "choch") for n in (2, 3)], "BOS/CHoCH 4h")
# retest entry (limit at the broken level, working up to 12 bars)
for tf in ["15m", "1h"]:
    scan("H5", "f2_bos", tf, [{"kind": k, "left": 3, "right": 3, "entry": "retest", "entry_ttl": 12, "target_r": 2.0}
                              for k in ("bos", "choch")], f"BOS/CHoCH retest entry {tf}")
# as a trend filter for the HTF-biased version
for tf in ["15m", "1h"]:
    scan("H5", "f2_bos", tf, [{"kind": k, "left": 5, "right": 5, "bias": "4h", "target_r": 2.0} for k in ("bos", "choch")],
         f"BOS/CHoCH with 4h bias {tf}")
