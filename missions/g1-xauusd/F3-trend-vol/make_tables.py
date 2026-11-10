import json
rows = [json.loads(l) for l in open("results/all_results.jsonl")]
seen = {}
for r in rows:
    seen[(r["strategy"], r["freq"], json.dumps(r["full_params"], sort_keys=True))] = r
u = list(seen.values())
order = {"H1": 1, "H2": 2, "H3": 3, "H4": 4, "H5": 5, "H6": 6, "H7": 7, "H8": 8, "H9": 9, "O1": 10, "O2": 11, "O3": 12, "O4": 13}
u.sort(key=lambda r: (order[r["hyp"]], -r["sharpe_timing_1x"]))
out = ["# F3 full results table (discovery 2015-2021, XAUUSD, in-sample)", "",
       f"{len(u)} distinct configurations scanned through `lab.scan` (cost multiples 0, 0.5, 1). Sorted by hypothesis, then by `sharpe_timing_1x`.",
       "Columns: gross Sharpe (0x), net at 0.5x and 1x costs, timing Sharpe at 1x (net of holding gold at the strategy's own average exposure), trades (engine count), "
       "break-even cost multiple, max drawdown at the 10% volatility target. Only parameters that differ from the strategy defaults are shown; the bar size is in the second column. "
       "`r` is the round (1 breadth, 2 neighbourhood/depth, 3 legs and bar-size checks).", "",
       "| hyp | r | strategy | bar | overrides | gross | 0.5x | 1x | timing 1x | trades | b/e | maxDD |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in u:
    o = json.dumps(r["overrides"], sort_keys=False).replace("|", "/")
    out.append(f"| {r['hyp']} | {r['round']} | {r['strategy']} | {r['freq']} | `{o}` | {r['sharpe_0x']:.2f} | {r['sharpe_0.5x']:.2f} | {r['sharpe_1x']:.2f} | {r['sharpe_timing_1x']:.2f} | {r['trades']} | {r['breakeven_cost_mult']} | {r['max_drawdown']:.3f} |")
open("results/ALL_RESULTS.md", "w").write("\n".join(out) + "\n")
print(len(u), "rows written")
