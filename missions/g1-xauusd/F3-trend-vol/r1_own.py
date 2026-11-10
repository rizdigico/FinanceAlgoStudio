from runlib import run, show
allrows = []
# O1 ensembles of momentum look-backs (vote), daily decision
cfg = [{"kind": "ens", "lbs": l, "decide_hour": 10.0} for l in ([24, 120, 480, 1500], [120, 480, 1500, 2900], [24, 72, 120, 240])]
allrows += run("O1", 1, "f3_trend", cfg, "1h", "ensemble vote of momentum look-backs")
# O2 trend quality: Kaufman efficiency ratio filter
A = {"kind": "ema", "fast": 24, "slow": 240}; B = {"kind": "mom", "lb": 480, "decide_hour": 10.0}
cfg = [{**b, "er_n": 240, "er_thr": t} for b in (A, B) for t in (0.08, 0.15)]
allrows += run("O2", 1, "f3_trend", cfg, "1h", "efficiency-ratio trend-quality filter")
# O3 how robust is the surprising 'low volatility is better for trend' result: vol-rank threshold variants
C = {"kind": "donch", "entry": 120, "exit": 40}
cfg = [{**b, "vol": "lo", "vthr": t} for b in (B, C) for t in (0.33, 0.66)]
allrows += run("O3", 1, "f3_trend", cfg, "1h", "low-vol-only trend, rank threshold variants")
# O4 granular session hand-offs
pairs = {"late Asia 00-03 -> London 03-08": (24, 27, 27, 32), "London hr1 03-04 -> 04-08": (27, 28, 28, 32), "London 03-05 -> 05-12": (27, 29, 29, 36),
         "NY hr1 08-09 -> 09-16": (32, 33, 33, 40), "NY 08-10 -> 10-16": (32, 34, 34, 40)}
cfg = [{"kind": "xsess", "p0": float(a), "p1": float(b), "t0": float(c), "t1": float(d), "sgn": s} for (a, b, c, d) in pairs.values() for s in (1, -1)]
allrows += run("O4", 1, "f3_session", cfg, "1h", "granular hand-offs: continuation (+1) / reversal (-1)")
show(allrows, 12)
