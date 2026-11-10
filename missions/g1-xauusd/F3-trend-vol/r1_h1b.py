from runlib import run, show
allrows = []
# H1b: moving-average trend rules at 1h and 4h with long look-backs
cfg = [{"kind": "ema", "fast": f, "slow": s} for f, s in ((12, 96), (24, 240), (48, 480), (96, 960), (24, 720))]
allrows += run("H1", 1, "f3_trend", cfg, "1h", "ema crossover 1h")
cfg = [{"kind": "ema", "fast": f, "slow": s} for f, s in ((6, 60), (12, 120), (24, 240), (6, 180))]
allrows += run("H1", 1, "f3_trend", cfg, "4h", "ema crossover 4h")
cfg = [{"kind": "donch", "entry": e, "exit": x} for e, x in ((120, 40), (480, 160))]
allrows += run("H1", 1, "f3_trend", cfg, "1h", "donchian 1h")
cfg = [{"kind": "donch", "entry": e, "exit": x} for e, x in ((30, 10), (90, 30))]
allrows += run("H1", 1, "f3_trend", cfg, "4h", "donchian 4h")
# H1 long / short legs of the daily-decision momentum rule at four pre-declared horizons
cfg = [{"kind": "mom", "lb": lb, "decide_hour": 10.0, "mode": m} for lb in (24, 120, 480, 1500) for m in (1, -1)]
allrows += run("H1", 1, "f3_trend", cfg, "1h", "tsmom legs (mode 1 long only, -1 short only)")
show(allrows)
