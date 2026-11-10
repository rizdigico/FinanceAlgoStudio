"""Broker interface and a paper broker.

Live trading cannot run in this ephemeral container; these are the contracts that an
always-on execution host implements, plus a paper broker for rehearsing the order flow.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Order:
    symbol: str
    qty: float  # signed: + buy, - sell
    kind: str = "market"  # market | stop | limit
    price: float | None = None
    stop_loss: float | None = None
    take_profit: float | None = None
    tag: str = ""


@dataclass
class Fill:
    symbol: str
    ts: int  # ns since epoch, UTC
    qty: float
    price: float
    commission: float = 0.0
    tag: str = ""


class Broker(ABC):
    @abstractmethod
    def place(self, order: Order) -> str: ...

    @abstractmethod
    def cancel(self, order_id: str) -> None: ...

    @abstractmethod
    def positions(self) -> dict[str, float]: ...

    @abstractmethod
    def equity(self) -> float: ...

    @abstractmethod
    def fills(self) -> list[Fill]: ...


@dataclass
class PaperBroker(Broker):
    """Fills market orders at the next quote it is shown, on the correct side of the book."""

    balance: float = 100_000.0
    slippage: float = 0.0
    commission_bps: float = 0.0
    _pos: dict[str, float] = field(default_factory=dict)
    _avg: dict[str, float] = field(default_factory=dict)
    _pending: list[tuple[str, Order]] = field(default_factory=list)
    _fills: list[Fill] = field(default_factory=list)
    _last: dict[str, tuple[float, float]] = field(default_factory=dict)
    _n: int = 0

    def place(self, order: Order) -> str:
        if order.kind != "market":
            raise NotImplementedError("the paper broker rehearses market orders only")
        self._n += 1
        oid = f"paper-{self._n}"
        self._pending.append((oid, order))
        return oid

    def cancel(self, order_id: str) -> None:
        self._pending = [(i, o) for i, o in self._pending if i != order_id]

    def on_quote(self, symbol: str, ts: int, bid: float, ask: float) -> list[Fill]:
        """Feed a quote; pending orders for the symbol fill against it."""
        self._last[symbol] = (bid, ask)
        done, keep = [], []
        for oid, o in self._pending:
            if o.symbol != symbol:
                keep.append((oid, o))
                continue
            px = ask + self.slippage if o.qty > 0 else bid - self.slippage
            comm = abs(o.qty) * px * self.commission_bps * 1e-4
            pos = self._pos.get(symbol, 0.0)
            avg = self._avg.get(symbol, 0.0)
            new = pos + o.qty
            if pos != 0 and (pos > 0) != (o.qty > 0):
                closed = min(abs(o.qty), abs(pos))
                self.balance += (px - avg) * closed * (1 if pos > 0 else -1)
                if abs(o.qty) > abs(pos):
                    avg = px
            elif new != 0:
                avg = (avg * abs(pos) + px * abs(o.qty)) / abs(new)
            self.balance -= comm
            self._pos[symbol], self._avg[symbol] = new, avg
            f = Fill(symbol, ts, o.qty, px, comm, o.tag)
            self._fills.append(f)
            done.append(f)
        self._pending = keep
        return done

    def positions(self) -> dict[str, float]:
        return {k: v for k, v in self._pos.items() if v != 0}

    def equity(self) -> float:
        eq = self.balance
        for s, p in self._pos.items():
            if p and s in self._last:
                bid, ask = self._last[s]
                eq += (bid - self._avg[s]) * p if p > 0 else (ask - self._avg[s]) * p
        return eq

    def fills(self) -> list[Fill]:
        return list(self._fills)
