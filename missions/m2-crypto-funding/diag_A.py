"""Descriptive diagnostics on discovery for idea A and C (no trials, no engine)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from rizalgo.strategies.base import Context
from xsprovider import FundingPanelProvider, UNIVERSE
from strategies import *
prov = FundingPanelProvider(end="2023-01-01")
st = FundingCarryXS(); p = st.params({"k":2,"rebal":18,"smooth":3})
rows = []
for s in UNIVERSE:
    md = prov.dev(s, "4h"); b = md.bars
    ctx = Context(instrument=md.inst, q2a=md.q2a, capital=1e5, aux=md.aux)
    tgt = pd.Series(st.signals(b, p, ctx).target).ffill().fillna(0).to_numpy()
    pos = np.r_[0.0, tgt[:-1]]; o = 0.5*(b.bid_o+b.ask_o); nxt = np.r_[o[1:], o[-1]]
    pr = pos*(nxt-o)/1e5; fu = -np.r_[0.0,pos[:-1]]*md.carry[0]/1e5
    yrs = pd.to_datetime(b.ts, unit="ns", utc=True).year
    d = pd.DataFrame({"pr":pr,"fu":fu,"y":yrs,"long":pos>0,"short":pos<0})
    g = d.groupby("y")[["pr","fu"]].sum()
    rows.append({"sym":s,"pct_long":d["long"].mean(),"pct_short":d["short"].mean(),
                 "price_pnl_bps_total":d.pr.sum()*1e4/12,"fund_pnl_bps_total":d.fu.sum()*1e4/12,
                 **{f"price_{y}":g.pr.get(y,0)*1e4/12 for y in (2020,2021,2022)}})
print(pd.DataFrame(rows).round(2).to_string(index=False))
