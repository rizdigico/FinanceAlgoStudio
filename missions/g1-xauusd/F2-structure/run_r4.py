"""Round 4: firm up the gap timeframe answer (targets 1R/3R for the unbiased 'touch' entry, more placebo seeds) and
look at the slow end of H5/H6 (daily structure breaks; 1h displacement follow-through held for hours)."""
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

# targets for the market-at-touch entry, three gap timeframes
scan("H1", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "touch", "target_r": t} for tf in ("15m", "1h", "4h") for t in (1.0, 3.0)], "touch 1R/3R")
# more placebo seeds
scan("H2", "f2_fvg", "5m", [{"gap_tf": tf, "target_r": 2.0, "placebo_seed": s} for tf in ("15m", "1h", "4h") for s in (4, 5)], "PLACEBO edge 2R more seeds")
scan("H2", "f2_fvg", "5m", [{"gap_tf": tf, "mode": "touch", "target_r": 2.0, "placebo_seed": s}
                            for tf, ss in (("15m", (3, 4)), ("1h", (3, 4)), ("4h", (1, 2, 3))) for s in ss], "PLACEBO touch 2R more seeds")
# slow displacement follow-through, held for hours (swing management)
sw = {"flat_hour": None}
scan("H6", "f2_disp", "1h", [{"mode": "follow", "disp_k": k, "max_hold_bars": h, "stop_atr": 2.0, **sw} for k in (2.0, 2.5) for h in (8, 24)], "1h follow-through held 8h/24h")
# daily structure breaks (few trades: cannot be judged, reported for completeness)
scan("H5", "f2_bos", "1d", [{"kind": "bos", "left": n, "right": n, "stop_mode": "swing", "target_r": 3.0, "flat_hour": None, "max_hold_bars": 10}
                              for n in (2, 3, 5)], "daily BOS")
