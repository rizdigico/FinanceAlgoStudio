"""Summary statistics for a daily return path and a trade list."""

from __future__ import annotations

import numpy as np


def max_drawdown(ret: np.ndarray) -> float:
    """Largest peak-to-trough fall of cumulative (additive) returns, as a positive number."""
    if len(ret) == 0:
        return 0.0
    cum = np.cumsum(ret)
    peak = np.maximum.accumulate(np.maximum(cum, 0.0))
    return float((peak - cum).max())


def periods_per_year(day: np.ndarray) -> float:
    if len(day) < 2:
        return 252.0
    years = (day[-1] - day[0] + 1) / 365.25
    return float(len(day) / years) if years > 0 else 252.0


def summary(
    ret: np.ndarray, day: np.ndarray | None = None, trade_ret: np.ndarray | None = None
) -> dict:
    ppy = periods_per_year(day) if day is not None else 252.0
    sd = float(ret.std(ddof=1)) if len(ret) > 1 else 0.0
    out = {
        "days": int(len(ret)),
        "ann_return": float(ret.mean() * ppy) if len(ret) else 0.0,
        "ann_vol": sd * np.sqrt(ppy),
        "sharpe": float(ret.mean() / sd * np.sqrt(ppy)) if sd > 0 else 0.0,
        "max_drawdown": max_drawdown(ret),
        "worst_day": float(ret.min()) if len(ret) else 0.0,
        "best_day": float(ret.max()) if len(ret) else 0.0,
        "positive_days": float((ret > 0).mean()) if len(ret) else 0.0,
    }
    if trade_ret is not None and len(trade_ret):
        wins = trade_ret[trade_ret > 0]
        losses = trade_ret[trade_ret < 0]
        tsd = trade_ret.std(ddof=1) if len(trade_ret) > 1 else 0.0
        out.update(
            trades=int(len(trade_ret)),
            win_rate=float(len(wins) / len(trade_ret)),
            profit_factor=float(wins.sum() / -losses.sum()) if losses.sum() < 0 else float("inf"),
            avg_trade=float(trade_ret.mean()),
            per_trade_sharpe=float(trade_ret.mean() / tsd) if tsd > 0 else 0.0,
        )
    else:
        out["trades"] = 0
    return out
