"""Conduct checks fire on planted violations and stay quiet otherwise."""

from __future__ import annotations

import numpy as np
import pytest

from rizalgo.core.types import NS_PER_SEC, Trades
from rizalgo.propsim.conduct import check_conduct

from .helpers import dd, phase, spec

MIN = 60 * NS_PER_SEC
# Monday 2026-11-02 00:00 UTC, three weeks of one-minute bars
T0 = int(np.datetime64("2026-11-02T00:00:00", "ns").astype(np.int64))
N_BARS = 3 * 7 * 1440
BAR_TS = T0 + np.arange(N_BARS, dtype=np.int64) * MIN


def bar(day: int, hh: int = 0, mm: int = 0) -> int:
    """Bar index of ``day`` days after Monday 2026-11-02 at hh:mm UTC."""
    return day * 1440 + hh * 60 + mm


def trades(entries, exits, pnl) -> Trades:
    n = len(entries)
    z = np.zeros(n)
    return Trades(
        entry_i=np.asarray(entries, dtype=np.int64),
        exit_i=np.asarray(exits, dtype=np.int64),
        side=np.ones(n),
        qty=np.ones(n),
        entry_px=z,
        exit_px=z,
        pnl=np.asarray(pnl, dtype=np.float64),
        costs=z,
        mae=z,
        mfe=z,
        reason=np.zeros(n, dtype=np.int8),
    )


def with_conduct(**conduct):
    return spec(phases=[phase(0.1, dd())], conduct=conduct)


def rules(violations):
    return {v.rule for v in violations}


def test_calendar_assumption():
    assert np.datetime64(T0, "ns").astype("datetime64[D]").astype(object).weekday() == 0


def test_clean_trades_raise_nothing():
    s = with_conduct(
        min_hold_seconds=300,
        min_hold_profit_share=0.5,
        max_orders_per_day=10,
        weekend_holding_allowed=False,
        news_window_minutes=5,
        ea_allowed=True,
    )
    t = trades(
        [bar(0, 9), bar(1, 9), bar(2, 9)],
        [bar(0, 10), bar(1, 11), bar(2, 12)],
        [100.0, 80.0, -30.0],
    )
    news = np.array([T0 + 3 * 1440 * MIN + 12 * 60 * MIN], dtype=np.int64)  # Thursday 12:00
    assert check_conduct(t, BAR_TS, s, news_ts=news) == []


def test_empty_trade_list_is_clean():
    s = with_conduct(min_hold_seconds=300, max_orders_per_day=5)
    assert check_conduct(trades([], [], []), BAR_TS, s) == []


def test_short_hold_profit_share_fires():
    s = with_conduct(min_hold_seconds=300, min_hold_profit_share=0.5)
    # 90 of 100 gross profit comes from trades held a single minute
    t = trades(
        [bar(0, 9), bar(0, 11), bar(0, 13)],
        [bar(0, 9, 1), bar(0, 11, 1), bar(0, 14)],
        [50.0, 40.0, 10.0],
    )
    v = check_conduct(t, BAR_TS, s)
    assert rules(v) == {"min_hold"}
    assert v[0].value == pytest.approx(0.9) and v[0].limit == 0.5 and v[0].count == 2
    # the same two short trades are fine when they are a small part of the profit
    t = trades(
        [bar(0, 9), bar(0, 11), bar(0, 13)],
        [bar(0, 9, 1), bar(0, 11, 1), bar(0, 14)],
        [5.0, 5.0, 90.0],
    )
    assert check_conduct(t, BAR_TS, s) == []
    # losses on short trades do not count towards the share (gross profit only)
    t = trades([bar(0, 9), bar(0, 13)], [bar(0, 9, 1), bar(0, 14)], [-500.0, 90.0])
    assert check_conduct(t, BAR_TS, s) == []


def test_short_hold_without_a_share_allowance_is_always_a_violation():
    s = with_conduct(min_hold_seconds=300)
    t = trades([bar(0, 9)], [bar(0, 9, 1)], [-5.0])
    assert rules(check_conduct(t, BAR_TS, s)) == {"min_hold"}


def test_orders_per_day_fires():
    s = with_conduct(max_orders_per_day=10)
    ok = trades([bar(0, 9 + i) for i in range(5)], [bar(0, 9 + i, 5) for i in range(5)], [1.0] * 5)
    assert check_conduct(ok, BAR_TS, s) == []  # 10 orders
    bad = trades([bar(0, 8 + i) for i in range(6)], [bar(0, 8 + i, 5) for i in range(6)], [1.0] * 6)
    v = check_conduct(bad, BAR_TS, s)
    assert rules(v) == {"orders_per_day"}
    assert v[0].value == 12 and v[0].limit == 10 and v[0].count == 1


def test_weekend_holding_fires():
    s = with_conduct(weekend_holding_allowed=False)
    # Friday 20:00 -> Monday 01:00 crosses Saturday noon
    t = trades([bar(4, 20)], [bar(7, 1)], [10.0])
    v = check_conduct(t, BAR_TS, s)
    assert rules(v) == {"weekend_holding"} and v[0].count == 1
    # Friday 20:00 -> Friday 21:00 and a Sunday-evening trade are fine
    t = trades([bar(4, 20), bar(6, 22)], [bar(4, 21), bar(7, 2)], [10.0, 10.0])
    assert check_conduct(t, BAR_TS, s) == []
    # allowed explicitly (or unknown): never flagged
    assert (
        check_conduct(
            trades([bar(4, 20)], [bar(7, 1)], [1.0]),
            BAR_TS,
            with_conduct(weekend_holding_allowed=True),
        )
        == []
    )
    assert check_conduct(trades([bar(4, 20)], [bar(7, 1)], [1.0]), BAR_TS, with_conduct()) == []


def test_news_window_fires_on_entry_and_exit():
    s = with_conduct(news_window_minutes=5)
    news = np.array([T0 + bar(2, 12, 30) * MIN], dtype=np.int64)  # Wednesday 12:30
    near_entry = trades([bar(2, 12, 28)], [bar(2, 15)], [1.0])
    near_exit = trades([bar(2, 9)], [bar(2, 12, 34)], [1.0])
    far = trades([bar(2, 9)], [bar(2, 14)], [1.0])
    just_outside = trades(
        [bar(2, 12, 20)], [bar(2, 12, 23)], [1.0]
    )  # bar ends 12:24, news-5 = 12:25
    assert rules(check_conduct(near_entry, BAR_TS, s, news_ts=news)) == {"news_window"}
    assert rules(check_conduct(near_exit, BAR_TS, s, news_ts=news)) == {"news_window"}
    assert check_conduct(far, BAR_TS, s, news_ts=news) == []
    assert check_conduct(just_outside, BAR_TS, s, news_ts=news) == []
    # no calendar supplied: nothing to check
    assert check_conduct(near_entry, BAR_TS, s) == []


def test_ea_ban_and_vps_warning():
    s = with_conduct(ea_allowed=False, vps_allowed=False)
    t = trades([bar(0, 9)], [bar(0, 10)], [1.0])
    v = {x.rule: x for x in check_conduct(t, BAR_TS, s)}
    assert v["ea_not_allowed"].severity == "violation"
    assert v["vps_not_allowed"].severity == "warning"
    # both are reported even with no trades
    assert rules(check_conduct(trades([], [], []), BAR_TS, s)) == {
        "ea_not_allowed",
        "vps_not_allowed",
    }


def test_trade_indices_outside_the_bar_index_are_rejected():
    s = with_conduct(max_orders_per_day=5)
    with pytest.raises(ValueError):
        check_conduct(trades([0], [N_BARS], [1.0]), BAR_TS, s)
