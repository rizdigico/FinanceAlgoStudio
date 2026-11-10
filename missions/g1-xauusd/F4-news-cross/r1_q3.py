"""Round 1, question 3: release-driven setups in their own right (5m bars, vol-targeted positions).
react: after the first w minutes follow (dir=+1) or fade (dir=-1) the move; pre: position into the
release (flat 15 minutes before); daybefore / dayafter: the whole trading day before / after a
release day (dayafter follows or fades the release-day move). All at 0 / 0.5 / 1 / 3 times costs."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

rel = S.STRATEGIES["f4_release"]
M = (0.0, 0.5, 1.0, 3.0)
cfgs = [{"mode": "react", "ev": ev, "w": w, "hold_h": h, "dir": d}
        for ev in ("t1", "t12") for w in (5, 15, 30) for h in (1.0, 4.0, 0.0) for d in (1, -1)]
rows = F.run_scan("Q3", 1, rel, cfgs, "5m", cost_mults=M, note="react")
F.show(rows, 12)
cfgs = ([{"mode": "pre", "ev": ev, "pre_h": ph, "side": s} for ev in ("fomc", "t1") for ph in (4.0, 24.0) for s in (1, -1)]
        + [{"mode": "daybefore", "ev": ev, "side": s} for ev in ("nfp", "cpi", "fomc", "t1") for s in (1, -1)]
        + [{"mode": "dayafter", "ev": ev, "day_dir": d} for ev in ("nfp", "cpi", "fomc", "t1") for d in (1, -1)])
rows2 = F.run_scan("Q3", 1, rel, cfgs, "5m", cost_mults=M, note="pre / day before / day after")
F.show(rows2, 30)
