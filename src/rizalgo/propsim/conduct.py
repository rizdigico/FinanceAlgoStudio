"""Conduct checks: does a backtest's trade list respect a programme's behaviour rules?

These rules do not move the account balance, so they are checked on the trade list instead
of inside the simulator. Times come from the bar index: ``bar_ts`` holds bar OPEN times in
nanoseconds since the Unix epoch (UTC), and a trade's hold time is
``bar_ts[exit_i] - bar_ts[entry_i]``, so it is only known to bar resolution.

Checks
* min_hold: share of gross profit that comes from trades held under ``min_hold_seconds``
  against ``min_hold_profit_share`` (the largest share allowed; no share given = none allowed).
* orders_per_day: entries plus exits per UTC day against ``max_orders_per_day``. This is a
  lower bound on the firm's count, which also includes order modifications.
* weekend_holding: a position open at Saturday 12:00 UTC when weekend holding is not allowed.
* news_window: an entry or exit bar that overlaps ``news_ts +/- news_window_minutes``.
* ea_not_allowed: the programme bans automation outright.
* vps_not_allowed: reported as a warning; it cannot be checked from trades.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from rizalgo.core.types import NS_PER_DAY, NS_PER_SEC, Trades
from rizalgo.propsim.spec import ProgramSpec

_SATURDAY_NOON_OFFSET = 2 * NS_PER_DAY + NS_PER_DAY // 2  # 1970-01-03 12:00 UTC was a Saturday
_WEEK = 7 * NS_PER_DAY


@dataclass(frozen=True)
class Violation:
    rule: str
    severity: str  # "violation" or "warning"
    value: float  # what was measured
    limit: float  # what the programme allows
    count: int  # trades (or days) involved
    detail: str


def _bar_seconds(bar_ts: np.ndarray) -> float:
    if bar_ts.shape[0] < 2:
        return 0.0
    return float(np.median(np.diff(bar_ts))) / NS_PER_SEC


def check_conduct(
    trades: Trades,
    bar_ts: np.ndarray,
    spec: ProgramSpec,
    news_ts: np.ndarray | None = None,
) -> list[Violation]:
    """Return every conduct rule of ``spec`` that the trades break (empty list = clean)."""
    c = spec.conduct
    out: list[Violation] = []
    if c.ea_allowed is False:
        out.append(
            Violation(
                "ea_not_allowed",
                "violation",
                1.0,
                0.0,
                len(trades),
                f"{spec.firm} {spec.program} does not allow automated trading",
            )
        )
    if c.vps_allowed is False:
        out.append(
            Violation(
                "vps_not_allowed",
                "warning",
                float("nan"),
                float("nan"),
                0,
                "orders must not be sent from a VPS or remote server (cannot be checked "
                "from trades)",
            )
        )
    n = len(trades)
    if n == 0:
        return out
    bar_ts = np.asarray(bar_ts, dtype=np.int64)
    entry_i = np.asarray(trades.entry_i, dtype=np.int64)
    exit_i = np.asarray(trades.exit_i, dtype=np.int64)
    if entry_i.min() < 0 or exit_i.max() >= bar_ts.shape[0]:
        raise ValueError("trade indices fall outside bar_ts")
    t_in = bar_ts[entry_i]
    t_out = bar_ts[exit_i]
    pnl = np.asarray(trades.pnl, dtype=np.float64)

    # ---- minimum hold time ----
    if c.min_hold_seconds is not None and c.min_hold_seconds > 0:
        hold_s = (t_out - t_in) / NS_PER_SEC
        short = hold_s < c.min_hold_seconds
        gross = np.clip(pnl, 0.0, None)
        total = float(gross.sum())
        share = float(gross[short].sum()) / total if total > 0 else 0.0
        limit = 0.0 if c.min_hold_profit_share is None else c.min_hold_profit_share
        n_short = int(short.sum())
        if (share > limit) or (c.min_hold_profit_share is None and n_short > 0):
            out.append(
                Violation(
                    "min_hold",
                    "violation",
                    share,
                    limit,
                    n_short,
                    f"{share:.1%} of gross profit comes from {n_short} trades held under "
                    f"{c.min_hold_seconds:g}s (allowed {limit:.0%})",
                )
            )

    # ---- orders per day ----
    if c.max_orders_per_day is not None:
        days = np.concatenate([t_in, t_out]) // NS_PER_DAY
        uniq, counts = np.unique(days, return_counts=True)
        over = counts > c.max_orders_per_day
        if over.any():
            worst = int(counts.max())
            out.append(
                Violation(
                    "orders_per_day",
                    "violation",
                    float(worst),
                    float(c.max_orders_per_day),
                    int(over.sum()),
                    f"{int(over.sum())} day(s) exceed {c.max_orders_per_day} orders "
                    f"(worst: {worst} on day {int(uniq[int(counts.argmax())])})",
                )
            )

    # ---- weekend holding ----
    if c.weekend_holding_allowed is False:
        # first Saturday 12:00 UTC strictly after the entry
        k = (t_in - _SATURDAY_NOON_OFFSET) // _WEEK + 1
        next_sat = _SATURDAY_NOON_OFFSET + k * _WEEK
        held = t_out > next_sat
        if held.any():
            out.append(
                Violation(
                    "weekend_holding",
                    "violation",
                    float(held.sum()),
                    0.0,
                    int(held.sum()),
                    f"{int(held.sum())} position(s) were open across a weekend",
                )
            )

    # ---- news window ----
    if c.news_window_minutes is not None and news_ts is not None and len(news_ts) > 0:
        news = np.sort(np.asarray(news_ts, dtype=np.int64))
        w = int(c.news_window_minutes * 60 * NS_PER_SEC)
        bar_ns = int(_bar_seconds(bar_ts) * NS_PER_SEC)

        def hits(t: np.ndarray) -> np.ndarray:
            # the action happened somewhere in [t, t + bar); does it overlap [news-w, news+w]?
            j = np.searchsorted(news, t - w, side="left")
            j = np.minimum(j, news.shape[0] - 1)
            return (news[j] >= t - w) & (news[j] <= t + bar_ns + w)

        bad = hits(t_in) | hits(t_out)
        if bad.any():
            out.append(
                Violation(
                    "news_window",
                    "violation",
                    float(bad.sum()),
                    0.0,
                    int(bad.sum()),
                    f"{int(bad.sum())} trade(s) opened or closed within "
                    f"{c.news_window_minutes:g} min of a news release",
                )
            )
    return out
