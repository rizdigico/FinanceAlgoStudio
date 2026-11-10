"""Round 5: does the 15m BOS + 1h-bias result sit on a plateau across execution timeframes? 30m and 1h, same definition."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

B = {"kind": "bos", "bias": "1h", "target_r": 4.0}
scan("R3", "f2_bos", "30m", [{**B, "left": n, "right": n} for n in (3, 5, 8)], "BOS 30m 1h-bias 4R")
scan("R3", "f2_bos", "1h", [{**B, "left": n, "right": n} for n in (3, 5)], "BOS 1h 1h-bias 4R")
