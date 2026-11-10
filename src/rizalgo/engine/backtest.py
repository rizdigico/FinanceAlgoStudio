"""Python wrapper around the simulation kernel: cost preparation, run, result assembly."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from rizalgo.core.types import (
    NS_PER_DAY,
    BacktestResult,
    BarData,
    CostModel,
    Daily,
    ExecConfig,
    Instrument,
    Signals,
    Trades,
)
from rizalgo.engine import kernel

FxLookup = Callable[[str], tuple[np.ndarray, np.ndarray]]  # ccy -> (ts ns, USD per 1 unit)


def quote_to_account(
    bars: BarData, inst: Instrument, fx_lookup: FxLookup | None = None
) -> np.ndarray:
    """Per-bar factor converting PnL in the quote currency into USD (the account currency)."""
    n = len(bars)
    if inst.quote_ccy in ("USD", "USDT", "USDC"):
        return np.ones(n)
    if inst.base_ccy == "USD":
        return 1.0 / bars.mid_c
    if fx_lookup is None:
        raise ValueError(
            f"{inst.symbol} is quoted in {inst.quote_ccy}; pass fx_lookup to convert PnL to USD"
        )
    ts, rate = fx_lookup(inst.quote_ccy)
    idx = np.searchsorted(ts, bars.ts, side="right") - 1
    idx = np.clip(idx, 0, len(rate) - 1)
    return np.ascontiguousarray(rate[idx], dtype=np.float64)


def carry_arrays(
    bars: BarData, inst: Instrument, costs: CostModel, roll_hour_utc: int = 22
) -> tuple[np.ndarray, np.ndarray]:
    """Financing charged once per day, on the first bar of each new trading day.

    FX, metals and CFDs charge three days on the Wednesday roll to cover the weekend.
    Returned values are in price units per unit of position (positive = cost).
    """
    n = len(bars)
    cl = np.zeros(n)
    cs = np.zeros(n)
    if n == 0 or (costs.swap_long_bps_day == 0.0 and costs.swap_short_bps_day == 0.0):
        return cl, cs
    roll_ns = roll_hour_utc * 3600 * 1_000_000_000
    day = (bars.ts - roll_ns) // NS_PER_DAY
    new_day = np.zeros(n, dtype=bool)
    new_day[1:] = day[1:] != day[:-1]
    mult = np.ones(n)
    if inst.asset_class != "crypto":
        # Day number 0 is Thursday 1970-01-01. A trading day is labelled by the calendar day
        # its 22:00 UTC roll falls on, so the Wednesday roll (which carries the weekend)
        # opens the trading day labelled Wednesday.
        weekday = (day + 3) % 7  # 0 = Monday
        mult = np.where(weekday == 2, 3.0, 1.0)
    px = bars.mid_c
    cl[new_day] = costs.swap_long_bps_day * 1e-4 * px[new_day] * mult[new_day]
    cs[new_day] = costs.swap_short_bps_day * 1e-4 * px[new_day] * mult[new_day]
    return cl, cs


def run_backtest(
    bars: BarData,
    signals: Signals,
    inst: Instrument,
    costs: CostModel,
    exec_cfg: ExecConfig | None = None,
    fx_lookup: FxLookup | None = None,
    q2a: np.ndarray | None = None,
    carry: tuple[np.ndarray, np.ndarray] | None = None,
) -> BacktestResult:
    """Simulate one strategy on one instrument. Pure function of its inputs."""
    cfg = exec_cfg or ExecConfig()
    n = len(bars)
    if len(signals.target) != n:
        raise ValueError(f"signals length {len(signals.target)} != bars length {n}")
    sig = signals.delayed(cfg.delay_bars).filled()
    c = costs.scaled(cfg.cost_mult)
    b = bars.widen_spread(cfg.cost_mult)
    if q2a is None:
        q2a = quote_to_account(bars, inst, fx_lookup)
    if carry is not None:
        # measured cash flows (perpetual funding): used as they are, never scaled as a "cost"
        cl = np.ascontiguousarray(carry[0], np.float64)
        cs = np.ascontiguousarray(carry[1], np.float64)
    else:
        cl, cs = carry_arrays(b, inst, c, cfg.day_roll_utc_hour)
    slip = (c.slippage_ticks * inst.tick_size + c.slippage_bps * 1e-4 * b.mid_c) * cfg.slippage_mult
    max_trades = int(np.count_nonzero(~np.isnan(sig.target))) + 2

    out = kernel.simulate(
        b.bid_o, b.bid_h, b.bid_l, b.bid_c,
        b.ask_o, b.ask_h, b.ask_l, b.ask_c,
        sig.target, sig.stop, sig.take, sig.entry_kind, sig.entry_px,
        np.ascontiguousarray(q2a, np.float64), cl, cs,
        np.ascontiguousarray(slip, np.float64),
        float(c.commission_bps), float(c.commission_per_unit),
        bool(cfg.pessimistic), float(cfg.skip_prob), int(cfg.seed), max_trades,
    )  # fmt: skip
    (eq_c, eq_l, eq_h, pos, e_i, x_i, side, qty, e_px, x_px, pnl, tcosts, mae, mfe, reason,
     tot_comm, tot_slip, tot_carry) = out  # fmt: skip

    roll_ns = cfg.day_roll_utc_hour * 3600 * 1_000_000_000
    if n:
        days, rets, lows, highs = kernel.daily_path(bars.ts, eq_c, eq_l, eq_h, roll_ns, cfg.capital)
    else:
        days = np.empty(0, np.int64)
        rets = lows = highs = np.empty(0)
    # trades closed per day
    n_tr = np.zeros(len(days), np.int64)
    if len(x_i):
        tday = (bars.ts[x_i] - roll_ns) // NS_PER_DAY
        pos_idx = np.searchsorted(days, tday)
        np.add.at(n_tr, np.clip(pos_idx, 0, len(days) - 1), 1)

    trades = Trades(e_i, x_i, side, qty, e_px, x_px, pnl, tcosts, mae, mfe, reason)
    return BacktestResult(
        symbol=bars.symbol,
        freq=bars.freq,
        ts=bars.ts,
        equity=eq_c,
        equity_low=eq_l,
        equity_high=eq_h,
        position=pos,
        trades=trades,
        daily=Daily(day=days, ret=rets, low=lows, high=highs, n_trades=n_tr),
        capital=cfg.capital,
        totals={
            "net_pnl": float(eq_c[-1]) if n else 0.0,
            "commission": float(tot_comm),
            "slippage": float(tot_slip),
            "financing": float(tot_carry),
        },
        meta={"exec": cfg, "costs": c, "carry": (cl, cs)},
    )
