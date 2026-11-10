"""Event-driven single-instrument simulator (Numba).

Timing: a decision made at the close of bar i is acted on in bar i+1.

Fill rules (pessimistic mode, the default):
  * market orders fill at the next bar's open on the correct side of the book, plus slippage;
  * protective stops fill at the stop price minus slippage, or at the open if price gapped through;
  * limit orders (entries and targets) need price to trade THROUGH the level, not just touch it;
  * if a stop and a target are both reachable inside one bar, the stop is taken;
  * a position opened inside a bar can be stopped in that bar but cannot reach its target in it.
Optimistic mode flips the last three, and exists only to measure how much the result depends
on intrabar ordering.

Buys pay the ask, sells receive the bid. Long positions are marked and stopped on bid prices,
short positions on ask prices.
"""

from __future__ import annotations

import numpy as np
from numba import njit

REASON_SIGNAL = 0
REASON_STOP = 1
REASON_TAKE = 2
REASON_END = 3


@njit(cache=True)
def _lcg(state: np.ndarray) -> float:
    # small deterministic generator so results do not depend on numba's global RNG state
    state[0] = (state[0] * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
    return ((state[0] >> 11) & 0x1FFFFFFFFFFFFF) / 9007199254740992.0


@njit(cache=True)
def simulate(
    bid_o,
    bid_h,
    bid_l,
    bid_c,
    ask_o,
    ask_h,
    ask_l,
    ask_c,
    target,
    stop,
    take,
    entry_kind,
    entry_px,
    q2a,  # quote currency -> account currency, per bar
    carry_long,  # financing cost per unit held long through bar j, price units (+ = cost)
    carry_short,
    slip_arr,  # adverse slippage per fill at bar j, price units
    comm_bps,
    comm_unit,
    pessimistic,
    skip_prob,
    seed,
    max_trades,
):
    n = bid_o.shape[0]
    eq_c = np.zeros(n)
    eq_l = np.zeros(n)
    eq_h = np.zeros(n)
    pos_out = np.zeros(n)

    t_entry_i = np.empty(max_trades, np.int64)
    t_exit_i = np.empty(max_trades, np.int64)
    t_side = np.empty(max_trades, np.int8)
    t_qty = np.empty(max_trades)
    t_entry_px = np.empty(max_trades)
    t_exit_px = np.empty(max_trades)
    t_pnl = np.empty(max_trades)
    t_costs = np.empty(max_trades)
    t_mae = np.empty(max_trades)
    t_mfe = np.empty(max_trades)
    t_reason = np.empty(max_trades, np.int8)
    nt = 0

    rng = np.empty(1, np.uint64)
    rng[0] = np.uint64(seed * 2654435761 + 88172645463325252)

    cash = 0.0  # realised PnL net of all costs, account currency
    pos = 0.0
    avg = 0.0  # average entry price of the open position
    cur_stop = np.nan
    cur_take = np.nan

    tot_comm = 0.0
    tot_slip = 0.0
    tot_carry = 0.0

    # per-episode (flat to flat) tracking
    ep_open = False
    ep_i = 0
    ep_side = 0
    ep_qty = 0.0
    ep_entry_px = 0.0
    ep_cash0 = 0.0
    ep_costs = 0.0
    ep_mae = 0.0
    ep_mfe = 0.0

    for j in range(n):
        slip = slip_arr[j]
        exit_reason = REASON_SIGNAL
        opened_this_bar = False
        traded_this_bar = False

        # ---- financing on the position carried into this bar
        if pos != 0.0:
            c = carry_long[j] if pos > 0 else carry_short[j]
            if c != 0.0:
                amt = c * abs(pos) * q2a[j]
                cash -= amt
                tot_carry += amt
                ep_costs += amt

        pend_kind = 0
        pend_px = np.nan
        pend_tgt = np.nan

        if j > 0:
            i = j - 1
            tgt = target[i]
            kind = entry_kind[i]
            if kind == 0:
                if not np.isnan(tgt) and tgt != pos:
                    delta = tgt - pos
                    do_fill = True
                    if pos == 0.0 and skip_prob > 0.0:
                        if _lcg(rng) < skip_prob:
                            do_fill = False
                    if do_fill:
                        # ---------- market fill at the open
                        if delta > 0:
                            px = ask_o[j] + slip
                        else:
                            px = bid_o[j] - slip
                        # (inlined fill)
                        qf = abs(delta)
                        comm = (comm_unit * qf + comm_bps * 1e-4 * px * qf) * q2a[j]
                        scost = slip * qf * q2a[j]
                        cash -= comm
                        tot_comm += comm
                        tot_slip += scost
                        new_pos = pos + delta
                        if pos == 0.0:
                            avg = px
                            ep_open = True
                            ep_i = j
                            ep_side = 1 if new_pos > 0 else -1
                            ep_qty = abs(new_pos)
                            ep_entry_px = px
                            ep_cash0 = cash + comm
                            ep_costs = comm + scost
                            ep_mae = 0.0
                            ep_mfe = 0.0
                            cur_stop = np.nan
                            cur_take = np.nan
                            opened_this_bar = True
                        elif (pos > 0) == (delta > 0):
                            # adding to the position
                            avg = (avg * abs(pos) + px * qf) / (abs(pos) + qf)
                            ep_costs += comm + scost
                            if abs(new_pos) > ep_qty:
                                ep_qty = abs(new_pos)
                        else:
                            closed = min(qf, abs(pos))
                            sign = 1.0 if pos > 0 else -1.0
                            cash += (px - avg) * closed * sign * q2a[j]
                            ep_costs += comm + scost
                            if abs(delta) >= abs(pos):
                                # flat, or flipped through flat
                                if nt < max_trades:
                                    t_entry_i[nt] = ep_i
                                    t_exit_i[nt] = j
                                    t_side[nt] = ep_side
                                    t_qty[nt] = ep_qty
                                    t_entry_px[nt] = ep_entry_px
                                    t_exit_px[nt] = px
                                    # commission for the flipped part belongs to the new trade
                                    rem = abs(delta) - abs(pos)
                                    frac_new = rem / qf
                                    t_pnl[nt] = cash - ep_cash0 + comm * frac_new
                                    t_costs[nt] = ep_costs - (comm + scost) * frac_new
                                    t_mae[nt] = ep_mae
                                    t_mfe[nt] = ep_mfe
                                    t_reason[nt] = REASON_SIGNAL
                                    nt += 1
                                ep_open = False
                                cur_stop = np.nan
                                cur_take = np.nan
                                if abs(delta) > abs(pos):
                                    rem = abs(delta) - abs(pos)
                                    frac_new = rem / qf
                                    avg = px
                                    ep_open = True
                                    ep_i = j
                                    ep_side = 1 if new_pos > 0 else -1
                                    ep_qty = abs(new_pos)
                                    ep_entry_px = px
                                    ep_cash0 = cash + comm * frac_new
                                    ep_costs = (comm + scost) * frac_new
                                    ep_mae = 0.0
                                    ep_mfe = 0.0
                                    opened_this_bar = True
                        pos = new_pos
                        traded_this_bar = True
            else:
                if not np.isnan(tgt) and not np.isnan(entry_px[i]) and tgt != pos:
                    pend_kind = kind
                    pend_px = entry_px[i]
                    pend_tgt = tgt

            # protective levels decided at bar i apply to whatever position now exists
            if pos != 0.0:
                if not np.isnan(stop[i]):
                    cur_stop = stop[i]
                if not np.isnan(take[i]):
                    cur_take = take[i]

        # ---- intrabar protective stop / target for the open position
        if pos != 0.0 and (not np.isnan(cur_stop) or not np.isnan(cur_take)):
            hit_stop = False
            hit_take = False
            if pos > 0:
                if not np.isnan(cur_stop) and bid_l[j] <= cur_stop:
                    hit_stop = True
                if not np.isnan(cur_take):
                    if pessimistic:
                        hit_take = bid_h[j] > cur_take
                    else:
                        hit_take = bid_h[j] >= cur_take
            else:
                if not np.isnan(cur_stop) and ask_h[j] >= cur_stop:
                    hit_stop = True
                if not np.isnan(cur_take):
                    if pessimistic:
                        hit_take = ask_l[j] < cur_take
                    else:
                        hit_take = ask_l[j] <= cur_take
            do_stop = hit_stop and (pessimistic or not hit_take)
            do_take = hit_take and not do_stop
            if do_stop or do_take:
                qf = abs(pos)
                sign = 1.0 if pos > 0 else -1.0
                if do_stop:
                    if pos > 0:
                        px = min(cur_stop, bid_o[j]) - slip
                    else:
                        px = max(cur_stop, ask_o[j]) + slip
                    scost = slip * qf * q2a[j]
                    exit_reason = REASON_STOP
                else:
                    px = cur_take
                    scost = 0.0
                    exit_reason = REASON_TAKE
                comm = (comm_unit * qf + comm_bps * 1e-4 * px * qf) * q2a[j]
                cash += (px - avg) * qf * sign * q2a[j] - comm
                tot_comm += comm
                tot_slip += scost
                ep_costs += comm + scost
                # the adverse excursion of a stopped trade is at least its loss
                if nt < max_trades:
                    t_entry_i[nt] = ep_i
                    t_exit_i[nt] = j
                    t_side[nt] = ep_side
                    t_qty[nt] = ep_qty
                    t_entry_px[nt] = ep_entry_px
                    t_exit_px[nt] = px
                    t_pnl[nt] = cash - ep_cash0
                    t_costs[nt] = ep_costs
                    t_mae[nt] = min(ep_mae, cash - ep_cash0)
                    t_mfe[nt] = max(ep_mfe, cash - ep_cash0)
                    t_reason[nt] = exit_reason
                    nt += 1
                pos = 0.0
                ep_open = False
                cur_stop = np.nan
                cur_take = np.nan
                traded_this_bar = True

        # ---- pending stop / limit entry, live for this bar only
        if pend_kind != 0 and pend_tgt != pos:
            delta = pend_tgt - pos
            trig = False
            px = 0.0
            slipped = 0.0
            if pend_kind == 1:  # stop order
                if delta > 0:
                    if ask_h[j] >= pend_px:
                        trig = True
                        px = max(pend_px, ask_o[j]) + slip
                        slipped = slip
                else:
                    if bid_l[j] <= pend_px:
                        trig = True
                        px = min(pend_px, bid_o[j]) - slip
                        slipped = slip
            else:  # limit order
                if delta > 0:
                    if (ask_l[j] < pend_px) or (not pessimistic and ask_l[j] <= pend_px):
                        trig = True
                        px = min(pend_px, ask_o[j])
                else:
                    if (bid_h[j] > pend_px) or (not pessimistic and bid_h[j] >= pend_px):
                        trig = True
                        px = max(pend_px, bid_o[j])
            if trig and pos == 0.0 and skip_prob > 0.0:
                if _lcg(rng) < skip_prob:
                    trig = False
            if trig:
                qf = abs(delta)
                comm = (comm_unit * qf + comm_bps * 1e-4 * px * qf) * q2a[j]
                scost = slipped * qf * q2a[j]
                cash -= comm
                tot_comm += comm
                tot_slip += scost
                new_pos = pos + delta
                if pos != 0.0 and (pos > 0) != (delta > 0):
                    closed = min(qf, abs(pos))
                    sign = 1.0 if pos > 0 else -1.0
                    cash += (px - avg) * closed * sign * q2a[j]
                    ep_costs += comm + scost
                    if abs(delta) >= abs(pos):
                        rem = abs(delta) - abs(pos)
                        frac_new = rem / qf
                        if nt < max_trades:
                            t_entry_i[nt] = ep_i
                            t_exit_i[nt] = j
                            t_side[nt] = ep_side
                            t_qty[nt] = ep_qty
                            t_entry_px[nt] = ep_entry_px
                            t_exit_px[nt] = px
                            t_pnl[nt] = cash - ep_cash0 + comm * frac_new
                            t_costs[nt] = ep_costs - (comm + scost) * frac_new
                            t_mae[nt] = ep_mae
                            t_mfe[nt] = ep_mfe
                            t_reason[nt] = REASON_SIGNAL
                            nt += 1
                        ep_open = False
                        cur_stop = np.nan
                        cur_take = np.nan
                        if rem > 0:
                            avg = px
                            ep_open = True
                            ep_i = j
                            ep_side = 1 if new_pos > 0 else -1
                            ep_qty = abs(new_pos)
                            ep_entry_px = px
                            ep_cash0 = cash + comm * frac_new
                            ep_costs = (comm + scost) * frac_new
                            ep_mae = 0.0
                            ep_mfe = 0.0
                            opened_this_bar = True
                elif pos == 0.0:
                    avg = px
                    ep_open = True
                    ep_i = j
                    ep_side = 1 if new_pos > 0 else -1
                    ep_qty = abs(new_pos)
                    ep_entry_px = px
                    ep_cash0 = cash + comm
                    ep_costs = comm + scost
                    ep_mae = 0.0
                    ep_mfe = 0.0
                    cur_stop = np.nan
                    cur_take = np.nan
                    opened_this_bar = True
                else:
                    avg = (avg * abs(pos) + px * qf) / (abs(pos) + qf)
                    ep_costs += comm + scost
                    if abs(new_pos) > ep_qty:
                        ep_qty = abs(new_pos)
                pos = new_pos
                traded_this_bar = True

                # protective levels for the freshly triggered position
                if pos != 0.0 and j > 0:
                    if not np.isnan(stop[j - 1]):
                        cur_stop = stop[j - 1]
                    if not np.isnan(take[j - 1]):
                        cur_take = take[j - 1]
                    # same-bar stop-out: the order of events inside the bar is unknown, so
                    # assume the worst. Targets are never credited in the entry bar here.
                    hit = False
                    if not np.isnan(cur_stop):
                        if pos > 0 and bid_l[j] <= cur_stop:
                            hit = True
                        elif pos < 0 and ask_h[j] >= cur_stop:
                            hit = True
                    took = False
                    if not pessimistic and not hit and not np.isnan(cur_take):
                        if pos > 0 and bid_h[j] >= cur_take:
                            took = True
                        elif pos < 0 and ask_l[j] <= cur_take:
                            took = True
                    if (hit and pessimistic) or (hit and not pessimistic and not took) or took:
                        qf = abs(pos)
                        sign = 1.0 if pos > 0 else -1.0
                        if took:
                            px2 = cur_take
                            sc2 = 0.0
                            r2 = REASON_TAKE
                        else:
                            # If the entry itself filled beyond the stop (a gap through both
                            # the limit and the stop), the stop is already breached: the exit
                            # is an immediate market order from the entry price, across the
                            # spread. Exiting at the stop level would book a profit that never
                            # existed.
                            spr = ask_o[j] - bid_o[j]
                            if sign > 0 and px <= cur_stop:
                                px2 = px - spr - slip
                            elif sign < 0 and px >= cur_stop:
                                px2 = px + spr + slip
                            else:
                                px2 = cur_stop - slip * sign
                            sc2 = slip * qf * q2a[j]
                            r2 = REASON_STOP
                        comm2 = (comm_unit * qf + comm_bps * 1e-4 * px2 * qf) * q2a[j]
                        cash += (px2 - avg) * qf * sign * q2a[j] - comm2
                        tot_comm += comm2
                        tot_slip += sc2
                        ep_costs += comm2 + sc2
                        if nt < max_trades:
                            t_entry_i[nt] = ep_i
                            t_exit_i[nt] = j
                            t_side[nt] = ep_side
                            t_qty[nt] = ep_qty
                            t_entry_px[nt] = ep_entry_px
                            t_exit_px[nt] = px2
                            t_pnl[nt] = cash - ep_cash0
                            t_costs[nt] = ep_costs
                            t_mae[nt] = min(ep_mae, cash - ep_cash0)
                            t_mfe[nt] = max(ep_mfe, cash - ep_cash0)
                            t_reason[nt] = r2
                            nt += 1
                        pos = 0.0
                        ep_open = False
                        cur_stop = np.nan
                        cur_take = np.nan

        # ---- mark to market
        prev = eq_c[j - 1] if j > 0 else 0.0
        if pos > 0:
            u_c = (bid_c[j] - avg) * pos * q2a[j]
            u_l = (bid_l[j] - avg) * pos * q2a[j]
            u_h = (bid_h[j] - avg) * pos * q2a[j]
        elif pos < 0:
            u_c = (ask_c[j] - avg) * pos * q2a[j]
            u_l = (ask_h[j] - avg) * pos * q2a[j]
            u_h = (ask_l[j] - avg) * pos * q2a[j]
        else:
            u_c = 0.0
            u_l = 0.0
            u_h = 0.0
        e = cash + u_c
        eq_c[j] = e
        lo = cash + u_l
        hi = cash + u_h
        if traded_this_bar or opened_this_bar:
            # the path inside a bar with fills is unknown; bound it with what we do know
            lo = min(lo, min(prev, e))
            hi = max(hi, max(prev, e))
        eq_l[j] = min(lo, e)
        eq_h[j] = max(hi, e)
        pos_out[j] = pos
        if ep_open and pos != 0.0:
            open_l = cash + u_l - ep_cash0
            open_h = cash + u_h - ep_cash0
            if open_l < ep_mae:
                ep_mae = open_l
            if open_h > ep_mfe:
                ep_mfe = open_h

    # ---- close whatever is still open at the last close, for reporting only
    if pos != 0.0 and nt < max_trades:
        j = n - 1
        px = bid_c[j] if pos > 0 else ask_c[j]
        t_entry_i[nt] = ep_i
        t_exit_i[nt] = j
        t_side[nt] = ep_side
        t_qty[nt] = ep_qty
        t_entry_px[nt] = ep_entry_px
        t_exit_px[nt] = px
        t_pnl[nt] = eq_c[j] - ep_cash0
        t_costs[nt] = ep_costs
        t_mae[nt] = ep_mae
        t_mfe[nt] = ep_mfe
        t_reason[nt] = REASON_END
        nt += 1

    return (
        eq_c,
        eq_l,
        eq_h,
        pos_out,
        t_entry_i[:nt],
        t_exit_i[:nt],
        t_side[:nt],
        t_qty[:nt],
        t_entry_px[:nt],
        t_exit_px[:nt],
        t_pnl[:nt],
        t_costs[:nt],
        t_mae[:nt],
        t_mfe[:nt],
        t_reason[:nt],
        tot_comm,
        tot_slip,
        tot_carry,
    )


@njit(cache=True)
def daily_path(ts, eq_c, eq_l, eq_h, roll_ns, capital):
    """Collapse a bar-level equity path into per-trading-day (return, low, high).

    A trading day starts at ``roll_ns`` nanoseconds past midnight UTC. ``low`` and ``high``
    are the extreme equity during the day relative to the day's starting equity.
    """
    n = ts.shape[0]
    day_ns = 86_400_000_000_000
    days = np.empty(n, np.int64)
    rets = np.empty(n)
    lows = np.empty(n)
    highs = np.empty(n)
    k = -1
    start_eq = 0.0
    cur = -(1 << 62)
    for i in range(n):
        d = (ts[i] - roll_ns) // day_ns
        if d != cur:
            if k >= 0:
                rets[k] = (eq_c[i - 1] - start_eq) / capital
                start_eq = eq_c[i - 1]
            k += 1
            cur = d
            days[k] = d
            lows[k] = 0.0
            highs[k] = 0.0
        lo = (eq_l[i] - start_eq) / capital
        hi = (eq_h[i] - start_eq) / capital
        if lo < lows[k]:
            lows[k] = lo
        if hi > highs[k]:
            highs[k] = hi
    if k >= 0:
        rets[k] = (eq_c[n - 1] - start_eq) / capital
    return days[: k + 1], rets[: k + 1], lows[: k + 1], highs[: k + 1]
