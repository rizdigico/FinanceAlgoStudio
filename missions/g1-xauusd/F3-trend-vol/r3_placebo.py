from runlib import run, show
# placebo reference levels: the first break of the range of the day 2 or 3 days back (not the previous day) in the London window.
# If the previous-day first-break result is a LEVEL effect it should be clearly stronger than these.
cfg = [{"ref": "prevday", "comp": "none", "dirmode": 1, "e0": 27.0, "e1": 30.0, "lag": 1},
       {"ref": "prevday", "comp": "none", "dirmode": 1, "e0": 27.0, "e1": 30.0, "lag": 2},
       {"ref": "prevday", "comp": "none", "dirmode": 1, "e0": 27.0, "e1": 32.0, "lag": 2},
       {"ref": "prevday", "comp": "none", "dirmode": 1, "e0": 27.0, "e1": 30.0, "lag": 3}]
rows = run("H3", 3, "f3_break", cfg, "1h", "placebo reference: range of the day lag days back")
show(rows)
