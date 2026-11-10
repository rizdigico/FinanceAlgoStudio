"""Round 3 details (sub-periods, per-trade R, best-day dependence, hours, hold) for the best configuration of each
hypothesis and the structure configurations nearest to a nomination. Re-runs logged configurations only."""
import json
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import HERE, detail

TOP = [
    ("f2_bos", "15m", {"kind": "bos", "left": 5, "right": 5, "bias": "4h", "target_r": 4.0}),
    ("f2_bos", "15m", {"kind": "bos", "left": 5, "right": 5, "bias": "1h", "target_r": 4.0}),
    ("f2_bos", "15m", {"kind": "bos", "left": 5, "right": 5, "bias": "1h", "target_r": 3.0}),
    ("f2_bos", "15m", {"kind": "bos", "left": 8, "right": 8, "bias": "4h", "target_r": 3.0}),
    ("f2_bos", "15m", {"kind": "bos", "left": 5, "right": 5, "bias": "1d", "target_r": 3.0}),
    ("f2_bos", "30m", {"kind": "bos", "bias": "1h", "target_r": 4.0, "left": 3, "right": 3}),
    ("f2_bos", "4h", {"kind": "bos", "left": 2, "right": 2, "stop_mode": "swing", "target_r": 2.0, "flat_hour": None, "max_hold_bars": 12}),
    ("f2_fvg", "5m", {"gap_tf": "1h", "mode": "touch", "target_r": 2.0, "min_size_atr": 1.0}),
    ("f2_fvg", "5m", {"gap_tf": "1h", "mode": "touch", "target_r": 2.0, "bias": "4h"}),
    ("f2_fvg", "5m", {"gap_tf": "4h", "mode": "fail", "target_r": 2.0}),
    ("f2_fvg", "5m", {"gap_tf": "15m", "target_r": 2.0}),
    ("f2_ob", "1h", {"max_age": 48, "target_r": 2.0, "mode": "confirm", "trend_align": True, "vol_lo": 0.5}),
    ("f2_disp", "1h", {"mode": "follow", "disp_k": 2.5, "max_hold_bars": 4}),
    ("f2_full", "5m", {"bias": "4h", "sweep_ref": "any", "need_disp": True, "sig_session": "both"}),
    ("f2_full", "5m", {"sweep_ref": "pdhl"}),
]
out = []
for setup, freq, over in TOP:
    d = detail(setup, freq, over)
    out.append(d)
    h = d.pop("entry_hours_NY", None)
    print(json.dumps(d))
(HERE / "results" / "round3_detail.json").write_text(json.dumps(out, indent=1))
