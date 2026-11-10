from __future__ import annotations

import datetime as dt
import hashlib
import io
import zipfile

import numpy as np
import polars as pl
import pytest

from rizalgo.data import _http, binance, store

from .conftest import ns

HEADER = (
    "open_time,open,high,low,close,volume,close_time,quote_volume,count,"
    "taker_buy_volume,taker_buy_quote_volume,ignore\n"
)


def kline_csv(t0_ms: int, n: int, *, header: bool, unit: str = "ms", price: float = 100.0) -> bytes:
    mult = 1 if unit == "ms" else 1000
    rows = []
    for i in range(n):
        t = (t0_ms + i * 60_000) * mult
        o = price + i
        rows.append(
            f"{t},{o:.2f},{o + 2:.2f},{o - 3:.2f},{o + 1:.2f},{10 + i}.5,"
            f"{t + 59_999 * mult},{1000 + i},{5 + i},{4 + i},{400 + i},0"
        )
    return ((HEADER if header else "") + "\n".join(rows) + "\n").encode()


def zipped(name: str, data: bytes) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, data)
    return buf.getvalue()


T0 = 1_577_836_800_000  # 2020-01-01T00:00:00Z in ms


@pytest.mark.parametrize("header", [True, False])
@pytest.mark.parametrize("unit", ["ms", "us"])
def test_parse_klines_header_and_timestamp_units(header, unit):
    df = binance.parse_klines_csv(kline_csv(T0, 3, header=header, unit=unit))
    assert df.columns == list(store.COLUMNS)
    assert df.schema["ts"] == pl.Datetime("ns", "UTC")
    t = ns("2020-01-01T00:00:00")
    assert df["ts"].dt.epoch("ns").to_list() == [t, t + 60 * 10**9, t + 120 * 10**9]
    assert df["bid_open"].to_list() == [100.0, 101.0, 102.0]
    assert df["bid_high"].to_list() == [102.0, 103.0, 104.0]
    assert df["bid_low"].to_list() == [97.0, 98.0, 99.0]
    assert df["bid_close"].to_list() == [101.0, 102.0, 103.0]
    for k in ("open", "high", "low", "close"):
        assert df[f"ask_{k}"].to_list() == df[f"bid_{k}"].to_list()  # trade bars on both sides
    assert df["volume"].to_list() == [10.5, 11.5, 12.5]


def test_parse_klines_empty():
    assert binance.parse_klines_csv(b"").height == 0
    assert binance.parse_klines_csv(HEADER.encode()).height == 0


def test_ts_unit_detection_by_magnitude():
    assert binance.ts_unit_ns(1_577_836_800) == 10**9  # seconds
    assert binance.ts_unit_ns(1_577_836_800_000) == 10**6  # milliseconds
    assert binance.ts_unit_ns(1_735_689_600_000_000) == 10**3  # microseconds
    assert binance.ts_unit_ns(1_735_689_600_000_000_000) == 1  # nanoseconds


@pytest.mark.parametrize("header", [True, False])
def test_parse_funding(header):
    head = "calc_time,funding_interval_hours,last_funding_rate\n" if header else ""
    body = f"{head}{T0 + 7},8,0.00010000\n{T0 + 8 * 3_600_000},8,-0.00002500\n".encode()
    df = binance.parse_funding_csv(body)
    assert df.columns == ["ts", "rate"]
    t = ns("2020-01-01T00:00:00")
    assert df["ts"].dt.epoch("ns").to_list() == [t, t + 8 * 3600 * 10**9]  # ms jitter rounded off
    assert df["rate"].to_list() == [0.0001, -0.000025]


def test_checksum_and_unzip():
    csv = kline_csv(T0, 2, header=True)
    z = zipped("BTCUSDT-1m-2020-01.csv", csv)
    digest = hashlib.sha256(z).hexdigest()
    assert binance.verify_checksum(z, f"{digest}  BTCUSDT-1m-2020-01.zip\n") == digest
    with pytest.raises(binance.ChecksumError):
        binance.verify_checksum(z + b"x", f"{digest}  BTCUSDT-1m-2020-01.zip\n")
    with pytest.raises(binance.ChecksumError):
        binance.verify_checksum(z, "")
    assert binance.unzip_single(z) == csv


class FakeVision:
    def __init__(self):
        self.files: dict[str, bytes] = {}
        self.calls: list[str] = []

    def add(self, url: str, body: bytes, checksum: bool = True, bad_checksum: bool = False):
        self.files[url] = body
        if checksum:
            digest = "0" * 64 if bad_checksum else hashlib.sha256(body).hexdigest()
            self.files[url + ".CHECKSUM"] = f"{digest}  x.zip\n".encode()

    def __call__(self, client, url, backoff, max_tries=8):
        self.calls.append(url)
        if url in self.files:
            return _http.Fetch(200, self.files[url], 1)
        return _http.Fetch(404, b"", 1)


def test_download_monthly_files_funding_ledger(data_env, monkeypatch):
    fake = FakeVision()
    monkeypatch.setattr(binance, "fetch", fake)
    jan = kline_csv(T0, 5, header=False)
    feb_ms = T0 + 31 * 86_400_000
    feb = kline_csv(feb_ms, 4, header=True, unit="us", price=200.0)
    fake.add(binance.kline_month_url("BTCUSDT", 2020, 1), zipped("a.csv", jan))
    fake.add(binance.kline_month_url("BTCUSDT", 2020, 2), zipped("b.csv", feb), checksum=False)
    funding = f"calc_time,funding_interval_hours,last_funding_rate\n{T0},8,0.0001\n".encode()
    fake.add(binance.funding_month_url("BTCUSDT", 2020, 1), zipped("f.csv", funding))

    logs: list[str] = []
    # 2019-12 does not exist (before listing): skipped without falling back to daily files
    st = binance.download("BTCUSDT", "2019-12-01", "2020-02-29", log=logs.append)
    assert st["rows_written"] == 9 and st["funding_rows"] == 1
    assert st["files"] == 3 and st["checksum_verified"] == 2 and st["checksum_absent"] == 1
    assert not any("/daily/" in u for u in fake.calls)

    raw = store.read_frame("BTCUSDT")
    assert raw.height == 9
    assert raw["bid_open"].to_list() == raw["ask_open"].to_list()
    assert raw["ts"].dt.epoch("ns")[0] == ns("2020-01-01T00:00:00")
    assert raw["ts"].dt.epoch("ns")[5] == ns("2020-02-01T00:00:00")
    f = binance.load_funding("BTCUSDT")
    assert f.height == 1 and f["rate"][0] == 0.0001
    assert f.schema["ts"] == pl.Datetime("ns", "UTC")
    assert (data_env / "funding" / "BTCUSDT.parquet").exists()

    fake.calls.clear()
    st2 = binance.download("BTCUSDT", "2020-01-01", "2020-02-29")
    assert st2["files"] == 0 and st2["rows_written"] == 0 and st2["skipped"] == 3
    assert all("2020-02" in u and "fundingRate" in u for u in fake.calls)  # only the missing one
    assert binance.load_funding("ETHUSDT").height == 0


def test_download_falls_back_to_daily_files_for_recent_months(data_env, monkeypatch):
    fake = FakeVision()
    monkeypatch.setattr(binance, "fetch", fake)
    today = dt.datetime.now(dt.UTC).date()
    days = [today - dt.timedelta(days=k) for k in (3, 2, 1)]
    for d in days:
        t0 = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.UTC).timestamp() * 1000)
        fake.add(
            binance.kline_day_url("ETHUSDT", d), zipped("d.csv", kline_csv(t0, 3, header=True))
        )
    st = binance.download("ETHUSDT", days[0], None)
    assert st["rows_written"] == 9
    raw = store.read_frame("ETHUSDT")
    assert raw.height == 9
    assert not any(binance.kline_day_url("ETHUSDT", today) == u for u in fake.calls)


def test_download_bad_checksum_raises_and_stores_nothing(data_env, monkeypatch):
    fake = FakeVision()
    monkeypatch.setattr(binance, "fetch", fake)
    fake.add(
        binance.kline_month_url("BTCUSDT", 2020, 1),
        zipped("a.csv", kline_csv(T0, 5, header=False)),
        bad_checksum=True,
    )
    with pytest.raises(binance.ChecksumError):
        binance.download("BTCUSDT", "2020-01-01", "2020-01-31")
    assert store.read_frame("BTCUSDT").height == 0


def test_download_rejects_non_binance_symbol(data_env):
    with pytest.raises(ValueError):
        binance.download("EURUSD", "2020-01-01", "2020-01-31")


@pytest.mark.network
def test_live_one_month_checksum_verified(data_env):
    st = binance.download("BTCUSDT", "2020-01-01", "2020-01-31")
    assert st["rows_written"] == 31 * 1440 and st["checksum_verified"] >= 1
    bars = store.load_bars("BTCUSDT")
    assert len(bars) == 31 * 1440 and np.all(np.diff(bars.ts) == 60 * 10**9)
    assert 6000 < bars.bid_c[0] < 8000
