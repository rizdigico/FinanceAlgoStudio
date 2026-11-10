"""Round 3 robustness for the leading cells (discovery data only).

For each candidate: re-run through lab.trial (same configuration => same ledger key, not a new
trial), then timing Sharpe at 1x in 2015-17 / 2018-19 / 2020-21, Sharpe after dropping the best 1%
of days, long-only and short-only legs (f1_leg_wrap: two NEW ledger configurations per
candidate), Sharpe at 1.5x and 2x costs (lab.scan, same configuration), trades by New York
entry hour, average hold, worst drawdown. Output: results/robust.json and results/ROBUST.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import runner  # noqa: E402

from rizalgo import lab  # noqa: E402
from rizalgo.engine.metrics import summary  # noqa: E402
from rizalgo.features.sessions import NY, local_clock  # noqa: E402
from rizalgo.strategies.base import Context  # noqa: E402
from rizalgo.strategies.events import SETUPS, EventStrategy  # noqa: E402

PERIODS = {"2015-17": ("2015-01-01", "2017-12-31"), "2018-19": ("2018-01-01", "2019-12-31"),
           "2020-21": ("2020-01-01", "2021-12-31")}


def _dates(day):
    return np.datetime64("1970-01-01") + day.astype("timedelta64[D]")


def sharpe(r, day):
    return float(summary(r, day)["sharpe"]) if len(r) > 5 else float("nan")


def analyse(label, setup, freq, params, legs=True):
    prov = runner.provider()
    strat = EventStrategy(setup)
    ev, st = lab.trial(runner.MISSION, strat, params, ["XAUUSD"], freq, provider=prov)
    day = ev.daily.day
    timing = ev.ret - ev.static_return()
    dts = _dates(day)
    out = {"label": label, "setup": setup, "freq": freq, "params": params,
           "trades": int(ev.n_trades), "sharpe_net_1x": round(float(st["sharpe"]), 3),
           "sharpe_timing_1x": round(sharpe(timing, day), 3),
           "max_drawdown": round(float(st["max_drawdown"]), 4)}
    out["sub_periods_timing_1x"] = {}
    for k, (a, b) in PERIODS.items():
        m = (dts >= np.datetime64(a)) & (dts <= np.datetime64(b))
        out["sub_periods_timing_1x"][k] = round(sharpe(timing[m], day[m]), 3)
    k = max(1, int(round(0.01 * len(timing))))
    keep = np.ones(len(timing), bool)
    keep[np.argsort(timing)[-k:]] = False
    out["timing_sharpe_drop_best_1pct_days"] = round(sharpe(timing[keep], day[keep]), 3)
    out["best_1pct_days_share_of_total_timing_pnl"] = round(
        float(np.sort(timing)[-k:].sum() / timing.sum()), 3) if timing.sum() != 0 else None
    # costs: scan the same configuration at 1.5x and 2x (same ledger key)
    row = lab.scan(runner.MISSION, strat, [params], ["XAUUSD"], freq, cost_mults=(0.0, 1.0, 1.5, 2.0),
                   provider=prov)[0]
    out["sharpe_by_cost_mult"] = {m: row[f"sharpe_{m}x"] for m in ("0", "1", "1.5", "2")}
    out["breakeven_cost_mult"] = row["breakeven_cost_mult"]
    # trades by hour, average hold (strategy's own simulation of the engine fills)
    md = prov.dev("XAUUSD", freq)
    p = strat.params(params)
    ctx = Context(md.inst, md.q2a, capital=100_000.0, aux=md.aux)
    _, tr = strat.simulate(md.bars, p, ctx)
    ent = np.flatnonzero(tr.ev & 1)
    ext = np.flatnonzero(tr.ev & (2 | 4 | 8))
    hrs = local_clock(md.bars.ts[ent], NY)[0]
    out["entries_by_ny_hour"] = {int(h): int(c) for h, c in zip(*np.unique(np.floor(hrs), return_counts=True))}
    holds = []
    j = 0
    for e in ent:
        while j < len(ext) and ext[j] < e:
            j += 1
        if j < len(ext):
            holds.append(ext[j] - e + 1)
    bar_h = {"5m": 5 / 60, "15m": 0.25, "1h": 1.0}[freq]
    out["avg_hold_hours"] = round(float(np.mean(holds)) * bar_h, 2) if holds else None
    out["exit_reasons"] = {"stop": int(((tr.ev & 2) > 0).sum()), "target": int(((tr.ev & 4) > 0).sum()),
                           "time": int(((tr.ev & 8) > 0).sum())}
    if legs:
        out["legs"] = {}
        for leg in ("long", "short"):
            lp = {**params, "base": setup, "leg": leg}
            lev, lst = lab.trial(runner.MISSION, EventStrategy("f1_leg_wrap"), lp, ["XAUUSD"], freq,
                                 provider=prov)
            lt = lev.ret - lev.static_return()
            out["legs"][leg] = {"trades": int(lev.n_trades),
                                "sharpe_net_1x": round(float(lst["sharpe"]), 3),
                                "sharpe_timing_1x": round(sharpe(lt, lev.daily.day), 3)}
    return out


CANDS = [
    ("C1a ldn_orb rng>=0.25", "f1_orb", "5m",
     {"tz": "Europe/London", "start_hour": 8.0, "minutes": 30, "trade_end_hour": 12.0,
      "mode": "break", "stop_mode": "range", "max_hold_bars": 0, "flat_hour": 16.5,
      "rng_pd_min": 0.25}),
    ("C1b ldn_orb rng>=0.30", "f1_orb", "5m",
     {"tz": "Europe/London", "start_hour": 8.0, "minutes": 30, "trade_end_hour": 12.0,
      "mode": "break", "stop_mode": "range", "max_hold_bars": 0, "flat_hour": 16.5,
      "rng_pd_min": 0.3}),
    ("C2a round50 first break stop3", "f1_round_event", "15m",
     {"event": "break", "dir": "with", "max_prior": 0, "max_trades_per_day": 2, "levels": ["rn"],
      "step": 50.0, "max_hold_bars": 0, "flat_hour": 16.5, "stop_atr": 3.0}),
    ("C2b round50 first break stop2", "f1_round_event", "15m",
     {"event": "break", "dir": "with", "max_prior": 0, "max_trades_per_day": 2, "levels": ["rn"],
      "step": 50.0, "max_hold_bars": 0, "flat_hour": 16.5, "stop_atr": 2.0}),
    ("C2c round100 first break stop2", "f1_round_event", "15m",
     {"event": "break", "dir": "with", "max_prior": 0, "max_trades_per_day": 2, "levels": ["rn"],
      "step": 100.0, "max_hold_bars": 0, "flat_hour": 16.5, "stop_atr": 2.0}),
    ("C2d round20 first break stop2", "f1_round_event2", "15m",
     {"event": "break", "dir": "with", "max_prior": 0, "max_trades_per_day": 2, "levels": ["rn"],
      "step": 20.0, "step_offset": 0.0, "max_hold_bars": 0, "flat_hour": 16.5, "stop_atr": 2.0}),
    ("C2e round20 first break stop2 bias_pw+", "f1_round_event2", "15m",
     {"event": "break", "dir": "with", "max_prior": 0, "max_trades_per_day": 2, "levels": ["rn"],
      "step": 20.0, "step_offset": 0.0, "max_hold_bars": 0, "flat_hour": 16.5, "stop_atr": 2.0,
      "bias_pw": 1}),
    ("C3 pd+pw break 1h hold72 stop3", "f1_level_event", "1h",
     {"event": "break", "dir": "with", "max_trades_per_day": 1, "levels": ["pd", "pw"],
      "stop_atr": 3.0, "max_hold_bars": 72}),
]

if __name__ == "__main__":
    only = sys.argv[1:]
    res = []
    for label, setup, freq, params in CANDS:
        if only and not any(o in label for o in only):
            continue
        # f1_leg_wrap has no attribute for step_offset-style v2 bases: v2 bases carry their own defaults
        res.append(analyse(label, setup, freq, params))
        r = res[-1]
        print(f"\n{label}: trades={r['trades']} timing1x={r['sharpe_timing_1x']} "
              f"subs={r['sub_periods_timing_1x']} drop1%={r['timing_sharpe_drop_best_1pct_days']} "
              f"cost={r['sharpe_by_cost_mult']} be={r['breakeven_cost_mult']}")
        print(f"   legs={r['legs']} hold_h={r['avg_hold_hours']} exits={r['exit_reasons']} "
              f"dd={r['max_drawdown']}")
        print(f"   hours={r['entries_by_ny_hour']}")
    out = HERE / "results" / "robust.json"
    prev = json.loads(out.read_text()) if out.exists() else []
    labels = {r["label"] for r in res}
    out.write_text(json.dumps([p for p in prev if p["label"] not in labels] + res, indent=1))
