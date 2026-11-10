"""HistData downloader: form scraping, EST -> UTC, period planning, ingest, politeness."""

from __future__ import annotations

import datetime as dt
import io
import zipfile

import httpx
import polars as pl
import pytest

from rizalgo.core import config as cfg
from rizalgo.data import _http, histdata, store

from .conftest import make_frame, ns, patch_instruments

FORM = """
<html><body><form id="file_down" name="file_down" target="nullDisplay" method="POST" action="/get.php">
 <input type="hidden" name="tk" id="tk" value="{tk}" />
 <input type="hidden" name="date" id="date" value="{year}" />
 <input type="hidden" name="datemonth" id="datemonth" value="{dm}" />
 <input type="hidden" name="platform" id="platform" value="ASCII" />
 <input type="hidden" name="timeframe" id="timeframe" value="M1" />
 <input type="hidden" name="fxpair" id="fxpair" value="{pair}" />
</form></body></html>
"""


def zip_of(csv: str, name: str = "DAT_ASCII_EURUSD_M1_2021.csv") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, csv)
        z.writestr(name.replace(".csv", ".txt"), "status report")
    return buf.getvalue()


CSV = (
    "20210103 170200;1.2200;1.2210;1.2195;1.2205;0\n"  # Sunday 17:02 EST (winter)
    "20210103 170300;1.2205;1.2208;1.2201;1.2203;0\n"
    "20210103 170300;9.9;9.9;9.9;9.9;0\n"  # duplicate stamp: last wins
    "garbage line\n"
)


def test_page_url_and_form_parsing():
    assert histdata.page_url("EURUSD") == (
        "https://www.histdata.com/download-free-forex-historical-data/"
        "?/ascii/1-minute-bar-quotes/eurusd"
    )
    assert histdata.page_url("SPXUSD", 2026, 10).endswith("/spxusd/2026/10")
    f = histdata.parse_form(FORM.format(tk="abc123", year=2026, dm=202610, pair="EURUSD"))
    assert f["tk"] == "abc123" and f["datemonth"] == "202610" and f["fxpair"] == "EURUSD"
    with pytest.raises(histdata.HistDataError):
        histdata.parse_form("<html>no form here</html>")
    with pytest.raises(histdata.HistDataError):
        histdata.parse_form(FORM.format(tk="", year=2019, dm=2019, pair="EURUSD"))


def test_parse_periods_reads_year_and_month_links():
    html = (
        "".join(
            f'<a href="/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/eurusd/{p}">x</a>'
            for p in ("2019", "2020", "2026/1", "2026/10", "2026/2")
        )
        + '<a href="/x/1-minute-bar-quotes/gbpusd/2018">other pair</a>'
    )
    years, months = histdata.parse_periods(html, "EURUSD")
    assert years == [2019, 2020] and months == {2026: [1, 2, 10]}


def test_plan_periods_clips_to_range_and_prefers_year_zips():
    plan = histdata.plan_periods(
        [2014, 2015, 2016],
        {2016: [1, 2], 2026: [1, 2, 3]},
        dt.date(2015, 6, 1),
        dt.date(2026, 2, 10),
    )
    # 2014 outside; 2016 months ignored because the whole-year zip exists; 2026-03 is after end
    assert plan == [(2015, None), (2016, None), (2026, 1), (2026, 2)]


def test_stamp_rule_by_year():
    assert [histdata.stamp_rule(y) for y in (2015, 2018, 2019, 2026)] == ["ny", "ny", "eu", "eu"]


def test_winter_stamps_are_utc_minus_five_under_both_rules():
    df = histdata.parse_csv(CSV.encode(), "eu")
    assert df.height == 2  # garbage dropped, duplicate stamp collapsed
    # Sunday 2021-01-03 17:02 stamp is the winter FX open: 17:02 New York = 22:02 UTC
    assert df["ts"][0] == dt.datetime(2021, 1, 3, 22, 2, tzinfo=dt.UTC)
    assert histdata.parse_csv(CSV.encode(), "ny")["ts"][0] == df["ts"][0]
    assert df["bid_close"][1] == 9.9  # keep last on a duplicate stamp


def test_stamps_are_not_a_fixed_utc_minus_five_in_summer():
    # Measured against the LSE bars: the weekly open is stamped 17:00 all year, and in summer
    # the 17:00 stamp is 21:00 UTC (offset 4 h), not 22:00 UTC (offset 5 h).
    summer = b"20210711 170100;1.18;1.18;1.18;1.18;0\n"
    for rule in ("ny", "eu"):
        ts = histdata.parse_csv(summer, rule)["ts"][0]
        assert ts == dt.datetime(2021, 7, 11, 21, 1, tzinfo=dt.UTC), rule
        assert ts.weekday() == 6  # a Sunday in UTC too


def test_the_two_rules_differ_only_between_the_us_and_eu_clock_changes():
    # 2021: US clocks changed on 14 March, EU clocks on 28 March. In between the vendor's EU-rule
    # stamps stay at UTC-5, so the Sunday open (21:00 UTC, New York already on EDT) reads 16:00.
    gap = b"20210321 160100;1.19;1.19;1.19;1.19;0\n"
    assert histdata.parse_csv(gap, "eu")["ts"][0] == dt.datetime(2021, 3, 21, 21, 1, tzinfo=dt.UTC)
    # the NY rule would read the same stamp as 20:01 UTC, an hour early: that is the rule of
    # 2015-2018, where the stamp of that open would be 17:00
    assert histdata.parse_csv(gap, "ny")["ts"][0] == dt.datetime(2021, 3, 21, 20, 1, tzinfo=dt.UTC)
    ny_open = b"20170312 170100;1.06;1.06;1.06;1.06;0\n"  # US clocks changed on 2017-03-12
    assert histdata.parse_csv(ny_open, "ny")["ts"][0] == dt.datetime(
        2017, 3, 12, 21, 1, tzinfo=dt.UTC
    )
    # the nonexistent hour on the clock-change night (market shut) is dropped, not guessed
    skipped = b"20170312 023000;1.06;1.06;1.06;1.06;0\n"
    assert histdata.parse_csv(skipped, "ny").height == 0
    with pytest.raises(ValueError):
        histdata.parse_csv(gap, "est")


def test_known_vendor_defect_rows_are_quarantined_at_ingestion(data_env, monkeypatch):
    patch_instruments(
        monkeypatch, DE40={"vendor": "histdata", "bid_ask": False, "vendor_symbol": "GRXEUR"}
    )
    csv = (
        "20200612 170000;12000;12010;11990;12005;0\n"  # before the defect: kept
        "20200616 090000;3300;3301;3299;3300;0\n"  # Euro Stoxx level prices: dropped
        "20231204 090000;16500;16510;16490;16505;0\n"  # after: kept
    )
    n = histdata.ingest_zip("DE40", zip_of(csv), dt.date(2015, 1, 1), dt.date(2026, 1, 1), 2020)
    assert n == 2
    got = store.read_frame("DE40")
    assert got["bid_close"].to_list() == [12005.0, 16505.0]
    assert histdata.QUARANTINE["GRXEUR"][0][2].startswith("GRXEUR (DAX 30) carries Euro Stoxx")


def test_bid_goes_to_both_sides_and_volume_is_zero():
    df = histdata.parse_csv(CSV.encode(), "eu")
    for c in ("open", "high", "low", "close"):
        assert df[f"bid_{c}"].to_list() == df[f"ask_{c}"].to_list()
    assert df["volume"].to_list() == [0.0, 0.0]
    assert df.columns == list(store.COLUMNS)


def test_read_zip_csv_validates_the_archive():
    assert histdata.read_zip_csv(zip_of(CSV)) == CSV.encode()
    with pytest.raises(histdata.HistDataError):
        histdata.read_zip_csv(b"<html>blocked</html>")
    with pytest.raises(histdata.HistDataError):
        histdata.read_zip_csv(b"PK\x03\x04 truncated")


def test_replace_range_makes_a_period_authoritative(data_env):
    old = make_frame("2021-01-04T00:00:00", 600, price=1.1)
    store.write_bars("EURUSD", old)
    new = make_frame("2021-01-04T02:00:00", 120, price=1.3)
    n = store.replace_range("EURUSD", new)
    assert n == 120
    got = store.read_frame("EURUSD")
    assert got.height == 600 - 120 + 120  # rows inside the new range were replaced, not added
    inside = got.filter(
        (pl.col("ts") >= pl.lit(ns("2021-01-04T02:00:00"), dtype=pl.Int64).cast(store.TS_DTYPE))
        & (pl.col("ts") < pl.lit(ns("2021-01-04T04:00:00"), dtype=pl.Int64).cast(store.TS_DTYPE))
    )
    assert inside["bid_close"].min() > 1.2  # all from the new frame
    assert got["bid_close"][0] < 1.2  # earlier rows untouched


# ---------------------------------------------------------------- end to end with a fake site


class FakeSite:
    def __init__(self, pair="EURUSD", years=(2021,), months=None, fail_post=None):
        self.pair = pair
        self.years = years
        self.months = months or {}
        self.fail_post = fail_post  # HTTP status for every POST
        self.log: list[tuple[str, str]] = []
        self.csvs = {}

    def handler(self, req: httpx.Request) -> httpx.Response:
        if req.method == "GET":
            q = req.url.query.decode()
            self.log.append(("GET", q))
            parts = q.strip("/").split("/")  # ascii/1-minute-bar-quotes/eurusd[/year[/month]]
            if len(parts) == 3:  # the pair page: list periods
                links = "".join(
                    f'<a href="/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/'
                    f'{self.pair.lower()}/{y}">{y}</a>'
                    for y in self.years
                )
                links += "".join(
                    f'<a href="/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/'
                    f'{self.pair.lower()}/{y}/{m}">m</a>'
                    for y, ms in self.months.items()
                    for m in ms
                )
                return httpx.Response(200, text=links)
            year = int(parts[3])
            dm = f"{year}{int(parts[4]):02d}" if len(parts) > 4 else str(year)
            return httpx.Response(
                200, text=FORM.format(tk=f"tok{len(self.log)}", year=year, dm=dm, pair=self.pair)
            )
        body = req.content.decode()
        self.log.append(("POST", body))
        assert "tk=tok" in body and "Referer" not in body
        assert req.headers["referer"].startswith("https://www.histdata.com/download-free")
        if self.fail_post:
            return httpx.Response(self.fail_post, text="slow down")
        dm = dict(kv.split("=") for kv in body.split("&"))["datemonth"]
        return httpx.Response(200, content=zip_of(self.csvs.get(dm, CSV)))


@pytest.fixture
def hd_env(data_env, monkeypatch):
    patch_instruments(
        monkeypatch, EURUSD={"vendor": "histdata", "bid_ask": False, "vendor_symbol": "EURUSD"}
    )
    return data_env


def _gate(**kw):
    return _http.PoliteGate(2.5, 300.0, 3, sleep=lambda s: None, **kw)


def test_download_ingests_caches_and_resumes(hd_env):
    site = FakeSite(years=(2021,))
    client = httpx.Client(transport=httpx.MockTransport(site.handler))
    logs: list[str] = []
    st = histdata.download(
        "EURUSD", "2021-01-01", "2021-12-31", client=client, gate=_gate(), log=logs.append
    )
    assert st["periods"] == 1 and st["fetched"] == 1 and st["ingested"] == 1 and not st["stopped"]
    assert st["rows_written"] == 2
    assert [m for m, _ in site.log] == ["GET", "GET", "POST"]  # discover, page, download
    bars = store.load_bars("EURUSD", start="2021-01-01", end="2021-12-31")
    assert len(bars) == 2 and bars.ts[0] == ns("2021-01-03T22:02:00")
    # synthetic spread is applied by the loader around the stored bid price
    assert bars.ask_c[0] > bars.bid_c[0]
    assert (bars.ask_c[0] - bars.bid_c[0]) / bars.bid_c[0] * 1e4 == pytest.approx(
        cfg.cost_model("EURUSD").spread_bps, rel=1e-3
    )
    assert (hd_env / "raw" / "histdata" / "EURUSD" / "2021.zip").exists()

    # second run: the year is final, so no download request, only the discovery page
    site.log.clear()
    st2 = histdata.download("EURUSD", "2021-01-01", "2021-12-31", client=client, gate=_gate())
    assert st2["cached"] == 1 and st2["fetched"] == 0 and st2["rows_written"] == 0
    assert [m for m, _ in site.log] == ["GET"]


def test_download_stops_cleanly_on_throttling(hd_env):
    site = FakeSite(years=(2020, 2021), fail_post=429)
    client = httpx.Client(transport=httpx.MockTransport(site.handler))
    st = histdata.download("EURUSD", "2020-01-01", "2021-12-31", client=client, gate=_gate())
    assert "consecutive throttle signals" in st["stopped"]
    assert st["fetched"] == 0 and st["rows_written"] == 0
    posts = [m for m, _ in site.log if m == "POST"]
    assert len(posts) == 3  # first period only, three tries, then stop: no storm, no next period


def test_non_zip_answers_are_failures_and_repeated_failures_stop(hd_env):
    class Html(FakeSite):
        def handler(self, req):
            r = super().handler(req)
            if req.method == "POST":
                return httpx.Response(200, text="<html>Please wait</html>")
            return r

    site = Html(years=tuple(range(2010, 2021)))
    client = httpx.Client(transport=httpx.MockTransport(site.handler))
    st = histdata.download("EURUSD", "2010-01-01", "2020-12-31", client=client, gate=_gate())
    assert st["failed"] == histdata.MAX_CONSECUTIVE_FAILURES and "in a row failed" in st["stopped"]


def test_only_histdata_instruments_are_accepted(data_env):
    with pytest.raises(ValueError):
        histdata.download("EURUSD", "2021-01-01", "2021-01-02")  # legacy universe: dukascopy


def test_real_config_routes_index_cfds_to_histdata():
    insts = cfg.instruments()
    assert insts["US500"].vendor == "histdata" and insts["US500"].vendor_symbol == "SPXUSD"
    assert insts["USTEC"].vendor_symbol == "NSXUSD"
    assert insts["DE40"].vendor_symbol == "GRXEUR" and insts["UK100"].vendor_symbol == "UKXGBP"
    assert insts["JP225"].vendor_symbol == "JPXJPY"
    for s in ("US500", "USTEC", "DE40", "UK100", "JP225"):
        assert insts[s].bid_ask is False and cfg.cost_model(s).spread_bps > 0


@pytest.mark.network
def test_live_eurusd_year_form_and_zip(data_env, monkeypatch):
    patch_instruments(
        monkeypatch, EURUSD={"vendor": "histdata", "bid_ask": False, "vendor_symbol": "EURUSD"}
    )
    st = histdata.download("EURUSD", "2019-03-01", "2019-03-10", penalty=1.0, max_strikes=1)
    if st["stopped"] or st["failed"]:
        pytest.skip(f"vendor refused: {st['stopped']}")
    bars = store.load_bars("EURUSD", start="2019-03-01", end="2019-03-11")
    assert 5000 < len(bars) < 9000 and 1.0 < bars.bid_c[0] < 1.3
    # The weekly open must land at the real 17:00 New York time. 2019-03-03 is a winter Sunday
    # (22:00 UTC); 2019-03-10 is the day US clocks changed (21:00 UTC): the vendor stamps the
    # second open 16:00, the stamp rule must still put it at 21:00 UTC.
    opens = {}
    for t in bars.ts:
        d = dt.datetime.fromtimestamp(t / 1e9, dt.UTC)
        if d.weekday() == 6:
            opens.setdefault(d.date(), d)
    assert opens[dt.date(2019, 3, 3)].hour == 22 and opens[dt.date(2019, 3, 10)].hour == 21
