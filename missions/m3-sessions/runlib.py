"""Run helpers: provider (JPY conversion workaround), scan wrapper that keeps a results log."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from rizalgo import lab  # noqa: E402
from rizalgo.data import fx  # noqa: E402
from rizalgo.validation.evaluate import MarketData, StoreProvider  # noqa: E402

import strategies as S  # noqa: E402

MISSION = "m3-sessions"
HERE = Path(__file__).parent
RES = HERE / "results"
RES.mkdir(exist_ok=True)
INDEX4 = ["US500", "USTEC", "UK100", "JP225"]
US2 = ["US500", "USTEC"]
INDEX3 = ["US500", "USTEC", "UK100"]


class Prov(StoreProvider):
    """StoreProvider with one change: USDJPY is not on disk, so JPY->USD uses a CONSTANT 1/110.

    Position size is units = capital*vol_target/(px*vol*q2a) and PnL = units*dpx*q2a, so the USD return stream is
    (to first order) invariant to q2a; a constant only affects the tiny per-unit commission (zero for indices).
    The lockbox is still enforced by the inherited loader (`load_bars` without unlock)."""

    def _build(self, bars, symbol, unlock):
        from rizalgo.core.config import cost_model, instrument
        from rizalgo.engine.backtest import quote_to_account

        inst = instrument(symbol)

        def lk(ccy):
            if ccy == "JPY":
                return np.zeros(1, np.int64), np.full(1, 1.0 / 110.0)
            return fx.usd_per(ccy, unlock=unlock)

        return MarketData(bars, inst, cost_model(symbol), quote_to_account(bars, inst, lk), {}, None)


def disc() -> Prov:
    return Prov(end="2021-01-01")


def conf() -> Prov:
    return Prov(start="2021-01-01")


def run_scan(tag, sname, configs, symbols, freq, provider, log="scan_log.jsonl"):
    t0 = time.time()
    strat = S.get(sname)
    rows = lab.scan(MISSION, strat, configs, symbols, freq, cost_mults=(0.0, 0.25, 1.0), provider=provider)
    for r in rows:
        r["tpy"] = round(r["trades"] / (r["days"] / 252.0), 1) if r.get("days") else 0.0
        r.update(tag=tag, strategy=sname, symbols=symbols, freq=freq, period=(provider.start, provider.end))
    with open(RES / log, "a") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")
    print(f"\n### {tag}: {sname} on {symbols} {freq} ({time.time() - t0:.0f}s)")
    cols = ["sharpe_0x", "sharpe_0.25x", "sharpe_1x", "breakeven_cost_mult", "gross_ann_return", "trades", "tpy", "max_drawdown"]
    print("| params | " + " | ".join(cols) + " |")
    for r in rows:
        print(f"| {r['params']} | " + " | ".join(str(r.get(c)) for c in cols) + " |")
    return rows
