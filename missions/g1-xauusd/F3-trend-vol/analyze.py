import json, collections, numpy as np, sys
rows = [json.loads(l) for l in open("results/all_results.jsonl")]
seen = {}
for r in rows:
    key = (r["strategy"], r["freq"], json.dumps(r["full_params"], sort_keys=True))
    seen[key] = r   # last wins
u = list(seen.values())
print("rows", len(rows), "unique configs", len(u))
by = collections.Counter(r["hyp"] for r in u); print(dict(sorted(by.items())))
t = np.array([r["sharpe_timing_1x"] for r in u]); g = np.array([r["sharpe_0x"] for r in u]); n = np.array([r["sharpe_1x"] for r in u])
print("timing 1x: mean %.2f sd %.2f max %.2f min %.2f | gross: mean %.2f sd %.2f max %.2f | net 1x: mean %.2f max %.2f" % (t.mean(), t.std(), t.max(), t.min(), g.mean(), g.std(), g.max(), n.mean(), n.max()))
print("share with timing>0: %.2f ; >0.3: %d ; >0.5: %d ; >1.0: %d" % ((t > 0).mean(), (t > .3).sum(), (t > .5).sum(), (t > 1).sum()))
u.sort(key=lambda r: -r["sharpe_timing_1x"])
print("TOP 12 by sharpe_timing_1x")
for r in u[:12]:
    print(f"{r['hyp']:3s} {r['strategy']:11s} {r['freq']:3s} {json.dumps(r['overrides'])[:100]:100s} g={r['sharpe_0x']:5.2f} 1x={r['sharpe_1x']:5.2f} tim={r['sharpe_timing_1x']:5.2f} tr={r['trades']:5d} be={r['breakeven_cost_mult']}")
for h in sorted(by):
    sub = [r for r in u if r["hyp"] == h]
    b = max(sub, key=lambda r: r["sharpe_timing_1x"])
    print(f"{h}: n={len(sub)} best timing {b['sharpe_timing_1x']:.2f} (gross {b['sharpe_0x']:.2f}); median timing {np.median([r['sharpe_timing_1x'] for r in sub]):.2f}; median gross {np.median([r['sharpe_0x'] for r in sub]):.2f}")
