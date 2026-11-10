"""H1: fair value gap retest, gap timeframe x entry x target (execution on 5m). Pre-declared grid."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

TFS = ["5m", "15m", "1h", "4h", "1d"]
# core: edge limit, size >= 0.3 ATR of the gap timeframe, stop beyond far edge + 0.1 ATR(5m), 2R target
scan("H1", "f2_fvg", "5m", [{"gap_tf": tf, "entry": "edge", "target_r": 2.0} for tf in TFS], "core edge 2R")
scan("H1", "f2_fvg", "5m", [{"gap_tf": tf, "entry": "mid", "target_r": 2.0} for tf in TFS], "mid 2R")
scan("H1", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "confirm", "target_r": 2.0} for tf in TFS], "confirm close 2R")
