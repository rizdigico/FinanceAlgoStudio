"""Round 1, question 1/7: the reference rules restricted by trading-day type (tier-1 release days,
tier-1/2 release days, only quiet days), each against a random removal of the same number of trade
days."""
import sys, json
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

ov = S.STRATEGIES["f4_overlay"]
refs = S.refs()
res = []
for base in refs:
    freq = refs[base][2]
    st, pr, fq = refs[base]
    ev_b, _ = F.trial_ev(st, pr, fq)
    cfgs = [{"base": base, "days": d} for d in ("not_t1", "not_t12", "only_none")]
    rows = F.run_scan("Q7", 1, ov, cfgs, freq, cost_mults=(0.0, 0.5, 1.0), note=f"day filter {base}")
    for r in rows:
        p = ov.params(r["params"])
        ev_c, _ = F.trial_ev(ov, p, freq)
        obs, pct, mu, sd = F.split_test(ev_b, ev_c)
        r["split_pct"] = round(pct, 3)
        r["null_mean"] = round(mu, 2)
        r["null_sd"] = round(sd, 2)
        print(f"{base:34s} {r['params']['days']:10s} 1x={r['sharpe_1x']:5.2f} tim={r['sharpe_timing_1x']:5.2f} g={r['sharpe_0x']:5.2f} tr={r['trades']:4d} "
              f"base1x={F.sharpe(ev_b.ret, ev_b.daily.day):5.2f} random-split null {mu:5.2f}+-{sd:4.2f} pct={pct:.3f}", flush=True)
        res.append({"base": base, **{k: v for k, v in r.items() if k != 'params'}, "days": r["params"]["days"]})
json.dump(res, open(F.RESULTS / "r1_q7_days.json", "w"), indent=1)
