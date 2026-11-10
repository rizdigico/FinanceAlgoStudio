"""Round 1, H1+H2 same-event pairs: break (continuation) vs fade, prior day / prior week levels.
Template: ATR stop 2.0 (bar timeframe ATR), time exit after N bars, one trade per day. 15m bars."""
from runner import run_grid

BASE = {"stop_atr": 2.0, "max_trades_per_day": 1}
HOLDS = [{"max_hold_bars": 2}, {"max_hold_bars": 4}, {"max_hold_bars": 8},
         {"max_hold_bars": 0, "flat_hour": 16.5}]  # 30m, 1h, 2h, to 16:30 NY
SESS = {"all": {}, "ldn_kz": {"sess_start": 2.0, "sess_end": 5.0},
        "ny_am": {"sess_start": 8.5, "sess_end": 11.0}}

for d in ("with", "against"):
    cfgs = []
    for lv, sessions in (("pd", ["all", "ldn_kz", "ny_am"]), ("pw", ["all"])):
        for sname in sessions:
            for exc in (0.0, 0.5):
                for h in HOLDS:
                    cfgs.append({**BASE, "levels": [lv], "event": "break", "dir": d,
                                 "min_exc_atr": exc, **SESS[sname], **h})
    from runner import run_configs
    run_configs("H1" if d == "with" else "H2", f"break_{d}", "f1_level_event", "15m", cfgs,
                note="same-event pair", keys=["levels", "min_exc_atr", "sess_start", "max_hold_bars", "flat_hour"])
