from runlib import run, show
allrows = []
# R2a: forecast-volatility gating (H5 x H6) of the break rules: HAR forecast of today's vol in the top / bottom half of its last 250 days
cfg = [{"ref": "prevday", "comp": c, "cthr": 0.5, "dirmode": d} for c in ("harhi", "harlo") for d in (0, 1)]
cfg += [{"ref": "asia", "comp": c, "cthr": 0.5, "dirmode": 1} for c in ("harhi", "harlo")]
allrows += run("H5", 2, "f3_break", cfg, "1h", "HAR-forecast-vol gate on break rules")
# R2b: neighbourhood of the 1-day momentum row (look-back and decision hour)
cfg = [{"kind": "mom", "lb": lb, "decide_hour": 10.0} for lb in (12, 18, 30, 36, 48)]
cfg += [{"kind": "mom", "lb": 24, "decide_hour": h} for h in (6.0, 8.0, 12.0)]
allrows += run("H1", 2, "f3_trend", cfg, "1h", "neighbours of 1-day momentum (lb, decision hour)")
# R2c: neighbourhood of the narrow-Asia break (London-only window)
base = {"ref": "asia", "comp": "narrow", "cthr": 0.6, "dirmode": 0, "e0": 27.0, "e1": 32.0}
cfg = [{**base, "cthr": 0.4}, {**base, "cthr": 0.5}, {**base, "cthr": 0.7}, {**base, "e1": 30.0}, {**base, "e1": 34.0}, {**base, "tl": 120}, {**base, "tl": 480}]
allrows += run("H3", 2, "f3_break", cfg, "1h", "neighbours of narrow-Asia break (London window)")
# R2d: neighbourhood of previous-day low-vol first-break (London window)
base = {"ref": "prevday", "comp": "lowvol", "dirmode": 1, "e0": 27.0, "e1": 32.0}
cfg = [{**base, "cthr": 0.2}, {**base, "cthr": 0.4}, {**base, "e1": 30.0}]
allrows += run("H3", 2, "f3_break", cfg, "1h", "neighbours of prev-day low-vol first-break")
# R2e: neighbourhood of the 8-week momentum with sized variants
cfg = [{"kind": "mom", "lb": lb, "decide_hour": 10.0} for lb in (800, 900, 1200)]
allrows += run("H1", 2, "f3_trend", cfg, "1h", "neighbours of 1000-bar momentum")
show(allrows)
