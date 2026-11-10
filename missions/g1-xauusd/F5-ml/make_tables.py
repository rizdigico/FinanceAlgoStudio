"""Tables from results/all_runs.jsonl: every configuration with gross / net / timing Sharpe, the
walk-forward (2017-2021) timing Sharpe and its three sub-periods, trades, break-even cost multiple
and average exposure, plus a per-tag summary.  Writes results/ALL_RUNS.md and results/SUMMARY.md."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import runlib as R  # noqa: E402


def main():
    rows = R.load_rows()
    seen, uniq = set(), []
    for r in rows:
        k = R._sig(r["overrides"], r["freq"], r["setup"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    lines = ["| # | tag | setup | bars | overrides | gross | 1x net | 1x timing | WF timing 2017-21 | 17-18 | 2019 | 20-21 | trades | b/e | avg expo |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(uniq, 1):
        lines.append(
            f"| {i} | {r['tag']} | {r['setup']} | {r['freq']} | `{json.dumps(r['overrides'], sort_keys=True, default=str)}` "
            f"| {r['sharpe_0x']} | {r['sharpe_1x']} | {r['sharpe_timing_1x']} | {r['wf_timing']} | {r['p1718']} "
            f"| {r['p19']} | {r['p2021']} | {r['trades']} | {r['breakeven_cost_mult']} | {r.get('avg_expo', '')} |")
    (HERE / "results" / "ALL_RUNS.md").write_text("\n".join(lines) + "\n")
    tags = {}
    for r in uniq:
        tags.setdefault(r["tag"], []).append(r)
    s = ["| tag | configs | WF timing: mean | best | worst | share > 0 | best has 3 positive sub-periods |", "|---|---|---|---|---|---|---|"]
    for t, rs in tags.items():
        w = np.array([r["wf_timing"] for r in rs])
        best = rs[int(np.argmax(w))]
        s.append(f"| {t} | {len(rs)} | {w.mean():.2f} | {w.max():.2f} | {w.min():.2f} | {(w > 0).mean():.2f} "
                 f"| {all(best[k] > 0 for k in ('p1718', 'p19', 'p2021'))} |")
    allw = np.array([r["wf_timing"] for r in uniq])
    s.append(f"| ALL | {len(uniq)} | {allw.mean():.2f} | {allw.max():.2f} | {allw.min():.2f} | {(allw > 0).mean():.2f} | |")
    (HERE / "results" / "SUMMARY.md").write_text("\n".join(s) + "\n")
    print("\n".join(s))


if __name__ == "__main__":
    main()
