from runlib import run, show
allrows = []
# G1: momentum on 4h bars (decision every 4h bar), look-backs 1d, 5d, 20d, 60d in 4h bars
cfg = [{"kind": "mom", "lb": lb} for lb in (6, 30, 120, 360)]
allrows += run("H1", 2, "f3_trend", cfg, "4h", "momentum on 4h bars")
# R3: long and short legs of the three break rows that were profiled
bases = [{"ref": "prevday", "comp": "lowvol", "dirmode": 1, "e0": 27.0, "e1": 30.0},
         {"ref": "prevday", "comp": "harhi", "cthr": 0.5, "dirmode": 1},
         {"ref": "asia", "comp": "narrow", "cthr": 0.6, "dirmode": 0, "e0": 27.0, "e1": 32.0, "tl": 480}]
cfg = [{**b, "side": s} for b in bases for s in (1, -1)]
rows = run("H3", 3, "f3_break", cfg, "1h", "long (side +1) and short (side -1) legs")
show(allrows + rows)
