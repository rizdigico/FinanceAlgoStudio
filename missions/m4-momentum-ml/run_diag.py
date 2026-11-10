"""Diagnostics on DISCOVERY data: buy-and-hold beta baseline and long-only / short-only legs."""
import sys

import common as C
import providers as P
import strategies as S

uni = sys.argv[1]
prov = P.MissionProvider("disc", panel=False, xs=False)
C.run_scan(f"D0_buy_hold_1d_{uni}", S.BuyHold(), [{}], uni, "1d", prov)
for side in ("long", "short"):
    C.run_scan(f"D1_ts_mom_{side}_1d_{uni}", S.TSMomentum(),
               [{"weeks": w, "side": side} for w in (1, 2, 4)], uni, "1d", prov, detail=False)
