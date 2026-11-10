"""Causality and logic checks for the F2 setups (run before any ledger scan).

1. Hand-built micro cases for the zone kernel (touch, first-touch-only, mid trigger, fill,
   failure, confirmation, age).
2. Prefix invariance: every Setup array computed on the full series must equal the one computed
   on a truncation, on the common prefix, for cuts chosen at random (so many fall in the middle
   of a 1h / 4h / daily bucket). Run on synthetic gold-like bars (tests/features/synth.py) and on
   a slice of the discovery bars. The placebo is excluded (it is a null reference, not causal).

Usage: .venv/bin/python missions/g1-xauusd/F2-structure/check_causality.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import setups as S  # noqa: E402
from rizalgo.strategies.events import MGMT_DEFAULTS, SETUPS  # noqa: E402
from tests.features.synth import make_bars  # noqa: E402


def micro() -> None:
    E = np.empty
    # bullish zone [98, 100] created at bar 0 (close 101)
    h = np.array([101.5, 102.0, 101.0, 100.6, 101.8, 99.5])
    l = np.array([100.5, 100.8, 99.7, 99.9, 100.5, 97.0])
    c = np.array([101.0, 101.5, 100.3, 100.4, 101.5, 97.5])
    ev = (np.array([0]), np.array([1], np.int8), np.array([100.0]), np.array([98.0]), np.array([np.nan]))
    out = S._zone_kernel(h, l, c, *ev, 100, 8, 0.0, True, 0)
    bl_e, bl_age, cf_dir, fl_dir = out[0], out[4], out[10], out[14]
    assert bl_e[0] == 100.0 and bl_age[0] == 0, "offered at the creation close"
    assert bl_e[1] == 100.0 and bl_age[1] == 1
    assert np.isnan(bl_e[2]) and bl_age[2] == -1, "first touch (low 99.7 <= 100) removes it"
    # first_touch_only only stops OFFERING the limit; failure tracking continues:
    # failure at bar 5 (close 97.5 < 98) -> short signal
    assert fl_dir[5] == -1 and cf_dir.sum() == 0
    assert out[14][5] == -1 and out[15][5] == 100.0 and out[16][5] == 98.0
    # reuse mode: touched but not filled zone is still offered when price is above the top again
    out = S._zone_kernel(h, l, c, *ev, 100, 8, 0.0, False, 0)
    assert out[4][4] == 4 and out[0][4] == 100.0, "reuse: offered again at bar 4"
    # mid trigger: entry level 99 is offered until a low reaches 99 (bar 5 only here)
    out = S._zone_kernel(h, l, c, *ev, 100, 8, 0.5, True, 0)
    assert out[0][2] == 99.0 and out[4][2] == 2, "mid not reached at bar 2 (low 99.7)"
    # confirmation: touch bar closing above the top (confirm_bars=1)
    h2 = np.array([101.5, 102.0, 101.0])
    l2 = np.array([100.5, 100.8, 99.8])
    c2 = np.array([101.0, 101.5, 100.5])
    out = S._zone_kernel(h2, l2, c2, *ev, 100, 8, 0.0, True, 1)
    assert out[10][2] == 1 and out[11][2] == 100.0 and out[12][2] == 98.0 and out[13][2] == 99.8
    # touch bar closes inside the zone: no confirmation with window 1
    c3 = np.array([101.0, 101.5, 99.4])
    out = S._zone_kernel(h2, l2, c3, *ev, 100, 8, 0.0, True, 1)
    assert out[10][2] == 0
    # touch event: first touch bar of a surviving zone (bar 2 low 99.7), once
    out = S._zone_kernel(h, l, c, *ev, 100, 8, 0.0, True, 0)
    assert out[17][2] == 1 and out[18][2] == 100.0 and out[19][2] == 98.0 and out[20][2] == 99.7
    assert out[17][3] == 0 and out[17][4] == 0, "touch fires once"
    # age: dead after max_age
    out = S._zone_kernel(h, l, c, *ev, 0, 8, 0.0, True, 0)
    assert out[4][1] == -1, "max_age 0: gone from bar 1 on"
    # bearish mirror: zone [100, 102] (bot=100, top=102) created at bar 0 with close 99
    hb = np.array([99.5, 99.4, 100.3, 100.2])
    lb = np.array([98.5, 98.6, 99.0, 99.0])
    cb = np.array([99.0, 99.0, 100.1, 98.5])
    evb = (np.array([0]), np.array([-1], np.int8), np.array([102.0]), np.array([100.0]), np.array([np.nan]))
    out = S._zone_kernel(hb, lb, cb, *evb, 100, 8, 0.0, True, 0)
    assert out[5][0] == 100.0 and out[9][0] == 0 and out[9][1] == 1
    assert np.isnan(out[5][2]) and out[9][2] == -1, "touched at bar 2 (high 100.3 >= 100)"
    print("micro cases ok")


def mapping_and_negative_control() -> None:
    """A 1h/4h/1d gap must be known only on the execution bar whose CLOSE is the gap bar's close,
    and the prefix checker must be able to fail (negative control with a look-ahead)."""
    from rizalgo import lab
    from rizalgo.features.rolling import atr

    bars = lab.discovery_provider("g1-xauusd").dev("XAUUSD", "5m").bars.slice(100_000, 160_000)
    a = atr(bars.mid_h, bars.mid_l, bars.mid_c, 14)
    for tf, sec in (("1h", 3600), ("4h", 14400)):
        p = merged("f2_fvg", {"gap_tf": tf, "min_size_atr": 0.0})
        j = S._gap_events(bars, p, a)[0]
        close_sec = (bars.ts[j] // 10**9) + 300
        # a missing 5m bar or the weekend close at the end of an HTF bucket delays the event to the next bar, never earlier
        assert len(j) > 50 and np.mean(close_sec % sec == 0) >= 0.95, f"{tf}: events not on the HTF close bar"
    p = merged("f2_fvg", {"gap_tf": "1d", "min_size_atr": 0.0})
    j = S._gap_events(bars, p, a)[0]
    close_sec = (bars.ts[j] // 10**9) + 300
    assert len(j) > 5 and np.mean(np.isin((close_sec - 22 * 3600) % 86400, (0, 300))) >= 0.95, "1d: not at the 22:00 UTC close"

    def peek(b):  # look-ahead on purpose: signal uses the next close
        c = b.mid_c
        x = np.zeros(len(c), bool)
        x[:-1] = c[1:] > c[:-1]
        return x

    n = len(bars)
    full, part = peek(bars), peek(bars.slice(0, n - 500))
    assert not same(full[: n - 500], part), "negative control failed: checker cannot see look-ahead"
    print("mapping and negative control ok")


def merged(name: str, over: dict) -> dict:
    return {**MGMT_DEFAULTS, **SETUPS[name].defaults, **over, "setup": name}


CASES = [
    ("f2_fvg", {"gap_tf": "5m"}),
    ("f2_fvg", {"gap_tf": "5m", "entry": "mid", "need_disp": True, "kz": "both", "bias": "1h", "struct": "15m"}),
    ("f2_fvg", {"gap_tf": "15m", "first_touch_only": False, "sig_session": "ldn_ny", "min_size_atr": 0.0}),
    ("f2_fvg", {"gap_tf": "1h", "mode": "confirm", "confirm_bars": 4, "bias": "dayopen_disc"}),
    ("f2_fvg", {"gap_tf": "1h", "mode": "fail"}),
    ("f2_fvg", {"gap_tf": "15m", "mode": "touch", "need_disp": True}),
    ("f2_fvg", {"gap_tf": "4h", "min_size_atr": 0.0, "bias": "4h"}),
    ("f2_fvg", {"gap_tf": "1d", "min_size_atr": 0.0}),
    ("f2_fvg", {"gap_tf": "1d", "mode": "fail", "fail_stop": "atr", "min_size_atr": 0.0}),
    ("f2_full", {}),
    ("f2_full", {"gap_tf": "15m", "sweep_ref": "asia", "bias": None}),
    ("f2_ob", {}),
    ("f2_ob", {"mode": "confirm", "entry": "mid", "trend_align": False, "bias": "1h"}),
    ("f2_ob", {"mode": "fail"}),
    ("f2_bos", {}),
    ("f2_bos", {"kind": "choch", "entry": "retest", "stop_mode": "atr"}),
    ("f2_donch", {"n": 20, "bias": "1h"}),
    ("f2_bos", {"bias": "1h", "side": "long"}),
    ("f2_disp", {}),
    ("f2_disp", {"mode": "fade", "stop_mode": "bar", "vol_lo": 0.3, "vol_hi": 1.0}),
]

ARRS = ("long", "short", "stop_long", "stop_short", "entry_long", "entry_short")


def same(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return bool(np.array_equal(np.asarray(a), np.asarray(b), equal_nan=True))


def prefix_check(bars, label: str, n_cuts: int = 8, seed: int = 7) -> int:
    rng = np.random.default_rng(seed)
    n = len(bars)
    cuts = sorted(int(x) for x in rng.integers(int(n * 0.35), n - 1, n_cuts))
    bad = 0
    from rizalgo.core.types import FREQ_SECONDS

    for name, over in CASES:
        p = merged(name, over)
        if p.get("gap_tf") and FREQ_SECONDS[p["gap_tf"]] < FREQ_SECONDS[bars.freq]:
            continue
        if p.get("struct") and FREQ_SECONDS[p["struct"]] < FREQ_SECONDS[bars.freq]:
            continue
        fn = SETUPS[name].fn
        full = fn(bars, None, p)
        nz = {k: int(np.count_nonzero(np.asarray(getattr(full, k)))) for k in ("long", "short")}
        for cut in cuts:
            part = fn(bars.slice(0, cut), None, p)
            for k in ARRS:
                if not same(getattr(full, k)[:cut] if getattr(full, k) is not None else None,
                            getattr(part, k)):  # fmt: skip
                    print(f"  FAIL {label} {name} {over} cut={cut} array={k}")
                    bad += 1
        print(f"  ok   {label:9s} {name:8s} {str(over)[:90]:90s} signals L/S={nz['long']}/{nz['short']}")
    return bad


def main() -> int:
    micro()
    mapping_and_negative_control()
    bad = 0
    synth = make_bars(40_000, seed=3, freq="5m")
    bad += prefix_check(synth, "synthetic")
    from rizalgo import lab

    prov = lab.discovery_provider("g1-xauusd")
    real = prov.dev("XAUUSD", "5m").bars
    k0 = int(np.searchsorted(real.ts, np.datetime64("2018-03-01", "ns").astype(np.int64)))
    real = real.slice(k0, k0 + 60_000)  # discovery bars only (2018-2019)
    bad += prefix_check(real, "real-5m")
    real15 = prov.dev("XAUUSD", "15m").bars
    k0 = int(np.searchsorted(real15.ts, np.datetime64("2018-03-01", "ns").astype(np.int64)))
    bad += prefix_check(real15.slice(k0, k0 + 25_000), "real-15m", n_cuts=5)
    print("TOTAL FAILURES:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
