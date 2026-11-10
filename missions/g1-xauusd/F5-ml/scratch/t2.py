import sys, time, numpy as np
sys.path.insert(0,'/home/user/RizAlgoStudio/missions/g1-xauusd/F5-ml')
import runlib as R, f5lib as F, direct as D
prov=F.provider(); md=prov.dev("XAUUSD","1h")
t=time.time(); X=D.get_features(md.bars, md.aux); print("features", X.shape, round(time.time()-t,1), "nan frac", np.isnan(X).mean(0).round(2))
from rizalgo.strategies.base import Context
s=D.F5Direct(); p=s.params({"H":4})
ctx=Context(md.inst, md.q2a, 100000.0, md.aux)
t=time.time(); dec,score,side=s.decisions(md.bars, md.aux, p); print("decisions", len(dec), "scored", np.isfinite(score).sum(), "taken", (side!=0).sum(), "long", (side>0).sum(), round(time.time()-t,1))
