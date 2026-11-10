"""Round 1, H6: equal highs/lows (liquidity pools) and confirmed swing extremes as levels.
Do moves accelerate into them (break/approach WITH) or stall (sweep/approach AGAINST)? 15m, ATR stop 2.0."""
from runner import run_configs, n_configs

HOLDS = [{"max_hold_bars": 4}, {"max_hold_bars": 0, "flat_hour": 16.5}]
KEYS = ["levels", "event", "dir", "eq_tol_atr", "sw_left", "app_atr", "max_hold_bars", "flat_hour"]
cfgs = []
EV = [("sweep", "against"), ("sweep", "with"), ("break", "with"), ("approach", "against"),
      ("approach", "with")]
base = {"stop_atr": 2.0, "max_trades_per_day": 2, "sw_left": 3, "sw_right": 3, "app_atr": 1.0}
for ev, d in EV:
    for h in HOLDS:
        cfgs.append({**base, "levels": ["eq"], "event": ev, "dir": d, "eq_tol_atr": 0.3, **h})
for ev, d in (("sweep", "against"), ("break", "with")):
    for h in HOLDS:
        cfgs.append({**base, "levels": ["eq"], "event": ev, "dir": d, "eq_tol_atr": 0.6, **h})
for ev, d in (("break", "with"), ("break", "against"), ("sweep", "against"),
              ("approach", "with"), ("approach", "against")):
    for h in HOLDS:
        cfgs.append({**base, "levels": ["swing"], "event": ev, "dir": d, **h})
for h in HOLDS:
    cfgs.append({**base, "levels": ["swing"], "event": "break", "dir": "with", "sw_left": 8,
                 "sw_right": 8, **h})
run_configs("H6", "eq_swing", "f1_level_event", "15m", cfgs, keys=KEYS)
print("configs so far:", n_configs())
