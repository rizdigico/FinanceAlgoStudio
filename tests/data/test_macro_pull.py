from __future__ import annotations

import datetime as dt

import pytest

from rizalgo.data import _http, macro, pull

from .conftest import patch_instruments

FRED = b"observation_date,DGS10\n2024-01-02,3.95\n2024-01-03,.\n2024-01-04,3.99\n"


def test_parse_fred_csv_handles_missing_values():
    df = macro.parse_fred_csv(FRED, "DGS10")
    assert df.columns == ["date", "value"]
    assert df["date"].to_list() == [dt.date(2024, 1, 2), dt.date(2024, 1, 3), dt.date(2024, 1, 4)]
    assert df["value"].to_list() == [3.95, None, 3.99]


def test_fred_downloads_once_then_uses_cache(data_env, monkeypatch):
    calls = []

    def fake(client, url, backoff, max_tries=8):
        calls.append(url)
        return _http.Fetch(200, FRED, 1)

    monkeypatch.setattr(macro, "fetch", fake)
    a = macro.fred("dgs10")
    b = macro.fred("DGS10")
    assert a.equals(b) and a.height == 3
    assert calls == ["https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10"]
    assert (data_env / "macro" / "DGS10.csv").read_bytes() == FRED
    macro.fred("DGS10", refresh=True)
    assert len(calls) == 2
    with pytest.raises(ValueError):
        macro.fred("../etc/passwd")


def test_fred_failure_raises_and_caches_nothing(data_env, monkeypatch):
    monkeypatch.setattr(macro, "fetch", lambda *a, **k: _http.Fetch(503, b"", 4, "HTTP 503"))
    with pytest.raises(RuntimeError):
        macro.fred("DGS10")
    assert not (data_env / "macro" / "DGS10.csv").exists()


def test_latest_revision_warning_is_documented():
    assert "not point-in-time" in macro.fred.__doc__.lower().replace("\n", " ")


@pytest.mark.network
def test_live_fred(data_env):
    try:
        df = macro.fred("DGS10")
    except RuntimeError as e:  # fred.stlouisfed.org is not reachable from every sandbox
        pytest.skip(str(e))
    assert df.height > 10_000 and df["value"].drop_nulls().min() > 0


def test_year_chunks_newest_first():
    chunks = pull._year_chunks(dt.date(2022, 3, 5), dt.date(2024, 2, 10))
    assert chunks == [
        (dt.date(2024, 1, 1), dt.date(2024, 2, 10)),
        (dt.date(2023, 1, 1), dt.date(2023, 12, 31)),
        (dt.date(2022, 3, 5), dt.date(2022, 12, 31)),
    ]


def test_pull_dispatches_by_vendor_and_updates_manifest(data_env, monkeypatch, capsys):
    seen = []

    def fake_binance(symbol, start, end, log=None):
        seen.append(("binance", symbol, str(start), str(end)))
        return {
            "symbol": symbol,
            "rows_written": 1,
            "funding_rows": 0,
            "files": 1,
            "checksum_verified": 1,
            "skipped": 0,
            "seconds": 0.0,
        }

    def fake_duka(symbol, start, end, workers=4, newest_first=True, log=None, **kw):
        seen.append(("duka", symbol, str(start), str(end), workers))
        if symbol == "XAUUSD" and start.year == 2021:
            raise RuntimeError("boom")
        return {
            "symbol": symbol,
            "fetched": 2,
            "bytes": 10,
            "empty": 0,
            "failed": 0,
            "cached": 0,
            "rows_written": 5,
            "throttle_signals": 0,
            "stopped": "",
            "seconds": 1.0,
            "files_per_sec": 2.0,
        }

    updates = []
    monkeypatch.setattr(pull.binance, "download", fake_binance)
    monkeypatch.setattr(pull.dukascopy, "download", fake_duka)
    monkeypatch.setattr(pull.manifest, "update", lambda: updates.append(1))
    res = pull.pull(["EURUSD", "BTCUSDT", "XAUUSD"], "2021-06-01", "2022-02-01", workers=2)
    assert seen == [
        ("binance", "BTCUSDT", "2021-06-01", "2022-02-01"),
        ("duka", "EURUSD", "2022-01-01", "2022-02-01", 2),  # newest year first, symbol order kept
        ("duka", "XAUUSD", "2022-01-01", "2022-02-01", 2),
        ("duka", "EURUSD", "2021-06-01", "2021-12-31", 2),
        ("duka", "XAUUSD", "2021-06-01", "2021-12-31", 2),
    ]
    assert len(updates) == 3  # after binance, after each dukascopy year
    assert sum("error" in r for r in res) == 1  # one symbol failing does not stop the batch
    out = capsys.readouterr().out
    assert "BTCUSDT done" in out and "XAUUSD 2021 FAILED" in out
    with pytest.raises(KeyError):
        pull.pull(["NOPE"], "2021-01-01")


def test_cli_parses_arguments(data_env, monkeypatch):
    got = {}

    def fake_pull(
        symbols, start, end, workers=4, update_manifest=True, order="year", newest_first=True, **kw
    ):
        got.update(
            symbols=symbols,
            start=start,
            end=end,
            workers=workers,
            m=update_manifest,
            order=order,
            newest_first=newest_first,
            kw=kw,
        )
        return []

    monkeypatch.setattr(pull, "pull", fake_pull)
    assert (
        pull.main(["--symbols", "EURUSD", "XAUUSD", "--start", "2023-01-01", "--workers", "2"]) == 0
    )
    assert got == {
        "symbols": ["EURUSD", "XAUUSD"],
        "start": "2023-01-01",
        "end": None,
        "workers": 2,
        "m": True,
        "order": "year",
        "newest_first": True,
        # Dukascopy defaults to polite mode; LSE waits only when asked to
        "kw": {"polite": True, "delay": 1.5, "lse_wait": False, "lse_fraction": 0.85},
    }
    args = [
        "--start",
        "2015-01-01",
        "--end",
        "2015-12-31",
        "--no-manifest",
        "--order",
        "symbol",
        "--oldest-first",
    ]
    assert pull.main(args) == 0
    assert got["symbols"] is None and got["end"] == "2015-12-31" and got["m"] is False
    assert got["order"] == "symbol" and got["newest_first"] is False
    pull.main(["--start", "2015-01-01", "--fast", "--lse-wait", "--delay", "3"])
    assert (
        got["kw"]["polite"] is False and got["kw"]["lse_wait"] is True and got["kw"]["delay"] == 3.0
    )


def test_pull_symbol_order_runs_each_symbol_over_the_whole_range(data_env, monkeypatch):
    seen = []

    def fake_duka(symbol, start, end, workers=4, newest_first=True, log=None, **kw):
        seen.append((symbol, str(start), str(end), workers, newest_first))
        return {
            "symbol": symbol,
            "fetched": 0,
            "bytes": 0,
            "empty": 0,
            "failed": 0,
            "cached": 0,
            "rows_written": 0,
            "throttle_signals": 0,
            "stopped": "",
            "seconds": 0.0,
            "files_per_sec": 0.0,
        }

    updates = []
    monkeypatch.setattr(pull.dukascopy, "download", fake_duka)
    monkeypatch.setattr(pull.manifest, "update", lambda: updates.append(1))
    pull.pull(
        ["XAUUSD", "EURUSD"],
        "2015-01-01",
        "2016-06-30",
        workers=8,
        order="symbol",
        newest_first=False,
    )
    assert seen == [
        ("XAUUSD", "2015-01-01", "2016-06-30", 8, False),
        ("EURUSD", "2015-01-01", "2016-06-30", 8, False),
    ]
    assert len(updates) == 2  # manifest refreshed as each symbol completes
    with pytest.raises(ValueError):
        pull.pull(["EURUSD"], "2015-01-01", "2015-02-01", order="sideways")


def test_pull_dispatches_lse_and_histdata_in_the_order_given(data_env, monkeypatch, capsys):
    seen = []

    def fake_lse(symbol, start, end, log=None, client=None, fraction=0.85, **kw):
        seen.append(("lse", symbol, str(start), str(end)))
        stop = symbol == "GBPUSD"
        return {
            "symbol": symbol,
            "fetched": 1,
            "cached": 0,
            "rows_written": 3,
            "calls": 3,
            "seconds": 0.1,
            "stopped": "daily row budget" if stop else "",
            "resets_in": 7200.0 if stop else 0.0,
        }

    def fake_hd(symbol, start, end, log=None, **kw):
        seen.append(("histdata", symbol, str(start), str(end)))
        return {
            "symbol": symbol,
            "fetched": 1,
            "cached": 0,
            "rows_written": 3,
            "failed": 0,
            "requests": 4,
            "seconds": 0.1,
            "stopped": "",
        }

    sleeps = []
    monkeypatch.setattr(pull.lse, "download", fake_lse)
    monkeypatch.setattr(
        pull.lse, "LseClient", lambda: type("C", (), {"close": lambda self: None})()
    )
    monkeypatch.setattr(pull.histdata, "download", fake_hd)
    monkeypatch.setattr(pull.manifest, "update", lambda: None)
    monkeypatch.setattr(pull.time, "sleep", sleeps.append)
    patch_instruments(
        monkeypatch,
        **{s: {"vendor": "lse"} for s in ("EURUSD", "GBPUSD", "XAUUSD")},
        US500={"vendor": "histdata"},
    )
    pull.pull(["EURUSD", "US500", "GBPUSD", "XAUUSD"], "2015-01-01", "2016-01-01")
    # without --lse-wait the first budget stop halts LSE work (HistData is independent)
    assert [x[:2] for x in seen] == [("lse", "EURUSD"), ("histdata", "US500"), ("lse", "GBPUSD")]
    assert "skipped" in capsys.readouterr().out and not sleeps

    seen.clear()
    calls = {"n": 0}
    real = fake_lse

    def once_stopped(symbol, start, end, **kw):
        out = real(symbol, start, end, **kw)
        if symbol == "GBPUSD":
            calls["n"] += 1
            if calls["n"] > 1:
                out["stopped"], out["resets_in"] = "", 0.0
        return out

    monkeypatch.setattr(pull.lse, "download", once_stopped)
    pull.pull(["GBPUSD", "XAUUSD"], "2015-01-01", "2016-01-01", lse_wait=True)
    assert sleeps == [7200.0 + 120.0]  # slept until the documented reset, then resumed
    assert [x[1] for x in seen] == ["GBPUSD", "GBPUSD", "XAUUSD"]
