"""Grid runner for the F1 family. Every configuration goes through lab.scan (so it is counted in
registry/trials.jsonl) on the DISCOVERY provider only, and one row is appended to
results/all_runs.jsonl. One process at a time.

    from runner import run_grid
    run_grid("H1", "break_pd_15m", "f1_level_event", base={...}, grid={...}, freq="15m")
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import setups  # noqa: E402,F401  (registers the f1_ setups)

from rizalgo import lab  # noqa: E402
from rizalgo.strategies.events import EventStrategy  # noqa: E402

MISSION = "g1-xauusd"
RESULTS = HERE / "results" / "all_runs.jsonl"
COST_MULTS = (0.0, 0.5, 1.0)
_prov = None


def provider():
    global _prov
    if _prov is None:
        _prov = lab.discovery_provider(MISSION)
        assert str(_prov.end) == "2021-12-31", _prov.end
    return _prov


def _sig(setup, freq, params):
    return json.dumps([setup, freq, params], sort_keys=True, default=str)


def load_rows() -> list[dict]:
    if not RESULTS.exists():
        return []
    return [json.loads(x) for x in RESULTS.read_text().splitlines() if x.strip()]


def n_configs() -> int:
    return len({_sig(r["setup"], r["freq"], r["params"]) for r in load_rows()})


def expand(grid: dict) -> list[dict]:
    keys = list(grid)
    return [dict(zip(keys, v, strict=True)) for v in itertools.product(*(grid[k] for k in keys))]


def run_configs(hyp, tag, setup, freq, configs, note="", quiet=False, keys=None):
    """configs: list of FULL override dicts (setup params + management params)."""
    done = {_sig(r["setup"], r["freq"], r["params"]) for r in load_rows()}
    strat = EventStrategy(setup)
    prov = provider()
    out = []
    RESULTS.parent.mkdir(exist_ok=True)
    for cfg in configs:
        if _sig(setup, freq, cfg) in done:
            continue
        t = time.time()
        row = lab.scan(MISSION, strat, [cfg], ["XAUUSD"], freq, cost_mults=COST_MULTS,
                       provider=prov)[0]
        rec = {"hyp": hyp, "tag": tag, "setup": setup, "freq": freq, "params": cfg,
               "note": note, "secs": round(time.time() - t, 2),
               **{k: v for k, v in row.items() if k != "params"}}
        be = rec.get("breakeven_cost_mult")
        if be == float("inf"):
            rec["breakeven_cost_mult"] = 999.0
        with open(RESULTS, "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")
        out.append(rec)
    if not quiet:
        show(out, f"{hyp}/{tag} ({len(out)} new)", keys=keys)
    return out


def run_grid(hyp, tag, setup, base, grid, freq, note="", quiet=False):
    configs = [{**base, **g} for g in expand(grid)]
    return run_configs(hyp, tag, setup, freq, configs, note, quiet, keys=list(grid))


def show(rows, title="", top=None, keys=None):
    rows = sorted(rows, key=lambda r: -r["sharpe_timing_1x"])
    if top:
        rows = rows[:top]
    print(f"\n== {title}: {len(rows)} rows (sorted by sharpe_timing_1x) ==")
    print(f"{'gross':>6} {'0.5x':>6} {'1x':>6} {'tim1x':>6} {'trd':>5} {'be':>5} {'dd':>5}  params")
    for r in rows:
        p = r["params"]
        if keys:
            p = {k: p[k] for k in keys if k in p}
        print(f"{r['sharpe_0x']:6.2f} {r['sharpe_0.5x']:6.2f} {r['sharpe_1x']:6.2f} "
              f"{r['sharpe_timing_1x']:6.2f} {r['trades']:5d} {r['breakeven_cost_mult']:5.2f} "
              f"{r['max_drawdown']:5.2f}  {json.dumps(p, default=str)}")
