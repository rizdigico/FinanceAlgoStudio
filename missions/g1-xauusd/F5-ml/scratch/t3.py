import sys, time, numpy as np
sys.path.insert(0,'/home/user/RizAlgoStudio/missions/g1-xauusd/F5-ml')
import runlib as R, f5lib as F, seq as Q
E, md, p = R.get_event_set()
pp={**p,"model":"cnn_meta","top_frac":1/3}
t=time.time()
sc=Q.event_scores_seq(E, md.bars, md.aux, {**pp,"arch":"cnn"})
print("time",round(time.time()-t,1),"scored",np.isfinite(sc).sum())
print(R.score_diag(E,sc))
from sklearn.metrics import roc_auc_score
ok=np.isfinite(sc)&np.isfinite(E.R)&(E.ts>=np.datetime64("2017-01-01","ns").astype(np.int64))
print("AUC", roc_auc_score(E.R[ok]>0, sc[ok]))
