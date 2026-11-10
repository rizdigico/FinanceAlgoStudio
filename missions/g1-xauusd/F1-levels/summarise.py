"""Build results/ALL_RUNS.csv, results/ALL_RUNS.md and results/SUMMARY.md from all_runs.jsonl."""
import csv
import json
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import runner  # noqa: E402

rows = runner.load_rows()
rows.sort(key=lambda r: -r["sharpe_timing_1x"])
cols = ["hyp", "tag", "setup", "freq", "sharpe_0x", "sharpe_0.5x", "sharpe_1x", "sharpe_timing_1x",
        "trades", "breakeven_cost_mult", "max_drawdown", "params"]
with open(HERE / "results" / "ALL_RUNS.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for r in rows:
        w.writerow([json.dumps(r[c], default=str) if c == "params" else r[c] for c in cols])
with open(HERE / "results" / "ALL_RUNS.md", "w") as f:
    f.write("# F1 all configurations (discovery 2015-2021, in-sample), sorted by sharpe_timing_1x\n\n")
    f.write("Costs: configs/costs.yaml XAUUSD (about $0.38 round trip). `sharpe_0x` is gross. "
            "`be` = break-even cost multiple (999 = never).\n\n")
    f.write("| # | hyp | tag | setup | bars | gross | 0.5x | 1x | timing 1x | trades | be | maxDD | params |\n")
    f.write("|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")
    for i, r in enumerate(rows, 1):
        f.write(f"| {i} | {r['hyp']} | {r['tag']} | {r['setup']} | {r['freq']} | {r['sharpe_0x']:.2f} | "
                f"{r['sharpe_0.5x']:.2f} | {r['sharpe_1x']:.2f} | {r['sharpe_timing_1x']:.2f} | "
                f"{r['trades']} | {r['breakeven_cost_mult']:.2f} | {r['max_drawdown']:.2f} | "
                f"`{json.dumps(r['params'], default=str)}` |\n")

out = []
out.append(f"configurations in all_runs.jsonl: {len(rows)}\n")
by = {}
for r in rows:
    by.setdefault(r["hyp"], []).append(r)
out.append("| hyp | n | max timing 1x | median timing 1x | max gross | n gross>=0.75 | n timing>0 | n timing>0 & trades>=150 |")
out.append("|---|---|---|---|---|---|---|---|")
for h in sorted(by):
    v = by[h]
    out.append(f"| {h} | {len(v)} | {max(r['sharpe_timing_1x'] for r in v):.2f} | "
               f"{st.median(r['sharpe_timing_1x'] for r in v):.2f} | {max(r['sharpe_0x'] for r in v):.2f} | "
               f"{sum(r['sharpe_0x']>=0.75 for r in v)} | {sum(r['sharpe_timing_1x']>0 for r in v)} | "
               f"{sum(r['sharpe_timing_1x']>0 and r['trades']>=150 for r in v)} |")
tot = rows
out.append(f"| ALL | {len(tot)} | {max(r['sharpe_timing_1x'] for r in tot):.2f} | "
           f"{st.median(r['sharpe_timing_1x'] for r in tot):.2f} | {max(r['sharpe_0x'] for r in tot):.2f} | "
           f"{sum(r['sharpe_0x']>=0.75 for r in tot)} | {sum(r['sharpe_timing_1x']>0 for r in tot)} | "
           f"{sum(r['sharpe_timing_1x']>0 and r['trades']>=150 for r in tot)} |")
# matched with / against pairs on identical events and exits
def key(r):
    p = dict(r["params"]); p.pop("dir", None)
    return json.dumps([r["setup"], r["freq"], p], sort_keys=True)
pairs = {}
for r in rows:
    if r["params"].get("dir") in ("with", "against") and r["setup"] in ("f1_level_event", "f1_round_event"):
        pairs.setdefault(key(r), {})[r["params"]["dir"]] = r
m = [(v["with"], v["against"]) for v in pairs.values() if len(v) == 2]
out.append(f"\nmatched WITH vs AGAINST pairs (same events, same exits): {len(m)}")
out.append(f"  mean gross Sharpe with={st.mean(a['sharpe_0x'] for a,b in m):.2f} against={st.mean(b['sharpe_0x'] for a,b in m):.2f}; "
           f"mean net timing with={st.mean(a['sharpe_timing_1x'] for a,b in m):.2f} against={st.mean(b['sharpe_timing_1x'] for a,b in m):.2f}; "
           f"with better gross in {sum(a['sharpe_0x']>b['sharpe_0x'] for a,b in m)}/{len(m)} pairs")
for ev in ("break", "sweep"):
    mm = [(a, b) for a, b in m if a["params"].get("event") == ev]
    if mm:
        out.append(f"  event={ev}: pairs={len(mm)} mean gross with={st.mean(a['sharpe_0x'] for a,b in mm):.2f} against={st.mean(b['sharpe_0x'] for a,b in mm):.2f}")
# hold-time effect
for lab_, f in (("time exit <= 2h", lambda r: r["params"].get("max_hold_bars", 0) and r["freq"] == "15m" and r["params"]["max_hold_bars"] <= 8),
                ("held to 16:30 NY", lambda r: r["params"].get("flat_hour") == 16.5 and not r["params"].get("max_hold_bars"))):
    v = [r for r in rows if f(r) and r["params"].get("dir", "with") == "with" and r["hyp"] in ("H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8")]
    if v:
        out.append(f"  {lab_}, WITH-direction configs: n={len(v)} mean gross={st.mean(r['sharpe_0x'] for r in v):.2f} mean timing 1x={st.mean(r['sharpe_timing_1x'] for r in v):.2f}")
(HERE / "results" / "SUMMARY.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
