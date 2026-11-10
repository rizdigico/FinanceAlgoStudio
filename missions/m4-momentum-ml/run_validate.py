"""RVS-1 gauntlet on the FULL development period at full costs (no lockbox). Usage: run_validate.py <which>"""
import sys
import time

import common as C
import providers as P
import strategies as S
from rizalgo import lab

which = sys.argv[1]
if which == "xs":
    prov, strat, params, syms, name = (P.MissionProvider("dev", xs=True), S.XSMomentum(),
                                       {"weeks": 3, "k": 3}, P.CRYPTO12, "xs_mom-w3k3-crypto12-1d")
elif which == "ts":
    prov, strat, params, syms, name = (P.MissionProvider("dev"), S.TSMomentum(),
                                       {"weeks": 2}, P.CRYPTO12, "ts_mom-w2-crypto12-1d")
elif which == "ml":
    prov, strat, params, syms, name = (P.MissionProvider("dev", panel=True), S.PanelML(),
                                       {"horizon": 2, "threshold": 0.02}, P.CRYPTO12, "panel_ml-h2-crypto12-1d")
t0 = time.time()
rep = lab.validate(C.MISSION, strat, params, syms, "1d", grid=True, provider=prov, name=name)
print(f"{name}: {time.time() - t0:.0f}s")
print("VERDICT", rep.verdict.label, rep.verdict.grade, "planning Sharpe", round(rep.verdict.planning_sharpe, 3))
for r in rep.verdict.reasons:
    print("  reason:", r)
for g, res in rep.gates.items():
    print(f"  {g}: {res.status}", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in res.metrics.items()})
    for n in res.notes:
        print("      note:", n)
