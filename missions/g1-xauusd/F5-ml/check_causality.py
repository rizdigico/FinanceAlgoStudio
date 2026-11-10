"""Signal-level prefix-invariance test for the F5 event strategy on REAL discovery data.

For several cut points (mid-day, mid-quarter, right after a refit) the whole input set (gold,
EURUSD, US500) is truncated at the cut, the strategy is rebuilt from scratch (events, features,
walk-forward models, selection) and its ``Signals`` must equal the full-series signals on the
common prefix, bit for bit.  Also checks the event feature matrix on the common events.

Run:  .venv/bin/python missions/g1-xauusd/F5-ml/check_causality.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import f5lib as F  # noqa: E402

from rizalgo.strategies.base import Context  # noqa: E402
from rizalgo.strategies.events import EventStrategy  # noqa: E402

CONFIGS = [
    {"model": "lgbm_reg"},
    {"model": "lgbm_clf", "top_frac": 0.25, "retrain_months": 6},
    {"model": "ridge", "label": "netR", "top_frac": 0.5, "max_train": 2000},
    {"model": "rule", "rule_feat": "har_over_atrd"},
    {"model": "rand", "seed": 3},
    {"model": "none", "max_trades_per_day": 1},
    {"model": "lgbm_reg", "families": ["pd", "orb", "rn50"], "stop_k": 0.5, "flat_hour": 16.0},
]


def same(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if a.dtype.kind == "f":
        return np.array_equal(a, b, equal_nan=True)
    return np.array_equal(a, b)


def sig_arrays(S):
    return {k: getattr(S, k) for k in ("target", "stop", "take", "entry_kind", "entry_px")}


def run(prov, params):
    md = prov.dev("XAUUSD", "15m")
    s = EventStrategy("f5_meta2")
    p = s.params(params)
    ctx = Context(instrument=md.inst, q2a=md.q2a, capital=100_000.0, aux=md.aux)
    sig = s.signals(md.bars, p, ctx).filled()
    E = F.get_events(md.bars, md.aux, {**F.META_DEFAULTS, **p})
    return md, sig, E


def main():
    full = F.F5Provider()
    md_full = full.dev("XAUUSD", "15m")
    n = len(md_full.bars)
    rng = np.random.default_rng(11)
    # cuts after the first refit (2017) so that models, scores and selections exist on the prefix
    i2017 = int(np.searchsorted(md_full.bars.ts, np.datetime64("2017-01-01", "ns").astype(np.int64)))
    cuts = sorted(int(x) for x in rng.integers(i2017 + 500, n - 50, size=5))
    cuts.append(int(np.searchsorted(md_full.bars.ts, np.datetime64("2019-07-01T00:00", "ns").astype(np.int64))) + 37)
    report = []
    ok_all = True
    for params in CONFIGS:
        F._EV_CACHE.clear()
        F._SC_CACHE.clear()
        _, sig_f, E_f = run(full, params)
        n_sig = int(np.isfinite(sig_f.target).sum())
        for k in cuts:
            F._EV_CACHE.clear()
            F._SC_CACHE.clear()
            cp = F.F5Provider(cut_ts=int(md_full.bars.ts[k]))
            md_c, sig_c, E_c = run(cp, params)
            assert len(md_c.bars) == k
            res = {}
            for name, a in sig_arrays(sig_c).items():
                res[name] = same(a, sig_arrays(sig_f)[name][:k])
            # event features on the common events (events at the cut's last bar included)
            kk = int(np.searchsorted(E_f.idx, k))
            feat_ok = E_c.idx.shape[0] == kk and same(E_c.idx, E_f.idx[:kk]) and same(
                E_c.X, E_f.X[:kk]
            )
            res["features"] = bool(feat_ok)
            ok = all(res.values())
            ok_all &= ok
            report.append({"params": params, "cut_bar": k, "cut_time": str(
                np.datetime64(int(md_full.bars.ts[k]), "ns")), "ok": ok,
                "n_signal_bars_in_prefix": int(np.isfinite(sig_c.target).sum()), **res})
            print(("PASS" if ok else "FAIL"), json.dumps(params), k,
                  "signals in prefix", int(np.isfinite(sig_c.target).sum()), "of", n_sig, flush=True)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "causality_check.json").write_text(json.dumps(report, indent=1))
    print("ALL PASS" if ok_all else "SOME FAILED", len(report), "checks")


if __name__ == "__main__":
    main()
