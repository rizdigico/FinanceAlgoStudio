"""Thin wrapper around lab.scan that appends every row to results/all_results.jsonl.

All evaluations go through lab.scan (logged in registry/trials.jsonl). The discovery provider is
lab.discovery_provider('g1-xauusd'); nothing here touches data after 2021-12-31."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rizalgo import lab
import strategies as S

MISSION = "g1-xauusd"
HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results", "all_results.jsonl")
PROV = lab.discovery_provider(MISSION)
assert str(PROV.end) <= "2021-12-31", PROV.end


def run(hyp, rnd, name, configs, freq, note=""):
    strat = S.STRATEGIES[name]
    t = time.time()
    rows = lab.scan(MISSION, strat, configs, ["XAUUSD"], freq, cost_mults=(0.0, 0.5, 1.0), provider=PROV)
    with open(RESULTS, "a") as f:
        for r in rows:
            rec = {"hyp": hyp, "round": rnd, "strategy": name, "freq": freq, "note": note,
                   "overrides": r["params"], "full_params": strat.params(r["params"])}
            rec.update({k: v for k, v in r.items() if k != "params"})
            f.write(json.dumps(rec) + "\n")
    print(f"[{hyp} r{rnd}] {name} {freq}: {len(rows)} configs in {time.time()-t:.0f}s", flush=True)
    return rows


def show(rows, n=None):
    rows = sorted(rows, key=lambda r: -r["sharpe_timing_1x"])
    for r in rows[:n]:
        print(f"{str(r['params']):95s} g={r['sharpe_0x']:6.2f} 0.5x={r['sharpe_0.5x']:6.2f} "
              f"1x={r['sharpe_1x']:6.2f} tim={r['sharpe_timing_1x']:6.2f} tr={r['trades']:5d} "
              f"be={r['breakeven_cost_mult']} dd={r['max_drawdown']}")
