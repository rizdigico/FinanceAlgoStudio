import json
from robust import profile, pretty
cases = [
 ("brk prevday lowvol first-break e27-32", "f3_break", {"ref": "prevday", "comp": "lowvol", "dirmode": 1, "e0": 27.0, "e1": 32.0}),
 ("brk prevday lowvol first-break e27-30", "f3_break", {"ref": "prevday", "comp": "lowvol", "dirmode": 1, "e0": 27.0, "e1": 30.0}),
 ("brk prevday harhi first-break", "f3_break", {"ref": "prevday", "comp": "harhi", "cthr": 0.5, "dirmode": 1}),
 ("brk prevday none first-break e27-32", "f3_break", {"ref": "prevday", "comp": "none", "dirmode": 1, "e0": 27.0, "e1": 32.0}),
 ("brk asia narrow0.6 trend480 e27-32", "f3_break", {"ref": "asia", "comp": "narrow", "cthr": 0.6, "dirmode": 0, "e0": 27.0, "e1": 32.0, "tl": 480}),
 ("brk asia narrow0.6 trend240 e27-32", "f3_break", {"ref": "asia", "comp": "narrow", "cthr": 0.6, "dirmode": 0, "e0": 27.0, "e1": 32.0}),
 ("mom24 daily decision", "f3_trend", {"kind": "mom", "lb": 24, "decide_hour": 10.0}),
 ("mom24 daily, har sized", "f3_trend", {"kind": "mom", "lb": 24, "decide_hour": 10.0, "sizing": "har", "resize": 0.25}),
 ("mom1000 rv22 sized", "f3_trend", {"kind": "mom", "lb": 1000, "decide_hour": 10.0, "sizing": "rv22", "resize": 0.25}),
 ("mom480 low-vol", "f3_trend", {"kind": "mom", "lb": 480, "decide_hour": 10.0, "vol": "lo", "vthr": 0.5}),
]
res = []
for lab_, n, o in cases:
    r = profile(n, o, "1h", lab_); res.append(r); pretty(r)
json.dump(res, open("results/robust_profile1.json", "w"), indent=1)
