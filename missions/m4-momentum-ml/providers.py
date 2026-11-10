"""Provider wrapper for mission m4: point-in-time aux arrays on top of ``StoreProvider``.

Only development data is ever loaded: every bar comes from ``StoreProvider.dev`` (the loader
clamps it to before the lockbox). ``full`` and ``unlock`` are disabled on purpose.

Point-in-time justification of each aux array (see also ``strategies.py``):

* funding    library helper ``funding.asof``: latest settlement at or before the bar's close.
* ref_c      the reference instrument's latest bar whose CLOSE time (open + bar length) is not
             later than this bar's close time. Same-lattice bars (all 1d bars roll at 22:00 UTC,
             4h bars are epoch aligned) give the same-timestamp bar, whose close coincides with
             this bar's close; a missing reference bar (holiday) gives the previous one.
* mkt_ret    mean over the 12 coins of the log return of the bar with the SAME open timestamp,
             i.e. information complete at that bar's close.
* xs_rank_L  rank of the coin's trailing L-week log return among coins with L weeks of history,
             closes up to and including the same bar. Ranks use no later bar of any coin.
* panel      training pool. ``PanelML`` reads a row only if its label end time is before the
             model's refit time, which is before every bar the model then predicts.
"""

from __future__ import annotations

import numpy as np

from rizalgo.core.types import FREQ_SECONDS
from rizalgo.core.config import instrument
from rizalgo.validation.evaluate import MarketData, StoreProvider

CRYPTO12 = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT",
    "ADAUSDT", "LINKUSDT", "AVAXUSDT", "LTCUSDT", "BCHUSDT", "DOTUSDT",
]  # fmt: skip
# coins already listed by 2020-02-10: a universe not chosen after the later booms (still survivors)
CRYPTO8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "ADAUSDT", "LINKUSDT", "LTCUSDT", "BCHUSDT"]
FX6 = ["EURUSD", "XAUUSD", "US500", "USTEC", "UK100"]  # JP225 dropped: no USDJPY on disk

# (start, end) per asset-class group; end is exclusive. The loader clamps to the lockbox anyway.
WINDOWS = {
    "disc": {"crypto": (None, "2023-01-01"), "other": (None, "2021-01-01")},
    "conf": {"crypto": ("2023-01-01", None), "other": ("2021-01-01", None)},
    "dev": {"crypto": (None, None), "other": (None, None)},
}


class Panel:
    """Shared training pool of one universe, plus a cache for rows and fitted models."""

    def __init__(self, members: dict[str, MarketData]):
        self.members = members
        self.cache: dict = {}


def _group(symbol: str) -> str:
    return "crypto" if instrument(symbol).asset_class == "crypto" else "other"


class MissionProvider:
    def __init__(self, window: str = "disc", panel: bool = False, xs: bool = False,
                 xs_symbols: list[str] | None = None):
        self.window = window
        self.xs_symbols = list(xs_symbols or CRYPTO12)  # universe the cross-sectional rank uses
        self.want_panel = panel
        self.want_xs = xs
        self._base = {
            g: StoreProvider(start=s, end=e) for g, (s, e) in WINDOWS[window].items()
        }
        self._members: dict[tuple, MarketData] = {}
        self._panels: dict[tuple, Panel] = {}
        self._xs: dict[str, dict] = {}
        self._dev: dict[tuple, MarketData] = {}

    # ------------------------------------------------------------------ Provider protocol
    def full(self, symbol, freq, token):  # pragma: no cover
        raise RuntimeError("m4 provider never opens the lockbox")

    def unlock(self, symbols, chash, reason):  # pragma: no cover
        raise RuntimeError("m4 provider never opens the lockbox")

    def data_hash(self, symbols):
        return self._base["crypto"].data_hash(symbols)

    # ------------------------------------------------------------------ helpers
    def _raw(self, symbol: str, freq: str) -> MarketData:
        return self._base[_group(symbol)].dev(symbol, freq)

    @staticmethod
    def _ref_symbol(symbol: str) -> str:
        if _group(symbol) == "crypto":
            return "ETHUSDT" if symbol == "BTCUSDT" else "BTCUSDT"
        return "USTEC" if symbol == "US500" else "US500"

    def _asof_close(self, md: MarketData, ref: MarketData) -> np.ndarray:
        """Reference close of the latest reference bar already closed at each bar's close."""
        bar_ns = FREQ_SECONDS[md.bars.freq] * 1_000_000_000
        ref_close_t = ref.bars.ts + bar_ns
        my_close_t = md.bars.ts + bar_ns
        idx = np.searchsorted(ref_close_t, my_close_t, side="right") - 1
        out = np.full(len(md.bars), np.nan)
        ok = idx >= 0
        out[ok] = ref.bars.mid_c[idx[ok]]
        return out

    def _crypto_grid(self, freq: str) -> tuple[np.ndarray, np.ndarray]:
        """Union timestamp grid and the (T x 12) close matrix of the crypto universe."""
        mds = {s: self._raw(s, freq) for s in self.xs_symbols}
        grid = np.unique(np.concatenate([m.bars.ts for m in mds.values()]))
        C = np.full((len(grid), len(self.xs_symbols)), np.nan)
        for j, s in enumerate(self.xs_symbols):
            C[np.searchsorted(grid, mds[s].bars.ts), j] = mds[s].bars.mid_c
        return grid, C

    def _xs_tables(self, freq: str) -> dict:
        if freq in self._xs:
            return self._xs[freq]
        grid, C = self._crypto_grid(freq)
        lc = np.log(C)
        bpw = 7 * max(1, 86_400 // FREQ_SECONDS[freq])
        out: dict = {"grid": grid}
        n_ok = None
        for weeks in (1, 2, 3, 4):
            L = weeks * bpw
            R = np.full_like(lc, np.nan)
            R[L:] = lc[L:] - lc[:-L]
            R[~np.isfinite(R)] = np.nan
            valid = np.isfinite(R)
            # rank 1 = strongest; NaNs sort last and are masked afterwards
            order = np.argsort(-np.where(valid, R, -np.inf), axis=1, kind="stable")
            rank = np.empty_like(R)
            rows = np.arange(R.shape[0])[:, None]
            rank[rows, order] = np.arange(1, R.shape[1] + 1)[None, :]
            rank[~valid] = np.nan
            out[f"xs_rank_{weeks}"] = rank
            n_ok = valid.sum(axis=1).astype(np.float64)
        out["xs_n"] = n_ok
        ret1 = np.full_like(lc, np.nan)
        ret1[1:] = lc[1:] - lc[:-1]
        ret1[~np.isfinite(ret1)] = np.nan
        import warnings

        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            out["mkt_ret"] = np.nanmean(np.where(np.isfinite(ret1), ret1, np.nan), axis=1)
        self._xs[freq] = out
        return out

    def _member(self, symbol: str, freq: str) -> MarketData:
        key = (symbol, freq)
        if key in self._members:
            return self._members[key]
        md = self._raw(symbol, freq)
        aux = dict(md.aux)
        aux["ref_c"] = self._asof_close(md, self._raw(self._ref_symbol(symbol), freq))
        if _group(symbol) == "crypto":
            t = self._xs_tables(freq)
            rows = np.searchsorted(t["grid"], md.bars.ts)
            col = self.xs_symbols.index(symbol) if symbol in self.xs_symbols else None
            aux["mkt_ret"] = t["mkt_ret"][rows]
            if self.want_xs and col is not None:
                for k in (1, 2, 3, 4):
                    aux[f"xs_rank_{k}"] = t[f"xs_rank_{k}"][rows, col]
                aux["xs_n"] = t["xs_n"][rows]
        out = MarketData(md.bars, md.inst, md.costs, md.q2a, aux, md.carry)
        self._members[key] = out
        return out

    # ------------------------------------------------------------------ public
    def dev(self, symbol: str, freq: str) -> MarketData:
        key = (symbol, freq)
        if key in self._dev:
            return self._dev[key]
        md = self._member(symbol, freq)
        if self.want_panel:
            g = _group(symbol)
            pk = (g, freq)
            if pk not in self._panels:
                uni = CRYPTO12 if g == "crypto" else FX6
                self._panels[pk] = Panel({s: self._member(s, freq) for s in uni})
            aux = dict(md.aux)
            aux["panel"] = self._panels[pk]
            md = MarketData(md.bars, md.inst, md.costs, md.q2a, aux, md.carry)
        self._dev[key] = md
        return md

    def panel(self, group: str, freq: str) -> Panel:
        self.dev("BTCUSDT" if group == "crypto" else "EURUSD", freq)
        return self._panels[(group, freq)]
