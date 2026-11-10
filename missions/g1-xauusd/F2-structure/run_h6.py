"""H6: displacement follow-through versus exhaustion. After a wide-range bar (>= k x previous ATR) that closes in the
extreme 25% of its range, go with it (follow) or against it (fade) at the next open and hold a fixed time
(about 1h or 4h), 2 ATR protective stop, no profit target, intraday management. Then by session and vol regime."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

HOLD = {"5m": (12, 48), "15m": (4, 16), "1h": (1, 4)}
for tf, holds in HOLD.items():
    cfgs = [{"mode": m, "disp_k": k, "max_hold_bars": h}
            for m in ("follow", "fade") for k in (1.5, 2.5) for h in holds]
    scan("H6", "f2_disp", tf, cfgs, f"displacement grid {tf}")
# by session and by volatility regime (trailing ATR rank over 500 bars); hold ~1h
for tf in ["5m", "15m"]:
    h = HOLD[tf][0]
    base = {"disp_k": 1.5, "max_hold_bars": h}
    cfgs = []
    for m in ("follow", "fade"):
        cfgs += [{**base, "mode": m, "sig_session": "ldn"}, {**base, "mode": m, "sig_session": "nyam"},
                 {**base, "mode": m, "vol_lo": 0.67}, {**base, "mode": m, "vol_hi": 0.33}]
    scan("H6", "f2_disp", tf, cfgs, f"displacement by session / vol regime {tf}")
# stop at the far end of the displacement bar (classic), 15m, hold 4h
scan("H6", "f2_disp", "15m", [{"mode": m, "disp_k": 1.5, "max_hold_bars": 16, "stop_mode": "bar"} for m in ("follow", "fade")], "bar stop")
