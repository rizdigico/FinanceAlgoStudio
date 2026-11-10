"""`riz`: command-line entry point for the lab."""

from __future__ import annotations

import json
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="RizAlgoStudio research lab", no_args_is_help=True, add_completion=False)
data_app = typer.Typer(help="Market data: pull, check, list", no_args_is_help=True)
mission_app = typer.Typer(help="Missions (gate G0)", no_args_is_help=True)
app.add_typer(data_app, name="data")
app.add_typer(mission_app, name="mission")
con = Console()


def _symbols(s: str) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()]


def _params(s: str | None) -> dict | None:
    return json.loads(s) if s else None


def _kv_table(title: str, d: dict) -> None:
    t = Table(title=title, show_header=False)
    for k, v in d.items():
        t.add_row(str(k), f"{v:.4g}" if isinstance(v, float) else str(v))
    con.print(t)


# ----------------------------------------------------------------------------------- doctor
@app.command()
def doctor() -> None:
    """Check that the environment is ready for work."""
    import importlib

    ok = True

    def check(name: str, fn) -> None:
        nonlocal ok
        try:
            msg = fn()
            con.print(f"[green]ok[/green]   {name}: {msg}")
        except Exception as e:  # noqa: BLE001
            ok = False
            con.print(f"[red]FAIL[/red] {name}: {type(e).__name__}: {e}")

    def libs():
        mods = ["numpy", "polars", "numba", "scipy", "sklearn", "lightgbm", "xgboost", "torch",
                "statsmodels", "arch", "cvxpy", "skfolio", "gymnasium", "optuna"]  # fmt: skip
        for m in mods:
            importlib.import_module(m)
        import torch

        return f"{len(mods)} core libraries import; torch {torch.__version__}, {torch.get_num_threads()} threads"

    def configs():
        from rizalgo.core import config

        v = config.validation_config()
        return (f"{len(config.instruments())} instruments; RVS-{v['version']} "
                f"({'frozen' if v.get('frozen') else 'not frozen'}); lockbox from {v['lockbox']['start']}")  # fmt: skip

    def engine():
        import numpy as np

        from rizalgo.core.types import BarData, CostModel, Instrument, Signals
        from rizalgo.engine.backtest import run_backtest

        ts = (np.arange(6) * 60 * 10**9).astype(np.int64)
        o = np.array([100, 101, 102, 103, 104, 105.0])
        bars = BarData.from_mid("T", "1m", ts, o, o + 1, o - 1, o + 0.5, spread=0.2)
        r = run_backtest(bars, Signals(np.array([10, np.nan, np.nan, 0, np.nan, np.nan])),
                         Instrument("T", "fx", "x", "T", tick_size=0.01), CostModel())  # fmt: skip
        assert abs(r.trades.pnl[0] - 28.0) < 1e-9
        return "reference trade reproduces to the cent"

    def data():
        from rizalgo.data.store import available

        df = available()
        if df.height == 0:
            raise RuntimeError("no market data on disk; run `riz data pull`")
        return f"{df.height} instruments on disk, {int(df['rows'].sum()):,} one-minute bars"

    def lockbox():
        from rizalgo.data.lockbox import lockbox_start_ns
        from rizalgo.data.store import available, load_bars

        sym = available()["symbol"][0]
        b = load_bars(sym, "1h")
        assert len(b) == 0 or b.ts[-1] < lockbox_start_ns(), "lockbox data served without unlock"
        return f"sealed (checked on {sym})"

    def propfirms():
        from rizalgo.propsim.spec import list_programs

        return f"{len(list_programs())} programmes loaded"

    check("libraries", libs)
    check("configs", configs)
    check("engine", engine)
    check("data", data)
    check("lockbox", lockbox)
    check("prop firms", propfirms)
    if not ok:
        raise typer.Exit(1)


# ----------------------------------------------------------------------------------- data
@data_app.command("pull")
def data_pull(
    symbols: Annotated[str, typer.Option(help="comma-separated; default all")] = "",
    start: str = "2015-01-01",
    end: Annotated[str | None, typer.Option()] = None,
) -> None:
    """Download market data (resumable)."""
    from rizalgo.data.pull import pull

    pull(_symbols(symbols) or None, start, end)


@data_app.command("status")
def data_status() -> None:
    """What is on disk."""
    from rizalgo.data.store import available

    df = available()
    t = Table("symbol", "first", "last", "1m bars")
    for row in df.iter_rows(named=True):
        t.add_row(
            row["symbol"], str(row["first_ts"])[:10], str(row["last_ts"])[:10], f"{row['rows']:,}"
        )
    con.print(t)


@data_app.command("qa")
def data_qa() -> None:
    """Run data quality checks and write docs/data/QA_REPORT.md."""
    from rizalgo.data.qa import report_all

    con.print(report_all())


@data_app.command("sync")
def data_sync(direction: Annotated[str, typer.Argument(help="push | pull")]) -> None:
    """Copy the data cache to or from durable storage (needs HF_DATASET_REPO and a token)."""
    from rizalgo.data import sync

    sync.run(direction)


# ----------------------------------------------------------------------------------- missions
@mission_app.command("new")
def mission_new(
    mission: str,
    title: Annotated[str, typer.Option()],
    hypothesis: str = "",
    mechanism: str = "",
    universe: str = "",
) -> None:
    """Register a mission card. Nothing can be run under a mission without one."""
    from rizalgo import lab

    con.print(f"created {lab.new_mission(mission, title, hypothesis, mechanism, universe)}")


@mission_app.command("list")
def mission_list() -> None:
    from rizalgo.core.config import missions_dir
    from rizalgo.validation.ledger import Ledger

    led = Ledger()
    t = Table("mission", "trials", "verdicts")
    for d in sorted(p for p in missions_dir().iterdir() if (p / "CARD.md").exists()):
        v = len(list((d / "verdicts").glob("*.md"))) if (d / "verdicts").exists() else 0
        t.add_row(d.name, str(led.count(d.name)), str(v))
    con.print(t)


# ----------------------------------------------------------------------------------- research
@app.command()
def strategies() -> None:
    """List the baseline strategy library."""
    from rizalgo.strategies import library

    t = Table("name", "defaults", "search space", "what it does")
    for name, cls in sorted(library.REGISTRY.items()):
        t.add_row(
            name,
            json.dumps(cls.defaults),
            json.dumps(cls.grid),
            (cls.__doc__ or "").strip().split("\n")[0],
        )
    con.print(t)


@app.command()
def backtest(
    mission: str,
    strategy: str,
    symbols: Annotated[str, typer.Option(help="comma-separated")],
    freq: str = "1h",
    params: Annotated[str | None, typer.Option(help="JSON overrides")] = None,
) -> None:
    """Backtest one configuration on development data. The run is recorded as a trial."""
    from rizalgo import lab

    _, s = lab.trial(mission, strategy, _params(params), _symbols(symbols), freq)
    _kv_table(f"{strategy} on {symbols} ({freq})", s)


@app.command()
def validate(
    mission: str,
    strategy: str,
    symbols: Annotated[str, typer.Option(help="comma-separated")],
    freq: str = "1h",
    params: Annotated[str | None, typer.Option(help="JSON overrides")] = None,
    no_grid: Annotated[bool, typer.Option(help="parameters were fixed in advance")] = False,
    open_lockbox: Annotated[bool, typer.Option(help="spend the single lockbox look")] = False,
    name: str = "",
) -> None:
    """Run the RVS-1 gauntlet on a frozen configuration and write the verdict."""
    from rizalgo import lab
    from rizalgo.validation.gauntlet import render

    r = lab.validate(mission, strategy, _params(params), _symbols(symbols), freq,
                     grid=not no_grid, open_lockbox=open_lockbox, name=name)  # fmt: skip
    con.print(render(r))


@app.command()
def ledger(mission: Annotated[str | None, typer.Argument()] = None) -> None:
    """Trial counts per mission, or the trials of one mission."""
    from collections import Counter

    from rizalgo.validation.ledger import Ledger

    led = Ledger()
    if mission is None:
        t = Table("mission", "trials")
        for m, n in sorted(Counter(r["mission"] for r in led.trials()).items()):
            t.add_row(m, str(n))
    else:
        t = Table("trial", "kind", "strategy", "symbols", "days", "trades", "ann. Sharpe (252)")
        for r in led.trials(mission):
            t.add_row(r["trial_id"][:8], r["kind"], r["strategy"], ",".join(r["symbols"]),
                      str(r["n_days"]), str(r["n_trades"]), f"{r['sr_period'] * 252**0.5:.2f}")  # fmt: skip
    con.print(t)


# ----------------------------------------------------------------------------------- propsim
@app.command()
def programs() -> None:
    """List the prop-firm programmes PropSim knows, with verification status."""
    from rizalgo.propsim.spec import is_stale, list_programs, load_program

    t = Table("id", "firm", "market", "size", "verified", "stale")
    for pid in list_programs():
        s = load_program(pid)
        t.add_row(
            s.id,
            s.firm,
            s.market,
            f"{s.account_size:,.0f}",
            str(s.source.verified),
            str(is_stale(s)),
        )
    con.print(t)


@app.command()
def propsim(
    program: str,
    mission: Annotated[str, typer.Option(help="mission whose verdict supplies the returns")],
    name: Annotated[str, typer.Option(help="verdict name inside the mission")],
    profile: Annotated[str, typer.Option(help="fast | consistent | safe")] = "consistent",
    paths: int = 4000,
) -> None:
    """Simulate a validated candidate through a prop-firm programme and size it."""
    from rizalgo.propsim import bridge

    con.print(bridge.run_for_verdict(program, mission, name, profile, n_paths=paths))


@app.command()
def calibrate(
    quick: Annotated[bool, typer.Option(help="small run for a smoke test")] = False,
    jobs: int = 4,
) -> None:
    """Mission M0: measure the standard's false-positive rate and power."""
    from rizalgo.validation import m0

    con.print(m0.run(quick=quick, n_jobs=jobs))


if __name__ == "__main__":
    app()
