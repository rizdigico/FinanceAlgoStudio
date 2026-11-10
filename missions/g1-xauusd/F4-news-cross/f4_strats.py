"""F4 strategies and setups (news calendar and cross-asset conditioning), mission g1-xauusd.

Names (ledger keys; a changed logic needs a new name):
    f4_overlay   a reference rule (its own simulated trades, stops and targets kept) with a news
                 blackout (flat from N minutes before to N minutes after tier-1 / tier-1+2
                 releases, bar-quantised: every bar overlapping the window is blocked), optional
                 re-entry after the window, and an optional trading-day-type filter
    f4_release   release-driven positions: reaction (continuation / fade after the first w
                 minutes), pre-release drift, day-before and day-after positions
    f4_cond      EventStrategy setup: a reference setup's signals masked by a pre-declared
                 cross-asset / calendar condition (EURUSD or US500 over the last W hours in
                 z-units, gold/US500 correlation sign, EURUSD volatility rank, day type)
    f4_resid     gold's move over the last lb hours net of its rolling beta to EURUSD: fade or follow

Conventions: a decision at the close of bar i executes at the open of bar i+1; positions are sized
with ``vol_target_units`` (frozen at entry) except the overlay / cond rules, which keep the sizing
of the reference rule. Calendar release times are scheduled in advance and so are causal inputs;
EURUSD / US500 arrive as ``ctx.aux`` arrays built by ``f4lib.AuxProvider``.
"""

from __future__ import annotations

import types

import numpy as np

import f4lib as F
import shadow as SH
from f4feat import (
    bars_per_day,
    clock,
    log_ret,
    nan_roll_corr_beta,
    nan_roll_std,
    prior_day_rank,
    xz,
)
from rizalgo.core.types import FREQ_SECONDS, BarData, Signals
from rizalgo.strategies.base import Context, Strategy, positions_to_signals, vol_target_units
from rizalgo.strategies.events import SETUPS, EventStrategy, Setup, register_setup

_REFS: dict | None = None


def refs() -> dict:
    global _REFS
    if _REFS is None:
        _REFS = F.reference_rules()
    return _REFS


# ----------------------------------------------------------------------------- overlay


def compose_signals(n, tr, blocked, allowed, reentry) -> Signals:
    target = np.full(n, np.nan)
    stop = np.full(n, np.nan)
    take = np.full(n, np.nan)
    for k in range(len(tr["e"])):
        if not allowed[k]:
            continue
        e, tl = int(tr["e"][k]), int(tr["t_last"][k])
        side, qty = tr["side"][k], tr["qty"][k]
        kind = int(tr["kind"][k])
        segs = []
        j = e
        while j <= tl:
            if blocked[j]:
                j += 1
                continue
            s = j
            while j <= tl and not blocked[j]:
                j += 1
            segs.append((s, j - 1))
        if not segs:
            continue
        if not reentry:
            if segs[0][0] != e:  # the entry bar itself is inside a blackout: trade denied
                continue
            segs = segs[:1]
        for s, u in segs:
            if s <= 0:
                continue
            target[s - 1] = side * qty
            stop[s - 1] = tr["stop"][k]
            take[s - 1] = tr["take"][k]
            if (u < tl or kind == SH.KIND_TIME) and u < n:
                target[u] = 0.0  # flat at the open of bar u+1
    return Signals(target, stop, take)


DAY_RULES = {
    "all": None, "not_t1": (0, 2), "not_t12": (0,), "only_t1": (1,), "only_t12": (1, 2),
    "only_none": (0,), "only_t2": (2,), "t1_or_none": (0, 1),
}  # fmt: skip


class F4Overlay(Strategy):
    name = "f4_overlay"
    defaults = {"base": "london_open_range_break", "blk_before": 0.0, "blk_after": 0.0,
                "blk_tier": "t1", "reentry": False, "days": "all"}  # fmt: skip

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        p = params
        strat, bparams, bfreq = refs()[p["base"]]
        if bars.freq != bfreq:
            raise ValueError(f"base {p['base']} runs on {bfreq} bars, got {bars.freq}")
        md = types.SimpleNamespace(bars=bars, inst=ctx.instrument, q2a=ctx.q2a, aux=ctx.aux)
        tr = SH.shadow_trades(strat, bparams, md)
        n = len(bars)
        bns = F.bar_ns(bars.freq)
        # one virtual bar after the data (the next open, one bar later) so that an entry decided at
        # the last bar is judged against the blackout too
        ts_ext = np.append(bars.ts, bars.ts[-1] + bns)
        if p["blk_before"] > 0 or p["blk_after"] > 0:
            ev = F.event_ns(p["blk_tier"])
            blocked = F.blocked_bars(ts_ext, bns, ev, p["blk_before"] * F.NS_M, p["blk_after"] * F.NS_M)
        else:
            blocked = np.zeros(n + 1, bool)
        allowed = np.ones(len(tr["e"]), bool)
        rule = DAY_RULES[p["days"]]
        if rule is not None and len(allowed):
            from rizalgo.features.sessions import trading_day

            dt = F.day_type_of_td(trading_day(ts_ext[tr["e"].astype(int)]))
            allowed = np.isin(dt, rule)
        return compose_signals(n, tr, blocked, allowed, bool(p["reentry"]))


# ----------------------------------------------------------------------------- release


def _first_ge(a, v):
    return int(np.searchsorted(a, v, side="left"))


class F4Release(Strategy):
    # v1 (name f4_release) had a flaw in day_window: a trading day without a 16:30 bar (early
    # closes) made the position "hold to the end of the data" and blocked all later events of
    # the day-before / day-after modes. react and pre modes are unaffected. The fixed version is
    # registered as f4_release2 (class F4Release2); v1 rows in the results are kept, flagged.
    _fix_day_window = False
    # v4 fix: on days that start with the 17:00-18:00 New York bars (summer, vendor break at 22:00 UTC)
    # those bars have linear hour >= 40.5 and were taken as the day's FLAT bar; the flat bar must come
    # after the entry bar
    _fix_exit_after_entry = False
    name = "f4_release"
    defaults = {
        "mode": "react", "ev": "t1", "w": 15, "hold_h": 2.0, "dir": 1, "min_z": 0.0,
        "trend_h": 0.0, "trend_agree": 0, "eur_agree": 0, "eur_min_z": 0.5,
        "pre_h": 24.0, "pre_exit_min": 15.0, "side": 1, "day_dir": 1,
        "ann_vol": 0.10, "years": None,
    }  # fmt: skip

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        p = params
        n = len(bars)
        freq = bars.freq
        bns = F.bar_ns(freq)
        bar_s = FREQ_SECONDS[freq]
        ts = bars.ts
        close_ts = ts + bns
        c = bars.mid_c
        ck = clock(bars)
        Lc = ck["Lc"]
        sd = nan_roll_std(log_ret(c, 1), 20 * bars_per_day(freq))
        units = vol_target_units(bars, ctx, p["ann_vol"])
        eur = ctx.aux.get("eur_c") if ctx.aux else None
        sdE = nan_roll_std(log_ret(eur, 1), 20 * bars_per_day(freq)) if eur is not None else None
        # all scheduled releases from the first bar on: the calendar is known in advance, so events
        # after the end of the data are legitimate inputs (needed for prefix invariance of the
        # pre-release and day-before positions); modes that need post-release prices skip them
        ev = F.event_ns(p["ev"], int(ts[0]), None)
        d = np.zeros(n)
        busy = -1
        w_ns = int(p["w"] * F.NS_M)
        nw = max(1, int(round(p["w"] * 60 / bar_s)))
        td_all = ck["td"]
        days, first = ck["days"], ck["first"]
        last = np.append(first[1:], n) - 1

        def day_window(k):
            """(decision bar for the entry at 19:00 NY or later, decision bar of the 16:30 flat)
            on dense trading-day index k, or None."""
            a, b = int(first[k]), int(last[k])
            idx = np.arange(a, b + 1)
            ent = idx[(Lc[idx] >= 19.0) & (Lc[idx] < 40.5)]
            ex = idx[Lc[idx] >= 40.5]
            if len(ent) and self._fix_exit_after_entry:
                ex = ex[ex > ent[0]]
            if len(ent) == 0:
                return None
            if len(ex):
                return int(ent[0]), int(ex[0])
            if self._fix_day_window and k < len(days) - 1:
                return int(ent[0]), b  # early close: flat at the day's last bar
            # no 16:30 bar yet (the data ends first): hold to the end of the data
            return int(ent[0]), n

        for E in ev:
            i_pre = _first_ge(close_ts, E)
            if p["mode"] == "react" and (i_pre >= n or close_ts[i_pre] != E or i_pre < 30):
                continue
            if p["mode"] == "react":
                i_dec = _first_ge(close_ts, E + w_ns)
                if i_dec >= n or close_ts[i_dec] != E + w_ns or i_dec <= busy:
                    continue
                m = np.log(c[i_dec] / c[i_pre])
                z = m / (sd[i_pre] * np.sqrt(nw)) if np.isfinite(sd[i_pre]) and sd[i_pre] > 0 else np.nan
                if not np.isfinite(z) or abs(z) < p["min_z"] or m == 0:
                    continue
                s = 1.0 if m > 0 else -1.0
                if p["trend_h"] > 0 and p["trend_agree"] != 0:
                    k = int(round(p["trend_h"] * 3600 / bar_s))
                    if i_pre - k < 0 or (ts[i_pre] - ts[i_pre - k]) > k * bns + 2 * F.NS_H:
                        continue
                    tr_ = np.sign(np.log(c[i_pre] / c[i_pre - k]))
                    if tr_ == 0 or (tr_ == s) != (p["trend_agree"] > 0):
                        continue
                if p["eur_agree"] != 0:
                    if eur is None or not (np.isfinite(eur[i_dec]) and np.isfinite(eur[i_pre])):
                        continue
                    ze = np.log(eur[i_dec] / eur[i_pre]) / (sdE[i_pre] * np.sqrt(nw))
                    if not np.isfinite(ze):
                        continue
                    conf = (np.sign(ze) == s) and abs(ze) >= p["eur_min_z"]
                    if conf != (p["eur_agree"] > 0):
                        continue
                direction = p["dir"] * s
                # exit: hold_h hours after the entry, never later than the 16:30 NY flat
                j = i_dec + 1
                while j < n and Lc[j] < 40.5 and td_all[j] == td_all[i_dec]:
                    j += 1
                i_flat = j  # == n: the flat bar is not in the data yet, hold to the end
                if p["hold_h"] > 0:
                    i_h = _first_ge(close_ts, close_ts[i_dec] + int(p["hold_h"] * F.NS_H))
                    i_x = min(i_h, i_flat)
                else:
                    i_x = i_flat
                if i_x <= i_dec:
                    continue
                d[i_dec:i_x] = direction * units[i_dec]
                busy = i_x
            elif p["mode"] == "pre":
                t0 = E - int(p["pre_h"] * F.NS_H)
                i0 = _first_ge(close_ts, t0)
                while i0 < n and not (19.0 <= Lc[i0] < 40.5):
                    i0 += 1
                t_exit = E - int(p["pre_exit_min"] * F.NS_M)
                i_x = int(np.searchsorted(close_ts, t_exit, side="right")) - 1
                if t_exit > close_ts[-1]:
                    i_x = n  # exit bar not in the data yet: hold to the end
                if i0 >= n or i_x <= i0 or i0 <= busy or close_ts[i0] > t_exit:
                    continue
                d[i0:i_x] = p["side"] * units[i0]
                busy = i_x
            elif p["mode"] in ("daybefore", "dayafter"):
                tdE = trading_day_of(E)
                wdE = int((tdE + 3) % 7)  # 0 = Monday
                if p["mode"] == "daybefore":
                    tdk = tdE - (3 if wdE == 0 else 1)  # previous weekday, by calendar
                    k = int(np.searchsorted(days, tdk))
                    if k >= len(days) or days[k] != tdk:
                        continue
                    direction = p["side"]
                else:
                    if i_pre >= n or close_ts[i_pre] != E:
                        continue
                    kE = int(np.searchsorted(days, tdE))
                    if kE >= len(days) or days[kE] != tdE:
                        continue
                    w_ = day_window(kE)
                    if w_ is None or w_[1] >= n or i_pre >= w_[1]:
                        continue
                    i_end = w_[1]
                    nb = i_end - i_pre
                    R = np.log(c[i_end] / c[i_pre]) / (sd[i_pre] * np.sqrt(nb)) if sd[i_pre] > 0 else np.nan
                    if not np.isfinite(R) or abs(R) < p["min_z"] or R == 0:
                        continue
                    direction = p["day_dir"] * (1.0 if R > 0 else -1.0)
                    tdk = tdE + (3 if wdE == 4 else 1)  # next weekday, by calendar
                    k = int(np.searchsorted(days, tdk))
                    if k >= len(days) or days[k] != tdk:
                        continue
                w2 = day_window(k)
                if w2 is None or w2[0] <= busy or w2[1] <= w2[0]:
                    continue
                d[w2[0] : w2[1]] = direction * units[w2[0]]
                busy = w2[1]
            else:
                raise ValueError(p["mode"])
        return positions_to_signals(d)


class F4Release2(F4Release):
    _fix_day_window = True
    name = "f4_release2"


class F4Release3(F4Release2):
    """f4_release2 plus mode "evday": hold the position over the whole trading day of a release,
    through the release (entry at the first bar closing at or after ``start_L`` on the event's
    trading day, flat at the 16:30 New York bar). Motivated by the announcement-premium
    literature and the descriptive release-day table in q7_descriptive.py (a post-hoc choice)."""

    name = "f4_release3"
    defaults = {**F4Release2.defaults, "start_L": 19.0, "end_L": 40.5}

    def signals(self, bars, params, ctx):
        p = params
        if p["mode"] != "evday":
            return super().signals(bars, p, ctx)
        n = len(bars)
        ck = clock(bars)
        Lc, days, first = ck["Lc"], ck["days"], ck["first"]
        last = np.append(first[1:], n) - 1
        units = vol_target_units(bars, ctx, p["ann_vol"])
        ev = F.event_ns(p["ev"], int(bars.ts[0]), None)
        d = np.zeros(n)
        start_L = max(19.0, float(p["start_L"]))
        for E in ev:
            tdE = trading_day_of(E)
            k = int(np.searchsorted(days, tdE))
            if k >= len(days) or days[k] != tdE:
                continue
            a, b = int(first[k]), int(last[k])
            idx = np.arange(a, b + 1)
            ent = idx[(Lc[idx] >= start_L) & (Lc[idx] < p["end_L"])]
            ex = idx[Lc[idx] >= p["end_L"]]
            if len(ent) and self._fix_exit_after_entry:
                ex = ex[ex > ent[0]]
            if len(ent) == 0:
                continue
            i0 = int(ent[0])
            if len(ex):
                i1 = int(ex[0])
            else:
                i1 = n if k == len(days) - 1 else b
            if i1 <= i0:
                continue
            d[i0:i1] = p["side"] * units[i0]
        return positions_to_signals(d)


class F4Release4(F4Release3):
    """f4_release3 with the day-window exit-after-entry fix (see _fix_exit_after_entry)."""

    _fix_exit_after_entry = True
    name = "f4_release4"


def trading_day_of(E: int) -> int:
    from rizalgo.features.sessions import trading_day

    return int(trading_day(np.array([E], dtype=np.int64))[0])


# ----------------------------------------------------------------------------- conditioning


def cond_masks(bars: BarData, ctx: Context, p: dict):
    """(long_ok, short_ok) for the f4_cond conditions (all causal, NaN -> not ok)."""
    n = len(bars)
    freq = bars.freq
    ts = bars.ts
    W = float(p["W"])
    thr = float(p["thr"])
    ok = np.ones(n, bool)
    lok = np.ones(n, bool)
    sok = np.ones(n, bool)
    kind = p["cond"]
    if kind in ("none", None):
        return lok, sok
    ck = clock(bars)
    if kind == "eur":
        z = xz(ctx.aux["eur_c"], ts, freq, W)
        cls = p["cls"]
        with np.errstate(invalid="ignore"):
            if cls == "conf":
                lok, sok = z >= thr, z <= -thr
            elif cls == "opp":
                lok, sok = z <= -thr, z >= thr
            elif cls == "notconf":  # not confirmed (flat or opposite); NaN -> excluded
                lok = np.isfinite(z) & ~(z >= thr)
                sok = np.isfinite(z) & ~(z <= -thr)
            elif cls == "flat":
                lok = sok = np.abs(z) < thr
            else:
                raise ValueError(cls)
    elif kind == "us":
        z = xz(ctx.aux["us_c"], ts, freq, W)
        cls = p["cls"]
        with np.errstate(invalid="ignore"):
            if cls == "riskoff":
                lok = sok = z <= -thr
            elif cls == "riskon":
                lok = sok = z >= thr
            elif cls == "neutral":
                lok = sok = np.abs(z) < thr
            elif cls == "agree":  # US500 moving in the break direction
                lok, sok = z >= thr, z <= -thr
            elif cls == "against":
                lok, sok = z <= -thr, z >= thr
            elif cls == "notriskoff":
                lok = sok = np.isfinite(z) & ~(z <= -thr)
            else:
                raise ValueError(cls)
    elif kind == "rho":
        g = log_ret(bars.mid_c, 1)
        u = log_ret(ctx.aux["us_c"], 1)
        rho, _ = nan_roll_corr_beta(u, g, int(p["rho_days"]) * bars_per_day(freq))
        with np.errstate(invalid="ignore"):
            m = rho < p["rho_thr"] if p["cls"] == "neg" else rho >= p["rho_thr"]
        lok = sok = m
    elif kind == "evol":
        r1 = log_ret(ctx.aux["eur_c"], 1)
        sd = nan_roll_std(r1, 20 * bars_per_day(freq))
        rk = prior_day_rank(sd, ck)
        with np.errstate(invalid="ignore"):
            if p["cls"] == "hi":
                m = rk >= 2.0 / 3.0
            elif p["cls"] == "lo":
                m = rk <= 1.0 / 3.0
            else:
                m = (rk > 1.0 / 3.0) & (rk < 2.0 / 3.0)
        lok = sok = m
    elif kind == "daytype":
        rule = DAY_RULES[p["cls"]]
        dt = F.day_type_of_td(ck["td"])
        m = np.isin(dt, rule)
        lok = sok = m
    else:
        raise ValueError(kind)
    return lok & ok, sok & ok


COND_DEFAULTS = {"base": "london_open_range_break", "cond": "none", "cls": "conf", "W": 2.0,
                 "thr": 0.5, "rho_days": 20, "rho_thr": 0.0}  # fmt: skip


@register_setup("f4_cond", dict(COND_DEFAULTS))
def f4_cond(bars, ctx, p):
    """A reference rule's signals masked by a cross-asset / calendar condition. The base rule's
    stops and management come from the reference parameters (copied to the top level)."""
    strat, bparams, bfreq = refs()[p["base"]]
    spec = SETUPS[bparams["setup"]]
    su = spec.fn(bars, ctx, {**spec.defaults, **bparams})
    lok, sok = cond_masks(bars, ctx, p)
    su.long = np.asarray(su.long) & lok
    su.short = np.asarray(su.short) & sok
    return su


_MGMT_KEYS = ("atr_len", "stop_atr", "target_r", "max_hold_bars", "flat_hour", "flat_tz",
              "max_trades_per_day", "risk_frac", "cooldown_bars", "breakeven_at_r", "entry_ttl",
              "max_leverage")  # fmt: skip


def cond_overrides(base: str, **cond) -> dict:
    """Parameter overrides for EventStrategy('f4_cond'): the reference rule's management
    parameters at the top level plus the condition."""
    strat, bparams, bfreq = refs()[base]
    ov = {k: bparams[k] for k in _MGMT_KEYS if k in bparams}
    ov["base"] = base
    ov.update(cond)
    return ov


# ----------------------------------------------------------------------------- residual


class F4Resid(Strategy):
    name = "f4_resid"
    defaults = {"lb": 4, "beta_days": 20, "thr": 2.0, "mode": "rev", "hold": 4, "e0": 19.0,
                "e1": 38.0, "exit_h": 40.0, "ann_vol": 0.10}  # fmt: skip

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        p = params
        n = len(bars)
        freq = bars.freq
        bns = F.bar_ns(freq)
        bpd = bars_per_day(freq)
        c = bars.mid_c
        eur = ctx.aux["eur_c"]
        lb = int(p["lb"])
        rg, re = log_ret(c, 1), log_ret(eur, 1)
        rho, beta = nan_roll_corr_beta(re, rg, int(p["beta_days"]) * bpd)
        res1 = rg - beta * re
        sd = nan_roll_std(res1, int(p["beta_days"]) * bpd)
        gk, ek = log_ret(c, lb), log_ret(eur, lb)
        ok_lag = F.lag_valid(bars.ts, lb, bns)
        with np.errstate(invalid="ignore", divide="ignore"):
            z = (gk - beta * ek) / (sd * np.sqrt(lb))
        z[~ok_lag] = np.nan
        z[~np.isfinite(z)] = np.nan
        ck = clock(bars)
        L, Ln = ck["L"], ck["Lc"]
        units = vol_target_units(bars, ctx, p["ann_vol"])
        d = np.zeros(n)
        pos = 0.0
        left = 0
        prev_big = False
        thr = float(p["thr"])
        sgn = -1.0 if p["mode"] == "rev" else 1.0
        hold = int(p["hold"])
        for i in range(n):
            zi = z[i]
            big = np.isfinite(zi) and abs(zi) >= thr
            if pos != 0.0:
                left -= 1
                if left <= 0 or Ln[i] >= p["exit_h"] or ck["tdn"][i] != ck["td"][i]:
                    pos = 0.0
            if pos == 0.0 and big and not prev_big and p["e0"] <= L[i] < p["e1"] and 19.0 <= Ln[i] < p["exit_h"]:
                pos = sgn * (1.0 if zi > 0 else -1.0) * units[i]
                left = hold
            prev_big = bool(big)
            d[i] = pos
        return positions_to_signals(d)


STRATEGIES = {
    "f4_overlay": F4Overlay(),
    "f4_release": F4Release(),
    "f4_release2": F4Release2(),
    "f4_release3": F4Release3(),
    "f4_release4": F4Release4(),
    "f4_resid": F4Resid(),
}


def cond_strategy(base: str, **cond):
    """EventStrategy wrapper for a conditioned reference rule + its parameters."""
    s = EventStrategy("f4_cond")
    return s, s.params(cond_overrides(base, **cond))
