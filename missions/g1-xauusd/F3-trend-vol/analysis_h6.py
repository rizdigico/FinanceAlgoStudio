"""H6: does a better volatility forecast improve volatility targeting / net Sharpe / drawdown?  Common window 2015-09-01..2021-12-31.
All configurations were scanned before (lab.trial on a scanned config is not a new trial)."""
import json
import numpy as np
from rizalgo import lab
from rizalgo.engine.metrics import summary, max_drawdown
import strategies as S
from runlib import PROV, MISSION

bases = {"long (benchmark)": {"kind": "long", "pickup": True}, "A ema24/240": {"kind": "ema", "fast": 24, "slow": 240},
         "C donch120/40": {"kind": "donch", "entry": 120, "exit": 40}, "B mom1000": {"kind": "mom", "lb": 1000, "decide_hour": 10.0},
         "D mom24": {"kind": "mom", "lb": 24, "decide_hour": 10.0}}
sizings = [("frozen at entry (trail)", {}), ("trail, resize 25%", {"sizing": "trail", "resize": 0.25}), ("rv22", {"sizing": "rv22", "resize": 0.25}),
           ("ewma .94", {"sizing": "ewma", "resize": 0.25}), ("HAR", {"sizing": "har", "resize": 0.25})]
t0 = np.datetime64("2015-09-01")
out = []
print(f"{'base':18s} {'sizing':24s} {'Sharpe':>6s} {'annRet%':>7s} {'annVol%':>7s} {'maxDD%':>6s} {'sd(roll63 vol)/mean':>20s} {'worst day%':>10s}")
for bn, b in bases.items():
    for sn, extra in sizings:
        over = {**b, **extra}
        ev, st = lab.trial(MISSION, S.STRATEGIES["f3_trend"], over, ["XAUUSD"], "1h", provider=PROV)
        day = np.array(ev.daily.day, dtype="int64").astype("datetime64[D]")
        m = day >= t0
        r = ev.ret[m]
        s = summary(r, ev.daily.day[m])
        rv = np.array([r[i - 63:i].std() * np.sqrt(252) for i in range(63, len(r))])
        rv = rv[rv > 0]
        disp = float(rv.std() / rv.mean()) if len(rv) else float("nan")
        row = dict(base=bn, sizing=sn, sharpe=round(s["sharpe"], 3), ann_ret=round(s["ann_return"], 4), ann_vol=round(s["ann_vol"], 4),
                   max_dd=round(s["max_drawdown"], 4), vol_dispersion=round(disp, 3), worst_day=round(s["worst_day"], 4))
        out.append(row)
        print(f"{bn:18s} {sn:24s} {s['sharpe']:6.2f} {100*s['ann_return']:7.2f} {100*s['ann_vol']:7.2f} {100*s['max_drawdown']:6.1f} {disp:20.2f} {100*s['worst_day']:10.2f}")
json.dump(out, open("results/h6_sizing_common_window.json", "w"), indent=1)
