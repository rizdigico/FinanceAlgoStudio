"""Round 1, question 3 (re-run of day-before / day-after under f4_release2 after fixing the early-close
flaw of f4_release.day_window; the v1 rows of these two modes in all_results.jsonl are superseded)."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

rel = S.STRATEGIES["f4_release2"]
M = (0.0, 0.5, 1.0, 3.0)
cfgs = ([{"mode": "daybefore", "ev": ev, "side": s} for ev in ("nfp", "cpi", "fomc", "t1") for s in (1, -1)]
        + [{"mode": "dayafter", "ev": ev, "day_dir": d} for ev in ("nfp", "cpi", "fomc", "t1") for d in (1, -1)])
rows = F.run_scan("Q3", 1, rel, cfgs, "5m", cost_mults=M, note="day before / day after (v2)")
F.show(rows, 16)
