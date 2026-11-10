"""Shared runner for the F2 scans: ledger-counted, de-duplicated, with a results file.

    from runner import scan, peek, show
    rows = scan("H1", "f2_fvg", "5m", [{"gap_tf": "15m"}, ...])

Every configuration goes through ``lab.scan`` (cost multiples 0, 0.5, 1) with the discovery
provider, and one line per configuration is appended to ``results/scan_results.jsonl``. A
configuration that is already in the results file (same setup, frequency and merged parameters) is
skipped, so it is never counted twice. ``peek`` counts simulated entries WITHOUT a backtest
(no P&L, nothing logged) to size a grid before spending trials.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import setups  # noqa: E402,F401  (registers the f2_ setups)
from rizalgo import lab  # noqa: E402
from rizalgo.strategies.base import Context  # noqa: E402
from rizalgo.strategies.events import EventStrategy  # noqa: E402

MISSION = "g1-xauusd"
RESULTS = HERE / "results" / "scan_results.jsonl"
PROV = lab.discovery_provider(MISSION)
assert str(PROV.end) <= "2021-12-31", PROV.end


def _key(setup: str, freq: str, over: dict) -> str:
    p = EventStrategy(setup).params({**over, "setup": setup})
    return json.dumps([setup, freq, p], sort_keys=True, default=str)


def load_results() -> list[dict]:
    if not RESULTS.exists():
        return []
    return [json.loads(x) for x in RESULTS.read_text().splitlines() if x.strip()]


def n_configs() -> int:
    return len(load_results())


def scan(hyp: str, setup: str, freq: str, configs: list[dict], note: str = "") -> list[dict]:
    done = {r["key"] for r in load_results()}
    fresh, seen = [], set()
    for c in configs:
        k = _key(setup, freq, c)
        if k in done or k in seen:
            continue
        seen.add(k)
        fresh.append(c)
    out = []
    if not fresh:
        print(f"[{hyp}] nothing new ({len(configs)} configs already run)")
        return out
    RESULTS.parent.mkdir(exist_ok=True)
    for c in fresh:
        t0 = time.time()
        rows = lab.scan(MISSION, EventStrategy(setup), [c], ["XAUUSD"], freq,
                        cost_mults=(0.0, 0.5, 1.0), provider=PROV)  # fmt: skip
        r = rows[0]
        rec = {"hyp": hyp, "setup": setup, "freq": freq, "params": c, "note": note,
               "key": _key(setup, freq, c), "sec": round(time.time() - t0, 1)}  # fmt: skip
        rec.update({k: v for k, v in r.items() if k != "params"})
        for k, v in list(rec.items()):
            if isinstance(v, float) and not np.isfinite(v):
                rec[k] = "inf" if v > 0 else "-inf"
        with open(RESULTS, "a") as f:
            f.write(json.dumps(rec) + "\n")
        out.append(rec)
        print(_line(rec), flush=True)
    return out


def _line(r: dict) -> str:
    return (f"{r['hyp']:5s} {r['setup']:8s} {r['freq']:3s} g={r['sharpe_0x']:6.2f} h={r['sharpe_0.5x']:6.2f} "
            f"n={r['sharpe_1x']:6.2f} tim={r['sharpe_timing_1x']:6.2f} tr={r['trades']:6d} "
            f"be={r['breakeven_cost_mult']} dd={r['max_drawdown']:.3f} {r['sec']}s {json.dumps(r['params'])}")


def show(rows: list[dict] | None = None, key: str = "sharpe_timing_1x", top: int = 20) -> None:
    rows = load_results() if rows is None else rows
    rows = sorted(rows, key=lambda r: -float(r[key]))
    for r in rows[:top]:
        print(_line(r))


def peek(setup: str, freq: str, over: dict) -> dict:
    """Number of simulated entries / stop-outs / take-profits and average stop distance, with no
    backtest and no ledger entry (``EventStrategy.simulate`` is the strategy's own bookkeeping)."""
    md = PROV.dev("XAUUSD", freq)
    strat = EventStrategy(setup)
    p = strat.params({**over, "setup": setup})
    ctx = Context(instrument=md.inst, q2a=md.q2a, capital=100_000.0, aux=md.aux)
    sig, tr = strat.simulate(md.bars, p, ctx)
    ev = tr.ev
    ent = ev & 1 > 0
    out = {"entries": int(ent.sum()), "stops": int(((ev & 2) > 0).sum()),
           "takes": int(((ev & 4) > 0).sum()), "time_exits": int(((ev & 8) > 0).sum())}  # fmt: skip
    # average initial stop distance in dollars (entry price vs stop of the order that filled)
    idx = np.flatnonzero(ent)
    if len(idx):
        dist = []
        for i in idx:
            k = i - 1  # the order was issued at the close of the previous bar
            st = sig.stop[k] if k >= 0 else np.nan
            px = tr.px[i]
            if np.isfinite(st) and np.isfinite(px):
                dist.append(abs(px - st))
        out["avg_stop_usd"] = round(float(np.mean(dist)), 2) if dist else None
    return out


# ---------------------------------------------------------------------------------- round 3 detail
SUBPERIODS = {"2015-17": ("2015-01-01", "2017-12-31"), "2018-19": ("2018-01-01", "2019-12-31"),
              "2020-21": ("2020-01-01", "2021-12-31")}


def _sharpe(r, day):
    from rizalgo.engine.metrics import summary

    return float(summary(r, day)["sharpe"]) if len(r) > 20 else float("nan")


def detail(setup: str, freq: str, over: dict) -> dict:
    """Round-3 statistics for a configuration that is ALREADY in the results file (so the
    ``trial`` calls below re-run a logged configuration and add nothing to the ledger):
    timing Sharpe by sub-period (full-sample average exposure removed), per-trade R at 1x and 0x
    costs, win rate, best-days dependence, entry hours and average hold."""
    from rizalgo.core.types import ExecConfig

    key = _key(setup, freq, over)
    assert key in {r["key"] for r in load_results()}, "scan the configuration first"
    strat = EventStrategy(setup)
    p = strat.params({**over, "setup": setup})
    risk = float(p["risk_frac"])
    ev1, st1 = lab.trial(MISSION, strat, over, ["XAUUSD"], freq, provider=PROV, exec_cfg=ExecConfig(cost_mult=1.0))
    ev0, st0 = lab.trial(MISSION, strat, over, ["XAUUSD"], freq, provider=PROV, exec_cfg=ExecConfig(cost_mult=0.0))
    day = ev1.daily.day
    timing = ev1.ret - ev1.static_return()
    out = {"setup": setup, "freq": freq, "params": over, "trades": int(ev1.n_trades),
           "sharpe_net": round(st1["sharpe"], 3), "sharpe_gross": round(st0["sharpe"], 3),
           "sharpe_timing": round(_sharpe(timing, day), 3)}  # fmt: skip
    dates = day.astype("datetime64[D]")
    for name, (a, b) in SUBPERIODS.items():
        m = (dates >= np.datetime64(a)) & (dates <= np.datetime64(b))
        out[f"timing_{name}"] = round(_sharpe(timing[m], day[m]), 3)
        out[f"gross_{name}"] = round(_sharpe(ev0.ret[m], day[m]), 3) if len(ev0.ret) == len(day) else None
    tr1, tr0 = ev1.trade_ret / risk, ev0.trade_ret / risk
    out.update(avg_R_net=round(float(tr1.mean()), 4), avg_R_gross=round(float(tr0.mean()), 4),
               win_rate=round(float((tr1 > 0).mean()), 3), cost_R=round(float(tr0.mean() - tr1.mean()), 4))  # fmt: skip
    # dependence on a few days
    o = np.sort(timing)[::-1]
    tot = float(timing.sum())
    out["best5_share_of_total"] = round(float(o[:5].sum() / tot), 2) if tot > 0 else None
    out["timing_ex_best10"] = round(_sharpe(np.sort(timing)[:-10], day[:-10]), 3)
    # entry hours (New York) and average hold from the strategy's own simulation
    from rizalgo.features.sessions import NY, local_clock

    md = PROV.dev("XAUUSD", freq)
    ctx = Context(instrument=md.inst, q2a=md.q2a, capital=100_000.0, aux=md.aux)
    sig, tr = strat.simulate(md.bars, p, ctx)
    ent = np.flatnonzero((tr.ev & 1) > 0)
    if len(ent):
        hr, _, _ = local_clock(md.bars.ts[ent], NY)
        out["entry_hours_NY"] = np.bincount(np.floor(hr).astype(int), minlength=24).tolist()
        bar_min = {"5m": 5, "15m": 15, "30m": 30, "1h": 60, "4h": 240, "1d": 1440}[freq]
        out["avg_hold_min"] = round(float((tr.pos != 0).sum() / len(ent) * bar_min), 1)
    # limit-fill sanity: trades that exit by stop but made money (engine limitation in TOOLKIT section 8)
    return out
