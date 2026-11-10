from runlib import run, show
allrows = []
# H3: compression -> expansion. dirmode 0 = break in direction of the prevailing trend (sign of 240-bar return),
# 1 = direction of the first break (no trend), 2 = fade the first break (mirror). Entries 03:00-12:00 NY, flat 16:00 NY.
cfg = [{"ref": "prevday", "comp": c, "dirmode": d} for c in ("none", "inside", "nr4", "nr7", "lowvol") for d in (0, 1, 2)]
allrows += run("H3", 1, "f3_break", cfg, "1h", "previous-day range break, compression condition on the previous day")
cfg = [{"ref": "asia", "comp": c, "cthr": th, "dirmode": d} for c, th in (("none", 0.3), ("narrow", 0.6), ("narrow", 0.8)) for d in (0, 1, 2)]
allrows += run("H3", 1, "f3_break", cfg, "1h", "Asian-session (20:00-03:00 NY) range break at London/NY")
show(allrows)
