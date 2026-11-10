from runlib import run, show
allrows = []
# H9: intraday-only / no-weekend versions of the trend rules, and multi-day holds of the break rules
bases = {"A_ema24_240": {"kind": "ema", "fast": 24, "slow": 240}, "D_mom24": {"kind": "mom", "lb": 24, "decide_hour": 10.0},
         "B_mom1000": {"kind": "mom", "lb": 1000, "decide_hour": 10.0}}
for nm, b in bases.items():
    cfg = [{**b, "intraday": True, "h0": 27.0, "h1": 40.0},
           {**b, "intraday": True, "h0": 32.0, "h1": 40.0},
           {**b, "no_weekend": True, "fh": 39.0}]
    rows = run("H9", 1, "f3_trend", cfg, "1h", f"holding-period variants of {nm}")
    for r in rows: r["base"] = nm
    allrows += rows
for base in ({"ref": "prevday", "comp": "lowvol", "dirmode": 1}, {"ref": "asia", "comp": "narrow", "cthr": 0.6, "dirmode": 0},
             {"ref": "prevday", "comp": "none", "dirmode": 1}):
    cfg = [{**base, "hold_days": 2}, {**base, "hold_days": 3}]
    rows = run("H9", 1, "f3_break", cfg, "1h", f"multi-day hold of {base}")
    allrows += rows
for r in sorted(allrows, key=lambda r: -r["sharpe_timing_1x"]):
    print(f"{r.get('base','break'):12s} {str({k:v for k,v in r['params'].items() if k not in ('kind','fast','slow','lb','decide_hour')}):70s} g={r['sharpe_0x']:5.2f} 1x={r['sharpe_1x']:5.2f} tim={r['sharpe_timing_1x']:5.2f} tr={r['trades']:5d} be={r['breakeven_cost_mult']} dd={r['max_drawdown']}")
