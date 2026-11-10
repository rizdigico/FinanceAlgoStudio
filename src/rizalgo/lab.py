"""The lab's front door. Research code calls these, so every run is counted in the ledger.

from rizalgo import lab
lab.new_mission("m1-trend", "Time-series trend on FX majors", hypothesis="...")
ev, stats = lab.trial("m1-trend", "trend_ema", {"fast": 20, "slow": 100}, ["EURUSD"], "1h")
report = lab.validate("m1-trend", "trend_ema", {...}, ["EURUSD", "GBPUSD"], "1h", grid=True)
"""

from __future__ import annotations

import time
from pathlib import Path

from rizalgo.core.config import missions_dir
from rizalgo.core.types import ExecConfig
from rizalgo.engine.metrics import summary
from rizalgo.strategies import library
from rizalgo.strategies.base import Strategy
from rizalgo.validation.evaluate import Evaluation, Provider, StoreProvider, evaluate
from rizalgo.validation.gauntlet import Candidate, Report, run_gauntlet, save_report
from rizalgo.validation.ledger import Ledger

CARD_TEMPLATE = """# Mission {id}: {title}

Created {date}. Status: open.

## Hypothesis
{hypothesis}

## Mechanism
Why should this edge exist, and who is on the other side of the trade?

{mechanism}

## Scope (fixed before the first run)
- Instruments: {universe}
- Bar size(s):
- Parameters that may be searched, and their ranges:
- Primary metric: net Sharpe after costs
- Planned number of configurations:

## Log
Dated notes: what was tried, what was learned, what was abandoned and why.

## Outcome
Verdicts are written to `verdicts/` by the gauntlet. Summarise here when the mission closes,
including what did NOT work.
"""


class MissionError(RuntimeError):
    pass


def mission_path(mission: str) -> Path:
    return missions_dir() / mission


def new_mission(
    mission: str, title: str, hypothesis: str = "", mechanism: str = "", universe: str = ""
) -> Path:
    """Gate G0: register the idea before any run."""
    d = mission_path(mission)
    card = d / "CARD.md"
    if card.exists():
        raise MissionError(f"mission {mission!r} already exists at {card}")
    d.mkdir(parents=True, exist_ok=True)
    card.write_text(
        CARD_TEMPLATE.format(
            id=mission,
            title=title,
            date=time.strftime("%Y-%m-%d"),
            hypothesis=hypothesis or "_state the idea in one or two sentences_",
            mechanism=mechanism or "_fill in_",
            universe=universe or "_fill in_",
        )  # fmt: skip
    )
    return card


def _require_card(mission: str) -> None:
    if not (mission_path(mission) / "CARD.md").exists():
        raise MissionError(
            f"mission {mission!r} has no card. Register it first: "
            f'`riz mission new {mission} --title "..."` (gate G0).'
        )


def _strategy(s: str | Strategy) -> Strategy:
    return library.get(s) if isinstance(s, str) else s


def trial(
    mission: str,
    strategy: str | Strategy,
    params: dict | None,
    symbols: list[str],
    freq: str,
    *,
    provider: Provider | None = None,
    ledger: Ledger | None = None,
    exec_cfg: ExecConfig | None = None,
) -> tuple[Evaluation, dict]:
    """Backtest one configuration on development data and record it as a trial."""
    _require_card(mission)
    strat = _strategy(strategy)
    p = strat.params(params)
    provider = _check_discovery_only(mission, provider) or StoreProvider()
    ledger = ledger or Ledger()
    ev = evaluate(strat, p, symbols, freq, provider, exec_cfg)
    ledger.log(
        mission=mission, strategy=strat.name, params=p, symbols=symbols, freq=freq,
        data_hash=provider.data_hash(symbols), daily=ev.daily, n_trades=ev.n_trades,
    )  # fmt: skip
    return ev, summary(ev.ret, ev.daily.day, ev.trade_ret)


def validate(
    mission: str,
    strategy: str | Strategy,
    params: dict | None,
    symbols: list[str],
    freq: str,
    *,
    grid: bool | dict = True,
    open_lockbox: bool = False,
    provider: Provider | None = None,
    ledger: Ledger | None = None,
    name: str = "",
    save: bool = True,
) -> Report:
    """Run RVS-1 on a frozen configuration and write the verdict.

    ``grid=True`` uses the strategy's declared search space; pass a dict for a custom one, or
    False if the parameters were fixed in advance and never tuned. ``open_lockbox=True`` spends
    the configuration's single look at the sealed holdout.
    """
    _require_card(mission)
    strat = _strategy(strategy)
    p = strat.params(params)
    g = strat.grid if grid is True else (grid or None)
    cand = Candidate(mission, strat, p, symbols, freq, grid=g, name=name)
    report = run_gauntlet(cand, provider or StoreProvider(), ledger or Ledger(),
                          open_lockbox=open_lockbox)  # fmt: skip
    if save:
        save_report(report)
    return report


def scan(
    mission: str,
    strategy: str | Strategy,
    configs: list[dict] | None,
    symbols: list[str],
    freq: str,
    *,
    cost_mults: tuple[float, ...] = (0.0, 0.25, 1.0),
    provider: Provider | None = None,
    ledger: Ledger | None = None,
) -> list[dict]:
    """Discovery scan: where could an edge live, before costs decide whether it is tradable?

    Runs each configuration at several multiples of the modelled costs (0 = gross) and reports
    the Sharpe at each, plus the cost multiple at which profit disappears. Every configuration
    is logged as a trial. This is a MAP, not a verdict: nothing found here is an edge until it
    passes `validate` at full costs. ``configs=None`` uses the strategy's declared grid.
    """
    import itertools

    _require_card(mission)
    strat = _strategy(strategy)
    provider = _check_discovery_only(mission, provider) or StoreProvider()
    ledger = ledger or Ledger()
    if configs is None:
        if strat.grid:
            keys = sorted(strat.grid)
            configs = [
                dict(zip(keys, v, strict=True))
                for v in itertools.product(*(strat.grid[k] for k in keys))
            ]
        else:
            configs = [{}]
    mults = sorted(set(cost_mults) | {1.0})
    dh = provider.data_hash(symbols)
    rows = []
    for over in configs:
        p = strat.params(over)
        row: dict = {"params": over}
        means = {}
        for m in mults:
            ev = evaluate(strat, p, symbols, freq, provider, ExecConfig(cost_mult=m))
            st = summary(ev.ret, ev.daily.day, ev.trade_ret)
            row[f"sharpe_{m:g}x"] = round(st["sharpe"], 3)
            means[m] = float(ev.ret.mean()) if len(ev.ret) else 0.0
            if m == 1.0:
                timing = ev.ret - float(ev.static_return().mean()) if len(ev.ret) else ev.ret
                row["sharpe_timing_1x"] = round(summary(timing, ev.daily.day)["sharpe"], 3)
                ledger.log(mission=mission, strategy=strat.name, params=p, symbols=symbols,
                           freq=freq, data_hash=dh, daily=ev.daily, n_trades=ev.n_trades)  # fmt: skip
                row.update(
                    trades=st["trades"], days=st["days"], max_drawdown=round(st["max_drawdown"], 4)
                )
        lo, hi = mults[0], mults[-1]
        slope = (means[lo] - means[hi]) / (hi - lo) if hi > lo else 0.0
        if means[lo] <= 0:
            row["breakeven_cost_mult"] = 0.0
        elif slope <= 0:
            row["breakeven_cost_mult"] = float("inf")
        else:
            row["breakeven_cost_mult"] = round(lo + means[lo] / slope, 2)
        row["gross_ann_return"] = round(
            means[lo] * 365 if "USDT" in symbols[0] else means[lo] * 252, 4
        )
        rows.append(row)
    rows.sort(key=lambda r: -r[f"sharpe_{mults[0]:g}x"])
    return rows


def scan_table(rows: list[dict]) -> str:
    """Markdown table for the output of ``scan``."""
    if not rows:
        return "(no rows)"
    cols = [c for c in rows[0] if c != "params"]
    out = ["| params | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for r in rows:
        out.append(f"| `{r['params']}` | " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


# --------------------------------------------------------------------------------------------
# Holdout missions: explore on a discovery period, confirm on a window the search never saw
# --------------------------------------------------------------------------------------------
def mission_config(mission: str) -> dict | None:
    """``missions/<id>/mission.yaml`` if the mission declares a discovery/confirmation split."""
    import yaml

    p = mission_path(mission) / "mission.yaml"
    if not p.exists():
        return None
    return yaml.safe_load(p.read_text()) or {}


def discovery_provider(mission: str) -> StoreProvider:
    """Data up to the mission's discovery cut-off. All exploration must use this."""
    cfg = mission_config(mission)
    if not cfg:
        raise MissionError(f"mission {mission!r} has no mission.yaml")
    return StoreProvider(start=cfg.get("start"), end=str(cfg["discovery_end"]))


def _check_discovery_only(mission: str, provider: Provider | None) -> Provider | None:
    cfg = mission_config(mission)
    if not cfg:
        return provider
    if provider is None:
        return discovery_provider(mission)
    end = getattr(provider, "end", None)
    if end is None or str(end) > str(cfg["discovery_end"]):
        raise MissionError(
            f"mission {mission!r} explores on data up to {cfg['discovery_end']} only. Use "
            "lab.discovery_provider(mission), or a wrapper that exposes the same `.end`."
        )
    return provider


def confirm(
    mission: str,
    strategy: str | Strategy,
    params: dict | None,
    symbols: list[str],
    freq: str,
    *,
    name: str,
    provider: Provider | None = None,
    open_lockbox: bool = False,
    save: bool = True,
    window: str = "confirmation",
) -> Report:
    """Spend one confirmation look on a configuration chosen from discovery data.

    ``window="prehistory"`` judges the same frozen configuration on the mission's declared
    pre-history instead (data from before the discovery period that the search never loaded):
    an independent replication, charged as its own look against the same budget. The lockbox
    cannot be opened from a pre-history look.

    The look is recorded before anything runs and cannot be taken back. Asking again for the
    same configuration does not spend another look (use that to add ``open_lockbox=True``
    once the candidate is ELIGIBLE and has been red-teamed).
    """
    import json
    import time as _time

    import numpy as np

    from rizalgo.core.config import registry_dir
    from rizalgo.validation.gauntlet import Holdout, run_holdout_gauntlet
    from rizalgo.validation.ledger import config_hash

    _require_card(mission)
    cfg = mission_config(mission)
    if not cfg:
        raise MissionError(f"mission {mission!r} has no mission.yaml (not a holdout mission)")
    strat = _strategy(strategy)
    p = strat.params(params)
    if window not in ("confirmation", "prehistory"):
        raise MissionError("window must be 'confirmation' or 'prehistory'")
    pre = cfg.get("prehistory") if window == "prehistory" else None
    if window == "prehistory":
        if not pre:
            raise MissionError(f"mission {mission!r} declares no prehistory window")
        if open_lockbox:
            raise MissionError("the lockbox is opened from the confirmation window only")
    chash = config_hash(strat.name, p, symbols, freq)
    look_key = chash if pre is None else f"{chash}:prehistory"
    log = registry_dir() / "confirmations.jsonl"
    rows = (
        [json.loads(x) for x in log.read_text().splitlines() if x.strip()] if log.exists() else []
    )
    mine = [r for r in rows if r["mission"] == mission]
    budget = int(cfg["max_confirmations"])
    if look_key not in {r["config_hash"] for r in mine}:
        if len(mine) >= budget:
            raise MissionError(f"mission {mission!r} has used all {budget} confirmation looks")
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a") as f:
            f.write(json.dumps({"ts": _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()),
                                "mission": mission, "name": name, "config_hash": look_key,
                                "window": window,
                                "strategy": strat.name, "symbols": symbols, "freq": freq}) + "\n")  # fmt: skip
    judge_from = str(pre["judge_from"]) if pre else str(cfg["confirm_start"])
    hold = Holdout(
        start_ns=int(np.datetime64(judge_from, "ns").astype(np.int64)),
        looks=budget, net_of_exposure=bool(cfg.get("net_of_exposure", True)),
    )  # fmt: skip
    cand = Candidate(mission, strat, p, symbols, freq, name=name)
    if pre:
        prov = provider or StoreProvider(start=str(pre["start"]), end=str(pre["end"]))
        if str(getattr(prov, "end", "9999")) > str(pre["end"]):
            raise MissionError("a pre-history look must use data ending at the pre-history end")
    else:
        prov = provider or StoreProvider(start=cfg.get("start"))
    report = run_holdout_gauntlet(cand, prov, Ledger(), hold, open_lockbox=open_lockbox)
    if save:
        save_report(report)
    return report
