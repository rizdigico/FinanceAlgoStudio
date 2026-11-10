"""Sanity checks (NOT evaluations): signal timing in local time, and causality by truncation. No engine, no ledger."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import strategies as S
from runlib import disc, INDEX4
from rizalgo.strategies.base import Context

prov = disc()
def sigs(sname, sym, params=None, freq="15m", k=None):
    md = prov.dev(sym, freq)
    strat = S.get(sname)
    p = strat.params(params)
    bars = md.bars if k is None else md.bars.slice(0, k)
    ctx = Context(instrument=md.inst, q2a=md.q2a if k is None else md.q2a[:k], capital=100000.0, aux={})
    return strat, p, bars, ctx, strat.signals(bars, p, ctx)

def times(bars, sig, tz, step_min=15, nmax=6):
    t = pd.DatetimeIndex(pd.to_datetime(bars.ts, unit="ns", utc=True)).tz_convert(tz)
    idx = np.where(~np.isnan(sig.target))[0]
    out = []
    for i in idx[200:200 + nmax]:
        nxt = t[i] + pd.Timedelta(minutes=step_min)
        out.append((str(nxt)[:16], round(float(np.sign(sig.target[i])), 0)))
    return out

for sname, sym, par in [("session_hold", "US500", {}), ("session_hold", "US500", {"window": "cash"}),
                        ("session_hold", "JP225", {}), ("session_hold", "UK100", {"skip_weekend": 1}),
                        ("weekday_overnight", "US500", {"days": "mon"}),
                        ("turn_of_month", "US500", {}), ("intraday_momentum", "US500", {}), ("gap_fade", "US500", {"k": 0.75}),
                        ("gold_fix", "XAUUSD", {"fix": "pm"}), ("fx_intraday_drift", "EURUSD", {"mode": "both"}),
                        ("quiet_meanrev", "EURUSD", {})]:
    strat, p, bars, ctx, sig = sigs(sname, sym, par)
    print(sname, sym, par, "n_orders", int((~np.isnan(sig.target)).sum()), "n_bars", len(bars))
    print("   decisions (local time at which the order takes effect, sign):", times(bars, sig, S.TZ[sym]))

# causality: signals on truncated history must equal those on the full history for bars < k
for sname, sym, par, fr in [("session_hold", "US500", {}, "15m"), ("turn_of_month", "UK100", {}, "15m"),
                            ("intraday_momentum", "US500", {"k": 0.5}, "15m"), ("gap_fade", "USTEC", {}, "15m"),
                            ("orb_local", "US500", {"filter": 1}, "5m"), ("fx_intraday_drift", "EURUSD", {}, "15m"),
                            ("quiet_meanrev", "EURUSD", {}, "15m"), ("pre_eu_drift", "UK100", {}, "15m")]:
    strat, p, bars, ctx, full = sigs(sname, sym, par, fr)
    rng = np.random.default_rng(1)
    bad = 0
    for k in rng.integers(len(bars) // 3, len(bars) - 10, 6):
        _, _, _, _, tr = sigs(sname, sym, par, fr, k=int(k))
        a, b = full.filled(), tr.filled()
        for f in ("target", "stop", "entry_px"):
            x, y = getattr(a, f)[:k], getattr(b, f)
            if not np.array_equal(np.nan_to_num(x, nan=-9e99), np.nan_to_num(y, nan=-9e99)):
                bad += 1
                print("   MISMATCH", sname, f, k)
    print("causality", sname, sym, "mismatches:", bad)
