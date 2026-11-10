"""Prefix-invariance for the direct-prediction and sequence strategies, plus a NEGATIVE CONTROL.

The whole input set (gold, EURUSD, US500) is truncated at each cut; the strategy is rebuilt from
scratch; its Signals must equal the full-series Signals on the common prefix.

Negative control: the event strategy with a deliberately leaky score (the realised outcome of the
trade, which looks beyond the cut) must FAIL this same test, proving the checker can detect
look-ahead.

Run:  .venv/bin/python missions/g1-xauusd/F5-ml/check_causality2.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import direct as D  # noqa: E402
import f5lib as F  # noqa: E402
import seq as Q  # noqa: E402

from rizalgo.strategies.base import Context  # noqa: E402
from rizalgo.strategies.events import EventStrategy  # noqa: E402


def same(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if a.dtype.kind == "f":
        return np.array_equal(a, b, equal_nan=True)
    return np.array_equal(a, b)


def sigs(prov, strat, params, freq):
    md = prov.dev("XAUUSD", freq)
    p = strat.params(params)
    ctx = Context(instrument=md.inst, q2a=md.q2a, capital=100_000.0, aux=md.aux)
    s = strat.signals(md.bars, p, ctx).filled()
    return md, s


def clear():
    F._EV_CACHE.clear()
    F._SC_CACHE.clear()
    D._FEAT_CACHE.clear()
    D._SIG_CACHE.clear()


def check(label, strat, params, freq, n_cuts=3, seed=5, cuts=None):
    clear()
    full = F.F5Provider()
    md_f, s_f = sigs(full, strat, params, freq)
    n = len(md_f.bars)
    i2017 = int(np.searchsorted(md_f.bars.ts, np.datetime64("2017-01-01", "ns").astype(np.int64)))
    rng = np.random.default_rng(seed)
    if cuts is None:
        cuts = sorted(int(x) for x in rng.integers(i2017 + 200, n - 20, size=n_cuts))
    res = []
    for k in cuts:
        clear()
        cp = F.F5Provider(cut_ts=int(md_f.bars.ts[k]))
        md_c, s_c = sigs(cp, strat, params, freq)
        assert len(md_c.bars) == k
        ok = all(same(getattr(s_c, a), getattr(s_f, a)[:k])
                 for a in ("target", "stop", "take", "entry_kind", "entry_px"))
        res.append({"cut_bar": k, "ok": bool(ok), "signals_in_prefix": int(np.isfinite(s_c.target).sum())})
        print(("PASS" if ok else "FAIL"), label, freq, k, "signals", res[-1]["signals_in_prefix"], flush=True)
    return {"label": label, "freq": freq, "params": params, "checks": res,
            "all_ok": all(r["ok"] for r in res)}


def main():
    out = []
    # ---- direct prediction (1h and 15m) and the sequence model (1h, short run: 2 cuts)
    out.append(check("f5_direct lgbm_clf", D.F5Direct(), {"H": 4, "model": "lgbm_clf"}, "1h", 4))
    out.append(check("f5_direct ridge gate", D.F5Direct(),
                     {"H": 8, "model": "ridge", "gate": "har", "top_frac": 0.4}, "1h", 3))
    out.append(check("f5_direct 15m", D.F5Direct(),
                     {"H": 16, "model": "lgbm_clf", "train_stride": 4}, "15m", 2))
    out.append(check("f5_seq cnn", Q.F5Seq(), {"H": 4, "arch": "cnn", "L": 48, "train_stride": 1,
                                               "min_train": 6000, "epochs": 3}, "1h", 2))
    # ---- event strategies not covered by check_causality.py: regime switch, cnn_meta, labels
    es = EventStrategy("f5_meta2")
    out.append(check("f5_meta2 regime", es, {"model": "regime", "perf_n": 30}, "15m", 3))
    out.append(check("f5_meta2 bigC clf", es, {"model": "lgbm_clf", "label": "bigC", "target_r": 2.0},
                     "15m", 3))
    out.append(check("f5_meta2 two-stage", es, {"model": "lgbm_reg", "gate_feat": "har_over_atrd"},
                     "15m", 3))
    out.append(check("f5_meta2 cnn_meta", es, {"model": "cnn_meta"}, "15m", 2))
    # ---- negative control: a leaky score must be caught
    orig = F.event_scores

    def leaky(E, p, return_models=False):
        if p["model"] == "rand":  # look-ahead: favour events whose realised outcome was good
            return -np.nan_to_num(E.R, nan=9.0)
        return orig(E, p, return_models)

    F.event_scores = leaky
    full = F.F5Provider()
    md = full.dev("XAUUSD", "15m")
    Ef = F.get_events(md.bars, md.aux, dict(F.META_DEFAULTS))
    i2017 = int(np.searchsorted(md.bars.ts, np.datetime64("2017-01-01", "ns").astype(np.int64)))
    cand = Ef.idx[Ef.idx > i2017 + 500]
    cuts = sorted(int(x) + 3 for x in np.random.default_rng(2).choice(cand, 3, replace=False))
    neg = check("NEGATIVE CONTROL (leaky score; must FAIL)", es,
                {"model": "rand", "top_frac": 0.3, "seed": 1}, "15m", cuts=cuts)
    F.event_scores = orig
    out.append(neg)
    ok_main = all(o["all_ok"] for o in out[:-1])
    print("main checks all pass:", ok_main, "| negative control detected (some cut fails):",
          not neg["all_ok"])
    (HERE / "results" / "causality_check2.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
