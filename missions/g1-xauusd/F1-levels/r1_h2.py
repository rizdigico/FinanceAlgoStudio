"""Round 1, H2: sweeps (wick through the level, close back inside) vs the same events traded
with the pierced direction. Levels: prior day, prior week, Asia range, London range. 15m bars.
Template A: ATR stop 2.0, time exit. Template B (against only): stop beyond the sweep bar + 0.1 ATR,
2R target, hold up to 8 bars / session end."""
from runner import run_configs

HOLDS = [{"max_hold_bars": 2}, {"max_hold_bars": 4}, {"max_hold_bars": 8},
         {"max_hold_bars": 0, "flat_hour": 16.5}]
KEYS = ["levels", "dir", "stop_mode", "target_r", "max_hold_bars", "flat_hour"]
A = []
for d in ("against", "with"):
    for lv in (["pd"], ["pw"], ["asia"], ["ldn"]):
        for h in HOLDS:
            A.append({"stop_atr": 2.0, "max_trades_per_day": 1, "levels": lv, "event": "sweep",
                      "dir": d, **h})
run_configs("H2", "sweep_pair_A", "f1_level_event", "15m", A, keys=KEYS)
B = []
for lv in (["pd"], ["pw"], ["asia"], ["ldn"], ["pd", "pw", "asia", "ldn"]):
    for tr in (1.0, 2.0):
        for h in ({"max_hold_bars": 8}, {"max_hold_bars": 0, "flat_hour": 16.5}):
            B.append({"max_trades_per_day": 1, "levels": lv, "event": "sweep", "dir": "against",
                      "stop_mode": "bar", "stop_k_atr": 0.1, "target_r": tr, **h})
run_configs("H2", "sweep_against_B", "f1_level_event", "15m", B, keys=KEYS)
