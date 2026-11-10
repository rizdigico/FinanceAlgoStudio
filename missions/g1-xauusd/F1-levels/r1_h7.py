"""Round 1, H7: level confluence. Does agreement of several levels (event level within tol ATR of
another level family or a $50 round number) change the odds, or is it just fewer trades?
15m, ATR stop 2.0, hold to 16:30 NY, one trade a day."""
from runner import run_configs, n_configs

KEYS = ["levels", "event", "dir", "confl_min", "confl_tol_atr", "step"]
base = {"stop_atr": 2.0, "max_trades_per_day": 1, "max_hold_bars": 0, "flat_hour": 16.5}
CW = ["pd", "pw", "asia", "ldn"]
cfgs = []
for ev, d in (("break", "with"), ("sweep", "against")):
    cfgs.append({**base, "levels": ["pd", "pw"], "event": ev, "dir": d})
    for mn in (1, 2):
        for tol in (3.0, 6.0):
            cfgs.append({**base, "levels": ["pd", "pw"], "event": ev, "dir": d, "confl_min": mn,
                         "confl_tol_atr": tol, "confl_with": CW, "confl_round": 50.0})
run_configs("H7", "confl_levels", "f1_level_event", "15m", cfgs, keys=KEYS)
cf2 = []
for tol in (3.0, 6.0):
    cf2.append({**base, "step": 50.0, "levels": ["rn"], "event": "break", "dir": "with",
                "max_prior": 0, "max_trades_per_day": 2, "confl_min": 1, "confl_tol_atr": tol,
                "confl_with": CW})
run_configs("H7", "confl_round50", "f1_round_event", "15m", cf2, keys=KEYS)
print("configs so far:", n_configs())
