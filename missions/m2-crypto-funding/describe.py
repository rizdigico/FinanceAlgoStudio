"""Descriptive work on DISCOVERY data only (<= 2022-12-31). No trials, no backtests."""
import numpy as np, pandas as pd
from rizalgo.validation.evaluate import StoreProvider
from rizalgo.data import funding

SYMS = "BTCUSDT ETHUSDT SOLUSDT BNBUSDT XRPUSDT DOGEUSDT ADAUSDT LINKUSDT AVAXUSDT LTCUSDT BCHUSDT DOTUSDT".split()
END = pd.Timestamp("2022-12-31 23:59:59", tz="UTC")
prov = StoreProvider(end="2022-12-31")
px, fr = {}, {}
for s in SYMS:
    md = prov.dev(s, "8h" if False else "4h")
    b = md.bars
    idx = pd.to_datetime(b.ts, unit="ns", utc=True)
    px[s] = pd.Series(0.5*(b.bid_o+b.ask_o), idx)  # open price
    ts, r = funding.funding_series(s)  # clipped to < lockbox
    fr[s] = pd.Series(r, pd.to_datetime(ts, unit="ns", utc=True))
P = pd.DataFrame(px)
P = P.loc[P.index.hour % 8 == 0]  # 8h grid (00,08,16 opens)
F = pd.DataFrame(fr)
F = F.loc[F.index <= END]
F = F.reindex(P.index)  # rate settled at the open of each bar
print("first valid per symbol:"); print(P.apply(lambda c: c.first_valid_index()).to_string())
print("\nFunding per 8h, discovery (bps): mean/median/std/p5/p95/%pos/%==1bp")
st = pd.DataFrame({"mean":F.mean()*1e4,"med":F.median()*1e4,"std":F.std()*1e4,"p5":F.quantile(.05)*1e4,"p95":F.quantile(.95)*1e4,"pos":(F>0).mean(),"at1bp":((F-1e-4).abs()<1e-7).mean()})
print(st.round(2).to_string())
print("annualised mean funding % (x3x365):"); print((F.mean()*3*365*100).round(1).to_string())
print("\nBy year, mean funding bps/8h (cross-section avg):")
print((F.mean(axis=1).groupby(F.index.year).mean()*1e4).round(2).to_string())
print("\nAutocorr of funding (lag 1,3(=1d),9(=3d),21(=1w)) avg across symbols")
for L in (1,3,9,21):
    print(L, round(np.nanmean([F[s].autocorr(L) for s in SYMS]),3))
# returns
R = np.log(P).diff().shift(-1)  # return of the bar that STARTS at this open (forward)
print("\nForward return vs funding level (pooled, pct-rank within symbol is NOT used; raw)")
rows=[]
for h,name in ((1,"8h"),(3,"24h"),(9,"72h")):
    fwd = np.log(P).shift(-h) - np.log(P)  # open t -> open t+h
    for s in SYMS: pass
    x = F.stack(); y = fwd.stack()
    d = pd.concat([x,y],axis=1,keys=["f","r"]).dropna()
    # ranks cross-sectionally per time
    rk = F.rank(axis=1,pct=True).stack()
    d["rk"]=rk
    d = d.dropna()
    z = (F - F.rolling(90,min_periods=30).mean())/F.rolling(90,min_periods=30).std()
    d["z"]=z.stack()
    d=d.dropna()
    d["fb"]=pd.cut(d.f*1e4,[-1e9,0,0.99,1.01,3,10,1e9])
    t=d.groupby("fb",observed=True).r.agg(["mean","count"]); t["mean"]*=1e4
    t["h"]=name
    print(f"\nhorizon {name}: mean fwd return (bps) by funding bucket (bps/8h)")
    print(t.round(1).to_string())
    print("corr(f,r)=",round(d.f.corr(d.r),4)," spearman=",round(d.f.corr(d.r,method='spearman'),4), " corr(z,r)=",round(d.z.corr(d.r),4))
    # cross-sectional: demeaned
    fd = F.sub(F.mean(axis=1),axis=0); rd = fwd.sub(fwd.mean(axis=1),axis=0)
    dd = pd.concat([fd.stack(),rd.stack()],axis=1,keys=["f","r"]).dropna()
    print("cross-sectional (demeaned) corr =",round(dd.f.corr(dd.r),4),"spearman",round(dd.f.corr(dd.r,method='spearman'),4))
    top = F.rank(axis=1,ascending=False)
    for k in (2,3,4):
        hi = fwd.where(top<=k).mean(axis=1); lo = fwd.where(top>12-k).mean(axis=1)  # rank assumes 12 present; ok approx
        n = F.notna().sum(axis=1)
        top2 = F.rank(axis=1,ascending=False); hi=fwd.where(top2<=k).mean(axis=1); lo=fwd.where(top2.gt(n-k,axis=0)).mean(axis=1)
        sp=(lo-hi).dropna()
        print(f" k={k}: long-low/short-high fwd {name} spread mean bps={sp.mean()*1e4:.1f}  t={sp.mean()/sp.std()*np.sqrt(len(sp)):.2f}  funding-only (avg F_high-F_low) bps/8h={ (F.where(top2<=k).mean(axis=1)-F.where(top2.gt(n-k,axis=0)).mean(axis=1)).mean()*1e4:.2f}")
# cross-sectional dispersion
print("\ncross-sectional std of funding (bps/8h) by year:")
print((F.std(axis=1).groupby(F.index.year).mean()*1e4).round(2).to_string())
print("\nrank persistence: autocorr of cross-sectional rank at 3,9,21 lags")
rk=F.rank(axis=1,pct=True)
for L in (1,3,9,21): print(L, round(np.nanmean([rk[s].autocorr(L) for s in SYMS]),3))
F.to_csv("/home/user/RizAlgoStudio/missions/m2-crypto-funding/funding_8h_discovery.csv")
