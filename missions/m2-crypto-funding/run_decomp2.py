import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from decomp import decompose
from rizalgo.strategies.base import Context
from xsprovider import FundingPanelProvider, UNIVERSE
from strategies import *
start = sys.argv[1] if len(sys.argv)>1 else None
end = sys.argv[2] if len(sys.argv)>2 else "2023-01-01"
prov = FundingPanelProvider(start=start, end=end)
for k, r in [(2,18),(4,18),(2,6),(4,6)]:
    print("A2", (k, r), decompose(FundingRelXS(), {"k":k,"rebal":r}, prov, "4h"))
st = FundingRelXS(); p = st.params({"k":2,"rebal":18}); rows=[]
for s in UNIVERSE:
    md = prov.dev(s, "4h"); b = md.bars
    ctx = Context(instrument=md.inst, q2a=md.q2a, capital=1e5, aux=md.aux)
    tgt = pd.Series(st.signals(b, p, ctx).target).ffill().fillna(0).to_numpy()
    pos = np.r_[0.0, tgt[:-1]]; o = 0.5*(b.bid_o+b.ask_o); nxt = np.r_[o[1:], o[-1]]
    pr = pos*(nxt-o)/1e5; fu = -np.r_[0.0,pos[:-1]]*md.carry[0]/1e5
    yrs = pd.to_datetime(b.ts, unit="ns", utc=True).year
    d = pd.DataFrame({"pr":pr,"fu":fu,"y":yrs,"long":pos>0,"short":pos<0})
    g = d.groupby("y").pr.sum()
    rows.append({"sym":s,"pct_long":d["long"].mean(),"pct_short":d["short"].mean(),"price_bps":d.pr.sum()*1e4/12,"fund_bps":d.fu.sum()*1e4/12,
                 **{f"p{y}":g.get(y,0)*1e4/12 for y in sorted(set(yrs))}})
print(pd.DataFrame(rows).round(1).to_string(index=False))
