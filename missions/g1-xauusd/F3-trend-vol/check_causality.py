"""Prefix-invariance check for every F3 strategy variant: signals computed on a truncated series
must equal the signals computed on the full series for every bar of the truncation (NaN-aware).
Runs on discovery data only (bars come from lab.discovery_provider)."""
import sys, json
import numpy as np
sys.path.insert(0, ".")
from rizalgo import lab
from rizalgo.strategies.base import Context
import strategies as S

prov = lab.discovery_provider("g1-xauusd")
CASES = [
 ("f3_trend", {"kind": "mom", "lb": 120}),
 ("f3_trend", {"kind": "mom", "lb": 240, "band": 0.5, "decide_hour": 10.0}),
 ("f3_trend", {"kind": "ema", "fast": 24, "slow": 240, "vol": "hi"}),
 ("f3_trend", {"kind": "ema", "fast": 24, "slow": 240, "vol": "rise", "vthr": 1.0}),
 ("f3_trend", {"kind": "sma", "fast": 24, "slow": 240, "agree": 120, "agree2": 600}),
 ("f3_trend", {"kind": "donch", "entry": 120, "exit": 40, "intraday": True, "h0": 27.0, "h1": 40.0}),
 ("f3_trend", {"kind": "ens", "lbs": [24, 120, 480], "decide_hour": 10.0}),
 ("f3_trend", {"kind": "ema", "fast": 24, "slow": 240, "er_n": 240, "er_thr": 0.1}),
 ("f3_trend", {"kind": "long", "pickup": True, "sizing": "har", "resize": 0.25}),
 ("f3_trend", {"kind": "mom", "lb": 120, "no_weekend": True, "exec_lo": 27.0, "exec_hi": 36.0}),
 ("f3_trend", {"kind": "ema", "fast": 24, "slow": 240, "sizing": "har", "resize": 0.25}),
 ("f3_trend", {"kind": "ema", "fast": 24, "slow": 240, "sizing": "rv22", "resize": 0.25}),
 ("f3_trend", {"kind": "ema", "fast": 24, "slow": 240, "sizing": "ewma", "resize": 0.25}),
 ("f3_break", {"ref": "prevday", "comp": "nr7", "dirmode": 0}),
 ("f3_break", {"ref": "prevday", "comp": "inside", "dirmode": 1, "hold_days": 2}),
 ("f3_break", {"ref": "prevday", "comp": "lowvol", "dirmode": 2}),
 ("f3_break", {"ref": "asia", "comp": "narrow", "cthr": 0.7, "dirmode": 0}),
 ("f3_break", {"ref": "prevday", "comp": "harhi", "cthr": 0.5, "dirmode": 1}),
 ("f3_break", {"ref": "prevday", "comp": "none", "dirmode": 1, "lag": 2}),
 ("f3_break", {"ref": "asia", "comp": "harlo", "cthr": 0.5, "dirmode": 1}),
 ("f3_session", {"kind": "tod", "direction": 1, "a": 20.0, "b": 27.0, "wd_mask": 15}),
 ("f3_session", {"kind": "xsess", "p0": 27.0, "p1": 28.0, "t0": 28.0, "t1": 32.0, "sgn": -1}),
 ("f3_session", {"kind": "xsess", "p0": 20.0, "p1": 27.0, "t0": 27.0, "t1": 36.0, "sgn": 1, "thr": 0.5}),
 ("f3_reversal", {"k": 2.0, "sgn": -1, "hold": 2, "s0": 27.0, "s1": 40.0}),
 ("f3_pullback", {"mode": 0, "k": 1.0}),
 ("f3_pullback", {"mode": 1}),
 ("f3_pullback", {"mode": 2, "maxhold": 48}),
]
out = []
for freq, cuts in (("1h", [4000, 9001, 15333, 23456, 30012, 41000]), ("15m", [20003, 70011, 120007])):
    md = prov.dev("XAUUSD", freq)
    nfull = len(md.bars)
    for name, over in CASES:
        if freq == "15m" and name not in ("f3_trend", "f3_reversal", "f3_session"):
            continue
        strat = S.STRATEGIES[name]
        p = strat.params(over)
        full = strat.signals(md.bars, p, Context(md.inst, md.q2a))
        bad = 0
        for k in cuts:
            if k >= nfull: continue
            mt = md.truncated(k)
            part = strat.signals(mt.bars, p, Context(mt.inst, mt.q2a))
            a, b = full.target[:k], part.target
            same = (np.isnan(a) & np.isnan(b)) | (a == b) | np.isclose(a, b, rtol=1e-9, atol=1e-9, equal_nan=False)
            bad += int((~same).sum())
        out.append({"freq": freq, "strategy": name, "params": over, "mismatches": bad,
                    "n_signal_changes": int(np.isfinite(full.target).sum())})
        print(freq, name, over, "mismatches:", bad, "changes:", int(np.isfinite(full.target).sum()), flush=True)
json.dump(out, open("results/causality_check.json", "w"), indent=1)
print("TOTAL MISMATCHES", sum(o["mismatches"] for o in out))

# ---- negative control: a deliberately leaky variant (decision uses the NEXT bar's close) must fail the check
import numpy as np
from rizalgo.strategies.base import positions_to_signals
class Leaky(S.F3Trend):
    name = "leaky_control"
    def signals(self, bars, params, ctx):
        c = bars.mid_c
        d = np.zeros(len(c)); d[:-1] = np.sign(c[1:] - c[:-1])   # looks one bar ahead
        return positions_to_signals(d * 10.0)
md = prov.dev("XAUUSD", "1h"); leaky = Leaky(); p = leaky.params({})
full = leaky.signals(md.bars, p, Context(md.inst, md.q2a)); bad = 0
for k in (9001, 23456):
    mt = md.truncated(k); part = leaky.signals(mt.bars, p, Context(mt.inst, mt.q2a))
    a, b = full.target[:k], part.target
    bad += int((~((np.isnan(a) & np.isnan(b)) | (a == b))).sum())
print("NEGATIVE CONTROL (look-ahead strategy) mismatches:", bad, "(must be > 0)")
