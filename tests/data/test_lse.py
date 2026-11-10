"""LSE downloader: key handling, paced client, quotas, job flow, parsing, resumable download."""

from __future__ import annotations

import datetime as dt
import hashlib
import io
import json

import httpx
import polars as pl
import pytest

from rizalgo.core import config as cfg
from rizalgo.data import lse, store

from .conftest import ns, patch_instruments

SECRET = "sk_test_THIS_MUST_NEVER_APPEAR_ANYWHERE"


def candles_parquet(start: str, n: int, price: float = 1.1, *, tz: bool = True) -> bytes:
    t0 = dt.datetime.fromisoformat(start)
    times = [t0 + dt.timedelta(minutes=i) for i in range(n)]
    df = pl.DataFrame(
        {
            "time": pl.Series(times, dtype=pl.Datetime("ms", "UTC" if tz else None)),
            "open": [price + 0.0001 * i for i in range(n)],
            "high": [price + 0.0001 * i + 0.0002 for i in range(n)],
            "low": [price + 0.0001 * i - 0.0002 for i in range(n)],
            "close": [price + 0.0001 * i + 0.00005 for i in range(n)],
            "volume": [0.0] * n,
            "trades": [10 + i for i in range(n)],
        }
    )
    buf = io.BytesIO()
    df.write_parquet(buf)
    return buf.getvalue()


USAGE = {
    "plan": "free",
    "rows": {
        "day": "2026-11-10",
        "per_day": 1000,
        "per_export": 500,
        "used_today": 0,
        "resets_in_seconds": 3600,
    },
    "weekly": {"allowance_bytes": 10**9, "used_bytes": 0, "week": "2026-W46"},
}


class FakeLse:
    """A tiny LSE server: /v3/usage, /v3/estimate, /v3/export (+ jobs)."""

    def __init__(self, rows_per_window: int = 100, usage: dict | None = None):
        self.n = rows_per_window
        self.usage = json.loads(json.dumps(usage or USAGE))
        self.calls: list[httpx.Request] = []
        self.jobs: dict[str, bytes] = {}
        self.as_job = False
        self.exports = 0

    def body_for(self, params) -> bytes:
        return candles_parquet(params["from"], self.n)

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.calls.append(req)
        assert req.headers["x-api-key"] == SECRET
        assert SECRET not in str(req.url)  # the key is sent as a header, never in the URL
        p = dict(req.url.params)
        path = req.url.path
        if path == "/v3/usage":
            return httpx.Response(200, json=self.usage)
        if path == "/v3/estimate":
            return httpx.Response(
                200, json={"rows": self.n, "estimated_bytes": 5000, "ceiling_bytes": 9000}
            )
        if path == "/v3/export":
            body = self.body_for(p)
            self.exports += 1
            self.usage["rows"]["used_today"] += self.n
            if self.as_job:
                jid = f"job{self.exports}"
                self.jobs[jid] = body
                return httpx.Response(
                    202,
                    json={
                        "job_id": jid,
                        "status": "building",
                        "status_url": f"/v3/jobs/{jid}",
                        "download_url": f"/v3/jobs/{jid}/file",
                        "checksum": hashlib.sha256(body).hexdigest(),
                    },
                )
            return httpx.Response(
                200,
                content=body,
                headers={
                    "x-checksum-sha256": hashlib.sha256(body).hexdigest(),
                    "x-export-rows": str(self.n),
                },
            )
        if path.startswith("/v3/jobs/") and path.endswith("/file"):
            return httpx.Response(200, content=self.jobs[path.split("/")[3]])
        if path.startswith("/v3/jobs/"):
            jid = path.split("/")[3]
            return httpx.Response(
                200,
                json={
                    "job_id": jid,
                    "status": "ready",
                    "status_url": path,
                    "download_url": f"{path}/file",
                    "checksum": hashlib.sha256(self.jobs[jid]).hexdigest(),
                },
            )
        return httpx.Response(404, json={"code": "not-found", "message": "no"})


def make_client(server, **kw) -> lse.LseClient:
    http = httpx.Client(transport=httpx.MockTransport(server), base_url=lse.BASE_URL)
    return lse.LseClient(SECRET, client=http, min_interval=0.0, sleep=lambda s: None, **kw)


@pytest.fixture
def lse_env(data_env, monkeypatch):
    patch_instruments(
        monkeypatch,
        EURUSD={"vendor": "lse", "bid_ask": False, "vendor_symbol": "forex:EUR_USD"},
    )
    return data_env


# ---------------------------------------------------------------- pure helpers


def test_split_vendor_symbol():
    assert lse.split_vendor_symbol("forex:EUR_USD") == ("forex", "EUR_USD")
    assert lse.split_vendor_symbol("commodities:XAU/USD") == ("commodities", "XAU/USD")
    with pytest.raises(ValueError):
        lse.split_vendor_symbol("EURUSD")


def test_timestamp_args_have_seconds_and_no_zone():
    assert lse.ts_arg(dt.date(2015, 1, 1)) == "2015-01-01 00:00:00"
    assert lse.ts_arg(dt.datetime(2015, 1, 1, 5, 6, 7, tzinfo=dt.UTC)) == "2015-01-01 05:06:07"


def test_plan_chunks_year_windows_then_months_of_the_current_year():
    today = dt.date(2026, 11, 10)
    plan = lse.plan_chunks(dt.date(2015, 1, 1), dt.date(2026, 11, 9), today)
    assert plan[0] == (dt.date(2015, 1, 1), dt.date(2016, 1, 1), True)
    assert plan[10] == (dt.date(2025, 1, 1), dt.date(2026, 1, 1), True)
    months = plan[11:]
    assert len(months) == 11 and months[0][0] == dt.date(2026, 1, 1)
    assert months[-1] == (
        dt.date(2026, 11, 1),
        dt.date(2026, 11, 10),
        False,
    )  # open month: refetched
    assert months[-2][2] is True  # October ended long ago
    # a mid-year start is clipped, windows tile without gaps or overlaps
    p2 = lse.plan_chunks(dt.date(2019, 6, 15), dt.date(2020, 12, 31), today)
    assert p2[0][0] == dt.date(2019, 6, 15) and p2[-1][1] == dt.date(2021, 1, 1)
    assert all(a[1] == b[0] for a, b in zip(p2, p2[1:], strict=False))


def test_parse_candles_parquet_and_csv_give_mid_in_both_sides_and_ticks_as_volume():
    df = lse.parse_candles(candles_parquet("2021-03-01T00:00:00", 5))
    assert df.columns == list(store.COLUMNS) and df.height == 5
    assert df["ts"][0] == dt.datetime(2021, 3, 1, tzinfo=dt.UTC)
    assert df["bid_close"].to_list() == df["ask_close"].to_list()
    assert df["volume"].to_list() == [10.0, 11.0, 12.0, 13.0, 14.0]
    naive = lse.parse_candles(candles_parquet("2021-03-01T00:00:00", 3, tz=False))
    assert naive["ts"][0] == dt.datetime(2021, 3, 1, tzinfo=dt.UTC)
    csv = (
        b'"time","open","high","low","close","volume","trades"\n'
        b'"2015-01-05 00:00:00",1.19471,1.19536,1.19471,1.19535,0,91\n'
        b'"2015-01-05 00:01:00",1.19532,1.195435,1.195295,1.19536,0,60\n'
    )
    c = lse.parse_candles(csv, "csv")
    assert c.height == 2 and c["ts"][1] == dt.datetime(2015, 1, 5, 0, 1, tzinfo=dt.UTC)
    assert c["bid_high"][1] == 1.195435 and c["volume"][0] == 91.0
    with pytest.raises(ValueError):
        lse.parse_candles(csv.replace(b'"close"', b'"settle"'), "csv")


# ---------------------------------------------------------------- key


def test_api_key_prefers_environment_then_dotenv_and_never_guesses(tmp_path, monkeypatch):
    monkeypatch.delenv("LSE_API_KEY", raising=False)
    monkeypatch.setattr(cfg, "repo_root", lambda: tmp_path)
    with pytest.raises(RuntimeError) as e:
        lse.api_key()
    assert "LSE_API_KEY" in str(e.value)
    (tmp_path / ".env").write_text(f'OTHER=1\nLSE_API_KEY="{SECRET}"\n')
    assert lse.api_key() == SECRET
    monkeypatch.setenv("LSE_API_KEY", "from-env")
    assert lse.api_key() == "from-env"


# ---------------------------------------------------------------- client


def test_client_sends_key_header_only_and_paces_calls():
    sleeps: list[float] = []
    now = [0.0]
    server = FakeLse()
    http = httpx.Client(transport=httpx.MockTransport(server), base_url=lse.BASE_URL)
    c = lse.LseClient(
        SECRET,
        client=http,
        min_interval=2.0,
        sleep=lambda s: (sleeps.append(s), now.__setitem__(0, now[0] + s)),
        clock=lambda: now[0],
    )
    c.usage()
    c.usage()
    c.usage()
    assert sleeps == [pytest.approx(2.0), pytest.approx(2.0)]
    assert all(r.url.host == "download.londonstrategicedge.com" for r in server.calls)
    assert all("key" not in dict(r.url.params) for r in server.calls)


def test_calls_exhausted_waits_retry_after_once_then_stops():
    sleeps: list[float] = []
    n = {"c": 0}

    def handler(req):
        n["c"] += 1
        return httpx.Response(
            429,
            json={"code": "calls-exhausted", "message": "slow", "retry_after": 7},
            headers={"retry-after": "7"},
        )

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url=lse.BASE_URL)
    c = lse.LseClient(SECRET, client=http, min_interval=0.0, sleep=sleeps.append)
    with pytest.raises(lse.QuotaStop) as e:
        c.usage()
    assert n["c"] == 2 and 8.0 in sleeps  # waited the server's 7 s (+1) once, then gave up
    assert e.value.resets_in == 7.0 and SECRET not in str(e.value)


def test_transient_failures_are_retried_with_backoff_then_raise():
    sleeps: list[float] = []
    seq = iter(
        [
            httpx.ConnectError("reset"),
            httpx.Response(503, json={"code": "query-busy", "message": "x"}),
        ]
    )

    def handler(req):
        r = next(seq, None)
        if isinstance(r, Exception):
            raise r
        return r or httpx.Response(200, json={"ok": True})

    c = lse.LseClient(
        SECRET,
        client=httpx.Client(transport=httpx.MockTransport(handler), base_url=lse.BASE_URL),
        min_interval=0.0,
        sleep=sleeps.append,
    )
    assert c.get("/v3/health").json() == {"ok": True}
    assert sleeps == [15.0, 30.0]  # transport error, then 503: escalating, no storm

    def always_down(req):
        return httpx.Response(502, text="bad gateway")

    c2 = lse.LseClient(
        SECRET,
        client=httpx.Client(transport=httpx.MockTransport(always_down), base_url=lse.BASE_URL),
        min_interval=0.0,
        sleep=lambda s: None,
    )
    with pytest.raises(lse.LseError) as e:
        c2.get("/v3/health")
    assert e.value.status == 502 and c2.calls == lse.MAX_TRANSIENT_TRIES


def test_own_download_still_open_waits_a_little_then_gives_up():
    sleeps: list[float] = []

    def handler(req):
        return httpx.Response(
            429, json={"code": "connections-exhausted", "message": "one at a time"}
        )

    c = lse.LseClient(
        SECRET,
        client=httpx.Client(transport=httpx.MockTransport(handler), base_url=lse.BASE_URL),
        min_interval=0.0,
        sleep=sleeps.append,
    )
    with pytest.raises(lse.LseError) as e:
        c.get("/v3/export")
    assert e.value.code == "connections-exhausted" and sleeps == [30.0, 30.0, 30.0]


def test_allowance_exhausted_stops_without_retrying():
    n = {"c": 0}

    def handler(req):
        n["c"] += 1
        return httpx.Response(
            429, json={"code": "allowance-exhausted", "message": "weekly used up"}
        )

    c = lse.LseClient(
        SECRET,
        client=httpx.Client(transport=httpx.MockTransport(handler), base_url=lse.BASE_URL),
        min_interval=0.0,
        sleep=lambda s: None,
    )
    with pytest.raises(lse.QuotaStop):
        c.export("forex", "EUR_USD", dt.date(2021, 1, 1), dt.date(2021, 2, 1))
    assert n["c"] == 1


def test_export_404_is_empty_and_other_refusals_raise_lse_error():
    def handler(req):
        if req.url.params["symbol"] == "AAA":
            return httpx.Response(404, json={"code": "data-unavailable", "message": "none"})
        return httpx.Response(403, json={"code": "plan-required", "message": "paid"})

    c = lse.LseClient(
        SECRET,
        client=httpx.Client(transport=httpx.MockTransport(handler), base_url=lse.BASE_URL),
        min_interval=0.0,
        sleep=lambda s: None,
    )
    assert c.export("forex", "AAA", dt.date(2021, 1, 1), dt.date(2021, 2, 1)) == (b"", {"rows": 0})
    with pytest.raises(lse.LseError) as e:
        c.export("cme", "ES", dt.date(2021, 1, 1), dt.date(2021, 2, 1))
    assert e.value.status == 403 and e.value.code == "plan-required"


def test_export_verifies_the_checksum():
    body = candles_parquet("2021-01-01T00:00:00", 3)

    def handler(req):
        return httpx.Response(200, content=body, headers={"x-checksum-sha256": "0" * 64})

    c = lse.LseClient(
        SECRET,
        client=httpx.Client(transport=httpx.MockTransport(handler), base_url=lse.BASE_URL),
        min_interval=0.0,
        sleep=lambda s: None,
    )
    with pytest.raises(lse.LseError) as e:
        c.export("forex", "EUR_USD", dt.date(2021, 1, 1), dt.date(2021, 2, 1))
    assert e.value.code == "checksum"


def test_prepared_job_is_polled_and_fetched():
    server = FakeLse(rows_per_window=50)
    server.as_job = True
    c = make_client(server)
    body, facts = c.export("forex", "EUR_USD", dt.date(2021, 1, 1), dt.date(2021, 2, 1))
    assert lse.parse_candles(body).height == 50 and facts["sha256"]
    assert [r.url.path for r in server.calls][-2:] == ["/v3/jobs/job1", "/v3/jobs/job1/file"]


# ---------------------------------------------------------------- budgets


def test_check_budget_uses_a_fraction_of_the_daily_rows_and_weekly_bytes():
    u = json.loads(json.dumps(USAGE))
    lse.check_budget(u, 400)  # 400 <= 85% of 1000 and <= per_export
    u["rows"]["used_today"] = 600
    with pytest.raises(lse.QuotaStop) as e:
        lse.check_budget(u, 300)  # 900 > 850
    assert e.value.resets_in == 3600 and "daily row budget" in e.value.reason
    u["rows"]["used_today"] = 0
    with pytest.raises(lse.QuotaStop):
        lse.check_budget(u, 600)  # above the per-export cap of 500
    u["weekly"]["used_bytes"] = 9 * 10**8
    with pytest.raises(lse.QuotaStop) as e2:
        lse.check_budget(u, 10, 10**6)
    assert "weekly" in e2.value.reason


# ---------------------------------------------------------------- end to end


def test_download_writes_incrementally_skips_final_windows_and_never_logs_the_key(lse_env):
    server = FakeLse(rows_per_window=100)
    c = make_client(server)
    logs: list[str] = []
    st = lse.download("EURUSD", "2020-01-01", "2021-12-31", client=c, log=logs.append)
    assert st["windows"] == 2 and st["fetched"] == 2 and not st["stopped"]
    assert st["rows_written"] == 200
    assert (lse_env / "bars" / "EURUSD" / "1m" / "2020.parquet").exists()
    assert (lse_env / "bars" / "EURUSD" / "1m" / "2021.parquet").exists()
    assert (
        SECRET not in "\n".join(logs)
        and SECRET not in (lse_env / "raw" / "lse" / "EURUSD" / "ledger.json").read_text()
    )
    # bars carry one price, the loader applies the configured spread symmetrically
    bars = store.load_bars("EURUSD", start="2020-01-01", end="2020-02-01")
    mid = 0.5 * (bars.bid_c + bars.ask_c)
    assert mid[0] == pytest.approx(1.10005)
    assert (bars.ask_c[0] - bars.bid_c[0]) / mid[0] * 1e4 == pytest.approx(
        cfg.cost_model("EURUSD").spread_bps
    )
    assert bars.ts[0] == ns("2020-01-01T00:00:00")

    exports_before = server.exports
    st2 = lse.download("EURUSD", "2020-01-01", "2021-12-31", client=c)
    assert st2["cached"] == 2 and st2["fetched"] == 0 and server.exports == exports_before


def test_download_stops_when_the_daily_budget_is_reached_and_resumes_later(lse_env):
    u = json.loads(json.dumps(USAGE))
    u["rows"]["per_day"] = 250  # own cap 85% = 212: room for exactly two 100-row windows
    u["rows"]["per_export"] = 500
    server = FakeLse(rows_per_window=100, usage=u)
    c = make_client(server)
    st = lse.download("EURUSD", "2019-01-01", "2021-12-31", client=c)
    assert st["fetched"] == 2 and "daily row budget" in st["stopped"] and st["resets_in"] == 3600
    assert server.exports == 2  # it did not try a third export against the quota
    # next day: the counter reset, the run continues with the missing window only
    server.usage["rows"]["used_today"] = 0
    st2 = lse.download("EURUSD", "2019-01-01", "2021-12-31", client=c)
    assert st2["cached"] == 2 and st2["fetched"] == 1 and not st2["stopped"]


def test_a_failed_window_is_skipped_and_retried_next_run(lse_env):
    server = FakeLse(rows_per_window=50)
    real = server.__call__
    state = {"fail": True}

    def flaky(req):
        if (
            state["fail"]
            and req.url.path == "/v3/export"
            and req.url.params["from"].startswith("2020")
        ):
            return httpx.Response(500, json={"code": "export-failed", "message": "boom"})
        return real(req)

    http = httpx.Client(transport=httpx.MockTransport(flaky), base_url=lse.BASE_URL)
    c = lse.LseClient(SECRET, client=http, min_interval=0.0, sleep=lambda s: None)
    st = lse.download("EURUSD", "2020-01-01", "2021-12-31", client=c)
    assert st["failed"] == 1 and st["fetched"] == 1
    state["fail"] = False
    st2 = lse.download("EURUSD", "2020-01-01", "2021-12-31", client=c)
    assert st2["fetched"] == 1 and st2["cached"] == 1 and st2["failed"] == 0


def test_only_lse_instruments_are_accepted(data_env):
    with pytest.raises(ValueError):
        lse.download("EURUSD", "2021-01-01", "2021-01-02")  # legacy universe: dukascopy


def test_real_config_maps_fx_metals_energy_to_lse_mid_prices():
    insts = cfg.instruments()
    assert insts["EURUSD"].vendor == "lse" and insts["EURUSD"].vendor_symbol == "forex:EUR_USD"
    assert insts["XAUUSD"].vendor_symbol == "commodities:XAU/USD"
    assert insts["WTI"].vendor_symbol == "commodities:WTICO/USD"
    assert insts["BRENT"].vendor_symbol == "commodities:BCO/USD"
    for s, i in insts.items():
        if i.vendor == "lse":
            m, sym = lse.split_vendor_symbol(i.vendor_symbol)
            assert m in ("forex", "commodities") and not i.bid_ask
            cm = cfg.cost_model(s)
            assert cm.spread_bps > 0 or cm.spread_abs > 0, f"{s} needs a synthetic spread"
    assert insts["US30"].vendor == "dukascopy" and insts["US30"].bid_ask


@pytest.mark.network
def test_live_one_week_eurusd(data_env, monkeypatch):
    patch_instruments(
        monkeypatch, EURUSD={"vendor": "lse", "bid_ask": False, "vendor_symbol": "forex:EUR_USD"}
    )
    try:
        lse.api_key()
    except RuntimeError:
        pytest.skip("no LSE key available")
    st = lse.download("EURUSD", "2019-03-04", "2019-03-08")
    if st["stopped"]:
        pytest.skip(st["stopped"])
    bars = store.load_bars("EURUSD", start="2019-03-04", end="2019-03-09")
    assert 6500 < len(bars) < 7300 and 1.1 < bars.bid_c[0] < 1.2
    assert bars.ts[0] >= ns("2019-03-04T00:00:00")
