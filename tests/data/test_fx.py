from __future__ import annotations

import numpy as np
import pytest

from rizalgo.core.types import BarData, Instrument
from rizalgo.data import fx, lockbox, store
from rizalgo.data.lockbox import LockboxError
from rizalgo.engine.backtest import quote_to_account

from .conftest import make_frame, ns

H = 3600 * 10**9


def test_usd_per_direct_pair_uses_hourly_open_mid(data_env):
    df = make_frame("2022-03-01T00:00:00", 180, price=1.10, spread=0.0002)
    store.write_bars("EURUSD", df)
    ts, rate = fx.usd_per("EUR")
    np.testing.assert_array_equal(ts, ns("2022-03-01T00:00:00") + np.arange(3) * H)
    mid_open = 0.5 * (df["bid_open"] + df["ask_open"]).to_numpy()
    np.testing.assert_allclose(rate, mid_open[[0, 60, 120]], rtol=1e-12)
    assert rate.dtype == np.float64 and ts.dtype == np.int64


def test_usd_per_inverted_pairs(data_env):
    store.write_bars("USDJPY", make_frame("2022-03-01T00:00:00", 120, price=150.0, spread=0.01))
    store.write_bars("USDCHF", make_frame("2022-03-01T00:00:00", 120, price=0.9, spread=0.0002))
    ts, rate = fx.usd_per("jpy")
    assert len(ts) == 2
    assert rate[0] == pytest.approx(1 / 150.0, rel=1e-9)
    _, chf = fx.usd_per("CHF")
    assert chf[0] == pytest.approx(1 / 0.9, rel=1e-9)


def test_usd_and_unknown_currency(data_env):
    ts, rate = fx.usd_per("USD")
    assert rate.tolist() == [1.0] and len(ts) == 1
    with pytest.raises(KeyError):
        fx.usd_per("SEK")
    with pytest.raises(LookupError):
        fx.usd_per("GBP")  # no GBPUSD stored


def test_usd_per_respects_lockbox(data_env):
    store.write_bars("EURUSD", make_frame("2024-06-30T00:00:00", 2 * 1440))
    ts, _ = fx.usd_per("EUR")
    assert ts.max() < lockbox.lockbox_start_ns() and len(ts) == 24
    with pytest.raises(LockboxError):
        fx.usd_per("EUR", unlock="bogus")
    token = lockbox.unlock(["DE40"], "cfg", "score DE40 in the lockbox")
    ts2, _ = fx.usd_per("EUR", unlock=token)
    assert len(ts2) == 48 and ts2.max() >= lockbox.lockbox_start_ns()


def test_usd_per_plugs_into_engine_quote_to_account(data_env):
    store.write_bars("EURUSD", make_frame("2022-03-01T00:00:00", 180, price=1.10, spread=0.0))
    inst = Instrument("DE40", "index", "dukascopy", "DEUIDXEUR", tick_size=0.01, quote_ccy="EUR")
    t = ns("2022-03-01T00:00:00") + np.array([0, 30, 60, 119, 125, 400]) * 60 * 10**9
    p = np.full(len(t), 15000.0)
    bars = BarData.from_mid("DE40", "1m", t, p, p, p, p)
    q = quote_to_account(bars, inst, fx.usd_per)
    ts, rate = fx.usd_per("EUR")
    np.testing.assert_allclose(q, [rate[0], rate[0], rate[1], rate[1], rate[2], rate[2]])
