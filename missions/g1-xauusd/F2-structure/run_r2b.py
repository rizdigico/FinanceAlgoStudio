"""Round 2b (declared before running): 15m BOS with trend bias, 2 x 3 x 2 grid over swing size {5, 8}, bias timeframe
{1h, 4h, 1d} and target {3R, 4R}. (n=5, 4h, 3R already exists from round 2.)"""
import itertools
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

cfgs = [{"kind": "bos", "left": n, "right": n, "bias": b, "target_r": t}
        for n, b, t in itertools.product((5, 8), ("1h", "4h", "1d"), (3.0, 4.0))]
scan("R2", "f2_bos", "15m", cfgs, "BOS 15m trend-bias grid")
