"""H1 (cont.): touch entry, swing management for the slow gaps. H2: failure signal and placebo baselines."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

TFS = ["5m", "15m", "1h", "4h", "1d"]
swing = {"flat_hour": None, "max_hold_bars": 576}  # hold up to two days, but never enter 17:00-18:00 NY
scan("H1", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "touch", "target_r": 2.0} for tf in TFS], "market at open after first touch bar, 2R")
scan("H1", "f2_fvg", "5m", [{"gap_tf": tf, "target_r": 2.0, **swing} for tf in ["1h", "4h", "1d"]], "edge 2R swing")
scan("H1", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "touch", "target_r": 2.0, **swing} for tf in ["1h", "4h", "1d"]], "touch 2R swing")
# H2a: placebo baselines for the retest (identical exits, gaps moved to random bars of the same NY half-hour)
scan("H2", "f2_fvg", "5m", [{"gap_tf": tf, "target_r": 2.0, "placebo_seed": s} for tf in ["5m", "15m", "1h", "4h"] for s in (1, 2, 3)], "PLACEBO edge 2R")
scan("H2", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "touch", "target_r": 2.0, "placebo_seed": s} for tf in ["5m", "15m", "1h"] for s in (1, 2)], "PLACEBO touch 2R")
# H2b: failure signal (close through the gap, trade the other way)
scan("H2", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "fail", "target_r": 2.0} for tf in ["5m", "15m", "1h", "4h"]], "fail, stop beyond gap")
scan("H2", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "fail", "fail_stop": "atr", "target_r": 2.0} for tf in ["5m", "15m", "1h", "4h"]], "fail, 1.5 ATR stop")
scan("H2", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "fail", "target_r": 2.0, "placebo_seed": s} for tf in ["15m", "1h"] for s in (1, 2)], "PLACEBO fail")
