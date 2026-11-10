"""Minute-level path after settlement when funding >= 10 bps (discovery only, descriptive)."""
import numpy as np, pandas as pd
from rizalgo.validation.evaluate import StoreProvider
from rizalgo.data import funding
SYMS = "BTCUSDT ETHUSDT SOLUSDT BNBUSDT XRPUSDT DOGEUSDT ADAUSDT LINKUSDT AVAXUSDT LTCUSDT BCHUSDT DOTUSDT".split()
prov = StoreProvider(end="2023-01-01")
paths=[]; base=[]
for s in SYMS:
    b=prov.dev(s,"1m").bars
    idx=pd.to_datetime(b.ts,unit="ns",utc=True)
    o=pd.Series(0.5*(b.bid_o+b.ask_o),idx); c=pd.Series(0.5*(b.bid_c+b.ask_c),idx)
    ts,r=funding.funding_series(s); t=pd.to_datetime(ts,utc=True); r=pd.Series(r,t)
    r=r[r.index<pd.Timestamp("2022-12-31 22:00",tz="UTC")]
    ev=r[r*1e4>=10].index
    for e in ev:
        if e not in o.index: continue
        mins=pd.date_range(e,periods=61,freq="min")
        if not mins[-1] in c.index or not e in o.index: continue
        p0=o.loc[e]
        # cumulative return from settlement open to close of minute m
        cm=c.reindex(mins[:60]).to_numpy()
        if np.isnan(cm).any(): continue
        paths.append(np.log(cm/p0)*1e4)
P=np.array(paths); print("events",len(P))
m=P.mean(axis=0)
for k in (0,1,2,4,9,14,29,44,59): print(f"cum return to end of minute {k+1:>2}: {m[k]:6.1f} bps")
# entering with a delay of d minutes (open of minute d, i.e. close of minute d-1) and exiting at hour end
for d in (1,2,5,10,15):
    print(f"enter at minute {d}, exit at +60m: mean {np.mean(P[:,59]-P[:,d-1]):.1f} bps")
