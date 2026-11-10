"""ML diagnostics on DISCOVERY data: importance, agreement with momentum, same-window comparison.

No new backtests: returns of already-logged trials are read back from the ledger, and the model
internals come from the fitted panel models (the same objects the backtests used).
"""
import json
import sys

import numpy as np

import common as C
import providers as P
import strategies as S
from rizalgo.core.config import registry_dir
from rizalgo.engine.metrics import summary
from rizalgo.strategies.base import Context
from rizalgo.validation.ledger import Ledger, trial_id

uni = sys.argv[1]
led = Ledger()
symbols = C.UNIVERSE[uni]
prov = P.MissionProvider("disc", panel=True, xs=False)
dh = prov.data_hash(symbols)


def returns(strategy, params, freq="1d"):
    st = {"ts_mom": S.TSMomentum, "panel_ml": S.PanelML, "ml_filter_trend": S.MLFilterTrend,
          "buy_hold": S.BuyHold}[strategy]()
    p = st.params(params)
    tid = trial_id(st.name, p, symbols, freq, dh)
    got = led._load_returns(C.MISSION, tid)
    assert got is not None, (strategy, params)
    return got


def sh(day, ret):
    return round(summary(ret, day)["sharpe"], 2)


if uni == "crypto":
    rule_p, ml_p, flt_p = {"weeks": 2}, {"horizon": 2, "threshold": 0.02}, {"weeks": 2, "horizon": 5, "threshold": 0.02}
else:
    rule_p, ml_p, flt_p = {"weeks": 12}, {"horizon": 5, "model": "logit", "threshold": 0.05}, {"weeks": 12, "horizon": 5, "threshold": 0.0}
out = {}
d_rule, r_rule = returns("ts_mom", rule_p)
d_ml, r_ml = returns("panel_ml", ml_p)
d_f, r_f = returns("ml_filter_trend", flt_p)
d_bh, r_bh = returns("buy_hold", {})
first = d_ml[np.flatnonzero(r_ml != 0)[0]]
print(f"[{uni}] first day the ML has a non-zero return: {np.datetime64(int(first), 'D')}")
for name, (d, r) in {"rule": (d_rule, r_rule), "ml": (d_ml, r_ml), "ml_filter": (d_f, r_f),
                     "buy_hold": (d_bh, r_bh)}.items():
    m = d >= first
    out[name] = {"sharpe_full": sh(d, r), "sharpe_since_ml_start": sh(d[m], r[m])}
    print(f"  {name:10s} Sharpe full {out[name]['sharpe_full']:5.2f}   same window as ML {out[name]['sharpe_since_ml_start']:5.2f}")
days = np.intersect1d(d_rule[d_rule >= first], d_ml)
def aligned(d, r): return r[np.searchsorted(d, days)]
print("  daily-return correlation ML vs rule:", round(float(np.corrcoef(aligned(d_ml, r_ml), aligned(d_rule, r_rule))[0, 1]), 2),
      " ML vs buy-hold:", round(float(np.corrcoef(aligned(d_ml, r_ml), aligned(d_bh, r_bh))[0, 1]), 2),
      " rule vs buy-hold:", round(float(np.corrcoef(aligned(d_rule, r_rule), aligned(d_bh, r_bh))[0, 1]), 2))

# ---- feature importance and agreement with momentum (rebuilds the same fitted models from cache)
st = S.PanelML()
p = st.params(ml_p)
grp = "crypto" if uni == "crypto" else "other"
panel = prov.panel(grp, "1d")
H = int(p["horizon"])
imps, names = [], None
agree, nz, tot = 0, 0, 0
scores, moms = [], []
for sym in symbols:
    md = prov.dev(sym, "1d")
    ctx = Context(md.inst, md.q2a, aux=md.aux)
    X = st.features(md.bars, ctx)
    names = st.feature_names
    side = st.ml_side(md.bars, p, ctx)
    L = 2 * (7 if uni == "crypto" else 5)
    rule = np.sign(np.nan_to_num(S.trailing_log_return(md.bars.mid_c, L), nan=0.0))
    has = side != 0
    nz += has.sum(); tot += len(side)
    agree += int(((side == rule) & has).sum())
    j = names.index("mom_14d")
    ok = np.isfinite(X[:, j]) & has
    scores.append(side[ok]); moms.append(X[ok, j])
print(f"  ML is in the market {nz / tot:.0%} of bars; when it is, its side equals the 2-week momentum sign {agree / max(nz, 1):.0%} of the time")
sc, mo = np.concatenate(scores), np.concatenate(moms)
print("  correlation of ML side with 14-day scaled momentum:", round(float(np.corrcoef(sc, mo)[0, 1]), 2))
pkey = tuple(p[k] for k in ("horizon", "retrain_days", "min_train", "max_train", "seed", "model", "label", "train_stride"))
fitted = panel.cache[("fitted", "1d", pkey)]
imp = []
for period, model, nrow in fitted:
    if model is None:
        continue
    g = model.booster_.feature_importance(importance_type="gain") if hasattr(model, "booster_") else None
    if g is not None and g.sum() > 0:
        imp.append(g / g.sum())
if not imp:  # logistic regression: mean absolute standardised coefficient
    for period, model, nrow in fitted:
        if model is not None and hasattr(model, "named_steps"):
            c = np.abs(model[-1].coef_[0])
            imp.append(c / c.sum())
imp = np.mean(imp, axis=0) if imp else None
if imp is not None:
    order = np.argsort(-imp)[:10]
    print("  importance (LightGBM gain share, or logistic |coef| share; mean over refits), top 10:")
    for i in order:
        print(f"    {names[i]:28s} {imp[i]:.3f}")
    out["importance"] = {names[i]: round(float(imp[i]), 4) for i in np.argsort(-imp)}
out["agree_with_mom2w"] = round(agree / max(nz, 1), 3)
out["in_market"] = round(nz / tot, 3)
json.dump(out, open(C.RESULTS / f"analysis_ml_{uni}.json", "w"), indent=1)
