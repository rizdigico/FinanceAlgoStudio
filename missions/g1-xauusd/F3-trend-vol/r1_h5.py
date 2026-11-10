from runlib import run, show
allrows = []
# H5: cost-and-range gating. Position changes only when the execution bar opens inside a window (03-12 NY, or 08-12 NY overlap),
# optionally also requiring above-median volatility. Ungated versions are in H1/H2.
A = {"kind": "ema", "fast": 24, "slow": 240}
C = {"kind": "donch", "entry": 120, "exit": 40}
cfg = []
for b in (A, C):
    cfg += [{**b, "exec_lo": 27.0, "exec_hi": 36.0},
            {**b, "exec_lo": 32.0, "exec_hi": 36.0},
            {**b, "exec_lo": 27.0, "exec_hi": 36.0, "vol": "hi", "vthr": 0.5}]
allrows += run("H5", 1, "f3_trend", cfg, "1h", "execution-window gating of continuous trend rules")
# 1-day momentum: decision hour varies (exec 03:00 NY, 15:00 NY) - hours differ in range/cost ratio
cfg = [{"kind": "mom", "lb": 24, "decide_hour": h} for h in (2.0, 14.0)]
allrows += run("H5", 1, "f3_trend", cfg, "1h", "1-day momentum, other decision hours")
# break strategies: entry window London only / NY overlap only versus default 03-12 NY
for base in ({"ref": "prevday", "comp": "lowvol", "dirmode": 1}, {"ref": "asia", "comp": "narrow", "cthr": 0.6, "dirmode": 0},
             {"ref": "prevday", "comp": "none", "dirmode": 1}):
    cfg = [{**base, "e0": 27.0, "e1": 32.0}, {**base, "e0": 32.0, "e1": 36.0}]
    allrows += run("H5", 1, "f3_break", cfg, "1h", f"entry window variants of {base}")
show(allrows)
