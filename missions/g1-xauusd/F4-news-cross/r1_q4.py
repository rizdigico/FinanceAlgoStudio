"""Round 1, questions 4 and 6: the three EventStrategy reference rules masked by pre-declared
cross-asset conditions (f4_cond). Each conditioned rule is compared with random removal of the
same number of trade days from the unfiltered rule (net Sharpe percentile)."""
import sys, json
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S
from rizalgo.strategies.events import EventStrategy

refs = S.refs()
out = []
for base in ("london_open_range_break", "round20_first_break_weekly_bias", "structure_break_1h_trend"):
    st, pr, fq = refs[base]
    ev_b, _ = F.trial_ev(st, pr, fq)
    conds = ([{"cond": "eur", "cls": c, "W": w} for c in ("flat", "notconf", "conf") for w in (1.0, 2.0, 4.0)]
             + [{"cond": "us", "cls": c, "W": w} for c in ("riskoff", "riskon") for w in (2.0, 4.0)]
             + [{"cond": "us", "cls": c, "W": 4.0} for c in ("against", "agree")]
             + [{"cond": "rho", "cls": c} for c in ("neg", "pos")]
             + [{"cond": "evol", "cls": c} for c in ("hi", "lo")])
    cfgs = [S.cond_overrides(base, **c) for c in conds]
    strat = EventStrategy("f4_cond")
    rows = F.run_scan("Q4", 1, strat, cfgs, fq, cost_mults=(0.0, 0.5, 1.0), note=f"cond {base}")
    for r in rows:
        p = strat.params(r["params"])
        ev_c, _ = F.trial_ev(strat, p, fq)
        obs, pct, mu, sd = F.split_test(ev_b, ev_c)
        sp = F.subperiod_timing(ev_c)
        cond = {k: r["params"][k] for k in ("cond", "cls", "W") if k in r["params"]}
        print(f"{base[:22]:22s} {str(cond):48s} tim={r['sharpe_timing_1x']:5.2f} 1x={r['sharpe_1x']:5.2f} g={r['sharpe_0x']:5.2f} "
              f"tr={r['trades']:4d} be={r['breakeven_cost_mult']} sub={sp} null {mu:4.2f}+-{sd:3.2f} pct={pct:.3f}", flush=True)
        out.append({"base": base, "cond": cond, "tim": r["sharpe_timing_1x"], "net": r["sharpe_1x"], "gross": r["sharpe_0x"],
                    "trades": r["trades"], "be": r["breakeven_cost_mult"], "sub": sp, "null_mean": round(mu, 3),
                    "null_sd": round(sd, 3), "pct": round(pct, 3)})
json.dump(out, open(F.RESULTS / "r1_q4.json", "w"), indent=1)
