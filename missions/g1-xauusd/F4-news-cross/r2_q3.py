"""Round 2, question 3: does conditioning the post-release reaction trade change the null? Base: after the
first 15 minutes, follow (dir=+1) or fade (dir=-1) the move, hold 4 hours (to 16:30 at the latest), 5m bars.
Pre-declared conditions: size of the initial move (|z| >= 1.5 or >= 3 in units of the trailing 20-day 5m
return sd * sqrt(3)), agreement (+) or disagreement (-) of the initial move with the prior 24h trend, and
dollar confirmation (+) or not (-) by EURUSD over the same 15 minutes (z >= 0.5 in the same direction)."""
import sys, json
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

rel = S.STRATEGIES["f4_release"]
M = (0.0, 0.5, 1.0, 3.0)
out = []
for ev in ("t1", "t12"):
    for d in (1, -1):
        base = {"mode": "react", "ev": ev, "w": 15, "hold_h": 4.0, "dir": d}
        ev_b, _ = F.trial_ev(rel, rel.params(base), "5m")
        conds = [{"min_z": 1.5}, {"min_z": 3.0}, {"trend_h": 24.0, "trend_agree": 1}, {"trend_h": 24.0, "trend_agree": -1},
                 {"eur_agree": 1}, {"eur_agree": -1}]
        cfgs = [{**base, **c} for c in conds]
        rows = F.run_scan("Q3", 2, rel, cfgs, "5m", cost_mults=M, note=f"react conditioning {ev} dir {d}")
        for r in rows:
            ev_c, _ = F.trial_ev(rel, rel.params(r["params"]), "5m")
            obs, pct, mu, sd = F.split_test(ev_b, ev_c)
            cnd = {k: v for k, v in r["params"].items() if k in ("min_z", "trend_h", "trend_agree", "eur_agree")}
            print(f"{ev:3s} dir{d:+d} base 1x={F.sharpe(ev_b.ret, ev_b.daily.day):5.2f} cond {str(cnd):40s} tim={r['sharpe_timing_1x']:5.2f} g={r['sharpe_0x']:5.2f} tr={r['trades']:4d} 3x={r['sharpe_3x']:5.2f} null {mu:5.2f}+-{sd:4.2f} pct={pct:.3f}", flush=True)
            out.append({"ev": ev, "dir": d, **cnd, "tim": r["sharpe_timing_1x"], "net": r["sharpe_1x"], "gross": r["sharpe_0x"], "trades": r["trades"], "s3x": r["sharpe_3x"], "pct": round(pct, 3), "null_mean": round(mu, 3), "null_sd": round(sd, 3)})
json.dump(out, open(F.RESULTS / "r2_q3.json", "w"), indent=1)
