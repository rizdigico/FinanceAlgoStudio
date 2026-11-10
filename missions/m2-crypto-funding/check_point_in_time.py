import sys, time, numpy as np
sys.path.insert(0,"/home/user/RizAlgoStudio/missions/m2-crypto-funding")
from xsprovider import FundingPanelProvider
t=time.time()
A=FundingPanelProvider(end="2022-06-01"); B=FundingPanelProvider(end="2023-01-01")
for s in ("BTCUSDT","SOLUSDT"):
    a=A.dev(s,"4h"); b=B.dev(s,"4h"); n=len(a.bars)
    print(s,n,len(b.bars))
    for k in a.aux:
        x=a.aux[k]; y=b.aux[k][:n]
        # last bar of A is partial-month clip; compare all but the last 2
        same=np.allclose(x[:-2],y[:-2],equal_nan=True)
        print("  ",k,same)
print(time.time()-t)
md=B.dev("BTCUSDT","4h")
for k in ("xs_rank1","xs_n","xs_comb_L42_w1","fsm1"):
    print(k,np.nanmin(md.aux[k]),np.nanmax(md.aux[k]),np.isnan(md.aux[k]).mean())
