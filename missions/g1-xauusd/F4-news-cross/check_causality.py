"""Prefix-invariance (causality) checks for every F4 strategy, including the cross-asset aux arrays.

For each cut k the gold bars are truncated to the first k bars AND the EURUSD / US500 inputs are
truncated to the bars closed by the close of gold bar k-1; the aux arrays are rebuilt from those
truncated inputs (not sliced from the full arrays); signals computed from the truncated market
must equal the full-series signals on the common prefix. Also: a negative control (aux aligned to
the NEXT bar) that must fail, micro tests of the blackout mask, and the identity test (an overlay
with no blackout reproduces the base rule exactly).
"""

import json
import sys
import types

import numpy as np

sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4_strats as S
import f4lib as F
from rizalgo.core.types import FREQ_SECONDS
from rizalgo.strategies.base import Context
from rizalgo.strategies.events import EventStrategy
from rizalgo.validation.evaluate import MarketData

base = F.lab.discovery_provider(F.MISSION)
prov = F.AuxProvider(base)


def build_md(freq, k=None, leak=False):
    """MarketData for the first k gold bars with aux rebuilt from truncated EURUSD / US500."""
    md = base.dev("XAUUSD", freq)
    b_full = md.bars
    k = len(b_full) if k is None else k
    b = b_full.slice(0, k)
    gb = F.bar_ns(freq)
    t_close = int(b.ts[-1]) + gb
    e = base.dev("EURUSD", freq).bars
    ufreq = freq if FREQ_SECONDS[freq] >= 900 else "15m"
    u = base.dev("US500", ufreq).bars
    ke = int(np.searchsorted(e.ts + F.bar_ns(freq), t_close, side="right"))  # bars closed by t_close
    ku = int(np.searchsorted(u.ts + F.bar_ns(ufreq), t_close, side="right"))
    if leak:  # negative control: one bar too many
        ke += 1
        ku += 1
    e = e.slice(0, ke)
    u = u.slice(0, ku)
    aux = {
        "eur_c": F.align_last_closed(b.ts, gb, e.ts, F.bar_ns(freq), e.mid_c, F.MAX_STALE_NS),
        "us_c": F.align_last_closed(b.ts, gb, u.ts, F.bar_ns(ufreq), u.mid_c, F.MAX_STALE_NS),
    }
    if leak:  # look-ahead alignment: use the bar that closes AFTER the gold bar
        aux = {
            "eur_c": F.align_last_closed(b.ts, gb, e.ts, F.bar_ns(freq), e.mid_c, F.MAX_STALE_NS * 2),
        }
        aux["eur_c"] = np.roll(aux["eur_c"], -1)
        aux["us_c"] = aux["eur_c"]
    return types.SimpleNamespace(bars=b, inst=md.inst, q2a=md.q2a[:k], aux=aux, costs=md.costs)


def signals_of(strategy, params, md):
    ctx = Context(instrument=md.inst, q2a=md.q2a, capital=100_000.0, aux=md.aux)
    return strategy.signals(md.bars, params, ctx)


def same(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return ((np.isnan(a) & np.isnan(b)) | (a == b) | np.isclose(a, b, rtol=1e-9, atol=1e-9)).all()


def cut_points(freq, n):
    md = base.dev("XAUUSD", freq)
    ts = md.bars.ts
    pts = []
    for d in ("2016-03-16T19:00", "2018-06-01T12:35", "2019-08-14T09:20", "2020-10-29T10:00",
              "2020-11-17T08:35", "2021-03-17T18:05", "2021-09-20T12:00"):  # fmt: skip
        pts.append(int(np.searchsorted(ts, np.datetime64(d, "ns").astype(np.int64))))
    rng = np.random.default_rng(5)
    pts += [int(x) for x in rng.integers(int(0.1 * n), n - 5, 4)]
    return sorted(set(p for p in pts if 1000 < p < n))


# (strategy object, params, freq, label)
refs = S.refs()
CASES = []
for lab_, (st, pr, fq) in refs.items():
    CASES.append((S.STRATEGIES["f4_overlay"], S.STRATEGIES["f4_overlay"].params(
        {"base": lab_, "blk_before": 5.0, "blk_after": 5.0, "blk_tier": "t12", "reentry": True, "days": "not_t1"}), fq, f"overlay:{lab_}"))  # fmt: skip
rel = S.STRATEGIES["f4_release2"]
for ov in (
    {"mode": "react", "ev": "t1", "w": 15, "hold_h": 2.0, "min_z": 1.0, "trend_h": 24.0, "trend_agree": 1, "eur_agree": 1},
    {"mode": "react", "ev": "t12", "w": 5, "hold_h": 0.0, "dir": -1, "eur_agree": -1},
    {"mode": "pre", "ev": "fomc", "pre_h": 24.0, "side": 1},
    {"mode": "daybefore", "ev": "nfp", "side": 1},
    {"mode": "dayafter", "ev": "t1", "min_z": 1.0, "day_dir": -1},
):
    CASES.append((rel, rel.params(ov), "5m", f"release:{ov['mode']}:{ov['ev']}"))
rel3 = S.STRATEGIES["f4_release4"]
for ov in ({"mode": "dayafter", "ev": "t1", "min_z": 1.0, "day_dir": -1}, {"mode": "daybefore", "ev": "nfp", "side": 1},
           {"mode": "evday", "ev": "cpi_fomc", "start_L": 19.0, "side": 1},
           {"mode": "evday", "ev": "alldays", "start_L": 27.0, "end_L": 36.0, "side": 1},
           {"mode": "react", "ev": "t1", "w": 15, "hold_h": 4.0, "min_z": 1.5, "trend_h": 24.0, "trend_agree": 1}):
    CASES.append((rel3, rel3.params(ov), "15m" if ov["mode"] == "evday" else "5m", f"release4:{ov['mode']}:{ov['ev']}"))
rs = S.STRATEGIES["f4_resid"]
for ov in ({"lb": 4, "thr": 2.0, "mode": "rev", "hold": 4}, {"lb": 8, "thr": 1.5, "mode": "mom", "hold": 2}):
    CASES.append((rs, rs.params(ov), "1h", f"resid:{ov['mode']}"))
for base_label in ("london_open_range_break", "round20_first_break_weekly_bias", "structure_break_1h_trend"):
    for cond in ({"cond": "eur", "cls": "conf", "W": 2.0}, {"cond": "us", "cls": "riskoff", "W": 4.0},
                 {"cond": "rho", "cls": "neg"}, {"cond": "evol", "cls": "hi"}, {"cond": "daytype", "cls": "not_t1"}):  # fmt: skip
        s, p = S.cond_strategy(base_label, **cond)
        CASES.append((s, p, refs[base_label][2], f"cond:{base_label}:{cond['cond']}"))

out = []
total_bad = 0
for strat, params, freq, label in CASES:
    full_md = build_md(freq)
    full = signals_of(strat, params, full_md)
    n = len(full_md.bars)
    bad = 0
    for k in cut_points(freq, n):
        part = signals_of(strat, params, build_md(freq, k))
        for nm in ("target", "stop", "take"):
            a, bb = getattr(full, nm), getattr(part, nm)
            if a is None or bb is None:
                continue
            if not same(a[:k], bb):
                bad += int((~((np.isnan(a[:k]) & np.isnan(bb)) | np.isclose(a[:k], bb, equal_nan=False))).sum())
    out.append({"label": label, "freq": freq, "mismatches": bad,
                "n_changes": int(np.isfinite(full.target).sum())})  # fmt: skip
    total_bad += bad
    print(f"{label:60s} {freq:4s} mismatches={bad} signal_changes={int(np.isfinite(full.target).sum())}", flush=True)

# ---- negative control: a strategy that peeks one bar ahead in the aux array must be caught
from rizalgo.strategies.base import Strategy, positions_to_signals


class Leaky(Strategy):
    name = "leaky_control"
    defaults = {}

    def signals(self, bars, params, ctx):
        e = ctx.aux["eur_c"]
        d = np.zeros(len(e))
        d[:-1] = np.sign(np.nan_to_num(e[1:] - e[:-1])) * 10.0  # uses the NEXT bar's EURUSD
        return positions_to_signals(d)


lk = Leaky()
full_md = build_md("1h")
full = signals_of(lk, {}, full_md)
neg_bad = 0
for k in (9000, 17000, 23000, 31000):
    part = signals_of(lk, {}, build_md("1h", k))
    a_, b_ = full.target[:k], part.target
    neg_bad += int((~((np.isnan(a_) & np.isnan(b_)) | np.isclose(a_, b_, equal_nan=False))).sum())
print("NEGATIVE CONTROL (strategy that peeks one aux bar ahead) mismatches:", neg_bad, "(must be > 0)")
bad = neg_bad

# ---- micro tests of the blackout mask
E = int(np.datetime64("2019-03-08T13:30", "ns").astype(np.int64))  # NFP 08:30 NY (EST)
ev = np.array([E], dtype=np.int64)
for freq, bef, aft, expect in (
    ("5m", 2, 2, ["13:25", "13:30"]),
    ("5m", 5, 5, ["13:25", "13:30"]),
    ("5m", 15, 15, ["13:15", "13:20", "13:25", "13:30", "13:35", "13:40"]),
    ("15m", 2, 2, ["13:15", "13:30"]),
    ("1h", 2, 2, ["13:00"]),
):
    day0 = np.datetime64("2019-03-08T12:00", "ns").astype(np.int64)
    step = FREQ_SECONDS[freq] * 10**9
    ts = day0 + np.arange(0, 12 * 3600 * 10**9 // step) * step
    m = F.blocked_bars(ts, step, ev, bef * F.NS_M, aft * F.NS_M)
    got = [str(np.datetime64(int(t), "ns"))[11:16] for t in ts[m]]
    ok = got == expect
    print(f"blackout mask {freq} +-{bef}/{aft} min: {got} expected {expect} -> {'OK' if ok else 'FAIL'}")
    total_bad += 0 if ok else 1

# ---- identity: overlay without blackout equals the base rule
from rizalgo import lab
from rizalgo.core.types import ExecConfig

ident = []
for lab_ in ("london_open_range_break", "structure_break_1h_trend", "prevday_first_break_low_vol"):
    st, pr, fq = refs[lab_]
    ov = S.STRATEGIES["f4_overlay"]
    p2 = ov.params({"base": lab_})
    ev_b, _ = lab.trial(F.MISSION, st, pr, ["XAUUSD"], fq, provider=prov, exec_cfg=ExecConfig())
    ev_o, _ = lab.trial(F.MISSION, ov, p2, ["XAUUSD"], fq, provider=prov, exec_cfg=ExecConfig())
    d = float(np.abs(ev_b.ret - ev_o.ret).max())
    print(f"identity {lab_}: base trades {ev_b.n_trades} overlay trades {ev_o.n_trades}, max |daily diff| {d:.2e}")
    ident.append({"base": lab_, "trades_base": int(ev_b.n_trades), "trades_overlay": int(ev_o.n_trades), "max_abs_daily_diff": d})
    total_bad += 0 if (d < 1e-12 and ev_b.n_trades == ev_o.n_trades) else 1

json.dump({"cases": out, "identity": ident, "negative_control_mismatches": bad,
           "total_mismatches": total_bad}, open(F.RESULTS / "causality_check.json", "w"), indent=1)
print("TOTAL MISMATCHES / FAILURES", total_bad)
