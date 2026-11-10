"""Round 1, H3: Asian-session range vs the London open (5m bars). Break (close beyond the Tokyo
range during 08:00-11:00 London), fail/Judas (beyond then closes back inside), fade of the break.
Exits: 1h hold, 3h hold, to 16:30 NY, 2R target + to 16:30 NY."""
from runner import run_configs

EXITS = [{"max_hold_bars": 12}, {"max_hold_bars": 36}, {"max_hold_bars": 0, "flat_hour": 16.5},
         {"max_hold_bars": 0, "flat_hour": 16.5, "target_r": 2.0}]
KEYS = ["mode", "stop_mode", "cross", "max_hold_bars", "flat_hour", "target_r", "rank_lo", "rank_hi"]
cfgs = []
for cross in (False, True):
    for sm in ("range", "mid"):
        for e in EXITS:
            cfgs.append({"mode": "break", "cross": cross, "stop_mode": sm, **e})
for e in EXITS:
    cfgs.append({"mode": "break", "cross": False, "stop_mode": "atr", "stop_atr": 3.0, **e})
for sm in ("ext", "range"):
    for e in EXITS:
        cfgs.append({"mode": "fail", "stop_mode": sm, **e})
for e in EXITS:
    cfgs.append({"mode": "fade", "stop_mode": "bar", "stop_k_atr": 0.5, **e})
run_configs("H3", "asia_london", "f1_asia_range", "5m", cfgs, keys=KEYS)
