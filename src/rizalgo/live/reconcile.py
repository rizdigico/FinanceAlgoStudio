"""Gate G8: compare live (or demo) fills with a backtest replay of the same period.

This tests the implementation, not the edge. It is a paired comparison, so a few dozen trades
are enough to see whether real fills match the modelled ones.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from rizalgo.live.broker import Fill


@dataclass
class ReconReport:
    n_live: int
    n_backtest: int
    matched: int
    trade_match: float  # matched / max(n_live, n_backtest)
    mean_slippage: float  # live price minus backtest price, adverse = positive, price units
    p95_slippage: float
    mean_delay_s: float
    ok: bool
    notes: list[str]


def reconcile(
    live: list[Fill],
    backtest: list[Fill],
    *,
    max_delay_s: float = 120.0,
    modelled_slippage: float = 0.0,
    min_trade_match: float = 0.90,
    min_trades: int = 30,
) -> ReconReport:
    """Match fills by symbol, side and nearest time; report the price and timing differences."""
    used: set[int] = set()
    slips, delays = [], []
    for lf in live:
        best, best_dt = None, max_delay_s * 1e9
        for j, bf in enumerate(backtest):
            if j in used or bf.symbol != lf.symbol or (bf.qty > 0) != (lf.qty > 0):
                continue
            dt = abs(lf.ts - bf.ts)
            if dt <= best_dt:
                best, best_dt = j, dt
        if best is None:
            continue
        used.add(best)
        bf = backtest[best]
        side = 1.0 if lf.qty > 0 else -1.0
        slips.append((lf.price - bf.price) * side)
        delays.append((lf.ts - bf.ts) / 1e9)
    matched = len(slips)
    denom = max(len(live), len(backtest), 1)
    match = matched / denom
    mean_slip = float(np.mean(slips)) if slips else 0.0
    p95 = float(np.quantile(slips, 0.95)) if slips else 0.0
    notes = []
    if len(live) < min_trades:
        notes.append(f"only {len(live)} live fills; need {min_trades} to judge")
    if match < min_trade_match:
        notes.append(f"only {match:.0%} of fills match the backtest replay")
    if mean_slip > modelled_slippage:
        notes.append(
            f"live slippage {mean_slip:.6g} exceeds the modelled {modelled_slippage:.6g}; "
            "raise the cost model and re-run G2"
        )
    return ReconReport(
        n_live=len(live), n_backtest=len(backtest), matched=matched, trade_match=match,
        mean_slippage=mean_slip, p95_slippage=p95,
        mean_delay_s=float(np.mean(delays)) if delays else 0.0, ok=not notes, notes=notes,
    )  # fmt: skip
