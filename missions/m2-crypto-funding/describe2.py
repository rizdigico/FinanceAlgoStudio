"""Descriptive part 2 (discovery only, no trials): settlement-hour effects, and yearly split of the cross-sectional spread."""
import numpy as np, pandas as pd
from rizalgo.validation.evaluate import StoreProvider
from rizalgo.data import funding
SYMS = "BTCUSDT ETHUSDT SOLUSDT BNBUSDT XRPUSDT DOGEUSDT ADAUSDT LINKUSDT AVAXUSDT LTCUSDT BCHUSDT DOTUSDT".split()
prov = StoreProvider(end="2022-12-31")
C={}; 
for s in SYMS:
    b=prov.dev(s,"1h").bars
    C[s]=pd.Series(np.log(0.5*(b.bid_c+b.ask_c)), pd.to_datetime(b.ts,unit="ns",utc=True))
C=pd.DataFrame(C)
R=C.diff()  # return of bar opening at index time (close-to-close of that hour): index = bar open
print("Mean hourly return by UTC hour (bps), pooled across 12 symbols, with yearly sign consistency")
g=R.mean(axis=1)
h=g.groupby(g.index.hour).agg(["mean","std","count"]); h["t"]=h["mean"]/h["std"]*np.sqrt(h["count"]); h["mean"]*=1e4
yr=pd.concat({y:(g[g.index.year==y].groupby(g[g.index.year==y].index.hour).mean()*1e4) for y in (2020,2021,2022)},axis=1)
print(pd.concat([h[["mean","t"]].round(2),yr.round(2)],axis=1).to_string())
# Specific: the hour before settlement (hours 23,7,15) vs the hour after (0,8,16)
for lab,hrs in (("hour BEFORE settle (23,7,15)",[23,7,15]),("hour AFTER settle (0,8,16)",[0,8,16])):
    x=g[g.index.hour.isin(hrs)]
    print(lab,"mean bps",round(x.mean()*1e4,2),"t",round(x.mean()/x.std()*np.sqrt(len(x)),2), " by year:",[round(x[x.index.year==y].mean()*1e4,2) for y in (2020,2021,2022)])
# funding level x return in the 3h around settlement, for the symbol's own funding rate (known at settlement)
print("\nreturn in 1h AFTER settlement vs the just-settled own rate sign (pooled)")
rows=[]
for s in SYMS:
    ts,r=funding.funding_series(s); ts=pd.to_datetime(ts,utc=True); r=pd.Series(r,ts)
    r=r[r.index<=pd.Timestamp("2022-12-31 23:00",tz="UTC")]
    after=R[s].reindex(r.index)  # hour starting at the settlement
    prior=R[s].reindex(r.index-pd.Timedelta(hours=1)).values
    rows.append(pd.DataFrame({"f":r.values*1e4,"after":after.values*1e4,"prior":prior*1e4,"s":s}))
D=pd.concat(rows).dropna()
D["bucket"]=pd.cut(D.f,[-1e9,0,0.99,1.01,3,10,1e9])
print(D.groupby("bucket",observed=True)[["prior","after"]].agg(["mean","count"]).round(2).to_string())
