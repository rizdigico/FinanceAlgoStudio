"""Round 3: robustness of the top handful of F4 rows (all discovery, in-sample): timing Sharpe at 1x and
3x costs, by sub-period, without the best 1% / 10 days, long vs short legs and entry hours (from the
base rule's own simulated trades, restricted to the days the variant keeps where it is a day filter),
break-even cost multiple, random-split percentile for filters."""
import sys, json
import numpy as np
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S
import shadow as SH
from rizalgo.core.types import ExecConfig
from rizalgo.features.sessions import local_clock, trading_day
from rizalgo.strategies.events import EventStrategy

refs = S.refs()
ov = S.STRATEGIES["f4_overlay"]
prov = F.provider()


def cands():
    out = []
    def add(name, strat, params, freq, base, kind, day_rule=None):
        out.append((name, strat, params, freq, base, kind, day_rule))
    add("A round20 + t1 blackout (re-entry)", ov, ov.params({"base": "round20_first_break_weekly_bias", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": True}), "15m", "round20_first_break_weekly_bias", "blackout")
    add("B lowvol + t12 blackout (no re-entry)", ov, ov.params({"base": "prevday_first_break_low_vol", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t12", "reentry": False}), "1h", "prevday_first_break_low_vol", "blackout")
    add("C lowvol, days without tier-1 release", ov, ov.params({"base": "prevday_first_break_low_vol", "days": "not_t1"}), "1h", "prevday_first_break_low_vol", "days", "not_t1")
    add("D bos + t1 blackout (no re-entry)", ov, ov.params({"base": "structure_break_1h_trend", "blk_before": 2.0, "blk_after": 2.0, "blk_tier": "t1", "reentry": False}), "15m", "structure_break_1h_trend", "blackout")
    add("E round20, days without tier-1 release", ov, ov.params({"base": "round20_first_break_weekly_bias", "days": "not_t1"}), "15m", "round20_first_break_weekly_bias", "days", "not_t1")
    s, p = S.cond_strategy("london_open_range_break", cond="eur", cls="flat", W=1.0)
    add("F orb + EURUSD flat over 1h", s, p, "5m", "london_open_range_break", "cond")
    s, p = S.cond_strategy("london_open_range_break", cond="rho", cls="pos")
    add("G orb + gold/US500 correlation >= 0", s, p, "5m", "london_open_range_break", "cond")
    s, p = S.cond_strategy("structure_break_1h_trend", cond="eur", cls="notconf", W=1.0)
    add("H bos + EURUSD not confirming (1h)", s, p, "15m", "structure_break_1h_trend", "cond")
    return out


res = []
for name, strat, params, freq, base, kind, day_rule in cands():
    ev1, st1 = F.trial_ev(strat, params, freq, 1.0)
    ev0, st0 = F.trial_ev(strat, params, freq, 0.0)
    ev3, st3 = F.trial_ev(strat, params, freq, 3.0)
    ev05, st05 = F.trial_ev(strat, params, freq, 0.5)
    tim = F.timing_series(ev1)
    day = ev1.daily.day
    pm = F.period_masks(day)
    sub = {k: round(F.sharpe(tim[m], day[m]), 2) for k, m in pm.items()}
    k1 = max(1, int(round(0.01 * len(tim))))
    ex1 = np.delete(tim, np.argsort(-tim)[:k1])
    ex10 = np.delete(tim, np.argsort(-tim)[:10])
    d_ex1 = np.delete(day, np.argsort(-tim)[:k1])
    d_ex10 = np.delete(day, np.argsort(-tim)[:10])
    # legs and hours from the base rule's simulated trades
    bst, bpr, bfq = refs[base]
    md = prov.dev("XAUUSD", bfq)
    tr = SH.shadow_trades(bst, bpr, md)
    e = tr["e"].astype(int)
    keep = np.ones(len(e), bool)
    if day_rule:
        from f4_strats import DAY_RULES
        keep = np.isin(F.day_type_of_td(trading_day(md.bars.ts[e])), DAY_RULES[day_rule])
    gross_raw, net = SH.trade_pnl(tr, md, 100_000.0, 1.0)
    legs = {}
    for nm, sd in (("long", 1.0), ("short", -1.0)):
        m = keep & (tr["side"] == sd) & np.isfinite(net)
        legs[nm] = {"n": int(m.sum()), "net_sum_pct": round(float(net[m].sum() * 100), 2)}
    hrs = local_clock(md.bars.ts[e[keep]], F.NY)[0]
    hh = np.bincount(np.floor(hrs).astype(int), minlength=24)
    top_hours = {int(h): int(hh[h]) for h in np.argsort(-hh)[:5]}
    rec = {"name": name, "freq": freq, "trades": int(ev1.n_trades),
           "gross": round(st0["sharpe"], 2), "net_0.5x": round(st05["sharpe"], 2), "net_1x": round(st1["sharpe"], 2), "net_3x": round(st3["sharpe"], 2),
           "timing_1x": round(F.sharpe(tim, day), 2), "sub": sub, "timing_ex_best1pct": round(F.sharpe(ex1, d_ex1), 2),
           "timing_ex_best10": round(F.sharpe(ex10, d_ex10), 2), "legs": legs, "top_entry_hours_NY": top_hours}
    if kind in ("days", "cond"):
        bev, _ = F.trial_ev(bst, bpr, bfq, 1.0)
        obs, pct, mu, sd = F.split_test(bev, ev1)
        rec["split"] = {"observed_net": round(obs, 2), "null_mean": round(mu, 2), "null_sd": round(sd, 2), "pct": round(pct, 3)}
    res.append(rec)
    print(json.dumps(rec), flush=True)
json.dump(res, open(F.RESULTS / "r3_robust.json", "w"), indent=1)
