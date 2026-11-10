"""Build tables/RESULTS_ALL.md from results/scan_log.jsonl and results/confirm_log.jsonl (every scanned configuration)."""
import json
from pathlib import Path
H = Path(__file__).parent
scan = [json.loads(l) for l in open(H / "results/scan_log.jsonl")]
conf = [json.loads(l) for l in open(H / "results/confirm_log.jsonl")]
key = lambda r: (r["strategy"], json.dumps(r["params"], sort_keys=True), tuple(r["symbols"]), r["freq"])
cmap = {key(r): r for r in conf}
LAB = {"a_": "(a) overnight/cash", "e_weekday": "(e) weekday [L]", "e_tom_gold": "(e) TOM gold [L]", "e_tom": "(e) turn of month",
       "c_momentum": "(c) 1st->last 30m", "f_": "(f) gap fade", "c_orb": "(c) ORB", "b_goldfix": "(b) gold fix", "b_goldasia": "(b) gold Asia",
       "d_fxdrift": "(d) FX B-R drift", "d_quiet": "(d) quiet mean-rev", "L_pre": "(L) pre-EU drift", "L_post": "(L) post-4pm-fix long"}
def lab(tag):
    for k, v in LAB.items():
        if tag.startswith(k):
            return v
    return tag
seen = set()
lines = ["| idea | strategy | params | symbols | bars | disc gross | disc 0.25x | disc 1x | break-even x | trades/yr | confirm gross / 0.25x / 1x | verdict |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in scan:
    k = key(r)
    if k in seen:
        continue
    seen.add(k)
    c = cmap.get(k)
    cs = f"{c['sharpe_0x']} / {c['sharpe_0.25x']} / {c['sharpe_1x']}" if c else "not run"
    ver = "PARK (G3 fail)" if (r["strategy"] == "turn_of_month" and r["params"] == {"pre": 0, "post": 2} and len(r["symbols"]) == 4) else ("scan only" if not c else "failed confirmation" if c["sharpe_1x"] <= 0.05 else "see text")
    p = {a: b for a, b in r["params"].items() if a != "ann_vol"}
    lines.append(f"| {lab(r['tag'])} | {r['strategy']} | {p} | {','.join(r['symbols'])} | {r['freq']} | {r['sharpe_0x']} | {r['sharpe_0.25x']} | {r['sharpe_1x']} | {r['breakeven_cost_mult']} | {r['tpy']} | {cs} | {ver} |")
(H / "tables/RESULTS_ALL.md").write_text("\n".join(lines) + f"\n\n{len(seen)} distinct configurations scanned on discovery; {len(cmap)} confirmed.\n")
print("\n".join(lines)); print(len(seen), len(cmap))
