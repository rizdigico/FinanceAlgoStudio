"""Per-year NET (1x) returns of discovery candidates through lab.trial (identical config + data = not a new trial)."""
import sys, json
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/m3-sessions")
import numpy as np, pandas as pd
from runlib import *
import strategies as S

p = disc()
CANDS = {
 "weekday_overnight mon_tue INDEX4": ("weekday_overnight", {"days": "mon_tue"}, INDEX4, "15m"),
 "turn_of_month pre0 post2 INDEX4": ("turn_of_month", {"pre": 0, "post": 2}, INDEX4, "15m"),
 "turn_of_month pre1 post3 gold": ("turn_of_month", {"pre": 1, "post": 3}, ["XAUUSD"], "15m"),
 "fx_intraday_drift both13": ("fx_intraday_drift", {"mode": "both", "eu_end": 13}, ["EURUSD"], "15m"),
 "session_hold overnight skip_we INDEX4": ("session_hold", {"window": "overnight", "skip_weekend": 1}, INDEX4, "15m"),
}
for nm, (s, par, syms, fr) in CANDS.items():
    ev, st = lab.trial(MISSION, S.get(s), par, syms, fr, provider=p)
    d = ev.daily
    yrs = pd.to_datetime(d.day * 86400, unit="s").year
    r = pd.Series(d.ret, index=yrs)
    by = r.groupby(level=0).agg(["sum", "std"])
    out = {int(y): round(float(by.loc[y, "sum"]) * 100, 2) for y in by.index}
    print(nm, "net Sharpe", round(st["sharpe"], 2), "| yearly net return %:", out)
