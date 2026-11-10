from runlib import run, show
allrows = []
# H8: after a bar move larger than k trailing standard deviations (sd of the previous sdw bars): sgn=+1 continuation, -1 reversal.
cfg = [{"k": k, "sgn": s, "hold": h} for k in (2.0, 3.0) for s in (-1, 1) for h in (1, 4)]
allrows += run("H8", 1, "f3_reversal", cfg, "1h", "1h bars, all sessions")
cfg = [{"k": 2.0, "sgn": s, "hold": 2, "s0": a, "s1": b} for (a, b) in ((19.0, 27.0), (27.0, 32.0), (32.0, 40.0)) for s in (-1, 1)]
allrows += run("H8", 1, "f3_reversal", cfg, "1h", "1h bars by session of the trigger bar: Asia 19-03, London 03-08, NY 08-16")
cfg = [{"k": 3.0, "sgn": s, "hold": h, "sdw": 480} for s in (-1, 1) for h in (1, 2)]
allrows += run("H8", 1, "f3_reversal", cfg, "15m", "15m bars, all sessions")
show(allrows)
