"""Build the result tables for REPORT.md from results/scan_results.jsonl (+ a few no-ledger peeks for stop sizes)."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runner import load_results, peek  # noqa: E402

R = load_results()
N = len(R)
for r in R:
    r["be"] = float("inf") if r["breakeven_cost_mult"] == "inf" else float(r["breakeven_cost_mult"])


def P(r):
    return r["params"]


def fmt(r):
    return (f"| {r['hyp']} | {r['setup']} | {r['freq']} | `{json.dumps(P(r), sort_keys=True)}` | {r['sharpe_0x']:.2f} | "
            f"{r['sharpe_0.5x']:.2f} | {r['sharpe_1x']:.2f} | {r['sharpe_timing_1x']:.2f} | {r['trades']} | {r['be']:.2f} | {r['max_drawdown']:.3f} |")


HDR = ("| hyp | setup | freq | params | gross | 0.5x | 1x | timing 1x | trades | break-even x | max DD |\n"
       "|---|---|---|---|---|---|---|---|---|---|---|")
out = [f"# F2 results: all {N} configurations (discovery 2015-2021, in-sample)\n",
       "Sharpe columns are annualised daily-return Sharpe at 0x (gross), 0.5x and 1x of the modelled costs; `timing 1x` "
       "is net of holding gold at the strategy's own average exposure. Sorted by hypothesis then timing Sharpe.\n", HDR]
for h in ("H1", "H2", "H3", "H4", "H5", "H6", "H7", "R2", "R3"):
    for r in sorted([x for x in R if x["hyp"] == h], key=lambda x: -x["sharpe_timing_1x"]):
        out.append(fmt(r))
(HERE / "results" / "ALL_RESULTS.md").write_text("\n".join(out) + "\n")

top = sorted(R, key=lambda x: -x["sharpe_timing_1x"])[:10]
t = [HDR] + [fmt(r) for r in top]
(HERE / "results" / "TOP10.md").write_text("\n".join(t) + "\n")
print("TOP10 by timing\n" + "\n".join(t))
print("\nTOP5 by gross\n" + "\n".join(fmt(r) for r in sorted(R, key=lambda x: -x["sharpe_0x"])[:5]))

# noise level for the best of N configurations (annual Sharpe SD 0.38 for 7 years)
rng = np.random.default_rng(1)
sd = 1 / np.sqrt(7.0)
for n in (50, 100, 200, N):
    m = rng.normal(0, sd, size=(4000, n)).max(axis=1)
    print(f"best of {n:3d} independent noise configs: mean {m.mean():.2f}, 95th pct {np.percentile(m, 95):.2f}")

# gap timeframe table
print("\nGAP TIMEFRAME (execution 5m, size >= 0.3 ATR of the gap timeframe, 2R, intraday)")
rows = []
def norm(d):
    return {k: v for k, v in d.items() if not (k == "entry" and v == "edge") and k != "placebo_seed"}


def find(setup, over, freq="5m"):
    for r in R:
        if r["setup"] == setup and r["freq"] == freq and norm(P(r)) == norm(over) and not P(r).get("placebo_seed"):
            return r
for mode_over, label in (({}, "retest edge"), ({"entry": "mid"}, "retest mid"), ({"mode": "touch"}, "touch (market)"),
                         ({"mode": "confirm"}, "confirm close"), ({"mode": "fail"}, "failure")):
    for tf in ("5m", "15m", "1h", "4h", "1d"):
        over = {"gap_tf": tf, **mode_over, "target_r": 2.0}
        r = find("f2_fvg", over)
        if r is None:
            continue
        pk = peek("f2_fvg", "5m", {**over})
        pl = [x for x in R if x["setup"] == "f2_fvg" and P(x).get("placebo_seed") and
              norm(P(x)) == norm(over)]
        pg = [x["sharpe_0x"] for x in pl]
        rows.append((label, tf, r["sharpe_0x"], r["sharpe_1x"], r["trades"], pk.get("avg_stop_usd"), r["be"],
                     (np.mean(pg) if pg else None), (np.std(pg, ddof=1) if len(pg) > 1 else None), len(pg)))
        print(f"{label:15s} {tf:3s} gross {r['sharpe_0x']:7.2f} net {r['sharpe_1x']:7.2f} trades {r['trades']:6d} "
              f"stop$ {pk.get('avg_stop_usd')} BE {r['be']:.2f} | placebo gross mean {np.mean(pg) if pg else float('nan'):.2f} "
              f"sd {np.std(pg, ddof=1) if len(pg) > 1 else float('nan'):.2f} n={len(pg)}")
json.dump(rows, open(HERE / "results" / "gap_timeframe_table.json", "w"))

print("\nABLATION (f2_full): bias sweep disp kz -> gross / net / trades; retest then touch")
for mode in ("retest", "touch"):
    for b in (1, 0):
        for s in (1, 0):
            for d in (1, 0):
                for k in (1, 0):
                    over = {"bias": "4h" if b else None, "sweep_ref": "any" if s else None, "need_disp": bool(d),
                            "sig_session": "both" if k else None, **({"mode": "touch"} if mode == "touch" else {})}
                    r = find("f2_full", over)
                    print(f"{mode:6s} bias={b} sweep={s} disp={d} kz={k}  gross {r['sharpe_0x']:7.2f} net {r['sharpe_1x']:7.2f} trades {r['trades']:6d} BE {r['be']:.2f}")
