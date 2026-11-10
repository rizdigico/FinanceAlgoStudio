import sys, numpy as np
sys.path.insert(0,'/home/user/RizAlgoStudio/missions/g1-xauusd/F5-ml')
import runlib as R, f5lib as F
from sklearn.metrics import roc_auc_score
E, md, p = R.get_event_set()
t0=int(np.datetime64("2017-01-01","ns").astype(np.int64))
for name,over in (("lgbm_clf",{"model":"lgbm_clf"}),("logit",{"model":"logit"}),("lgbm_reg",{"model":"lgbm_reg"}),("ridge",{"model":"ridge"})):
    pp={**p,**over,"top_frac":1/3}
    sc=F.event_scores(E,pp)
    ok=np.isfinite(sc)&np.isfinite(E.R)&(E.ts>=t0)
    print(name,"AUC(R>0) %.4f"%roc_auc_score(E.R[ok]>0, sc[ok]), "n",ok.sum())
    tk=F.select_events(E,sc,pp)
    print("  taken",tk.sum(),"long share %.2f"%((E.dir[tk]>0).mean()))
E2,md,p2=R.get_event_set({"flat_hour":14.0})
pp={**p2,"model":"rule","rule_feat":"har_over_atrd","top_frac":0.25,"pred_start":"2015-07-01","flat_hour":14.0}
sc=F.event_scores(E2,pp); tk=F.select_events(E2,sc,pp)
print("HAR gate taken",tk.sum(),"long share %.2f"%((E2.dir[tk]>0).mean()))
d,n,t=R.proxy_daily(E2,tk,md,2,start="2015-07-01")
t=np.array(t); lg=E2.dir[t]>0
print("trades",n,"long",lg.sum(),"short",(~lg).sum(),"meanR long %.4f short %.4f"%(E2.R[t][lg].mean(),E2.R[t][~lg].mean()))
# trade-level t-stat / by year
yr=E2.ts[t].astype('datetime64[ns]').astype('datetime64[Y]').astype(int)+1970
for y in range(2015,2022):
    m=yr==y
    if m.sum(): print(y,m.sum(),"meanR %.4f"%E2.R[t][m].mean())
r=E2.R[t]; print("t-stat of mean R per trade: %.2f"%(r.mean()/r.std(ddof=1)*np.sqrt(len(r))))
# drop best 1%/10 trades days
dd=np.sort(d)[::-1]
print("sharpe full %.2f, without best 10 days %.2f"%(R.sharpe(d), R.sharpe(np.sort(d)[:-10])))
