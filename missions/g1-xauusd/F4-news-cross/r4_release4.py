"""Re-run under f4_release4 (exit-after-entry fix) of everything that used the day window: the release-day
premium rows (evday), their placebos and neighbours, and day-before / day-after. The f4_release2 / f4_release3
rows for the same modes are superseded (they dropped about 7% of event days)."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

rel = S.STRATEGIES["f4_release4"]
M = (0.0, 0.5, 1.0, 3.0)
cfgs = ([{"mode": "evday", "ev": ev, "start_L": sl, "side": 1} for ev in ("cpi_fomc", "cpi", "fomc", "t1") for sl in (19.0, 27.0, 32.0)]
        + [{"mode": "evday", "ev": "cpi_fomc", "start_L": 24.0, "side": 1}]
        + [{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "end_L": e, "side": 1} for e in (32.0, 36.0)]
        + [{"mode": "evday", "ev": ev, "start_L": 19.0, "side": 1} for ev in ("nfp", "t2_0830", "alldays")])
rows = F.run_scan("Q7", 3, rel, cfgs, "15m", cost_mults=M, note="release-day premium under f4_release4")
F.show(rows)
cfgs = ([{"mode": "daybefore", "ev": ev, "side": s} for ev in ("nfp", "cpi", "fomc", "t1") for s in (1, -1)]
        + [{"mode": "dayafter", "ev": ev, "day_dir": d} for ev in ("nfp", "cpi", "fomc", "t1") for d in (1, -1)])
rows = F.run_scan("Q3", 3, rel, cfgs, "5m", cost_mults=M, note="day before / after under f4_release4")
F.show(rows, 8)
for fq in ("5m", "30m"):
    rows = F.run_scan("Q7", 3, rel, [{"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1}], fq, cost_mults=M, note="bar-size neighbour (f4_release4)")
    F.show(rows)
