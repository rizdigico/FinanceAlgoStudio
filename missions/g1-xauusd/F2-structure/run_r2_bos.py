"""Round 2: neighbourhood of the only structure configuration with a positive net timing Sharpe in round 1
(f2_bos, 15m, BOS, swings 5/5, 4h trend bias aligned, swing stop, 2R), declared before running:
swing size, bias timeframe and threshold, target, stop cap, execution timeframe, the two legs, and a PLACEBO that keeps
the bias, session clock, direction and stop distance in ATR units but moves every break to a random bar."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

B = {"kind": "bos", "left": 5, "right": 5, "bias": "4h", "target_r": 2.0}
cfgs = [
    {**B, "left": 3, "right": 3}, {**B, "left": 8, "right": 8},
    {**B, "bias": "1h"}, {**B, "bias": "1d"}, {**B, "bias_thr": 0.25},
    {**B, "target_r": 1.5}, {**B, "target_r": 3.0},
    {**B, "max_stop_atr": 3.0}, {**B, "max_stop_atr": 6.0},
    {**B, "side": "long"}, {**B, "side": "short"},
] + [{**B, "placebo_seed": s} for s in (1, 2, 3, 4)]
scan("R2", "f2_bos", "15m", cfgs, "BOS 15m + 4h bias neighbourhood, legs, placebo")
scan("R2", "f2_bos", "5m", [B], "BOS 5m + 4h bias")
scan("R2", "f2_bos", "1h", [{**B, "left": 3, "right": 3}], "BOS 1h n=3 + 4h bias")
sw4 = {"flat_hour": None, "max_hold_bars": 12}
scan("R2", "f2_bos", "4h", [{"kind": "bos", "left": 2, "right": 2, "stop_mode": "swing", "target_r": 2.0, "bias": "1d", **sw4}], "BOS 4h + 1d bias")
