import sys, numpy as np
sys.path.insert(0,'/home/user/RizAlgoStudio/missions/g1-xauusd/F5-ml')
import f5lib as F
from rizalgo import lab
from rizalgo.strategies.base import Context
from rizalgo.strategies.events import EventStrategy
# the HAR gate must give identical signals with and without the cross-asset arrays
prov=lab.discovery_provider("g1-xauusd"); md=prov.dev("XAUUSD","15m")
pr2=F.F5Provider(); md2=pr2.dev("XAUUSD","15m")
s=EventStrategy("f5_meta2"); p=s.params({"model":"rule","rule_feat":"har_over_atrd","rule_sign":1.0,"top_frac":0.25,"flat_hour":14.0})
a=s.signals(md.bars,p,Context(md.inst,md.q2a,100000.0,md.aux)).filled()
F._EV_CACHE.clear(); F._SC_CACHE.clear()
b=s.signals(md2.bars,p,Context(md2.inst,md2.q2a,100000.0,md2.aux)).filled()
print("identical target/stop:", np.array_equal(a.target,b.target,equal_nan=True), np.array_equal(a.stop,b.stop,equal_nan=True), int(np.isfinite(a.target).sum()))
