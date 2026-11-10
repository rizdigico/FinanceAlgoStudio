"""Hand-built micro cases with known answers for the F1 helpers, plus a negative control that
proves the prefix-invariance check in check_causality.py fails on look-ahead."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import setups as S  # noqa: E402
import check_causality as CC  # noqa: E402

from rizalgo.features.rolling import shift  # noqa: E402
from rizalgo.strategies.events import Setup, register_setup  # noqa: E402


def t_range_events():
    hi = np.full(8, 10.0)
    lo = np.full(8, 5.0)
    #        0    1    2     3    4     5    6    7
    h = np.array([9.0, 10.5, 10.4, 9.0, 11.0, 9.5, 9.0, 4.8])
    l = np.array([8.0, 8.5, 9.0, 8.0, 9.0, 8.0, 8.0, 4.0])
    c = np.array([8.5, 10.2, 9.5, 8.5, 10.6, 9.0, 8.5, 4.9])
    v = np.ones(8, bool)
    bu, bd, fu, fd = S._range_events(h, l, c, hi, lo, v, 3, True)
    # break up (first close beyond): bar 1 (8.5 -> 10.2) and bar 4 (8.5 -> 10.6)
    assert bu.tolist() == [False, True, False, False, True, False, False, False], bu
    assert bd.tolist() == [False] * 7 + [True], bd
    # fail up: bar 2 closes back inside after the close beyond at bar 1 (previous close beyond);
    # bar 5 closes back inside after bar 4 (within 3 bars) -- first closes back inside only
    assert fu.tolist() == [False, False, True, False, False, True, False, False], fu
    # bar 7: low 4.0 < lo but close 4.9 < lo -> a break, not a fail
    assert not fd.any(), fd
    # wick sweep: a bar that goes beyond but closes inside is a fail on that bar
    h2 = np.array([9.0, 10.5, 9.0]); l2 = np.array([8.0, 8.5, 8.0]); c2 = np.array([8.5, 9.5, 8.5])
    _, _, fu2, _ = S._range_events(h2, l2, c2, hi[:3], lo[:3], np.ones(3, bool), 3, True)
    assert fu2.tolist() == [False, True, False], fu2


def t_prior_touch():
    day = np.array([1, 1, 1, 1, 2, 2], dtype=np.int64)
    h = np.array([10.0, 11.0, 9.0, 11.0, 11.0, 11.0])
    l = np.array([9.0, 10.0, 8.0, 10.5, 10.0, 10.0])
    lev = np.full(6, 10.0)
    m = np.ones(6, bool)
    out = S._prior_touch_count(h, l, day, lev, m)
    # day 1: bar0 touches (9<=10<=10), bar1 touches (10..11), bar2 touches, bar3 does not (10.5..11)
    assert out.tolist() == [0, 1, 2, 2, 0, 1], out


def t_group_cum():
    x = np.array([1.0, 3.0, 2.0, 5.0, 4.0, 6.0])
    g = np.array([0, 0, 0, 1, 1, 1])
    assert S._group_cum(x, g, 1).tolist() == [1, 3, 3, 5, 5, 6]
    assert S._group_cum(x, g, -1).tolist() == [1, 1, 1, 5, 4, 4]


def t_rank():
    n = 40
    rng = np.arange(n, dtype=float)
    comp = np.ones(n, bool)
    r = S._range_rank(comp, rng, 60)
    # monotone increasing ranges: each is above all earlier ones -> rank 1 once 10 exist
    assert np.isnan(r[:10]).all() and (r[10:] == 1.0).all()


def t_eff_ratio():
    c = np.arange(20, dtype=float)
    assert np.allclose(S._eff_ratio(c, 5)[5:], 1.0)
    c2 = np.tile([0.0, 1.0], 10)
    assert S._eff_ratio(c2, 4)[4:].max() == 0.0


def t_negative_control():
    @register_setup("f1__lookahead_ctl", {})
    def bad(bars, ctx, p):
        c = bars.mid_c
        up = c > np.concatenate([c[1:], [np.nan]])  # uses the NEXT close: look-ahead
        return Setup(up, np.zeros(len(c), bool))

    f, _ = CC.run("5m", slice(2000, 12000), [5003, 7001], [("f1__lookahead_ctl", {})])
    assert f == 1, "the causality check failed to flag a look-ahead setup"


if __name__ == "__main__":
    for fn in (t_range_events, t_prior_touch, t_group_cum, t_rank, t_eff_ratio, t_negative_control):
        fn()
        print("ok", fn.__name__)
