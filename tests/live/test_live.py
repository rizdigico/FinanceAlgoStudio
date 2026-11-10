import pytest

from rizalgo.live.broker import Fill, Order, PaperBroker
from rizalgo.live.reconcile import reconcile


def test_paper_broker_round_trip():
    b = PaperBroker(balance=1000.0)
    b.place(Order("X", 10))
    b.on_quote("X", 1, 99.9, 100.1)
    assert b.positions() == {"X": 10}
    b.on_quote("X", 2, 101.9, 102.1)
    assert b.equity() == pytest.approx(1000 + (101.9 - 100.1) * 10)
    b.place(Order("X", -10))
    b.on_quote("X", 3, 101.9, 102.1)
    assert b.positions() == {} and b.balance == pytest.approx(1018.0)
    assert len(b.fills()) == 2


def test_reconcile_flags_excess_slippage_and_missing_fills():
    bt = [Fill("X", i * 60_000_000_000, 1 if i % 2 == 0 else -1, 100.0) for i in range(40)]
    live_ok = [
        Fill(f.symbol, f.ts + 2_000_000_000, f.qty, f.price + 0.01 * (1 if f.qty > 0 else -1))
        for f in bt
    ]
    r = reconcile(live_ok, bt, modelled_slippage=0.02)
    assert r.ok and r.trade_match == 1.0 and r.mean_slippage == pytest.approx(0.01)
    assert r.mean_delay_s == pytest.approx(2.0)
    r2 = reconcile(live_ok, bt, modelled_slippage=0.005)
    assert not r2.ok and "slippage" in r2.notes[0]
    r3 = reconcile(live_ok[:32], bt, modelled_slippage=0.02)
    assert not r3.ok and r3.trade_match == pytest.approx(0.8)
