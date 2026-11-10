from runlib import run, show
allrows = []
# H4a: fixed-window drift by New York clock (L = trading-day linear hour: 20 = 20:00 NY, 27 = 03:00 NY, 32 = 08:00 NY, 40 = 16:00 NY)
wins = {"roll+1h 19-21": (19, 21), "asia 20-03": (20, 27), "early London 03-05": (27, 29), "London am 03-08": (27, 32),
        "NY am 08-12": (32, 36), "NY pm 12-16": (36, 40), "asia+London 20-08": (20, 32), "NY 08-16": (32, 40)}
cfg = [{"kind": "tod", "direction": d, "a": float(a), "b": float(b)} for (a, b) in wins.values() for d in (1, -1)]
allrows += run("H4", 1, "f3_session", cfg, "1h", "time-of-day windows, both directions")
# end-of-day / week effects: Friday-only and Monday-only full day (19:00 NY to 16:00 NY), long
cfg = [{"kind": "tod", "direction": 1, "a": 19.0, "b": 40.0, "wd_mask": 16},
       {"kind": "tod", "direction": 1, "a": 19.0, "b": 40.0, "wd_mask": 1},
       {"kind": "tod", "direction": 1, "a": 19.0, "b": 40.0, "wd_mask": 14}]
allrows += run("H4", 1, "f3_session", cfg, "1h", "weekday effects: Fri only, Mon only, Tue-Thu")
# H4b: session-to-session: predictor window [p0,p1) move -> position in [t0,t1)
pairs = {"asia->London+NY": (20, 27, 27, 40), "asia->NY am": (20, 27, 32, 36), "asia->London": (20, 27, 27, 32),
         "London->NY am": (27, 32, 32, 36), "London->NY 08-16": (27, 32, 32, 40)}
cfg = [{"kind": "xsess", "p0": float(a), "p1": float(b), "t0": float(c), "t1": float(d), "sgn": s}
       for (a, b, c, d) in pairs.values() for s in (1, -1)]
allrows += run("H4", 1, "f3_session", cfg, "1h", "session-to-session continuation (+1) / reversal (-1)")
cfg = [{"kind": "xsess", "p0": float(a), "p1": float(b), "t0": float(c), "t1": float(d), "sgn": s, "thr": 1.0}
       for (a, b, c, d) in (pairs["asia->London+NY"], pairs["London->NY am"]) for s in (1, -1)]
allrows += run("H4", 1, "f3_session", cfg, "1h", "same, only when predictor move >= 1x trailing mean |move|")
show(allrows)
