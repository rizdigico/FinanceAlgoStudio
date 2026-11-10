"""Breakdown of the TOM candidate (full development period 2015-2024-06) by symbol and year; lab.trial on an identical
configuration + data hash is not a new trial."""
import sys
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/m3-sessions")
import numpy as np, pandas as pd
from runlib import *
import strategies as S

p = Prov()  # development data only (lockbox sealed by the loader)
ev, st = lab.trial(MISSION, S.get("turn_of_month"), {"pre": 0, "post": 2}, INDEX4, "15m", provider=p)
print("basket net Sharpe (dev 2015-2024.06):", round(st["sharpe"], 2), "trades", ev.n_trades, "maxDD", round(st["max_drawdown"], 3))
rows = {}
for sym, d in ev.per_symbol.items():
    yrs = pd.to_datetime(d.day * 86400, unit="s").year
    r = pd.Series(d.ret, index=yrs)
    rows[sym] = {int(y): round(float(v) * 100, 2) for y, v in r.groupby(level=0).sum().items()}
    print(sym, "net Sharpe (alone, equal-capital leg)", round(float(d.ret.mean() / d.ret.std() * np.sqrt(252)), 2), rows[sym])
yrs = pd.to_datetime(ev.daily.day * 86400, unit="s").year
r = pd.Series(ev.daily.ret, index=yrs)
print("basket by year %:", {int(y): round(float(v) * 100, 2) for y, v in r.groupby(level=0).sum().items()})
