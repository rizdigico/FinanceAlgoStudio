"""Round 1, H4: opening-range break / fade / fail at the London open (08:00 London, 30m), the NY
data time (08:30 NY, 15m) and the US cash open (09:30 NY, 30m). 5m bars, one trade per day."""
from runner import run_configs

WINS = {
    "ldn": {"tz": "Europe/London", "start_hour": 8.0, "minutes": 30, "trade_end_hour": 12.0},
    "ny830": {"tz": "America/New_York", "start_hour": 8.5, "minutes": 15, "trade_end_hour": 11.0},
    "us930": {"tz": "America/New_York", "start_hour": 9.5, "minutes": 30, "trade_end_hour": 15.0},
}
EXITS = [{"max_hold_bars": 12}, {"max_hold_bars": 36}, {"max_hold_bars": 0, "flat_hour": 16.5}]
KEYS = ["tz", "start_hour", "mode", "stop_mode", "max_hold_bars", "flat_hour"]
cfgs = []
for w in WINS.values():
    for e in EXITS:
        for sm, extra in (("range", {}), ("atr", {"stop_atr": 3.0})):
            cfgs.append({**w, "mode": "break", "stop_mode": sm, **extra, **e})
        cfgs.append({**w, "mode": "fail", "stop_mode": "ext", **e})
        cfgs.append({**w, "mode": "fade", "stop_mode": "bar", "stop_k_atr": 0.5, **e})
run_configs("H4", "orb", "f1_orb", "5m", cfgs, keys=KEYS)
