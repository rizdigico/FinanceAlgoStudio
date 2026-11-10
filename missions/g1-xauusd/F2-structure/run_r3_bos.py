"""Round 3 for the best structure configuration so far: f2_bos 15m, swings 5/5, 1h trend bias, swing stop, 4R target
(net timing 0.75). Legs, placebo, neighbours, and a plain channel-breakout CONTROL (f2_donch, not an ICT concept)."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

B = {"kind": "bos", "left": 5, "right": 5, "bias": "1h", "target_r": 4.0}
cfgs = [{**B, "side": "long"}, {**B, "side": "short"}]
cfgs += [{**B, "placebo_seed": s} for s in (1, 2, 3)]
cfgs += [{**B, "left": 4, "right": 4}, {**B, "left": 6, "right": 6}, {**B, "bias_slope": 3}, {**B, "bias_slope": 8},
         {**B, "max_stop_atr": 3.0}, {**B, "max_stop_atr": 6.0}]
scan("R3", "f2_bos", "15m", cfgs, "BOS 15m 1h-bias 4R: legs, placebo, neighbours")
scan("R3", "f2_donch", "15m", [{"n": n, "bias": b, "target_r": 4.0} for n in (10, 20, 40) for b in ("1h", "4h")],
     "CONTROL plain channel breakout with the same bias, stop at the channel, 4R")
