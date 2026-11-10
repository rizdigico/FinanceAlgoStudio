"""Descriptive: annualised funding yield by year (mean rate x 3 x 365), pre-lockbox data only. Not a trial."""
import numpy as np, pandas as pd
from rizalgo.data import funding
SYMS = "BTCUSDT ETHUSDT SOLUSDT BNBUSDT XRPUSDT DOGEUSDT ADAUSDT LINKUSDT AVAXUSDT LTCUSDT BCHUSDT DOTUSDT".split()
F={}
for s in SYMS:
    ts,r=funding.funding_series(s); F[s]=pd.Series(r,pd.to_datetime(ts,utc=True))
F=pd.DataFrame(F)
y=F.index.year.astype(str)+np.where((F.index.year==2024),"H1","")
ann=(F.groupby(y).mean()*3*365*100)
ann["avg12"]=ann.mean(axis=1)
neg=(F<0).groupby(y).mean(); ann["share_neg_BTC"]=neg["BTCUSDT"]*100
print(ann[["BTCUSDT","ETHUSDT","avg12","share_neg_BTC"]].round(1).to_string())
print("last funding timestamp:",F.index.max())
# per-half-year BTC
h=F["BTCUSDT"].groupby([F.index.year,(F.index.month>6).astype(int)]).mean()*3*365*100
print(h.round(1).to_string())
