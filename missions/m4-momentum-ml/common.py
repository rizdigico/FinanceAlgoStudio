"""Shared runner for mission m4. Everything goes through lab.scan / lab.trial (the ledger)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

import providers as P
from rizalgo import lab
from rizalgo.core.types import ExecConfig
from rizalgo.engine.metrics import summary

MISSION = "m4-momentum-ml"
HERE = Path(__file__).parent
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)

UNIVERSE = {"crypto8": P.CRYPTO8, "crypto": P.CRYPTO12, "fx": P.FX6, "all": P.CRYPTO12 + P.FX6}
COSTS = (0.0, 0.25, 1.0)


def years_of(daily) -> float:
    d = daily.day
    return float((d[-1] - d[0] + 1) / 365.25) if len(d) > 1 else 0.0


def sharpe_of(ret, day) -> float:
    return round(summary(ret, day)["sharpe"], 3) if len(ret) > 2 else 0.0


def sharpe_from(ev, since_day: int | None = None, until_day: int | None = None) -> float:
    d = ev.daily
    m = np.ones(len(d.day), bool)
    if since_day is not None:
        m &= d.day >= since_day
    if until_day is not None:
        m &= d.day < until_day
    return sharpe_of(d.ret[m], d.day[m])


def day_number(date: str) -> int:
    return int(np.datetime64(date, "D").astype(int))


def run_scan(
    tag: str,
    strat,
    configs: list[dict],
    uni: str,
    freq: str,
    provider,
    win_tag: str = "",
    detail: bool = True,
    slices: dict | None = None,
) -> list[dict]:
    """Scan ``configs`` at 0 / 0.25 / 1x costs, add per-symbol detail, save JSON, print a table.

    ``win_tag`` goes into the params (key ``_window``) so that runs of the same parameters on
    another data window are separate ledger trials (the trial id does not see the window).
    """
    symbols = UNIVERSE[uni]
    cfgs = [dict(c, **({"_window": win_tag} if win_tag else {})) for c in configs]
    t0 = time.time()
    rows = lab.scan(MISSION, strat, cfgs, symbols, freq, cost_mults=COSTS, provider=provider)
    for r in rows:
        r["strategy"] = strat.name
        r["universe"] = uni
        r["freq"] = freq
        if detail:
            per = {}
            for m in COSTS:
                ev, _ = lab.trial(MISSION, strat, r["params"], symbols, freq, provider=provider,
                                  exec_cfg=ExecConfig(cost_mult=m))
                yrs = years_of(ev.daily)
                for s, d in ev.per_symbol.items():
                    per.setdefault(s, {})[f"sharpe_{m:g}x"] = sharpe_of(d.ret, d.day)
                    if m == 1.0:
                        per[s]["trades_per_year"] = round(
                            float(d.n_trades.sum()) / max(yrs, 1e-9), 1
                        ) if d.n_trades is not None else None
                for name, (a, b) in (slices or {}).items():
                    r.setdefault("slices", {}).setdefault(name, {})[f"sharpe_{m:g}x"] = sharpe_from(
                        ev, day_number(a) if a else None, day_number(b) if b else None
                    )
                if m == 1.0:
                    r["years"] = round(yrs, 2)
                    r["trades_per_year_per_symbol"] = round(
                        ev.n_trades / max(yrs, 1e-9) / len(symbols), 1
                    )
            r["per_symbol"] = per
    out = RESULTS / f"{tag}.json"
    out.write_text(json.dumps(rows, indent=1, default=lambda o: str(o)))
    print(f"\n== {tag}  [{uni} {freq} {strat.name}]  {time.time() - t0:.0f}s  -> {out.name}")
    print(f"{'params':58s} {'g':>6s} {'0.25x':>6s} {'1x':>6s} {'tr/y/sym':>8s} {'BE':>6s} {'grossRet':>8s}")
    for r in rows:
        p = {k: v for k, v in r["params"].items() if k != "_window"}
        print(
            f"{json.dumps(p):58s} {r['sharpe_0x']:6.2f} {r['sharpe_0.25x']:6.2f} "
            f"{r['sharpe_1x']:6.2f} {r.get('trades_per_year_per_symbol', float('nan')):8.1f} "
            f"{r['breakeven_cost_mult']:6.2f} {r['gross_ann_return']:8.3f}",
            flush=True,
        )
    return rows


def show_per_symbol(rows: list[dict], top: int = 3, key: str = "sharpe_0.25x") -> None:
    for r in sorted(rows, key=lambda r: -r[key])[:top]:
        p = {k: v for k, v in r["params"].items() if k != "_window"}
        print(f"  per symbol, {json.dumps(p)}")
        for s, v in r.get("per_symbol", {}).items():
            print(f"    {s:9s} gross {v['sharpe_0x']:6.2f}  0.25x {v['sharpe_0.25x']:6.2f}  "
                  f"1x {v['sharpe_1x']:6.2f}  trades/y {v.get('trades_per_year')}")
