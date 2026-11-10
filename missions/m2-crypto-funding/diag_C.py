"""Descriptive diagnostics for the post-settlement cell (discovery only, no trials)."""
import numpy as np, pandas as pd
from rizalgo.validation.evaluate import StoreProvider
from rizalgo.data import funding
SYMS = "BTCUSDT ETHUSDT SOLUSDT BNBUSDT XRPUSDT DOGEUSDT ADAUSDT LINKUSDT AVAXUSDT LTCUSDT BCHUSDT DOTUSDT".split()
prov = StoreProvider(end="2023-01-01")
rows=[]
for s in SYMS:
    b=prov.dev(s,"1h").bars
    idx=pd.to_datetime(b.ts,unit="ns",utc=True)
    o=pd.Series(0.5*(b.bid_o+b.ask_o),idx); c=pd.Series(0.5*(b.bid_c+b.ask_c),idx)
    ts,r=funding.funding_series(s); t=pd.to_datetime(ts,utc=True); r=pd.Series(r,t)
    r=r[r.index<pd.Timestamp("2023-01-01",tz="UTC")]
    for h in (0,1,2,3):  # return of the hour starting h hours after settlement
        pass
    ret=np.log(c/o)  # return within each hour (open->close)
    df=pd.DataFrame({"f":r.values*1e4},index=r.index)
    for h in range(-2,4):
        df[f"h{h}"]=ret.reindex(r.index+pd.Timedelta(hours=h)).values*1e4
    df["s"]=s; rows.append(df)
D=pd.concat(rows).dropna(subset=["f","h0"])
hi=D[D.f>=10]
print("n",len(hi),"events; by symbol:"); print(hi.groupby("s").h0.agg(["mean","count"]).round(1).T.to_string())
print("by year:"); print(hi.groupby(hi.index.year).h0.agg(["mean","count"]).round(1).T.to_string())
print("by settle hour:"); print(hi.groupby(hi.index.hour).h0.agg(["mean","count"]).round(1).T.to_string())
print("hours around settlement (mean bps, f>=10):"); print(hi[[f"h{h}" for h in range(-2,4)]].mean().round(1).to_string())
# event clustering: number of distinct days, and cell mean per month
days=hi.index.floor("D"); print("distinct days:",days.nunique())
m=hi.groupby(hi.index.to_period("M")).h0.agg(["mean","count"]); print(m.round(1).T.to_string())
# t-stat clustered by settlement time (average across symbols at same settlement)
g=hi.groupby(level=0).h0.mean(); print("settlement-level n",len(g),"mean",round(g.mean(),1),"t",round(g.mean()/g.std()*np.sqrt(len(g)),2))
# same hour h0 returns for ALL settlements as baseline
print("baseline all settlements h0 mean",round(D.h0.mean(),2),"; f in [3,10): ",round(D[(D.f>=3)&(D.f<10)].h0.mean(),2))
# alternative: the 1m path inside the first hour for BTC
