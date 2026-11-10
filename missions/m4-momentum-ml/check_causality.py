"""Causality checks for the m4 strategies and providers. Signals only: no backtests, no ledger.

1. Aux arrays built from data that ends earlier equal the arrays built from the full window on
   the common timestamps (an aux look-ahead would make them differ).
2. Signals for the first k bars do not change when bars after k are removed (as the gauntlet
   does) and, for the ML strategies, when the whole panel is also cut at k's date.
"""

from __future__ import annotations

import sys
import time

import numpy as np

import providers as P
import strategies as S
from rizalgo.strategies.base import Context
from rizalgo.validation.evaluate import MarketData

FREQ = sys.argv[1] if len(sys.argv) > 1 else "1d"
rng = np.random.default_rng(1)


def cut_provider(group: str, freq: str, cut_ts: int):
    """A provider whose data stops at cut_ts (exclusive), built from scratch."""
    pr = P.MissionProvider("disc", panel=True, xs=True)
    iso = np.datetime64(int(cut_ts), "ns").astype("datetime64[s]").astype(str) + "Z"
    for g in pr._base:
        pr._base[g] = type(pr._base[g])(start=None, end=iso)
    return pr


def same(a, b, k):
    a, b = a.filled(), b.filled()
    for f in ("target", "stop", "take", "entry_kind", "entry_px"):
        x, y = getattr(a, f)[:k], getattr(b, f)[:k]
        if x.dtype.kind == "f":
            if not np.allclose(x, y, rtol=1e-9, atol=1e-12, equal_nan=True):
                return False
        elif not (x == y).all():
            return False
    return True


t0 = time.time()
full = P.MissionProvider("disc", panel=True, xs=True)
tests = [
    ("crypto", "BTCUSDT", S.TSMomentum(), {"weeks": 4}),
    ("crypto", "SOLUSDT", S.TrendFilter(), {"weeks": 4, "thr_in": 1.5}),
    ("crypto", "SOLUSDT", S.XSMomentum(), {"weeks": 2, "k": 3}),
    ("crypto", "ETHUSDT", S.PanelML(), {"horizon": 5, "threshold": 0.02}),
    ("crypto", "ETHUSDT", S.PanelML(), {"horizon": 5, "model": "logit", "threshold": 0.02}),
    ("crypto", "ETHUSDT", S.PanelML(), {"horizon": 5, "model": "lgbm_reg", "label": "vsr",
                                         "threshold": 0.05}),
    ("crypto", "ETHUSDT", S.MLFilterTrend(), {"weeks": 4, "horizon": 5, "threshold": 0.0}),
]
if FREQ == "1d":
    tests += [
        ("other", "USTEC", S.PanelML(), {"horizon": 5, "threshold": 0.02}),
        ("other", "XAUUSD", S.MLFilterTrend(), {"weeks": 4, "horizon": 5, "threshold": 0.0}),
        ("other", "EURUSD", S.TrendFilter(), {"weeks": 8, "thr_in": 1.5}),
    ]
bad = 0
for group, sym, strat, over in tests:
    md = full.dev(sym, FREQ)
    n = len(md.bars)
    p = strat.params(over)
    ctx = Context(md.inst, md.q2a, aux=md.aux)
    sig = strat.signals(md.bars, p, ctx)
    for k in sorted(rng.integers(n // 2, n - 1, size=3)):
        k = int(k)
        # (a) bars truncated, aux truncated as the gauntlet does it, panel left whole
        mk = md.truncated(k)
        part = strat.signals(mk.bars, p, Context(mk.inst, mk.q2a, aux=mk.aux))
        ok_a = same(sig, part, k)
        # (b) everything rebuilt from data that ends at bar k (panel and ranks included)
        cut = int(md.bars.ts[k])
        pr2 = cut_provider(group, FREQ, cut)
        md2 = pr2.dev(sym, FREQ)
        # compare on the common prefix only
        m = min(len(md2.bars), k)
        sig2 = strat.signals(md2.bars, p, Context(md2.inst, md2.q2a, aux=md2.aux))
        ok_b = same(sig, sig2, m - 1)  # last bar of a cut series may be a partial bucket
        aux_ok = True
        for key, v in md.aux.items():
            if isinstance(v, np.ndarray) and key in md2.aux:
                a, b = v[: m - 1], md2.aux[key][: m - 1]
                aux_ok &= bool(np.allclose(a, b, rtol=1e-9, atol=1e-12, equal_nan=True))
        status = "ok " if (ok_a and ok_b and aux_ok) else "BAD"
        bad += status == "BAD"
        print(f"{status} {sym:8s} {strat.name:16s} k={k:5d} trunc={ok_a} rebuilt={ok_b} aux={aux_ok}",
              flush=True)
print(f"done in {time.time() - t0:.0f}s, failures: {bad}")
sys.exit(1 if bad else 0)
