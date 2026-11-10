"""Stage A on DISCOVERY data. Usage: run_stage_a.py crypto|fx"""

import sys

import common as C
import providers as P
import strategies as S
from rizalgo.strategies import library

uni = sys.argv[1]
win = "disc"
prov = P.MissionProvider(win, panel=False, xs=(uni == "crypto"))
only = sys.argv[2:] or ["a1d", "a1h", "a2", "a3", "a4"]

if "a1d" in only:
    rows = C.run_scan(f"A1_ts_mom_1d_{uni}", S.TSMomentum(),
                      [{"weeks": w} for w in (1, 2, 4, 8, 12)], uni, "1d", prov)
    C.show_per_symbol(rows)
if "a1h" in only:
    rows = C.run_scan(f"A1_ts_mom_4h_{uni}", S.TSMomentum(),
                      [{"weeks": w} for w in (1, 2, 4, 8, 12)], uni, "4h", prov)
    C.show_per_symbol(rows, top=2)
if "a2" in only:
    rows = C.run_scan(f"A2_trend_ema_1d_{uni}", library.get("trend_ema"),
                      [{"fast": f, "slow": s} for f, s in ((10, 50), (20, 100), (20, 200), (50, 200))],
                      uni, "1d", prov)
    C.show_per_symbol(rows, top=1)
    rows = C.run_scan(f"A2_donchian_1d_{uni}", library.get("donchian"),
                      [{"entry": a, "exit": b} for a, b in ((55, 20), (100, 40), (20, 10))],
                      uni, "1d", prov)
    C.show_per_symbol(rows, top=1)
if "a3" in only:
    grid = [{"weeks": w, "thr_in": t} for w in (2, 4, 8, 12) for t in (0.75, 1.5, 2.5)]
    rows = C.run_scan(f"A3_trend_filter_1d_{uni}", S.TrendFilter(), grid, uni, "1d", prov)
    C.show_per_symbol(rows, top=2)
if "a4" in only and uni == "crypto":
    grid = [{"weeks": w, "k": k} for w in (1, 2, 3, 4) for k in (2, 3)]
    rows = C.run_scan("A4_xs_mom_1d_crypto", S.XSMomentum(), grid, "crypto", "1d", prov)
    C.show_per_symbol(rows, top=2)
