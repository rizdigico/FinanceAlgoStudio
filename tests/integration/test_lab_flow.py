"""End to end on a temporary lab: store -> lockbox -> mission -> trial -> gauntlet -> verdict."""

import shutil
from pathlib import Path

import numpy as np
import polars as pl
import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def lab_env(tmp_path, monkeypatch):
    from rizalgo.core import config

    root = tmp_path / "lab"
    shutil.copytree(REPO / "configs", root / "configs")
    (root / "pyproject.toml").write_text("")
    monkeypatch.setenv("RIZ_ROOT", str(root))
    monkeypatch.delenv("RIZ_DATA", raising=False)
    caches = (config.repo_root, config.instruments, config._costs_raw, config.validation_config)
    for c in caches:
        c.cache_clear()
    yield root
    for c in caches:
        c.cache_clear()


def write_synthetic(
    symbol: str, start: str, end: str, seed: int, step_min: int = 5, px0: float = 1.1
):
    from rizalgo.data.store import write_bars

    t = np.arange(np.datetime64(start, "m"), np.datetime64(end, "m"), np.timedelta64(step_min, "m"))
    n = len(t)
    rng = np.random.default_rng(seed)
    c = px0 * np.exp(np.cumsum(rng.normal(0, 3e-4, n)))
    o = np.roll(c, 1)
    o[0] = c[0]
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 1e-4, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 1e-4, n)))
    half = 0.00004
    df = pl.DataFrame(
        {
            "ts": t.astype("datetime64[ns]"),
            "bid_open": o - half,
            "bid_high": h - half,
            "bid_low": l - half,
            "bid_close": c - half,
            "ask_open": o + half,
            "ask_high": h + half,
            "ask_low": l + half,
            "ask_close": c + half,
            "volume": np.ones(n),
        }
    ).with_columns(pl.col("ts").dt.replace_time_zone("UTC"))
    write_bars(symbol, df)


def test_full_flow(lab_env):
    from rizalgo import lab
    from rizalgo.data.lockbox import LockboxError, lockbox_start_ns, unlock_log
    from rizalgo.data.store import available, load_bars
    from rizalgo.validation.ledger import Ledger

    write_synthetic("EURUSD", "2022-01-01", "2025-06-30", seed=1)
    assert available().height == 1

    # the loader never serves the lockbox period without a logged unlock
    dev = load_bars("EURUSD", "1h", end="2030-01-01")
    assert dev.ts[-1] < lockbox_start_ns()
    with pytest.raises(LockboxError):
        load_bars("EURUSD", "1h", unlock="not-a-token")

    # G0: nothing runs without a mission card
    with pytest.raises(lab.MissionError):
        lab.trial("m-test", "trend_ema", None, ["EURUSD"], "1h")
    lab.new_mission("m-test", "integration test")
    ev, summary = lab.trial("m-test", "trend_ema", None, ["EURUSD"], "1h")
    assert summary["trades"] > 10 and len(ev.ret) > 300
    lab.trial("m-test", "trend_ema", None, ["EURUSD"], "1h")  # identical config: not a new trial
    lab.trial("m-test", "trend_ema", {"fast": 10}, ["EURUSD"], "1h")
    assert Ledger().count("m-test") == 2

    # gauntlet on a random walk: a trend strategy must not be accepted
    rep = lab.validate("m-test", "trend_ema", None, ["EURUSD"], "1h", grid=True, open_lockbox=True)
    assert rep.verdict.label in ("REJECT", "PARK")
    assert (lab_env / "missions" / "m-test" / "verdicts" / f"{rep.name}.md").exists()
    assert (lab_env / "registry" / "verdicts.jsonl").exists()
    # it never got far enough to earn a lockbox look, so none was spent
    assert unlock_log() == []


def test_lockbox_opens_once_and_is_logged(lab_env):
    from rizalgo.data.lockbox import lockbox_start_ns, unlock_log
    from rizalgo.strategies import library
    from rizalgo.validation.evaluate import StoreProvider, evaluate

    write_synthetic("EURUSD", "2022-01-01", "2025-06-30", seed=2)
    prov = StoreProvider()
    st = library.get("trend_ema")
    token = prov.unlock(["EURUSD"], "cfg123", "test")
    ev = evaluate(st, st.params(), ["EURUSD"], "1h", prov, lockbox_token=token)
    roll = 22 * 3600 * 10**9
    assert ev.daily.day.min() > (lockbox_start_ns() - roll) // 86_400_000_000_000
    log = unlock_log()
    assert len(log) == 1 and log[0]["config_hash"] == "cfg123"


def test_non_usd_quote_converts_through_fx(lab_env):
    from rizalgo.validation.evaluate import StoreProvider

    write_synthetic("USDJPY", "2023-01-01", "2023-06-30", seed=3, px0=140.0)
    write_synthetic("EURJPY", "2023-01-01", "2023-06-30", seed=4, px0=150.0)
    md = StoreProvider().dev("EURJPY", "1h")
    # PnL in yen converts at roughly 1/140 dollars per yen
    assert md.q2a == pytest.approx(1 / 140.0, rel=0.25)


def test_crypto_funding_is_a_real_cash_flow_and_scan_maps_costs(lab_env):
    from rizalgo import lab
    from rizalgo.core.config import data_dir
    from rizalgo.core.types import ExecConfig
    from rizalgo.data import funding
    from rizalgo.data.lockbox import lockbox_start_ns
    from rizalgo.validation.evaluate import StoreProvider, evaluate

    write_synthetic("BTCUSDT", "2023-01-01", "2024-12-31", seed=5, step_min=60, px0=30000.0)
    t = np.arange(
        np.datetime64("2023-01-01T00", "h"),
        np.datetime64("2024-12-31T00", "h"),
        np.timedelta64(8, "h"),
    ).astype("datetime64[ns]")
    fdir = data_dir() / "funding"
    fdir.mkdir(parents=True, exist_ok=True)
    pl.DataFrame({"ts": t, "rate": np.full(len(t), 0.001)}).with_columns(
        pl.col("ts").dt.replace_time_zone("UTC")
    ).write_parquet(fdir / "BTCUSDT.parquet")

    # the lockbox also seals funding observations
    ts, _ = funding.funding_series("BTCUSDT")
    assert ts.max() < lockbox_start_ns()

    prov = StoreProvider()
    md = prov.dev("BTCUSDT", "1h")
    assert md.carry is not None and np.isfinite(md.aux["funding"][10:]).all()
    # a settlement every 8 hours, each worth rate x price for one unit long
    hits = np.flatnonzero(md.carry[0])
    assert np.all(np.diff(hits) == 8)
    assert md.carry[0][hits[5]] == pytest.approx(0.001 * md.bars.mid_o[hits[5]], rel=1e-3)
    assert np.array_equal(md.carry[1], -md.carry[0])

    # one unit held long pays rate x price at every settlement
    from rizalgo.core.types import Signals
    from rizalgo.strategies.base import Strategy

    class HoldOne(Strategy):
        name = "hold_one"

        def signals(self, bars, params, ctx):
            tgt = np.full(len(bars), np.nan)
            tgt[5] = 1.0
            return Signals(target=tgt)

    paid = evaluate(HoldOne(), {}, ["BTCUSDT"], "1h", prov, ExecConfig(cost_mult=0.0))
    expected = md.carry[0][7:].sum()  # the position exists from bar 6 on
    md.carry = None
    free = evaluate(HoldOne(), {}, ["BTCUSDT"], "1h", prov, ExecConfig(cost_mult=0.0))
    assert (free.ret.sum() - paid.ret.sum()) * 100_000 == pytest.approx(expected, rel=1e-6)
    assert expected > 0

    lab.new_mission("m-scan", "scan test")
    rows = lab.scan(
        "m-scan",
        "trend_ema",
        [{"fast": 10}, {"fast": 40}],
        ["BTCUSDT"],
        "1h",
        provider=StoreProvider(),
    )
    assert len(rows) == 2 and {"sharpe_0x", "sharpe_1x", "breakeven_cost_mult"} <= set(rows[0])
    assert all(r["sharpe_0x"] >= r["sharpe_1x"] for r in rows)
    assert "breakeven_cost_mult" in lab.scan_table(rows)


def test_confirmation_and_prehistory_looks_are_separate_and_budgeted(lab_env):
    import json

    from rizalgo import lab

    write_synthetic("EURUSD", "2012-01-01", "2023-12-31", seed=9, step_min=60)
    lab.new_mission("m-hold", "holdout protocol test")
    (lab_env / "missions" / "m-hold" / "mission.yaml").write_text(
        'start: "2016-01-01"\ndiscovery_end: "2020-12-31"\nconfirm_start: "2021-01-01"\n'
        "max_confirmations: 2\nnet_of_exposure: true\n"
        'prehistory:\n  start: "2012-01-01"\n  judge_from: "2012-07-01"\n  end: "2015-12-31"\n'
    )
    # exploration is confined to discovery data
    ev, _ = lab.trial("m-hold", "trend_ema", None, ["EURUSD"], "1h")
    assert str(ev.daily.day.astype("datetime64[D]").max()) <= "2020-12-31"
    with pytest.raises(lab.MissionError):
        lab.trial("m-hold", "trend_ema", None, ["EURUSD"], "1h", provider=lab.StoreProvider())

    r1 = lab.confirm("m-hold", "trend_ema", None, ["EURUSD"], "1h", name="c1")
    r2 = lab.confirm(
        "m-hold", "trend_ema", None, ["EURUSD"], "1h", name="c1-pre", window="prehistory"
    )
    assert r1.stats["holdout"] and r2.stats["holdout"]
    days2 = r2.daily.day.astype("datetime64[D]")
    # trading days roll at 22:00 UTC, so the first one is labelled the evening before
    assert str(days2.max()) <= "2015-12-31" and str(days2.min()) >= "2011-12-31"
    rows = [
        json.loads(x)
        for x in (lab_env / "registry" / "confirmations.jsonl").read_text().splitlines()
    ]
    assert [r["window"] for r in rows] == ["confirmation", "prehistory"]
    # asking again spends nothing; a third distinct look exceeds the budget of 2
    lab.confirm("m-hold", "trend_ema", None, ["EURUSD"], "1h", name="c1")
    assert len((lab_env / "registry" / "confirmations.jsonl").read_text().splitlines()) == 2
    with pytest.raises(lab.MissionError):
        lab.confirm("m-hold", "trend_ema", {"fast": 10}, ["EURUSD"], "1h", name="c2")
    with pytest.raises(lab.MissionError):
        lab.confirm(
            "m-hold",
            "trend_ema",
            None,
            ["EURUSD"],
            "1h",
            name="x",
            window="prehistory",
            open_lockbox=True,
        )
