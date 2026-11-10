"""Run a strategy configuration over a set of instruments and return one combined daily path."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from rizalgo.core.types import BarData, CostModel, Daily, ExecConfig, Instrument
from rizalgo.engine.backtest import run_backtest
from rizalgo.strategies.base import Context, Ensemble, Strategy


@dataclass
class MarketData:
    bars: BarData
    inst: Instrument
    costs: CostModel
    q2a: np.ndarray
    aux: dict = field(default_factory=dict)
    carry: tuple[np.ndarray, np.ndarray] | None = None  # measured financing, e.g. perp funding

    def truncated(self, k: int) -> MarketData:
        aux = {
            key: (v[:k] if isinstance(v, np.ndarray) and len(v) == len(self.bars) else v)
            for key, v in self.aux.items()
        }
        carry = None if self.carry is None else (self.carry[0][:k], self.carry[1][:k])
        return MarketData(self.bars.slice(0, k), self.inst, self.costs, self.q2a[:k], aux, carry)


class Provider(Protocol):
    """Source of market data. ``dev`` never includes the lockbox period."""

    def dev(self, symbol: str, freq: str) -> MarketData: ...

    def full(self, symbol: str, freq: str, token: str) -> tuple[MarketData, int]:
        """Development plus lockbox data, and the timestamp (ns) where the lockbox starts."""
        ...

    def data_hash(self, symbols: list[str]) -> str: ...

    def unlock(self, symbols: list[str], chash: str, reason: str) -> str:
        """Record a lockbox opening and return the access token."""
        ...


class StoreProvider:
    """Real data from the Parquet store, with the lockbox enforced by the loader."""

    def __init__(self, start: str | None = None, end: str | None = None):
        self.start = start
        self.end = end  # optional earlier cut-off, e.g. to keep part of development data unseen
        self._cache: dict[tuple, MarketData] = {}

    def _build(self, bars: BarData, symbol: str, unlock: str | None) -> MarketData:
        from rizalgo.core.config import cost_model, instrument
        from rizalgo.data import fx
        from rizalgo.engine.backtest import quote_to_account

        inst = instrument(symbol)
        q2a = quote_to_account(bars, inst, lambda ccy: fx.usd_per(ccy, unlock=unlock))
        aux: dict = {}
        carry = None
        if inst.asset_class == "crypto":
            from rizalgo.data import funding

            if len(funding.funding_series(symbol, unlock)[0]):
                carry = funding.carry(bars, symbol, unlock)
                aux["funding"] = funding.asof(bars, symbol, unlock)
        return MarketData(bars, inst, cost_model(symbol), q2a, aux, carry)

    def dev(self, symbol: str, freq: str) -> MarketData:
        key = (symbol, freq, "dev")
        if key not in self._cache:
            from rizalgo.data.store import load_bars

            bars = load_bars(symbol, freq, start=self.start, end=self.end)
            self._cache[key] = self._build(bars, symbol, None)
        return self._cache[key]

    def full(self, symbol: str, freq: str, token: str) -> tuple[MarketData, int]:
        from rizalgo.data.lockbox import lockbox_start_ns
        from rizalgo.data.store import load_bars

        bars = load_bars(symbol, freq, start=self.start, unlock=token)
        return self._build(bars, symbol, token), lockbox_start_ns()

    def data_hash(self, symbols: list[str]) -> str:
        from rizalgo.data.manifest import data_hash

        return data_hash(symbols)

    def unlock(self, symbols: list[str], chash: str, reason: str) -> str:
        from rizalgo.data.lockbox import unlock

        return unlock(symbols, chash, reason)


class MemoryProvider:
    """Synthetic or pre-loaded data with an explicit lockbox split (calibration and tests)."""

    def __init__(self, data: dict[str, MarketData], lockbox_start_ns: int, tag: str = "memory"):
        self.data = data
        self.lockbox_start = int(lockbox_start_ns)
        self.tag = tag
        self.unlocks = 0

    def dev(self, symbol: str, freq: str) -> MarketData:
        md = self.data[symbol]
        k = int(np.searchsorted(md.bars.ts, self.lockbox_start))
        return md.truncated(k)

    def full(self, symbol: str, freq: str, token: str) -> tuple[MarketData, int]:
        self.unlocks += 1
        return self.data[symbol], self.lockbox_start

    def data_hash(self, symbols: list[str]) -> str:
        return self.tag

    def unlock(self, symbols: list[str], chash: str, reason: str) -> str:
        return "memory"


@dataclass
class Evaluation:
    daily: Daily
    trade_ret: np.ndarray  # per-trade net PnL as a fraction of capital, all symbols
    n_trades: int
    per_symbol: dict[str, Daily]
    # per symbol: (day, average signed notional exposure as a fraction of capital that day,
    # the asset's own daily return, financing cost that day per unit of long exposure, the
    # same per unit of short exposure). Lets a caller separate timing from simply holding.
    exposure: dict[str, tuple] = field(default_factory=dict)

    def static_return(self, mask_fn=None) -> np.ndarray:
        """Daily return of holding each asset at the strategy's AVERAGE exposure.

        Aligned with ``daily.day``. ``mask_fn(day_array) -> bool array`` restricts the window
        over which the average exposure is taken (and outside which the result is zero).
        Subtracting this from the strategy's return leaves what its timing earned.
        """
        out = np.zeros(len(self.daily.day))
        if not self.exposure:
            return out
        w = 1.0 / len(self.exposure)
        for day, expo, aret, fin_long, fin_short in self.exposure.values():
            m = np.ones(len(day), dtype=bool) if mask_fn is None else mask_fn(day)
            if not m.any():
                continue
            avg = float(expo[m].mean())
            idx = np.searchsorted(self.daily.day, day[m])
            # holding is not free: the static position pays the same financing the strategy does
            fin = fin_long[m] if avg > 0 else fin_short[m]
            out[idx] += w * (avg * aret[m] - abs(avg) * fin)
        return out

    @property
    def ret(self) -> np.ndarray:
        return self.daily.ret


def combine_daily(parts: list[Daily], weights: np.ndarray | None = None) -> Daily:
    """Weighted sum of daily paths on the union of trading days.

    Intraday lows are added as if every component hit its worst point at the same moment,
    which is the conservative reading when their timing within the day is unknown.
    """
    if not parts:
        e = np.empty(0)
        return Daily(np.empty(0, np.int64), e, e, e, np.empty(0, np.int64))
    w = np.full(len(parts), 1.0 / len(parts)) if weights is None else np.asarray(weights, float)
    days = np.unique(np.concatenate([p.day for p in parts]))
    ret = np.zeros(len(days))
    low = np.zeros(len(days))
    high = np.zeros(len(days))
    ntr = np.zeros(len(days), np.int64)
    for p, wi in zip(parts, w, strict=True):
        idx = np.searchsorted(days, p.day)
        ret[idx] += wi * p.ret
        low[idx] += wi * p.low
        high[idx] += wi * p.high
        if p.n_trades is not None:
            ntr[idx] += p.n_trades
    return Daily(days, ret, low, high, ntr)


def evaluate(
    strategy: Strategy,
    params: dict,
    symbols: list[str],
    freq: str,
    provider: Provider,
    exec_cfg: ExecConfig | None = None,
    *,
    lockbox_token: str | None = None,
    transform=None,
) -> Evaluation:
    """Backtest one configuration on every symbol and combine with equal capital per symbol.

    With ``lockbox_token`` the run covers development plus lockbox data (so indicators are warm)
    and only the lockbox days and trades are returned. ``transform`` optionally maps MarketData
    to MarketData before signals are computed (used for surrogate-market placebos).
    """
    cfg = exec_cfg or ExecConfig()
    if isinstance(strategy, Ensemble):
        return _evaluate_ensemble(strategy, symbols, freq, provider, cfg, lockbox_token, transform)
    parts: dict[str, Daily] = {}
    expos: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    trade_rets = []
    n_trades = 0
    for sym in symbols:
        if lockbox_token is None:
            md, lb_ns = provider.dev(sym, freq), None
        else:
            md, lb_ns = provider.full(sym, freq, lockbox_token)
        if transform is not None:
            md = transform(md)
        if len(md.bars) < 3:
            continue
        ctx = Context(instrument=md.inst, q2a=md.q2a, capital=cfg.capital, aux=md.aux)
        sig = strategy.signals(md.bars, params, ctx)
        res = run_backtest(md.bars, sig, md.inst, md.costs, cfg, q2a=md.q2a, carry=md.carry)
        d = res.daily
        tr = res.trades
        ex = _daily_exposure(md, res.position, cfg, res.meta.get("carry"))
        if lb_ns is not None:
            roll_ns = cfg.day_roll_utc_hour * 3600 * 1_000_000_000
            first_day = (lb_ns - roll_ns) // 86_400_000_000_000 + 1
            keep = d.day >= first_day
            d = Daily(d.day[keep], d.ret[keep], d.low[keep], d.high[keep], d.n_trades[keep])
            ek = ex[0] >= first_day
            ex = tuple(a[ek] for a in ex)
            tkeep = md.bars.ts[tr.entry_i] >= lb_ns
            pnl = tr.pnl[tkeep]
        else:
            pnl = tr.pnl
        parts[sym] = d
        expos[sym] = ex
        trade_rets.append(pnl / cfg.capital)
        n_trades += len(pnl)
    daily = combine_daily(list(parts.values()))
    n_sym = max(1, len(parts))
    trade_ret = np.concatenate(trade_rets) / n_sym if trade_rets else np.empty(0)
    return Evaluation(
        daily=daily, trade_ret=trade_ret, n_trades=n_trades, per_symbol=parts, exposure=expos
    )


def _evaluate_ensemble(ens, symbols, freq, provider, cfg, lockbox_token, transform) -> Evaluation:
    evs, ws = [], []
    for strat, params, w, mfreq in ens.members:
        evs.append(evaluate(strat, params, symbols, mfreq or freq, provider, cfg,
                            lockbox_token=lockbox_token, transform=transform))  # fmt: skip
        ws.append(w)
    w = np.asarray(ws, dtype=float)
    daily = combine_daily([e.daily for e in evs], weights=w)
    per_symbol = {}
    exposure = {}
    for sym in symbols:
        have = [(e, wi) for e, wi in zip(evs, w, strict=True) if sym in e.per_symbol]
        if not have:
            continue
        per_symbol[sym] = combine_daily([e.per_symbol[sym] for e, _ in have],
                                        weights=np.array([wi for _, wi in have]))  # fmt: skip
        days = np.unique(np.concatenate([e.exposure[sym][0] for e, _ in have]))
        expo = np.zeros(len(days))
        aret = np.zeros(len(days))
        fl = np.zeros(len(days))
        fs = np.zeros(len(days))
        for e, wi in have:
            d, x, a, f_long, f_short = e.exposure[sym]
            idx = np.searchsorted(days, d)
            expo[idx] += wi * x
            aret[idx] = a
            fl[idx] = f_long
            fs[idx] = f_short
        exposure[sym] = (days, expo, aret, fl, fs)
    # per-symbol paths were averaged over symbols inside each member; undo that for exposure
    trade_ret = np.concatenate([e.trade_ret * wi for e, wi in zip(evs, w, strict=True)])
    return Evaluation(daily=daily, trade_ret=trade_ret, n_trades=sum(e.n_trades for e in evs),
                      per_symbol=per_symbol, exposure=exposure)  # fmt: skip


def _daily_exposure(md: MarketData, position: np.ndarray, cfg: ExecConfig, carry=None):
    """Per trading day: average signed notional / capital, the asset's own daily return, and
    the financing charged that day per unit of long and of short exposure."""
    b = md.bars
    roll_ns = cfg.day_roll_utc_hour * 3600 * 1_000_000_000
    day = (b.ts - roll_ns) // 86_400_000_000_000
    days, first = np.unique(day, return_index=True)
    mid = b.mid_c
    notional = position * mid * md.q2a / cfg.capital
    counts = np.diff(np.append(first, len(day)))
    expo = np.add.reduceat(notional, first) / counts
    last = np.append(first[1:], len(day)) - 1
    close = mid[last]
    aret = np.zeros(len(days))
    aret[1:] = close[1:] / close[:-1] - 1.0
    aret[0] = close[0] / b.mid_o[0] - 1.0
    fin_long = np.zeros(len(days))
    fin_short = np.zeros(len(days))
    if carry is not None:
        fin_long = np.add.reduceat(carry[0] / mid, first)
        fin_short = np.add.reduceat(carry[1] / mid, first)
    return days, expo, aret, fin_long, fin_short


def surrogate_market(md: MarketData, seed: int) -> MarketData:
    """A market with the same volatility path but no directional predictability.

    Each bar's log return (and its gap from the previous close) keeps its size and gets a
    random sign (with a small drift correction so the price is a martingale); highs and lows
    are mirrored to match. Volatility clustering, intraday seasonality in range, and the spread
    are preserved. Anything a strategy earns here beyond
    chance is not coming from the market, so it points to a leak or an accounting error.
    """
    b = md.bars
    n = len(b)
    rng = np.random.default_rng(seed)
    flip = rng.random(n) < 0.5
    mo, mh, ml, mc = b.mid_o, b.mid_h, b.mid_l, b.mid_c
    prev_c = np.empty(n)
    prev_c[0] = mo[0]
    prev_c[1:] = mc[:-1]
    gap = np.log(mo / prev_c)  # previous close -> open
    body = np.log(mc / mo)  # open -> close
    up = np.log(mh / mo)  # >= 0
    dn = np.log(ml / mo)  # <= 0
    s = np.where(flip, -1.0, 1.0)
    gap_s = gap * s
    # A random sign on a LOG return leaves a positive arithmetic drift of about half the
    # variance (large for crypto), which would pay any long-biased strategy for nothing.
    # Subtracting log cosh of the bar's total move makes the surrogate price a martingale.
    body_s = body * s - np.log(np.cosh(gap + body))
    up_s = np.where(flip, -dn, up)
    dn_s = np.where(flip, -up, dn)
    # rebuild the path: open_i = close_{i-1} * exp(gap), close_i = open_i * exp(body)
    cum = np.cumsum(gap_s + body_s)
    log_c = np.log(mo[0]) + cum
    log_o = log_c - body_s
    o2 = np.exp(log_o)
    c2 = np.exp(log_c)
    h2 = o2 * np.exp(up_s)
    l2 = o2 * np.exp(dn_s)
    half = lambda a, bb: 0.5 * (a - bb)  # noqa: E731
    bars2 = BarData(
        symbol=b.symbol,
        freq=b.freq,
        ts=b.ts,
        bid_o=o2 - half(b.ask_o, b.bid_o),
        bid_h=h2 - half(b.ask_h, b.bid_h),
        bid_l=l2 - half(b.ask_l, b.bid_l),
        bid_c=c2 - half(b.ask_c, b.bid_c),
        ask_o=o2 + half(b.ask_o, b.bid_o),
        ask_h=h2 + half(b.ask_h, b.bid_h),
        ask_l=l2 + half(b.ask_l, b.bid_l),
        ask_c=c2 + half(b.ask_c, b.bid_c),
        volume=b.volume,
    )
    carry = md.carry
    if carry is not None:
        # measured financing is quoted in price units, so it follows the surrogate price level
        k = o2 / mo
        carry = (carry[0] * k, carry[1] * k)
    return MarketData(bars2, md.inst, md.costs, md.q2a, md.aux, carry)
