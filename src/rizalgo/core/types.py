"""Shared data contracts. Every layer of the lab talks through these types."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

NS_PER_SEC = 1_000_000_000
NS_PER_DAY = 86_400 * NS_PER_SEC

FREQ_SECONDS = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "4h": 14400,
    "1d": 86400,
}


@dataclass(frozen=True)
class BarData:
    """Bid and ask OHLC bars for one instrument.

    ``ts`` is the bar OPEN time in nanoseconds since the Unix epoch (UTC), strictly increasing.
    Sources that only publish trade bars are given a synthetic spread at load time, so the
    engine always sees a bid and an ask.
    """

    symbol: str
    freq: str
    ts: np.ndarray  # int64
    bid_o: np.ndarray
    bid_h: np.ndarray
    bid_l: np.ndarray
    bid_c: np.ndarray
    ask_o: np.ndarray
    ask_h: np.ndarray
    ask_l: np.ndarray
    ask_c: np.ndarray
    volume: np.ndarray

    def __len__(self) -> int:
        return int(self.ts.shape[0])

    @property
    def mid_c(self) -> np.ndarray:
        return 0.5 * (self.bid_c + self.ask_c)

    @property
    def mid_o(self) -> np.ndarray:
        return 0.5 * (self.bid_o + self.ask_o)

    @property
    def mid_h(self) -> np.ndarray:
        return 0.5 * (self.bid_h + self.ask_h)

    @property
    def mid_l(self) -> np.ndarray:
        return 0.5 * (self.bid_l + self.ask_l)

    def slice(self, start: int, stop: int | None = None) -> BarData:
        s = np.s_[start:stop]
        return replace(
            self,
            ts=self.ts[s],
            bid_o=self.bid_o[s],
            bid_h=self.bid_h[s],
            bid_l=self.bid_l[s],
            bid_c=self.bid_c[s],
            ask_o=self.ask_o[s],
            ask_h=self.ask_h[s],
            ask_l=self.ask_l[s],
            ask_c=self.ask_c[s],
            volume=self.volume[s],
        )

    def widen_spread(self, mult: float) -> BarData:
        """Return a copy whose bid-ask spread is multiplied by ``mult`` around the mid."""
        if mult == 1.0:
            return self
        out = {}
        for k in ("o", "h", "l", "c"):
            b = getattr(self, f"bid_{k}")
            a = getattr(self, f"ask_{k}")
            mid = 0.5 * (a + b)
            half = 0.5 * (a - b) * mult
            out[f"bid_{k}"] = mid - half
            out[f"ask_{k}"] = mid + half
        return replace(self, **out)

    @staticmethod
    def from_mid(
        symbol: str,
        freq: str,
        ts: np.ndarray,
        o: np.ndarray,
        h: np.ndarray,
        l: np.ndarray,
        c: np.ndarray,
        volume: np.ndarray | None = None,
        spread: float | np.ndarray = 0.0,
    ) -> BarData:
        """Build bars from trade/mid prices and an absolute spread (price units)."""
        half = 0.5 * np.asarray(spread, dtype=np.float64)
        f = lambda x: np.ascontiguousarray(x, dtype=np.float64)  # noqa: E731
        o, h, l, c = f(o), f(h), f(l), f(c)
        vol = np.zeros(len(ts)) if volume is None else f(volume)
        return BarData(
            symbol=symbol,
            freq=freq,
            ts=np.ascontiguousarray(ts, dtype=np.int64),
            bid_o=o - half,
            bid_h=h - half,
            bid_l=l - half,
            bid_c=c - half,
            ask_o=o + half,
            ask_h=h + half,
            ask_l=l + half,
            ask_c=c + half,
            volume=vol,
        )


# Entry order kinds for Signals.entry_kind
ENTRY_MARKET = 0
ENTRY_STOP = 1
ENTRY_LIMIT = 2


@dataclass
class Signals:
    """Decisions made at the CLOSE of bar i, acted on from bar i+1.

    target      desired signed position in units after this decision; NaN = no order.
    stop        protective stop price for the position; NaN = keep the current one.
    take        take-profit price for the position; NaN = keep the current one.
    entry_kind  0 = market at next open, 1 = stop order, 2 = limit order. Stop and limit
                orders are live for the next bar only; re-issue them to keep them working.
    entry_px    trigger price for stop/limit orders.

    A strategy must be causal: signals[i] may depend only on bars[0..i].
    """

    target: np.ndarray
    stop: np.ndarray | None = None
    take: np.ndarray | None = None
    entry_kind: np.ndarray | None = None
    entry_px: np.ndarray | None = None

    def filled(self) -> Signals:
        n = len(self.target)
        nan = lambda: np.full(n, np.nan)  # noqa: E731
        return Signals(
            target=np.ascontiguousarray(self.target, dtype=np.float64),
            stop=nan() if self.stop is None else np.ascontiguousarray(self.stop, np.float64),
            take=nan() if self.take is None else np.ascontiguousarray(self.take, np.float64),
            entry_kind=(
                np.zeros(n, np.int8)
                if self.entry_kind is None
                else np.ascontiguousarray(self.entry_kind, np.int8)
            ),
            entry_px=(
                nan() if self.entry_px is None else np.ascontiguousarray(self.entry_px, np.float64)
            ),
        )

    def delayed(self, bars: int) -> Signals:
        """Shift every decision ``bars`` later (execution-delay stress)."""
        if bars <= 0:
            return self
        s = self.filled()

        def sh(a: np.ndarray, fill: float) -> np.ndarray:
            out = np.empty_like(a)
            out[:bars] = fill
            out[bars:] = a[:-bars]
            return out

        return Signals(
            target=sh(s.target, np.nan),
            stop=sh(s.stop, np.nan),
            take=sh(s.take, np.nan),
            entry_kind=sh(s.entry_kind, 0),
            entry_px=sh(s.entry_px, np.nan),
        )


@dataclass(frozen=True)
class Instrument:
    symbol: str
    asset_class: str  # fx | metal | index | energy | crypto | future | stock
    vendor: str
    vendor_symbol: str
    tick_size: float
    contract_size: float = 1.0  # units of the underlying per 1.0 lot / contract
    quote_ccy: str = "USD"
    base_ccy: str = ""
    price_scale: float = 1.0  # vendor integer price divisor (Dukascopy)
    session: str = "24x5"
    bid_ask: bool = True  # False = trade bars; a synthetic spread is applied on load


@dataclass(frozen=True)
class CostModel:
    """Per-instrument trading costs. Spread is carried by the bid/ask bars themselves."""

    commission_bps: float = 0.0  # of notional, per side
    commission_per_unit: float = 0.0  # account currency per unit, per side
    slippage_ticks: float = 0.0  # adverse ticks on market and stop fills
    slippage_bps: float = 0.0  # adverse slippage as bps of price (added to the tick figure)
    spread_bps: float = 0.0  # synthetic spread for trade-bar sources (full spread)
    spread_abs: float = 0.0  # synthetic spread in price units (full spread), added to the bps part
    swap_long_bps_day: float = 0.0  # financing cost per day held long, bps of notional
    swap_short_bps_day: float = 0.0  # same for shorts (negative = you receive)

    def scaled(self, mult: float) -> CostModel:
        """Scale every explicit cost. Spread is scaled separately on the bars."""
        if mult == 1.0:
            return self
        return replace(
            self,
            commission_bps=self.commission_bps * mult,
            commission_per_unit=self.commission_per_unit * mult,
            slippage_ticks=self.slippage_ticks * mult,
            slippage_bps=self.slippage_bps * mult,
            swap_long_bps_day=self.swap_long_bps_day * (mult if self.swap_long_bps_day > 0 else 1),
            swap_short_bps_day=self.swap_short_bps_day
            * (mult if self.swap_short_bps_day > 0 else 1),
        )


@dataclass(frozen=True)
class ExecConfig:
    """Execution assumptions for one simulation run."""

    pessimistic: bool = True  # stop-before-target, trade-through limits, no same-bar target
    cost_mult: float = 1.0  # scales commission, slippage, financing and spread
    slippage_mult: float = 1.0  # extra multiplier on slippage only
    delay_bars: int = 0  # act this many extra bars late
    skip_prob: float = 0.0  # probability an entry from flat is missed
    seed: int = 0
    capital: float = 100_000.0  # reference capital for turning PnL into returns
    day_roll_utc_hour: int = 22  # trading-day boundary (22:00 UTC is about 17:00 New York)


@dataclass
class Trades:
    entry_i: np.ndarray
    exit_i: np.ndarray
    side: np.ndarray  # +1 long, -1 short
    qty: np.ndarray  # peak absolute position during the trade
    entry_px: np.ndarray
    exit_px: np.ndarray
    pnl: np.ndarray  # net, account currency
    costs: np.ndarray  # commission + slippage + financing, account currency
    mae: np.ndarray  # worst open equity during the trade (<= 0), account currency
    mfe: np.ndarray  # best open equity during the trade (>= 0)
    reason: np.ndarray  # 0 signal, 1 stop, 2 take, 3 end of data

    def __len__(self) -> int:
        return int(self.pnl.shape[0])


@dataclass
class Daily:
    """Per trading day account path, as fractions of reference capital."""

    day: np.ndarray  # int64 day number (days since epoch of the trading-day start)
    ret: np.ndarray  # close-to-close return
    low: np.ndarray  # worst intraday excursion relative to the day's start (<= 0 or small)
    high: np.ndarray  # best intraday excursion relative to the day's start
    n_trades: np.ndarray | None = None


@dataclass
class BacktestResult:
    symbol: str
    freq: str
    ts: np.ndarray
    equity: np.ndarray  # cumulative PnL at bar close, account currency
    equity_low: np.ndarray
    equity_high: np.ndarray
    position: np.ndarray
    trades: Trades
    daily: Daily
    capital: float
    totals: dict[str, float] = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    @property
    def n_trades(self) -> int:
        return len(self.trades)
