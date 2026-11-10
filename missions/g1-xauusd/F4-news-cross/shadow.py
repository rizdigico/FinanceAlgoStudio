"""Trade records of a strategy's own simulation ("shadow trades"), used to (a) decompose a
reference rule by release timing and (b) overlay news blackouts / day-type filters on a rule
while keeping its stops and targets.

A shadow trade: first held bar ``e`` (position opened at that bar's open), last held bar
``t_last`` (the bar in which the position still exists; for a stop / target exit that is the
exit bar itself, for a time exit the bar before the flattening open), side, qty, protective
stop / take levels (absolute prices), entry / exit prices from the strategy's own simulation
(they include the modelled spread, not slippage and commission) and the exit kind.
"""

from __future__ import annotations

import numpy as np

from rizalgo.core.types import BarData, Signals
from rizalgo.strategies.base import Context
from rizalgo.strategies.events import EventStrategy

KIND_TIME, KIND_STOP, KIND_TAKE, KIND_END = 0, 1, 2, 3


def _empty():
    return {k: np.empty(0) for k in
            ("e", "t_last", "x", "side", "qty", "stop", "take", "entry_px", "exit_px", "kind")}  # fmt: skip


def _pack(rows):
    if not rows:
        return _empty()
    arr = np.array(rows, dtype=np.float64)
    keys = ("e", "t_last", "x", "side", "qty", "stop", "take", "entry_px", "exit_px", "kind")
    return {k: arr[:, i] for i, k in enumerate(keys)}


def from_event_strategy(strat: EventStrategy, params: dict, bars: BarData, ctx: Context):
    sig, tr = strat.simulate(bars, params, ctx)
    if sig.entry_kind is not None and np.any(np.asarray(sig.entry_kind)[np.isfinite(sig.target)] != 0):
        raise ValueError("shadow overlay supports market entries only")
    n = len(bars)
    ev, pos, px = tr.ev, tr.pos, tr.px
    ent = np.flatnonzero((ev & 1) > 0)
    rows = []
    for j in ent:
        if j == 0:
            continue
        tgt = sig.target[j - 1]
        side = 1.0 if tgt > 0 else -1.0
        qty = abs(tgt)
        z = np.flatnonzero(pos[j:] == 0.0)
        if len(z) == 0:
            x = n - 1
            # a flatten decided at the very last bar executes at an open that is not in the data
            kind = KIND_TIME if sig.target[n - 1] == 0.0 else KIND_END
        else:
            x = j + int(z[0])
            f = int(ev[x])
            kind = KIND_STOP if f & 2 else (KIND_TAKE if f & 4 else (KIND_TIME if f & 8 else KIND_END))
        t_last = x if kind in (KIND_STOP, KIND_TAKE) else x - 1
        stop = sig.stop[j - 1] if sig.stop is not None else np.nan
        take = sig.take[j - 1] if sig.take is not None else np.nan
        entry_px = px[j]
        if x == j:  # stopped in its entry bar: the trace holds only the exit price for that bar
            entry_px = bars.ask_o[j] if side > 0 else bars.bid_o[j]
        rows.append((j, t_last, x, side, qty, stop, take, entry_px, px[x] if x < n else np.nan, kind))
    # an entry decided at the very last bar executes at the next open, which is not in the data:
    # record it as a trade whose first held bar is the virtual bar n
    if n and np.isfinite(sig.target[n - 1]) and sig.target[n - 1] != 0.0 and pos[n - 1] == 0.0 \
            and not (ev[n - 1] & 1):
        tgt = sig.target[n - 1]
        stop = sig.stop[n - 1] if sig.stop is not None else np.nan
        take = sig.take[n - 1] if sig.take is not None else np.nan
        rows.append((n, n, n, 1.0 if tgt > 0 else -1.0, abs(tgt), stop, take, np.nan, np.nan, KIND_END))
    return _pack(rows)


def positions_from_signals(sig: Signals, n: int) -> np.ndarray:
    """Position held DURING each bar implied by a target-only Signals (decision at i -> bar i+1)."""
    tgt = np.asarray(sig.target, dtype=np.float64)
    idx = np.where(np.isfinite(tgt), np.arange(n), -1)
    np.maximum.accumulate(idx, out=idx)
    dec = np.where(idx >= 0, tgt[np.maximum(idx, 0)], 0.0)
    held = np.zeros(n)
    held[1:] = dec[:-1]
    return held


def from_position_strategy(sig: Signals, bars: BarData):
    """Shadow trades from a pure position path (f3-style strategies, no stops)."""
    n = len(bars)
    held = positions_from_signals(sig, n)
    tgt = np.asarray(sig.target, dtype=np.float64)
    idx_ = np.where(np.isfinite(tgt), np.arange(n), -1)
    np.maximum.accumulate(idx_, out=idx_)
    dec_all = np.where(idx_ >= 0, tgt[np.maximum(idx_, 0)], 0.0)
    held_next_dec = dec_all[n - 1] if n else 0.0  # decision at the last bar (acts after the data)
    sgn = np.sign(held)
    rows = []
    j = 0
    while j < n:
        if sgn[j] == 0:
            j += 1
            continue
        s = sgn[j]
        qty = abs(held[j])
        k = j
        while k + 1 < n and sgn[k + 1] == s:
            k += 1
        # exit executes at the open of bar k+1
        if k + 1 < n:
            x = k + 1
            exit_px = bars.bid_o[x] if s > 0 else bars.ask_o[x]
            kind = KIND_TIME
        else:
            x, exit_px = k, np.nan
            # a flatten decided at the very last bar executes at an open that is not in the data
            dec_last = held_next_dec
            kind = KIND_TIME if np.sign(dec_last) != s else KIND_END
        entry_px = bars.ask_o[j] if s > 0 else bars.bid_o[j]
        rows.append((j, k, x, s, qty, np.nan, np.nan, entry_px, exit_px, kind))
        j = k + 1
    if n and dec_all[n - 1] != 0.0 and np.sign(dec_all[n - 1]) != sgn[n - 1]:
        rows.append((n, n, n, float(np.sign(dec_all[n - 1])), abs(dec_all[n - 1]), np.nan, np.nan,
                     np.nan, np.nan, KIND_END))  # entry decided at the last bar
    return _pack(rows)


def shadow_trades(strategy, params: dict, md) -> dict:
    ctx = Context(instrument=md.inst, q2a=md.q2a, capital=100_000.0, aux=md.aux)
    if isinstance(strategy, EventStrategy):
        return from_event_strategy(strategy, params, md.bars, ctx)
    sig = strategy.signals(md.bars, params, ctx)
    return from_position_strategy(sig, md.bars)


def trade_pnl(trades: dict, md, capital: float = 100_000.0, cost_mult: float = 1.0):
    """Per-trade (gross, net) PnL as a fraction of capital. Gross = fills at bid/ask from the
    strategy's simulation (spread included, so 'gross' here is after the spread, before
    commission and slippage); net also subtracts commission and slippage per side (stop exits
    pay slippage, target exits do not; a flat charge of two sides is used for simplicity)."""
    qty, side = trades["qty"], trades["side"]
    raw = side * qty * (trades["exit_px"] - trades["entry_px"])
    c = md.costs
    per_unit_side = c.commission_per_unit + c.slippage_ticks * md.inst.tick_size
    net = raw - 2.0 * per_unit_side * qty * cost_mult
    return raw / capital, net / capital
