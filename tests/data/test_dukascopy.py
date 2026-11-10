from __future__ import annotations

import datetime as dt
import lzma
import struct

import numpy as np
import pytest

from rizalgo.data import _http, dukascopy, store

from .conftest import ns


def bi5(records: list[tuple[int, int, int, int, int, float]]) -> bytes:
    """Encode (t, open, close, low, high, volume) records the way the vendor does."""
    raw = b"".join(struct.pack(">5if", *r) for r in records)
    return lzma.compress(raw, format=lzma.FORMAT_ALONE)


def test_candle_url_uses_zero_based_month():
    assert dukascopy.candle_url("EURUSD", dt.date(2024, 1, 5), "BID") == (
        "https://datafeed.dukascopy.com/datafeed/EURUSD/2024/00/05/BID_candles_min_1.bi5"
    )
    assert dukascopy.candle_url("USA500IDXUSD", dt.date(2023, 12, 31), "ASK").endswith(
        "/USA500IDXUSD/2023/11/31/ASK_candles_min_1.bi5"
    )


def test_decode_bi5_field_order_open_close_low_high():
    body = bi5(
        [(0, 109268, 109300, 109250, 109310, 12.5), (60, 109300, 109290, 109280, 109305, 0.0)]
    )
    rec = dukascopy.decode_bi5(body)
    assert len(rec) == 2
    assert rec["t"].tolist() == [0, 60]
    assert rec["open"].tolist() == [109268, 109300]
    assert rec["close"].tolist() == [109300, 109290]
    assert rec["low"].tolist() == [109250, 109280]
    assert rec["high"].tolist() == [109310, 109305]
    assert rec["vol"].tolist() == [12.5, 0.0]
    assert len(dukascopy.decode_bi5(b"")) == 0


def test_decode_bi5_rejects_corrupt_bodies():
    with pytest.raises(ValueError):
        dukascopy.decode_bi5(b"this is not lzma")
    with pytest.raises(ValueError):
        dukascopy.decode_bi5(lzma.compress(b"\x00" * 25, format=lzma.FORMAT_ALONE))


def test_build_frame_joins_sides_scales_and_drops_dead_minutes():
    day = dt.date(2024, 3, 13)
    bid = dukascopy.decode_bi5(
        bi5(
            [
                (0, 109268, 109300, 109250, 109310, 12.5),
                (60, 109300, 109300, 109300, 109300, 0.0),  # dead: zero volume both sides
                (120, 109300, 109300, 109300, 109300, 1.0),  # quiet but real: flat, volume > 0
                (180, 109300, 109320, 109290, 109330, 0.0),  # bid vol 0 but ask vol > 0: kept
            ]
        )
    )
    ask = dukascopy.decode_bi5(
        bi5(
            [
                (0, 109271, 109303, 109253, 109313, 7.5),
                (60, 109303, 109303, 109303, 109303, 0.0),
                (120, 109303, 109303, 109303, 109303, 2.0),
                (180, 109303, 109323, 109293, 109333, 3.0),
            ]
        )
    )
    df, info = dukascopy.build_frame([(day, bid, ask)], price_scale=100000)
    assert info == {"raw_minutes": 4, "dead_minutes": 1, "one_sided_days": 0}
    assert df.columns == list(store.COLUMNS)
    t0 = ns("2024-03-13T00:00:00")
    assert df["ts"].dt.epoch("ns").to_list() == [t0, t0 + 120 * 10**9, t0 + 180 * 10**9]
    first = df.row(0, named=True)
    assert first["bid_open"] == pytest.approx(1.09268)
    assert first["bid_high"] == pytest.approx(1.09310)
    assert first["bid_low"] == pytest.approx(1.09250)
    assert first["bid_close"] == pytest.approx(1.09300)
    assert first["ask_open"] == pytest.approx(1.09271)
    assert first["ask_high"] == pytest.approx(1.09313)
    assert first["ask_low"] == pytest.approx(1.09253)
    assert first["ask_close"] == pytest.approx(1.09303)
    assert first["volume"] == pytest.approx(20.0)
    assert df["volume"].to_list() == pytest.approx([20.0, 3.0, 3.0])


def test_build_frame_one_sided_and_empty_days():
    day = dt.date(2024, 3, 13)
    bid = dukascopy.decode_bi5(bi5([(0, 100, 100, 100, 100, 1.0)]))
    none = dukascopy.decode_bi5(b"")
    df, info = dukascopy.build_frame([(day, bid, none), (day, none, none)], price_scale=1000)
    assert df.height == 0 and info["one_sided_days"] == 1


class FakeServer:
    """Stands in for rizalgo.data._http.fetch: serves bodies by URL and counts requests."""

    def __init__(self):
        self.bodies: dict[str, bytes] = {}
        self.status: dict[str, list[int]] = {}
        self.calls: list[str] = []

    def __call__(self, client, url, backoff, max_tries=8):
        self.calls.append(url)
        queue = self.status.get(url)
        if queue:
            code = queue.pop(0)
            if code != 200:
                return _http.Fetch(code, b"", max_tries, f"HTTP {code}")
        if url in self.bodies:
            return _http.Fetch(200, self.bodies[url], 1)
        return _http.Fetch(404, b"", 1)


def _day_records(base: int, live: range) -> list[tuple[int, int, int, int, int, float]]:
    out = []
    for m in range(1440):
        p = base + m
        vol = 1.5 if m in live else 0.0
        out.append((m * 60, p, p + 1, p - 2, p + 3, vol) if vol else (m * 60, p, p, p, p, 0.0))
    return out


def test_download_builds_bars_is_resumable_and_retries_failures(data_env, monkeypatch):
    fake = FakeServer()
    monkeypatch.setattr(dukascopy, "fetch", fake)
    d1, d2, d3, d4 = (dt.date(2021, 2, d) for d in (1, 2, 3, 4))
    for day, base in ((d1, 110000), (d2, 111000)):
        fake.bodies[dukascopy.candle_url("EURUSD", day, "BID")] = bi5(
            _day_records(base, range(600))
        )
        fake.bodies[dukascopy.candle_url("EURUSD", day, "ASK")] = bi5(
            _day_records(base + 10, range(600))
        )
    # d3: no file at all (404). d4: BID fails with 503 on the first run, fine on the second.
    fake.bodies[dukascopy.candle_url("EURUSD", d4, "BID")] = bi5(_day_records(112000, range(60)))
    fake.bodies[dukascopy.candle_url("EURUSD", d4, "ASK")] = bi5(_day_records(112010, range(60)))
    fake.status[dukascopy.candle_url("EURUSD", d4, "BID")] = [503]

    logs: list[str] = []
    st = dukascopy.download("EURUSD", "2021-02-01", "2021-02-04", workers=2, log=logs.append)
    assert st["fetched"] == 5 and st["empty"] == 2 and st["failed"] == 1
    assert len(fake.calls) == 8
    assert st["one_sided_days"] == 1  # d4 has ASK only so far
    assert st["rows_written"] == 1200 and st["dead_minutes"] == 2 * 840
    assert logs and "2021-02" in logs[0]
    raw = data_env / "raw" / "dukascopy" / "EURUSD" / "2021" / "02"
    assert (raw / "01_BID.bi5").exists() and (raw / "02_ASK.bi5").exists()
    assert (raw / "03_BID.empty").exists() and (raw / "03_ASK.empty").exists()
    assert not (raw / "04_BID.bi5").exists() and not (raw / "04_BID.empty").exists()

    bars = store.load_bars("EURUSD")
    assert len(bars) == 1200
    assert bars.ts[0] == ns("2021-02-01T00:00:00") and bars.ts[-1] == ns("2021-02-02T09:59:00")
    assert bars.bid_o[0] == pytest.approx(1.10000) and bars.ask_o[0] == pytest.approx(1.10010)
    assert bars.bid_h[0] == pytest.approx(1.10003) and bars.bid_l[0] == pytest.approx(1.09998)
    assert bars.bid_c[0] == pytest.approx(1.10001)
    assert np.all(bars.volume == 3.0)

    # rerun: only the failed file is requested again, and the month is rebuilt with day 4
    fake.calls.clear()
    st2 = dukascopy.download("EURUSD", "2021-02-01", "2021-02-04", workers=2)
    assert fake.calls == [dukascopy.candle_url("EURUSD", d4, "BID")]
    assert st2["cached"] == 7 and st2["fetched"] == 1 and st2["failed"] == 0
    assert len(store.load_bars("EURUSD")) == 1260

    # third run: nothing to fetch, nothing rebuilt
    fake.calls.clear()
    st3 = dukascopy.download("EURUSD", "2021-02-01", "2021-02-04", workers=2)
    assert fake.calls == [] and st3["months_built"] == 0 and st3["cached"] == 8

    # the store can be rebuilt from the raw cache alone
    for p in (data_env / "bars" / "EURUSD" / "1m").glob("*.parquet"):
        p.unlink()
    assert dukascopy.rebuild("EURUSD") == 1260
    assert len(store.load_bars("EURUSD")) == 1260


def test_download_never_requests_today_and_skips_recent_empty_markers(data_env, monkeypatch):
    fake = FakeServer()
    monkeypatch.setattr(dukascopy, "fetch", fake)
    today = dt.datetime.now(dt.UTC).date()
    start = today - dt.timedelta(days=1)
    dukascopy.download(
        "EURUSD", start, today + dt.timedelta(days=5), workers=1, skip_saturdays=False
    )
    assert sorted(fake.calls) == sorted(
        dukascopy.candle_url("EURUSD", start, s) for s in ("BID", "ASK")
    )
    # yesterday returned 404 but is too recent to be marked permanently empty
    assert not dukascopy.empty_marker("EURUSD", start, "BID").exists()


def test_download_rejects_non_dukascopy_symbol(data_env):
    with pytest.raises(ValueError):
        dukascopy.download("BTCUSDT", "2021-01-01", "2021-01-02")


def test_backoff_escalates_once_per_burst_and_decays():
    b = _http.Backoff(base=10.0, cap=100.0)
    first = b.hit()
    assert 7.5 <= first <= 12.5 and b.level == 1
    again = b.hit()  # same burst: no escalation
    assert b.level == 1 and again <= first
    assert b.hits == 2
    b._until = 0.0  # pretend the pause has elapsed
    second = b.hit()
    assert b.level == 2 and 15.0 <= second <= 25.0
    b._until = 0.0
    b.ok()
    assert b.level == 1


@pytest.mark.network
def test_live_one_day_eurusd(data_env):
    # polite mode with an immediate stop: the vendor answers 429 to this machine at the moment
    # (see data/README.md), and this test must neither hammer it nor sit in back-off.
    st = dukascopy.download(
        "EURUSD", "2024-03-13", "2024-03-13", polite=True, delay=1.5, penalty=1.0, max_strikes=1
    )
    if st["failed"] or st["stopped"]:
        pytest.skip("vendor throttled the request")
    bars = store.load_bars("EURUSD")
    assert 1300 < len(bars) <= 1440
    assert 1.0 < bars.bid_c[0] < 1.2 and np.all(bars.ask_c >= bars.bid_c)


def test_saturdays_are_skipped_by_default(data_env, monkeypatch):
    fake = FakeServer()
    monkeypatch.setattr(dukascopy, "fetch", fake)
    # 2021-02-05 is a Friday, 06 a Saturday, 07 a Sunday
    dukascopy.download("EURUSD", "2021-02-05", "2021-02-07", workers=1)
    days = sorted({u.split("/")[-2] for u in fake.calls})
    assert days == ["05", "07"] and len(fake.calls) == 4
    fake.calls.clear()
    dukascopy.download("GBPUSD", "2021-02-05", "2021-02-07", workers=1, skip_saturdays=False)
    assert len(fake.calls) == 6


def test_oldest_first_month_order(data_env, monkeypatch):
    fake = FakeServer()
    monkeypatch.setattr(dukascopy, "fetch", fake)
    dukascopy.download("EURUSD", "2021-01-29", "2021-02-01", workers=1, newest_first=False)
    months = [u.split("/")[-3] for u in fake.calls]
    assert months[0] == "00" and months[-1] == "01"
    fake.calls.clear()
    dukascopy.download("GBPUSD", "2021-01-29", "2021-02-01", workers=1)
    assert [u.split("/")[-3] for u in fake.calls][0] == "01"
