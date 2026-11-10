"""Prefix-invariance (causality) test for the F1 setups on REAL discovery bars (5m and 1h).

A setup is causal if its arrays on a truncated series equal the prefix of its arrays on the full
series. For each setup and a set of parameter variants (covering every filter and event type) we
compute on two slices of discovery data and on truncations at awkward cut points (mid higher-
timeframe bucket, mid session), and compare every array NaN-aware. Also reports how many signals
each variant fires so a vacuous pass (no events) is visible. Discovery data only.

Run:  .venv/bin/python missions/g1-xauusd/F1-levels/check_causality.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import setups as S  # noqa: E402,F401  (registers the setups)

from rizalgo import lab  # noqa: E402
from rizalgo.strategies.base import Context  # noqa: E402
from rizalgo.strategies.events import SETUPS  # noqa: E402

VARIANTS = [
    ("f1_level_event", {"levels": ["pd"], "event": "break", "dir": "with", "min_exc_atr": 0.2}),
    ("f1_level_event", {"levels": ["pd", "pw"], "event": "sweep", "dir": "against",
                        "stop_mode": "bar", "max_prior": 1}),
    ("f1_level_event", {"levels": ["pw"], "event": "break", "dir": "against", "stop_mode": "level"}),
    ("f1_level_event", {"levels": ["asia", "ldn"], "event": "sweep", "dir": "against",
                        "sess_start": 2.0, "sess_end": 11.0, "stop_mode": "level"}),
    ("f1_level_event", {"levels": ["pm"], "event": "approach", "dir": "against"}),
    ("f1_level_event", {"levels": ["swing"], "event": "break", "dir": "with", "min_prior": 0,
                        "sw_left": 2, "sw_right": 2}),
    ("f1_level_event", {"levels": ["eq"], "event": "sweep", "dir": "against", "stop_mode": "bar",
                        "eq_tol_atr": 0.5}),
    ("f1_level_event", {"levels": ["pd"], "event": "break", "dir": "with", "confl_min": 1,
                        "confl_tol_atr": 6.0, "confl_round": 50.0}),
    ("f1_level_event", {"levels": ["pd"], "event": "sweep", "dir": "against", "bias_pd": 1,
                        "bias_pw": -1, "trend_dir": 1, "vr_lo": 0.8, "vr_hi": 2.0,
                        "er_len": 12, "er_min": 0.1, "pos_ref": "wk", "pos_lo": 0.0,
                        "pos_hi": 1.0}),
    ("f1_level_event", {"levels": ["pd"], "event": "sweep", "dir": "against", "pos_ref": "pd"}),
    ("f1_level_event", {"levels": ["pw"], "event": "break", "dir": "with", "pos_ref": "dd"}),
    ("f1_round_event", {"step": 10.0, "event": "sweep", "dir": "against", "min_exc_atr": 0.1}),
    ("f1_round_event", {"step": 50.0, "event": "break", "dir": "with", "max_prior": 0,
                        "stop_mode": "level"}),
    ("f1_round_event", {"step": 50.0, "event": "approach", "dir": "against", "min_prior": 1}),
    ("f1_level_event2", {"levels": ["pd", "pw"], "event": "pierce", "dir": "with",
                         "min_exc_atr": 0.1}),
    ("f1_level_event2", {"levels": ["pdx"], "plc_frac": -0.25, "event": "break", "dir": "with"}),
    ("f1_level_event2", {"levels": ["pdx"], "plc_frac": 0.25, "event": "pierce", "dir": "with"}),
    ("f1_round_event2", {"step": 50.0, "step_offset": 17.0, "event": "break", "dir": "with",
                         "max_prior": 0}),
    ("f1_round_event2", {"step": 25.0, "step_offset": 0.0, "event": "pierce", "dir": "with"}),
    ("f1_leg_wrap", {"base": "f1_orb", "leg": "short", "tz": "Europe/London", "start_hour": 8.0,
                     "minutes": 30, "trade_end_hour": 12.0, "rng_pd_min": 0.25}),
    ("f1_leg_wrap", {"base": "f1_round_event", "leg": "long", "step": 50.0, "max_prior": 0}),
    ("f1_asia_range", {"mode": "break"}),
    ("f1_asia_range", {"mode": "break", "cross": True, "rank_lo": 0.5, "stop_mode": "mid"}),
    ("f1_asia_range", {"mode": "fail", "stop_mode": "ext", "rank_hi": 0.4}),
    ("f1_asia_range", {"mode": "fade", "stop_mode": "bar"}),
    ("f1_orb", {"mode": "break"}),
    ("f1_orb", {"mode": "fail", "stop_mode": "ext", "ovn_dir": 1, "ovn_thr": 0.1,
                "rng_pd_min": 0.05}),
    ("f1_orb", {"mode": "fade", "tz": "Europe/London", "start_hour": 8.0, "minutes": 30,
                "trade_end_hour": 11.0, "stop_mode": "bar", "pos_ref": "pd"}),
    ("f1_orb", {"mode": "break", "tz": "America/New_York", "start_hour": 8.5, "minutes": 15,
                "trade_end_hour": 11.0, "ovn_dir": -1}),
]


def _same(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if a.dtype.kind == "f":
        return np.array_equal(a, b, equal_nan=True)
    return np.array_equal(a, b)


def _arrays(su):
    out = {}
    for k in ("long", "short", "stop_long", "stop_short", "entry_long", "entry_short"):
        v = getattr(su, k)
        if v is not None:
            out[k] = v
    return out


def run(freq: str, sl: slice, cuts: list[int], variants=VARIANTS) -> tuple[int, int]:
    prov = lab.discovery_provider("g1-xauusd")
    md = prov.dev("XAUUSD", freq)
    bars = md.bars.slice(sl.start, sl.stop)
    q2a = md.q2a[sl]
    fails = checks = 0
    for name, over in variants:
        spec = SETUPS[name]
        p = {**spec.defaults, **over}
        ctx = Context(md.inst, q2a, capital=100_000.0, aux={})
        full = _arrays(spec.fn(bars, ctx, p))
        sig = int(full["long"].sum() + full["short"].sum())
        bad = []
        for k in cuts:
            ctx_k = Context(md.inst, q2a[:k], capital=100_000.0, aux={})
            part = _arrays(spec.fn(bars.slice(0, k), ctx_k, p))
            for key, arr in part.items():
                checks += 1
                if not _same(arr, full[key][:k]):
                    bad.append((k, key))
        status = "OK " if not bad else "FAIL"
        fails += bool(bad)
        print(f"  {status} {name:16s} signals={sig:5d} {over}" + (f"  BAD={bad[:3]}" if bad else ""))
    return fails, checks


if __name__ == "__main__":
    tot_f = tot_c = 0
    # 5m: one slice in 2015-16 (about 105 days) and one in 2019 around the US/UK DST changes
    for label, freq, sl, cuts in [
        ("5m 2015-16", "5m", slice(2000, 32000), [9001, 14003, 20011, 26417, 29999]),
        ("5m 2019", "5m", slice(300000, 330000), [7777, 13001, 18433, 24001, 29111]),
        ("1h 2017-18", "1h", slice(8000, 20000), [3001, 5555, 8111, 11003]),
    ]:
        print(label)
        f, c = run(freq, sl, cuts)
        tot_f += f
        tot_c += c
    print(f"\nvariants failing: {tot_f}; array comparisons: {tot_c}")
    sys.exit(1 if tot_f else 0)
