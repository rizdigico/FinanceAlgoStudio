"""Round 1, H5: round numbers ($10 / $50 / $100). Rejection (sweep, against) vs break-through
(break, with) vs fade of the break; first touch today vs later touches. 15m, ATR stop 2.0."""
from runner import run_configs, n_configs

HOLDS = [{"max_hold_bars": 4}, {"max_hold_bars": 0, "flat_hour": 16.5}]
KEYS = ["step", "event", "dir", "max_prior", "min_prior", "max_hold_bars", "flat_hour"]
cfgs = []
for step in (10.0, 50.0, 100.0):
    for ev, d in (("sweep", "against"), ("break", "with"), ("break", "against")):
        for pr in ({"max_prior": 0}, {"min_prior": 1}):
            for h in HOLDS:
                cfgs.append({"step": step, "event": ev, "dir": d, "stop_atr": 2.0,
                             "max_trades_per_day": 2, **pr, **h})
run_configs("H5", "round", "f1_round_event", "15m", cfgs, keys=KEYS)
print("configs so far:", n_configs())
