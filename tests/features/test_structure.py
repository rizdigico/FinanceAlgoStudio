"""Market-structure features: hand-built cases with known answers."""

import numpy as np
import pytest

from rizalgo.features import structure as T
from rizalgo.features.rolling import atr
from tests.features.synth import bars_from_ohlc, make_bars

NS = 10**9


def nanclose(a, b):
    return np.allclose(a, b, equal_nan=True)


# ----------------------------------------------------------------------------- swings


def test_swing_confirmed_exactly_right_bars_later():
    h = np.array([1, 2, 3, 7, 4, 3, 2, 2, 1, 1, 1], dtype=float)
    l = h - 0.5
    left, right = 2, 3
    sw = T.swings(h, l, left, right)
    # the peak is bar 3; it is confirmed at bar 3 + 3 = 6 and not one bar earlier
    assert sw.sh_new.tolist() == [i == 6 for i in range(len(h))]
    assert sw.sh_idx[5] == -1 and np.isnan(sw.sh_price[5])
    assert sw.sh_idx[6] == 3 and sw.sh_price[6] == 7.0
    assert (sw.sh_idx[6:] == 3).all() and (sw.sh_price[6:] == 7.0).all()
    # the confirmation bar equals swing index + right, always
    ev = np.flatnonzero(sw.sh_new)
    assert np.array_equal(sw.sh_idx[ev], ev - right)


def test_swing_needs_strictly_higher_on_the_left_and_first_of_equal_highs_wins():
    h = np.array([1, 2, 5, 5, 3, 2, 1, 1], dtype=float)
    sw = T.swings(h, h - 1, 2, 2)
    # two equal peaks at bars 2 and 3: the FIRST one is the swing, the second is not
    assert np.flatnonzero(sw.sh_new).tolist() == [4]
    assert sw.sh_idx[4] == 2
    # a peak without `left` bars of history is never a swing
    h2 = np.array([9, 5, 4, 3, 2, 1, 1, 1], dtype=float)
    assert not T.swings(h2, h2 - 1, 2, 2).sh_new.any()


def test_swing_lows_mirror_swing_highs():
    rng = np.random.default_rng(2)
    c = 100 + np.cumsum(rng.normal(0, 1, 500))
    h, l = c + rng.random(500), c - rng.random(500)
    a = T.swings(h, l, 3, 4)
    b = T.swings(-l, -h, 3, 4)  # reflect prices
    assert np.array_equal(a.sh_new, b.sl_new) and np.array_equal(a.sl_new, b.sh_new)
    assert nanclose(a.sh_price, -b.sl_price) and np.array_equal(a.sh_idx, b.sl_idx)


def test_swings_validate_arguments():
    with pytest.raises(ValueError):
        T.swings(np.ones(5), np.ones(5), 0, 2)


# ----------------------------------------------------------------------------- structure


def test_market_structure_bos_choch_known_sequence():
    c = np.array([10, 12, 11, 13, 12, 14, 13, 11, 12, 9, 10, 8], dtype=float)
    h, l = c + 0.5, c - 0.5
    ms = T.market_structure(h, l, c, 1, 1)
    assert np.flatnonzero(ms.sw.sh_new).tolist() == [2, 4, 6, 9, 11]
    assert np.flatnonzero(ms.sw.sl_new).tolist() == [3, 5, 8, 10]
    # first break up (trend undefined -> BOS), second break up (BOS), then a close below the last
    # swing low while the trend is up is a CHoCH, then two BOS down
    assert ms.bos.tolist() == [0, 0, 0, 1, 0, 1, 0, 0, 0, -1, 0, -1]
    assert ms.choch.tolist() == [0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 0, 0]
    assert ms.trend.tolist() == [0, 0, 0, 1, 1, 1, 1, -1, -1, -1, -1, -1]
    assert ms.break_level[3] == 12.5 and ms.break_swing_idx[3] == 1
    assert ms.break_level[7] == 11.5 and ms.break_swing_idx[7] == 4
    assert np.isnan(ms.break_level[4]) and ms.break_swing_idx[4] == -1


def test_a_swing_can_only_be_broken_once():
    c = np.array([10, 12, 11, 13, 14, 15, 16, 17], dtype=float)
    h, l = c + 0.5, c - 0.5
    ms = T.market_structure(h, l, c, 1, 1)
    assert (ms.bos != 0).sum() == 1 and ms.bos[3] == 1  # later closes above 12.5 add nothing
    assert (ms.choch != 0).sum() == 0


def test_market_structure_events_use_only_confirmed_swings():
    # the peak at bar 3 (price 13.5) is not confirmed until bar 4, so the close at bar 4 cannot
    # "break" it; with right=1 it is confirmed at 4 and broken at 5
    c = np.array([10, 12, 11, 13, 12.5, 14, 13, 12], dtype=float)
    h, l = c + 0.5, c - 0.5
    ms = T.market_structure(h, l, c, 1, 1)
    assert ms.sw.sh_idx[4] == 3
    assert ms.bos[5] == 1 and ms.break_swing_idx[5] == 3


def test_seq_trend_from_swing_sequence():
    c = np.array([10, 12, 11, 13, 12, 14, 13, 15, 14, 16, 15, 17, 16], dtype=float)
    ms = T.market_structure(c + 0.5, c - 0.5, c, 1, 1)
    assert ms.seq_trend[-1] == 1  # rising highs and rising lows
    ms2 = T.market_structure(-c + 20.5, -c + 19.5, -c + 20, 1, 1)
    assert ms2.seq_trend[-1] == -1


# ----------------------------------------------------------------------------- displacement


def test_displacement_wide_bars_closing_near_the_extreme():
    #          open  high  low  close
    rows = [
        (10.0, 10.5, 9.5, 10.2),
        (10.2, 10.7, 9.9, 10.5),
        (10.5, 12.5, 10.4, 12.4),  # range 2.1 >= 1.5*1.0, close near high -> +1
        (12.4, 12.6, 10.2, 10.3),  # range 2.4, close near low -> -1
        (10.3, 12.4, 10.3, 11.0),  # wide but closes mid-range -> 0
        (11.0, 11.4, 10.8, 11.2),  # narrow -> 0
    ]
    o, h, l, c = (np.array([r[k] for r in rows]) for k in range(4))
    d = T.displacement(o, h, l, c, np.ones(len(o)), k=1.5, close_frac=0.25)
    assert d.tolist() == [0, 0, 1, -1, 0, 0]
    # the yardstick is the PREVIOUS bar's ATR: a huge bar cannot raise its own threshold
    a = np.array([1, 1, 5.0, 5, 5, 5])
    assert T.displacement(o, h, l, c, a, 1.5, 0.25).tolist() == [0, 0, 1, 0, 0, 0]


# ----------------------------------------------------------------------------- fair value gaps

FVG_ROWS = [
    # high  low   close     (open is irrelevant to the gap logic)
    (10.0, 9.0, 9.9),
    (11.5, 9.8, 11.4),
    (12.5, 11.0, 12.2),  # bar 2: low 11.0 > high[0] 10.0 -> bullish gap, zone [10, 11]
    (12.8, 11.4, 12.6),
    (12.6, 10.8, 11.2),  # bar 4: low 10.8 <= top 11 -> mitigation; close 11.2 above the zone
    (11.5, 10.5, 10.6),  # bar 5: close inside the zone, no new mitigation
    (10.9, 9.7, 9.9),  # bar 6: low 9.7 <= bottom 10 -> fully filled
    (10.6, 9.5, 9.6),
]


def _fvg(rows=FVG_ROWS, **kw):
    a = np.array(rows)
    return T.fair_value_gaps(a[:, 0], a[:, 1], a[:, 2], **kw)


def test_fair_value_gap_created_entered_and_filled():
    f = _fvg()
    n = len(FVG_ROWS)
    assert np.flatnonzero(f.new_bull).tolist() == [2] and not f.new_bear.any()
    # known at the close of bar 2, never earlier
    assert np.isnan(f.bull_top[:2]).all()
    assert f.bull_top[2:5].tolist() == [11.0] * 3 and f.bull_bottom[2:5].tolist() == [10.0] * 3
    assert f.bull_age[2:5].tolist() == [0, 1, 2]
    # "below price": bars 2-4 close above the zone top; bar 5 closes inside it
    assert f.in_bull.tolist() == [False] * 5 + [True] + [False] * 2
    assert np.isnan(f.bull_top[5])  # inside the zone is not "below price"
    # first return into the gap is bar 4 only
    assert np.flatnonzero(f.mit_bull).tolist() == [4]
    assert (f.mit_bull_top[4], f.mit_bull_bottom[4]) == (11.0, 10.0)
    # full fill at bar 6, after which the gap is gone
    assert np.flatnonzero(f.fill_bull).tolist() == [6]
    assert np.isnan(f.bull_top[6:]).all() and (f.n_bull[6:] == 0).all()
    assert f.n_bull[2:6].tolist() == [1] * 4 and f.n_bull[:2].tolist() == [0, 0]
    assert f.bull_age[6] == -1 and n == 8


def test_fair_value_gap_min_size_and_max_age():
    assert not _fvg(min_size=1.5).new_bull.any()  # the gap is 1.0 wide
    assert _fvg(min_size=1.0).new_bull[2]
    f = _fvg(max_age=2)  # a gap older than 2 bars is dropped before it is evaluated
    assert f.bull_age[2:5].tolist() == [0, 1, 2] and f.bull_age[5] == -1
    assert not f.fill_bull.any()
    # ATR-relative size filter and reporting
    atr_arr = np.full(len(FVG_ROWS), 0.5)
    f = _fvg(atr_arr=atr_arr, min_atr=2.1)
    assert not f.new_bull.any()
    f = _fvg(atr_arr=atr_arr, min_atr=1.5)
    assert f.new_bull[2] and f.bull_size_atr[2] == 2.0


def test_bearish_gap_is_the_mirror_image():
    a = np.array(FVG_ROWS)
    f = T.fair_value_gaps(a[:, 0], a[:, 1], a[:, 2])
    g = T.fair_value_gaps(-a[:, 1], -a[:, 0], -a[:, 2])  # reflect prices: high' = -low
    assert np.array_equal(f.new_bull, g.new_bear) and np.array_equal(f.mit_bull, g.mit_bear)
    assert np.array_equal(f.fill_bull, g.fill_bear) and np.array_equal(f.in_bull, g.in_bear)
    assert nanclose(f.bull_top, -g.bear_bottom) and nanclose(f.bull_bottom, -g.bear_top)
    assert np.array_equal(f.bull_age, g.bear_age)


def test_fair_value_gap_stack_is_bounded_and_drops_the_oldest():
    # three consecutive up-gaps with max_active=2: only the two newest survive
    rows = []
    p = 10.0
    for _ in range(4):
        rows += [(p + 1, p, p + 0.5), (p + 3, p + 1.5, p + 2.5), (p + 4.5, p + 3.5, p + 4.2)]
        p += 5
    a = np.array(rows)
    f = T.fair_value_gaps(a[:, 0], a[:, 1], a[:, 2], max_active=2)
    assert f.n_bull.max() == 2
    big = T.fair_value_gaps(a[:, 0], a[:, 1], a[:, 2], max_active=16)
    assert big.n_bull.max() > 2


def _ref_fvg(h, l, c, min_size, max_age, max_active):
    """Independent, loop-based reference written straight from the specification."""
    n = len(h)
    gaps = []
    keys = ("bull_top", "bull_bottom", "bear_top", "bear_bottom")
    o = {k: np.full(n, np.nan) for k in keys}
    o["bull_age"] = np.full(n, -1)
    o["bear_age"] = np.full(n, -1)
    for k in (
        "new_bull",
        "new_bear",
        "mit_bull",
        "mit_bear",
        "fill_bull",
        "fill_bear",
        "in_bull",
        "in_bear",
    ):
        o[k] = np.zeros(n, bool)
    o["n_bull"] = np.zeros(n, int)
    o["n_bear"] = np.zeros(n, int)
    for i in range(n):
        keep = []
        for g in gaps:
            if i - g["i"] > max_age:
                continue
            if g["d"] > 0:
                if not g["mit"] and l[i] <= g["top"]:
                    g["mit"] = True
                    o["mit_bull"][i] = True
                if l[i] <= g["bot"]:
                    o["fill_bull"][i] = True
                    continue
            else:
                if not g["mit"] and h[i] >= g["bot"]:
                    g["mit"] = True
                    o["mit_bear"][i] = True
                if h[i] >= g["top"]:
                    o["fill_bear"][i] = True
                    continue
            keep.append(g)
        gaps = keep
        if i >= 2:
            if l[i] > h[i - 2] and l[i] - h[i - 2] >= min_size:
                gaps.append({"d": 1, "top": l[i], "bot": h[i - 2], "i": i, "mit": False})
                o["new_bull"][i] = True
            elif h[i] < l[i - 2] and l[i - 2] - h[i] >= min_size:
                gaps.append({"d": -1, "top": l[i - 2], "bot": h[i], "i": i, "mit": False})
                o["new_bear"][i] = True
            gaps = gaps[-max_active:]
        bulls = [g for g in gaps if g["d"] > 0]
        bears = [g for g in gaps if g["d"] < 0]
        o["n_bull"][i], o["n_bear"][i] = len(bulls), len(bears)
        below = [g for g in bulls if g["top"] <= c[i]]
        if below:
            g = max(below, key=lambda g: g["top"])
            o["bull_top"][i], o["bull_bottom"][i], o["bull_age"][i] = g["top"], g["bot"], i - g["i"]
        above = [g for g in bears if g["bot"] >= c[i]]
        if above:
            g = min(above, key=lambda g: g["bot"])
            o["bear_top"][i], o["bear_bottom"][i], o["bear_age"][i] = g["top"], g["bot"], i - g["i"]
        o["in_bull"][i] = any(g["bot"] <= c[i] < g["top"] for g in bulls)
        o["in_bear"][i] = any(g["bot"] < c[i] <= g["top"] for g in bears)
    return o


@pytest.mark.parametrize("kw", [dict(min_size=0.0, max_age=500, max_active=16),
                                dict(min_size=0.4, max_age=40, max_active=3)])  # fmt: skip
def test_fair_value_gaps_match_loop_reference_on_random_bars(kw):
    b = make_bars(3000, seed=17, freq="5m", price0=100.0, vol=4e-3)
    h, l, c = b.mid_h, b.mid_l, b.mid_c
    f = T.fair_value_gaps(h, l, c, **kw)
    ref = _ref_fvg(h, l, c, **kw)
    assert f.new_bull.sum() > 20 and f.fill_bull.sum() > 5 and f.mit_bear.sum() > 5
    for k, v in ref.items():
        got = getattr(f, k)
        assert np.array_equal(got, v, equal_nan=got.dtype.kind == "f"), k


def _ref_swings(high, low, left, right):
    n = len(high)
    new_h = np.zeros(n, bool)
    new_l = np.zeros(n, bool)
    for i in range(n):
        j = i - right
        if j < left:
            continue
        new_h[i] = all(high[j] > high[j - k] for k in range(1, left + 1)) and all(
            high[j] >= high[j + k] for k in range(1, right + 1)
        )
        new_l[i] = all(low[j] < low[j - k] for k in range(1, left + 1)) and all(
            low[j] <= low[j + k] for k in range(1, right + 1)
        )
    return new_h, new_l


@pytest.mark.parametrize("lr", [(1, 1), (2, 3), (5, 2)])
def test_swings_match_brute_force_definition(lr):
    b = make_bars(3000, seed=4)
    sw = T.swings(b.mid_h, b.mid_l, *lr)
    nh, nl = _ref_swings(b.mid_h, b.mid_l, *lr)
    assert np.array_equal(sw.sh_new, nh) and np.array_equal(sw.sl_new, nl)
    ev = np.flatnonzero(sw.sh_new)
    assert np.array_equal(sw.sh_idx[ev], ev - lr[1]) and nh.sum() > 50


# ----------------------------------------------------------------------------- order blocks

OB_ROWS = [
    (10.0, 10.6, 9.8, 10.4),
    (10.4, 11.0, 10.2, 10.8),  # swing high 11.0 (confirmed at bar 2)
    (10.8, 10.9, 10.3, 10.4),
    (10.4, 10.5, 10.1, 10.2),  # last bearish candle before the displacement: the order block
    (10.2, 12.0, 10.1, 11.9),  # displacement up that closes above 11.0 -> BOS
    (11.9, 12.1, 11.5, 11.8),
    (11.8, 11.9, 10.4, 10.6),  # low 10.4 <= block top 10.5 -> first retest
    (10.6, 11.0, 10.5, 10.9),
]


def _ob(rows=OB_ROWS, **kw):
    a = np.array(rows)
    o, h, l, c = (a[:, k] for k in range(4))
    return T.order_blocks(o, h, l, c, np.ones(len(o)), left=1, right=1, k=1.5, **kw)


def test_order_block_created_at_break_and_retested_once():
    ob = _ob()
    assert np.flatnonzero(ob.new_bull).tolist() == [4] and not ob.new_bear.any()
    # known at the close of the breaking bar (4): zone is the bearish candle's range
    assert np.isnan(ob.bull_top[:4]).all()
    assert ob.bull_top[4:6].tolist() == [10.5, 10.5] and ob.bull_bottom[4:6].tolist() == [
        10.1,
        10.1,
    ]
    assert ob.bull_age[4:6].tolist() == [0, 1] and ob.bull_idx[4] == 3
    assert np.flatnonzero(ob.retest_bull).tolist() == [6]
    assert (ob.rt_bull_top[6], ob.rt_bull_bottom[6]) == (10.5, 10.1)
    assert np.isnan(ob.bull_top[6:]).all() and not ob.inval_bull.any()
    # body-only zone
    ob2 = _ob(use_body=True)
    assert ob2.bull_top[4] == 10.4 and ob2.bull_bottom[4] == 10.2


def test_no_order_block_without_displacement():
    rows = list(OB_ROWS)
    rows[4] = (10.2, 11.3, 10.1, 11.2)  # still breaks 11.0, but range 1.2 < 1.5 ATR
    assert not _ob(rows).new_bull.any()
    # the displacement sits on the break bar itself, so a zero look-back still finds it
    assert _ob(disp_lookback=0).new_bull[4]


def test_order_block_invalidated_by_close_through_the_far_edge():
    rows = list(OB_ROWS)
    rows[5] = (11.9, 12.0, 9.9, 10.0)  # drops through the block and closes below its bottom
    ob = _ob(rows)
    assert ob.inval_bull[5] and np.isnan(ob.bull_top[5:]).all()
    assert ob.retest_bull[5]  # it also traded into the zone on the way


def test_bearish_order_block_is_the_mirror_image():
    a = np.array(OB_ROWS)
    o, h, l, c = (a[:, k] for k in range(4))
    f = T.order_blocks(o, h, l, c, np.ones(len(o)), left=1, right=1, k=1.5)
    g = T.order_blocks(-o, -l, -h, -c, np.ones(len(o)), left=1, right=1, k=1.5)
    assert np.array_equal(f.new_bull, g.new_bear) and np.array_equal(f.retest_bull, g.retest_bear)
    assert nanclose(f.bull_top, -g.bear_bottom) and nanclose(f.bull_bottom, -g.bear_top)


# ----------------------------------------------------------------------------- sweeps


def test_liquidity_sweep_versus_clean_break():
    ref_h = np.full(5, 100.0)
    ref_l = np.full(5, 90.0)
    h = np.array([101.0, 101.0, 99.9, 101.0, 95.0])
    l = np.array([95.0, 95.0, 95.0, 89.0, 89.0])
    c = np.array([99.5, 100.5, 99.0, 99.5, 91.0])
    # bar 0: through 100, closed back -> sweep of the high; bar 1: closed above -> a break, not a
    # sweep; bar 2: never reached; bar 3: outside bar sweeping both; bar 4: sweep of the low
    atr_arr = np.full(5, 0.5)
    s = T.liquidity_sweeps(h, l, c, ref_h, ref_l, atr_arr)
    assert s.sweep_high.tolist() == [True, False, False, True, False]
    assert s.sweep_low.tolist() == [False, False, False, True, True]
    assert s.side.tolist() == [-1, 0, 0, 0, 1]
    assert np.allclose(s.exc_high[[0, 3]], [2.0, 2.0]) and np.isnan(s.exc_high[1])
    assert np.isclose(s.exc_low[4], 2.0) and np.isclose(s.excursion[3], 2.0)
    # without ATR the excursion is in price units; NaN references never sweep
    s2 = T.liquidity_sweeps(h, l, c, np.where(np.arange(5) == 0, np.nan, ref_h), ref_l)
    assert not s2.sweep_high[0] and np.isclose(s2.exc_high[3], 1.0)


# ----------------------------------------------------------------------------- equal levels


def _eq_rows():
    hs = np.array([18, 19, 20.0, 19, 18.5, 19.4, 20.05, 19.2, 19.0, 20.5, 19])
    return hs, hs - 1.0, hs - 0.5


def test_equal_highs_form_a_pool_and_are_swept():
    h, l, c = _eq_rows()
    sw = T.swings(h, l, 1, 1)
    eq = T.equal_levels(sw, h, l, c, tol=0.1)
    assert np.flatnonzero(eq.eqh_new).tolist() == [7]  # second peak confirmed at bar 7
    assert eq.eqh_level[7] == 20.05 and eq.eqh_count[7] == 2 and eq.eqh_age[7] == 0
    assert (eq.eqh_level[7:9] == 20.05).all() and eq.eqh_age[8] == 1
    assert np.isnan(eq.eqh_level[:7]).all()
    # bar 9 trades through 20.05: swept, and gone from the level array on that same bar
    assert np.flatnonzero(eq.eqh_swept).tolist() == [9]
    assert eq.eqh_swept_level[9] == 20.05 and np.isnan(eq.eqh_level[9:]).all()
    # tolerance too tight: no pool of two
    eq0 = T.equal_levels(sw, h, l, c, tol=0.01)
    assert not eq0.eqh_new.any() and np.isnan(eq0.eqh_level).all()
    # tolerance in ATR units
    eqa = T.equal_levels(sw, h, l, c, tol=0.0, atr_arr=np.full(len(h), 1.0), tol_atr=0.1)
    assert eqa.eqh_new[7]


def test_equal_lows_mirror_equal_highs():
    h, l, c = _eq_rows()
    a = T.equal_levels(T.swings(h, l, 1, 1), h, l, c, tol=0.1)
    b = T.equal_levels(T.swings(-l, -h, 1, 1), -l, -h, -c, tol=0.1)
    assert np.array_equal(a.eqh_new, b.eql_new) and np.array_equal(a.eqh_swept, b.eql_swept)
    assert nanclose(a.eqh_level, -b.eql_level) and nanclose(a.eqh_swept_level, -b.eql_swept_level)


# ----------------------------------------------------------------------------- volatility helpers


def test_vol_rank_trailing_percentile():
    x = np.array([1, 3, 2, 5, 4, 4.0])
    r = T.vol_rank(x, 3)
    assert np.isnan(r[:2]).all()
    assert np.isclose(r[2], 2 / 3)  # window [1,3,2], current 2 -> two values <= 2
    assert np.isclose(r[3], 1.0)  # window [3,2,5], current 5 is the max
    assert np.isclose(r[4], 2 / 3)  # window [2,5,4]
    assert np.isclose(r[5], 2 / 3)  # window [5,4,4]: only the two 4s are <= 4
    # NaN inside the window blocks the value
    y = np.array([np.nan, 1, 2, 3, 4.0])
    assert np.isnan(T.vol_rank(y, 3)[:3]).all() and np.isclose(T.vol_rank(y, 3)[3], 1.0)


def test_range_compression_narrowest_of_m():
    h = np.array([3.0, 4.0, 2.0, 5.0, 1.5, 3.0, 2.0])
    l = np.array([1.0, 1.0, 1.0, 1.0, 0.5, 2.0, 1.0])
    # n=1 ranges: 2,3,1,4,1,1,1
    rc = T.range_compression(h, l, 1, 3)
    assert rc.tolist() == [False, False, True, False, True, True, True]
    # n=2 uses a 2-bar range; nothing before the first full window of ranges
    assert not T.range_compression(h, l, 2, 3)[:3].any()


def test_trend_regime_from_ma_slope():
    n = 60
    up = np.arange(n, dtype=float)
    a = np.ones(n)
    assert T.trend_regime(up, a, 5, 5, 0.25)[-1] == 1
    assert T.trend_regime(-up, a, 5, 5, 0.25)[-1] == -1
    assert T.trend_regime(np.full(n, 3.0), a, 5, 5, 0.25)[-1] == 0
    assert (T.trend_regime(up, a, 5, 5, 0.25)[:9] == 0).all()  # warm-up


def test_atr_reexport_and_true_range():
    b = make_bars(500, seed=2)
    assert nanclose(T.atr(b.mid_h, b.mid_l, b.mid_c, 14), atr(b.mid_h, b.mid_l, b.mid_c, 14))
    tr = T.true_range(b.mid_h, b.mid_l, b.mid_c)
    assert tr[0] == b.mid_h[0] - b.mid_l[0] and (tr >= b.mid_h - b.mid_l - 1e-12).all()


# ----------------------------------------------------------------------------- multi-timeframe


def _hour_bars(n_hours=6, minutes=5, start=1583798400):  # Tue 2020-03-10 00:00 UTC
    n = n_hours * 60 // minutes
    ts = (start + np.arange(n) * minutes * 60) * NS
    px = 100 + np.arange(n) * 0.1
    return bars_from_ohlc(np.c_[px, px + 0.05, px - 0.05, px + 0.02], freq="5m", ts=ts)


def test_htf_align_never_uses_an_unfinished_higher_timeframe_bar():
    ltf_ns = 300 * NS
    htf_ns = 3600 * NS
    start = 1583798400 * NS
    ltf_ts = start + np.arange(72) * ltf_ns  # 6 hours of 5-minute bars
    htf_ts = start + np.arange(6) * htf_ns
    vals = np.arange(6) * 10.0  # value of hour h is 10 * h
    out = T.htf_align(ltf_ts, ltf_ns, htf_ts, htf_ns, vals)
    # bars of hour 0 close before any hour bar is complete, except the last (00:55 closes 01:00)
    assert np.isnan(out[:11]).all() and out[11] == 0.0
    # the 10:50 bar closes at 10:55: hour 10 is unfinished -> value of hour 9
    k = lambda h, m: h * 12 + m // 5  # noqa: E731
    assert out[k(3, 50)] == 20.0 and out[k(3, 55)] == 30.0 and out[k(4, 0)] == 30.0
    assert out[k(4, 55)] == 40.0 and out[k(5, 55)] == 50.0
    idx = T.htf_index(ltf_ts, ltf_ns, htf_ts, htf_ns)
    assert idx[k(3, 50)] == 2 and idx[k(3, 55)] == 3 and idx[0] == -1
    # events appear once, on the first bar after the HTF close
    ev = T.htf_align_events(ltf_ts, ltf_ns, htf_ts, htf_ns, np.ones(6))
    assert np.flatnonzero(ev).tolist() == [11, 23, 35, 47, 59, 71]


def test_on_timeframe_aligns_resampled_closes_and_ignores_partial_bars():
    b = _hour_bars()
    htf_close = T.on_timeframe(b, "1h", lambda h: h.mid_c)
    k = lambda h, m: h * 12 + m // 5  # noqa: E731
    # 02:55 closes the 02:00 hour: its close equals the 5-minute close of that bar...
    assert htf_close[k(2, 55)] == b.mid_c[k(2, 55)]
    # ... while at 03:50 the latest closed hour is 02:00-03:00, whose close is the 02:55 bar
    assert htf_close[k(3, 50)] == b.mid_c[k(2, 55)]
    # truncating mid-hour does not change anything already known and never leaks the partial hour
    cut = k(3, 30)
    part = T.on_timeframe(b.slice(0, cut), "1h", lambda h: h.mid_c)
    assert np.array_equal(part, htf_close[:cut], equal_nan=True)
    assert part[-1] == b.mid_c[k(2, 55)]
    # structured return values stay structured
    out = T.on_timeframe(b, "1h", lambda h: T.swings(h.mid_h, h.mid_l, 1, 1))
    assert isinstance(out, T.Swings) and len(out.sh_price) == len(b)
    out = T.on_timeframe(b, "1h", lambda h: {"c": h.mid_c, "o": h.mid_o})
    assert set(out) == {"c", "o"}


def test_on_timeframe_daily_uses_the_22_utc_bucket_and_closed_days_only():
    b = make_bars(4000, seed=9, freq="1h")
    d = T.on_timeframe(b, "1d", lambda h: h.mid_c)
    ts = b.ts // NS
    # at any bar, the aligned daily close belongs to a day that ended at or before the bar close
    from rizalgo.data.store import resample

    daily = resample(b, "1d")
    i = len(b) - 50
    closed = daily.ts // NS + 86400 <= ts[i] + 3600
    assert d[i] == daily.mid_c[closed][-1]
