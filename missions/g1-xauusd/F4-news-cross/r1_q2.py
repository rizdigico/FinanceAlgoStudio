"""Round 1, question 2: reference rules made compliant with a +-N minute blackout around tier-1 and
tier-1+2 releases (flat from N minutes before to N minutes after, bar-quantised), re-entering after
the window or not. All scans at 0 / 0.5 / 1 / 3 times costs (3x because re-entry trades right after
a release, where the flat cost model flatters execution)."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

ov = S.STRATEGIES["f4_overlay"]
M = (0.0, 0.5, 1.0, 3.0)
refs = S.refs()
for base, Ns in (("london_open_range_break", (2, 5, 15)),
                 ("round20_first_break_weekly_bias", (2,)),
                 ("structure_break_1h_trend", (2,)),
                 ("prevday_first_break_low_vol", (2,)),
                 ("plain_pd_break_london_15m", (2,)),
                 ("plain_pd_break_london_1h", (2,))):
    freq = refs[base][2]
    cfgs = [{"base": base, "blk_before": float(N), "blk_after": float(N), "blk_tier": t, "reentry": r}
            for N in Ns for t in ("t1", "t12") for r in (False, True)]
    rows = F.run_scan("Q2", 1, ov, cfgs, freq, cost_mults=M, note=f"blackout {base}")
    F.show(rows)
