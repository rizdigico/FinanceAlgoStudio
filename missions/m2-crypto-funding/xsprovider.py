"""Provider wrapper that adds cross-sectional funding / momentum ranks to each symbol's aux.

Every array put in ``aux`` has one value per bar of that symbol and the value at bar i uses
only information available by the CLOSE of bar i:

* ``funding`` rates come from ``rizalgo.data.funding`` (clipped to the pre-lockbox period); the
  value for bar i is the last rate whose settlement time is <= the bar's close.
* ``fsm{n}`` is the mean of the last n settled rates (n=1 raw, 3 = 24h) as of the bar's close.
* Cross-sectional ranks at bar i compare only values that exist at the close of bar i, across
  the symbols that have a finite value at that bar (new listings join only once they have data).
  Rank 1 = highest key. Ties (very common: many perps sit at exactly the 1 bp interest floor)
  are broken by the trailing 7-day mean funding (21 settlements, also point-in-time), never
  by symbol order.
* Momentum is log(close_i / close_{i-L}) of the symbol's own bars.
* Combined score for the carry+momentum idea is a fixed linear blend of two cross-sectional
  percentile ranks, both point-in-time, ranked again across symbols at the same bar.

The wrapper refuses to serve lockbox data: ``full`` and ``unlock`` raise.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from rizalgo.core.types import FREQ_SECONDS
from rizalgo.data import funding
from rizalgo.validation.evaluate import MarketData, StoreProvider

UNIVERSE = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT",
            "LINKUSDT", "AVAXUSDT", "LTCUSDT", "BCHUSDT", "DOTUSDT"]
SMOOTHS = (1, 3)
MOM_L = (42, 180)          # bars (4h): 7 days, 30 days
BLEND_W = (0.5, 1.0, 99.0)
VERSION = "xs1"


def _smooth_asof(bars, symbol: str, n: int) -> np.ndarray:
    """Mean of the last n settled rates, as of each bar's close (point-in-time)."""
    ts, r = funding.funding_series(symbol)  # no unlock: clipped to < lockbox start
    out = np.full(len(bars), np.nan)
    if len(ts) == 0:
        return out
    m = pd.Series(r).rolling(n, min_periods=n).mean().to_numpy()  # trailing, includes current
    close_ns = bars.ts + FREQ_SECONDS[bars.freq] * 1_000_000_000
    idx = np.searchsorted(ts, close_ns, side="right") - 1
    ok = idx >= 0
    out[ok] = m[idx[ok]]
    return out


def _rank_desc(key: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    return key.rank(axis=1, ascending=False, method="first"), key.notna().sum(axis=1)


class FundingPanelProvider:
    def __init__(self, start: str | None = None, end: str | None = None, universe=None):
        self.start, self.end = start, end
        self.universe = list(universe or UNIVERSE)
        self.base = StoreProvider(start=start, end=end)
        self._feat: dict[str, dict[str, dict[str, np.ndarray]]] = {}

    # ------------------------------------------------------------------ features
    def _build(self, freq: str) -> None:
        bars = {s: self.base.dev(s, freq).bars for s in self.universe}
        keys: dict[str, pd.DataFrame] = {}
        tie = {}
        for s in self.universe:
            tie[s] = pd.Series(_smooth_asof(bars[s], s, 21), index=bars[s].ts)
        tiebreak = pd.DataFrame(tie).fillna(0.0)
        for n in SMOOTHS:
            cols = {s: pd.Series(_smooth_asof(bars[s], s, n), index=bars[s].ts) for s in self.universe}
            f = pd.DataFrame(cols)
            keys[f"fsm{n}"] = f
            keys[f"rank{n}"] = f + 1e-3 * tiebreak.reindex(f.index)
        moms = {}
        for L in MOM_L:
            m = {}
            for s in self.universe:
                c = np.log(0.5 * (bars[s].bid_c + bars[s].ask_c))
                x = np.full(len(c), np.nan)
                x[L:] = c[L:] - c[:-L]
                m[s] = pd.Series(x, index=bars[s].ts)
            moms[L] = pd.DataFrame(m)
        out: dict[str, pd.DataFrame] = {}
        n_all = None
        for n in SMOOTHS:
            rk, cnt = _rank_desc(keys[f"rank{n}"])
            out[f"xs_rank{n}"] = rk
            if n == 1:
                n_all = cnt
        out["xs_n"] = pd.DataFrame({s: n_all for s in self.universe})
        # relative funding: 24h mean minus own trailing 30-day (90 settlements) mean, removes the
        # persistent coin-specific level (point-in-time: both terms use settled rates only)
        rel = pd.DataFrame({s: pd.Series(_smooth_asof(bars[s], s, 3) - _smooth_asof(bars[s], s, 90),
                                         index=bars[s].ts) for s in self.universe})
        rrk, rcnt = _rank_desc(rel + 1e-3 * tiebreak.reindex(rel.index))
        out["xs_rankrel"] = rrk.where(rel.notna())
        out["xs_n_rel"] = pd.DataFrame({s: rel.notna().sum(axis=1) for s in self.universe})
        # blended carry + momentum score (percentile ranks in [0,1]; high = long candidate)
        rk1, cnt1 = _rank_desc(keys["rank1"])
        carry_pct = (rk1.sub(1.0)).div((cnt1 - 1).replace(0, np.nan), axis=0)  # 0 highest funding
        for L in MOM_L:
            rm, cm = _rank_desc(moms[L])
            assert rm.index.equals(carry_pct.index)
            mom_pct = (cm.values[:, None] - rm.reindex(carry_pct.index)).div(
                (cm - 1).replace(0, np.nan).reindex(carry_pct.index), axis=0)
            mom_pct = mom_pct.where(rm.reindex(carry_pct.index).notna())
            for w in BLEND_W:
                score = carry_pct + w * mom_pct
                rr, _ = _rank_desc(-score)  # rank 1 = best SHORT candidate (lowest score)
                # strategy convention: rank 1 = short candidate, rank n = long candidate
                out[f"xs_comb_L{L}_w{w:g}"] = rr
        per_sym: dict[str, dict[str, np.ndarray]] = {s: {} for s in self.universe}
        for name, df in out.items():
            for s in self.universe:
                per_sym[s][name] = df[s].reindex(bars[s].ts).to_numpy(dtype=np.float64)
        for s in self.universe:
            per_sym[s]["fsm1"] = keys["fsm1"][s].reindex(bars[s].ts).to_numpy()
        self._feat[freq] = per_sym

    # ------------------------------------------------------------------ Provider protocol
    def dev(self, symbol: str, freq: str) -> MarketData:
        md = self.base.dev(symbol, freq)
        if symbol not in self.universe:
            return md
        if freq not in self._feat:
            self._build(freq)
        aux = dict(md.aux)
        aux.update(self._feat[freq][symbol])
        return MarketData(md.bars, md.inst, md.costs, md.q2a, aux, md.carry)

    def full(self, symbol, freq, token):  # pragma: no cover
        raise PermissionError("m2-crypto-funding never opens the lockbox")

    def unlock(self, symbols, chash, reason):  # pragma: no cover
        raise PermissionError("m2-crypto-funding never opens the lockbox")

    def data_hash(self, symbols: list[str]) -> str:
        # include the period and wrapper version so discovery / confirmation / full-development
        # runs of one configuration are counted as separate trials in the ledger
        return f"{self.base.data_hash(symbols)}|{VERSION}|{self.start}|{self.end}"
