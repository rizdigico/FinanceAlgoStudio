"""Descriptive decomposition (NOT a trial, no engine, no costs): where does a configuration's gross
P&L come from, funding cash flow or price? Uses the strategy's own signals, bar opens, and the
funding carry arrays. Position during bar j = target decided at the close of bar j-1 (ffilled);
price P&L of bar j = pos_j * (open_{j+1} - open_j); funding paid on the position carried into bar j
= pos_{j-1} * rate*open_j at the settlement inside bar j (longs pay when rate > 0)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from rizalgo.strategies.base import Context
from xsprovider import UNIVERSE

def decompose(strat, params, prov, freq, symbols=UNIVERSE, capital=100_000.0):
    p = strat.params(params)
    price, fund, turn = {}, {}, {}
    for s in symbols:
        md = prov.dev(s, freq)
        b = md.bars
        ctx = Context(instrument=md.inst, q2a=md.q2a, capital=capital, aux=md.aux)
        sig = strat.signals(b, p, ctx)
        tgt = pd.Series(sig.target).ffill().fillna(0.0).to_numpy()
        pos = np.r_[0.0, tgt[:-1]]                      # position during bar j
        o = 0.5 * (b.bid_o + b.ask_o)
        nxt = np.r_[o[1:], o[-1]]
        pr = pos * (nxt - o) * md.q2a
        cl = md.carry[0]
        pos_prev = np.r_[0.0, pos[:-1]]
        fu = -pos_prev * cl * md.q2a                    # long pays rate>0
        idx = pd.to_datetime(b.ts - 22 * 3600 * 10**9 + 0, unit="ns", utc=True).floor("D")
        price[s] = pd.Series(pr / capital, idx).groupby(level=0).sum()
        fund[s] = pd.Series(fu / capital, idx).groupby(level=0).sum()
        notion = np.abs(np.diff(np.r_[0.0, pos])) * o
        turn[s] = pd.Series(notion / capital, idx).groupby(level=0).sum()
    n = len(symbols)
    P = pd.DataFrame(price).fillna(0).sum(axis=1) / n
    F = pd.DataFrame(fund).fillna(0).sum(axis=1) / n
    T = pd.DataFrame(turn).fillna(0).sum(axis=1) / n
    sr = lambda x: float(x.mean() / x.std() * np.sqrt(365)) if x.std() > 0 else 0.0
    return {"sharpe_price": round(sr(P), 2), "sharpe_funding": round(sr(F), 2), "sharpe_total": round(sr(P + F), 2),
            "ann_price": round(P.mean() * 365, 4), "ann_funding": round(F.mean() * 365, 4),
            "ann_turnover_x_capital": round(T.mean() * 365, 2), "corr_price_funding": round(float(P.corr(F)), 2)}
