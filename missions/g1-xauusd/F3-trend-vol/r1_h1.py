from runlib import run, show
# H1: time-series momentum, 1h bars, one decision a day at 11:00 NY (bar open 10), long/short, vol-scaled
cfg = [{"kind": "mom", "lb": lb, "decide_hour": 10.0} for lb in (24, 72, 120, 240, 480, 1000, 1500, 2900)]
rows = run("H1", 1, "f3_trend", cfg, "1h", "tsmom sign of L-bar return, daily decision")
show(rows)
