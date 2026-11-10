"""Polite request mode: pacing, long back-off on the first throttle signal, hard stop."""

from __future__ import annotations

import datetime as dt

import httpx
import pytest

from rizalgo.data import _http, dukascopy, store

from .conftest import ns
from .test_dukascopy import bi5


class Clock:
    """Fake time: ``sleep`` advances ``now`` and is recorded."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.sleeps.append(s)
        self.now += s


def client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), base_url="https://x.test")


def gate(clock: Clock, **kw) -> _http.PoliteGate:
    return _http.PoliteGate(sleep=clock.sleep, clock=clock, **kw)


def test_requests_are_paced_at_least_min_delay():
    clk = Clock()
    g = gate(clk, min_delay=1.5)
    c = client(lambda r: httpx.Response(200, content=b"ok"))
    for _ in range(3):
        assert g.request(c, "/a").ok
    # first request is immediate, the next two each wait the full delay
    assert clk.sleeps == [pytest.approx(1.5), pytest.approx(1.5)]
    assert g.requests == 3 and g.hits == 0


def test_first_503_backs_off_for_minutes_then_retries_once_not_a_storm():
    clk = Clock()
    g = gate(clk, min_delay=1.5, penalty=300.0)
    seen = []

    def handler(req):
        seen.append(req.url.path)
        return (
            httpx.Response(503, content=b"busy")
            if len(seen) == 1
            else httpx.Response(200, content=b"data")
        )

    res = g.request(client(handler), "/f")
    assert res.ok and res.body == b"data"
    assert len(seen) == 2  # exactly one retry
    assert 300.0 in clk.sleeps  # the very first signal sleeps the full penalty
    assert g.hits == 1 and g.strikes == 0  # a success clears the strike count


def test_sustained_throttling_escalates_then_stops_cleanly():
    clk = Clock()
    g = gate(clk, min_delay=1.5, penalty=300.0, max_strikes=3)
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(429, json={"error": "Too Many Requests"})

    with pytest.raises(_http.ThrottleStop):
        g.request(client(handler), "/f")
    assert len(calls) == 3  # three tries in total, no more
    long_sleeps = [s for s in clk.sleeps if s >= 300]
    assert long_sleeps == [300.0, 600.0]  # 5 min, then 10 min; the third strike stops instead


def test_transport_errors_count_as_throttle_signals():
    clk = Clock()
    g = gate(clk, penalty=10.0, max_strikes=2)

    def handler(req):
        raise httpx.ConnectError("reset")

    with pytest.raises(_http.ThrottleStop):
        g.request(client(handler), "/f")
    assert g.hits == 2


def test_404_is_a_final_answer_and_resets_strikes():
    clk = Clock()
    g = gate(clk, penalty=10.0, max_strikes=3)
    answers = iter([503, 404])
    res = g.request(client(lambda r: httpx.Response(next(answers))), "/f")
    assert res.missing and g.strikes == 0


# ---------------------------------------------------------------- Dukascopy polite download


def _records(price: int, n: int):
    return [(60 * i, price, price + 1, price - 1, price + 2, 1.0) for i in range(n)]


def test_dukascopy_polite_download_stops_after_sustained_429_and_keeps_what_it_has(
    data_env, monkeypatch
):
    clk = Clock()
    monkeypatch.setattr(
        dukascopy,
        "PoliteGate",
        lambda d, p, s: _http.PoliteGate(d, p, s, sleep=clk.sleep, clock=clk),
    )
    d_ok, d_bad = dt.date(2021, 2, 1), dt.date(2021, 2, 2)
    hits: list[str] = []

    def handler(req):
        hits.append(req.url.path)
        if "/2021/01/02/" in req.url.path:  # 2021-02-02: throttled for ever
            return httpx.Response(429, json={"error": "Too Many Requests"})
        side = "BID" if "BID_" in req.url.path else "ASK"
        return httpx.Response(200, content=bi5(_records(110000 + (10 if side == "ASK" else 0), 30)))

    monkeypatch.setattr(dukascopy, "make_client", lambda max_connections=1: client(handler))
    logs: list[str] = []
    st = dukascopy.download(
        "EURUSD",
        d_ok,
        d_bad,
        polite=True,
        delay=0.0,
        workers=8,
        newest_first=False,
        log=logs.append,
    )
    assert st["stopped"] and "consecutive throttle signals" in st["stopped"]
    # d_ok landed (both sides), d_bad never succeeded; the run did not hammer: 2 + 3 requests
    assert st["fetched"] == 2
    assert len(hits) == 2 + 3
    assert any("STOP" in m for m in logs)
    # the partial month was built into the store and the raw cache is resumable
    assert len(store.load_bars("EURUSD")) == 30
    assert dukascopy.cache_path("EURUSD", d_ok, "BID").exists()
    assert not dukascopy.cache_path("EURUSD", d_bad, "BID").exists()
    assert ns("2021-02-01T00:00:00") == store.load_bars("EURUSD").ts[0]


def test_dukascopy_polite_delay_never_below_floor(data_env, monkeypatch):
    made = {}

    def make_gate(d, p, s):
        made["delay"] = d
        return _http.PoliteGate(d, p, s, sleep=lambda x: None)

    monkeypatch.setattr(dukascopy, "PoliteGate", make_gate)
    monkeypatch.setattr(
        dukascopy, "make_client", lambda max_connections=1: client(lambda r: httpx.Response(404))
    )
    dukascopy.download("EURUSD", "2021-02-01", "2021-02-01", polite=True, delay=0.1)
    assert made["delay"] == 1.5
