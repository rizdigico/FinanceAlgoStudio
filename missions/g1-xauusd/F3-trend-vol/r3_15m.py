from runlib import run, show
# bar-size robustness of the strongest gross structure (first break of the previous-day range in the London window)
cfg = [{"ref": "prevday", "comp": "lowvol", "dirmode": 1, "e0": 27.0, "e1": 30.0},
       {"ref": "prevday", "comp": "harhi", "cthr": 0.5, "dirmode": 1},
       {"ref": "prevday", "comp": "none", "dirmode": 1, "e0": 27.0, "e1": 30.0}]
rows = run("H3", 3, "f3_break", cfg, "15m", "15m bars")
show(rows)
