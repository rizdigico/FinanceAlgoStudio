"""Candidate E2: two unrelated gold effects at equal risk.

Member A (family F4): long gold through CPI and FOMC-decision days (an announcement premium).
Member B (family F5): break-continuation events taken only on high-forecast-volatility days
and closed by 14:00 New York.

Each was its family's closest cell and fell just short of the nomination bar alone (discovery
timing Sharpe 1.03 and 0.94). They rest on different mechanisms. The composition was fixed
before the pair was evaluated together. Weights are equal risk, frozen below.
"""

from __future__ import annotations

import sys
from pathlib import Path

from rizalgo.strategies.base import Ensemble
from rizalgo.strategies.events import EventStrategy

HERE = Path(__file__).resolve().parent.parent


def members():
    for sub in ("F4-news-cross", "F5-ml"):
        p = str(HERE / sub)
        if p not in sys.path:
            sys.path.insert(0, p)
    import f4_strats
    import f5lib  # noqa: F401  (registers the setup)

    rel = f4_strats.STRATEGIES["f4_release4"]
    rel_p = rel.params(
        {"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "end_L": 40.5, "side": 1}
    )
    har = EventStrategy("f5_meta2")
    har_p = har.params({"model": "rule", "rule_feat": "har_over_atrd", "rule_sign": 1.0,
                        "top_frac": 0.25, "flat_hour": 14.0})  # fmt: skip
    return [
        ("release_day_long_cpi_fomc", rel, rel_p, "15m"),
        ("high_vol_break_continuation", har, har_p, "15m"),
    ]


# Equal risk: 1 / (discovery daily volatility), normalised. Computed once on 2015-2021 data
# on 2026-11-10 and frozen.
WEIGHTS: dict[str, float] = {
    "release_day_long_cpi_fomc": 0.4217,
    "high_vol_break_continuation": 0.5783,
}


def build(weights: dict[str, float] | None = None) -> Ensemble:
    w = weights or WEIGHTS
    ms = members()
    if not w:
        w = {label: 1.0 / len(ms) for label, *_ in ms}
    return Ensemble(
        [(s, p, w[label], f) for label, s, p, f in ms], name="g1_e2_premium_plus_continuation"
    )
