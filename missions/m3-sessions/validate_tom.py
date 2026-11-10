import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/m3-sessions")
from runlib import *
import strategies as S

rep = lab.validate(MISSION, S.get("turn_of_month"), {"pre": 0, "post": 2}, INDEX4, "15m",
                   grid=S.TurnOfMonth.grid, provider=Prov(), name="tom_INDEX4_pre0_post2")
print(rep.verdict if hasattr(rep, "verdict") else rep)
print(rep.summary() if hasattr(rep, "summary") else "")
