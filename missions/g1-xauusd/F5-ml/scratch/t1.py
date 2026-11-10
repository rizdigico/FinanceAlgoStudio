import sys, time, numpy as np
sys.path.insert(0,'/home/user/RizAlgoStudio/missions/g1-xauusd/F5-ml')
import runlib as R, f5lib as F
E, md, p = R.get_event_set()
print("events",len(E.idx))
print("R mean",np.nanmean(E.R),"rem_range/atrd mean",np.nanmean(E.rem_range),"cont mean",np.nanmean(E.cont_ret), "nan cont", np.isnan(E.cont_ret).sum())
print(np.unique(E.reason,return_counts=True))
E2,_,_=R.get_event_set({"target_r":2.0})
print("tp reasons",np.unique(E2.reason,return_counts=True), np.nanmean(E2.R))
for over in ({"model":"range_lgbm"},{"model":"range_ridge"},{"model":"lgbm_reg","gate_feat":"har_over_atrd","gate_frac":0.5}):
    pp={**p,**over,"top_frac":1/3}
    sc=F.event_scores(E,pp); tk=F.select_events(E,sc,pp)
    d,n,t=R.proxy_daily(E,tk,md,2)
    print(over,"selected",tk.sum(),"proxy sharpe %.2f trades %d"%(R.sharpe(d),n))
