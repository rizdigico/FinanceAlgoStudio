"""Candidate E1: the gold "break-continuation basket".

Three independent researchers (families F1, F2, F3) each found the same gross effect in
discovery data: after a first close beyond a visible extreme, gold tends to keep going for the
rest of the session. No single expression of it reached the nomination bar. This basket holds
one expression from each line of work, chosen by one rule fixed before the basket was ever
evaluated: the family's best near-miss that was positive in all three discovery sub-periods
with at least 150 trades. Weights are equal risk (inverse discovery volatility), frozen below.

Build with `build()`; nothing here touches data.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from rizalgo.strategies.base import Ensemble
from rizalgo.strategies.events import EventStrategy

HERE = Path(__file__).resolve().parent.parent


def _load(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    if str(path.parent) not in sys.path:
        sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def members():
    """(label, strategy, params, bar size) for each member."""
    _load("g1_f1_setups", HERE / "F1-levels" / "setups.py")
    _load("g1_f2_setups", HERE / "F2-structure" / "setups.py")
    f3 = _load("g1_f3_strategies", HERE / "F3-trend-vol" / "strategies.py")

    orb = EventStrategy("f1_orb")
    orb_p = orb.params({"tz": "Europe/London", "start_hour": 8.0, "minutes": 30,
                        "trade_end_hour": 12.0, "mode": "break", "stop_mode": "range",
                        "max_hold_bars": 0, "flat_hour": 16.5, "rng_pd_min": 0.3})  # fmt: skip
    rn = EventStrategy("f1_round_event2")
    rn_p = rn.params({"event": "break", "dir": "with", "max_prior": 0, "max_trades_per_day": 2,
                      "levels": ["rn"], "step": 20.0, "step_offset": 0.0, "max_hold_bars": 0,
                      "flat_hour": 16.5, "stop_atr": 2.0, "bias_pw": 1})  # fmt: skip
    bos = EventStrategy("f2_bos", kind="bos", left=5, right=5, bias="1h", target_r=4.0)
    bos_p = bos.params()
    brk = f3.STRATEGIES["f3_break"]
    brk_p = brk.params({"ref": "prevday", "comp": "lowvol", "dirmode": 1, "e0": 27.0, "e1": 30.0})
    return [
        ("london_open_range_break", orb, orb_p, "5m"),
        ("round20_first_break_weekly_bias", rn, rn_p, "15m"),
        ("structure_break_1h_trend", bos, bos_p, "15m"),
        ("prevday_first_break_low_vol", brk, brk_p, "1h"),
    ]


# Equal-risk weights: 1 / (discovery daily volatility of each member), normalised to sum to 1.
# Computed once from discovery data (2015-2021) on 2026-11-10 and frozen.
WEIGHTS: dict[str, float] = {
    "london_open_range_break": 0.279,
    "round20_first_break_weekly_bias": 0.2017,
    "structure_break_1h_trend": 0.1627,
    "prevday_first_break_low_vol": 0.3565,
}


def build(weights: dict[str, float] | None = None) -> Ensemble:
    w = weights or WEIGHTS
    ms = members()
    if not w:
        w = {label: 1.0 / len(ms) for label, *_ in ms}
    return Ensemble([(s, p, w[label], f) for label, s, p, f in ms], name="g1_break_basket")
