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
    provider = provider or StoreProvider()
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
