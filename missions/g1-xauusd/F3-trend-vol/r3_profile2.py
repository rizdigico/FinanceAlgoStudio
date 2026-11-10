import json
from robust import profile, pretty
cases = [
 ("brk asia narrow0.6 trend480 LONG leg", "f3_break", {"ref": "asia", "comp": "narrow", "cthr": 0.6, "dirmode": 0, "e0": 27.0, "e1": 32.0, "tl": 480, "side": 1}),
 ("brk prevday harhi first-break SHORT leg", "f3_break", {"ref": "prevday", "comp": "harhi", "cthr": 0.5, "dirmode": 1, "side": -1}),
 ("brk prevday lowvol e27-30 LONG leg", "f3_break", {"ref": "prevday", "comp": "lowvol", "dirmode": 1, "e0": 27.0, "e1": 30.0, "side": 1}),
 ("brk prevday lowvol e27-30 SHORT leg", "f3_break", {"ref": "prevday", "comp": "lowvol", "dirmode": 1, "e0": 27.0, "e1": 30.0, "side": -1}),
 ("brk prevday lowvol e27-30 on 15m", "f3_break", {"ref": "prevday", "comp": "lowvol", "dirmode": 1, "e0": 27.0, "e1": 30.0}),
 ("mom24 SHORT leg", "f3_trend", {"kind": "mom", "lb": 24, "decide_hour": 10.0, "mode": -1}),
 ("mom24 LONG leg", "f3_trend", {"kind": "mom", "lb": 24, "decide_hour": 10.0, "mode": 1}),
 ("tod long 19-21 NY (post-roll)", "f3_session", {"kind": "tod", "direction": 1, "a": 19.0, "b": 21.0}),
 ("tod long Asia 20-03 NY", "f3_session", {"kind": "tod", "direction": 1, "a": 20.0, "b": 27.0}),
 ("tod short NY 08-16", "f3_session", {"kind": "tod", "direction": -1, "a": 32.0, "b": 40.0}),
 ("xsess Asia->London+NY continuation thr1", "f3_session", {"kind": "xsess", "p0": 20.0, "p1": 27.0, "t0": 27.0, "t1": 40.0, "sgn": 1, "thr": 1.0}),
 ("reversal-test: continuation after 3sd 1h move, hold 4", "f3_reversal", {"k": 3.0, "sgn": 1, "hold": 4}),
 ("ema 24/240 trend gated to overlap exec", "f3_trend", {"kind": "ema", "fast": 24, "slow": 240, "exec_lo": 32.0, "exec_hi": 36.0}),
 ("ens vote 24/72/120/240", "f3_trend", {"kind": "ens", "lbs": [24, 72, 120, 240], "decide_hour": 10.0}),
]
res = []
for lab_, n, o in cases:
    f = "15m" if "15m" in lab_ else "1h"
    r = profile(n, o, f, lab_); res.append(r); pretty(r)
json.dump(res, open("results/robust_profile2.json", "w"), indent=1)
