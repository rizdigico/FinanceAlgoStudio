from runlib import run, show
# H2: trend conditional on volatility regime and on higher-timeframe agreement.
# Base rules A,B,C pre-declared; D (1-day momentum) added after round 1 because it was the best H1 row.
bases = {
 "A_ema24_240": {"kind": "ema", "fast": 24, "slow": 240},
 "B_mom480": {"kind": "mom", "lb": 480, "decide_hour": 10.0},
 "C_donch120_40": {"kind": "donch", "entry": 120, "exit": 40},
 "D_mom24": {"kind": "mom", "lb": 24, "decide_hour": 10.0},
}
allrows = []
for nm, b in bases.items():
    cfg = []
    for v, th in (("hi", 0.5), ("lo", 0.5), ("rise", 1.0)):
        cfg.append({**b, "vol": v, "vthr": th})
    for ag in (480, 2300):
        cfg.append({**b, "agree": ag})
    cfg.append({**b, "vol": "hi", "vthr": 0.5, "agree": 2300})
    rows = run("H2", 1, "f3_trend", cfg, "1h", f"base {nm}")
    for r in rows: r["base"] = nm
    allrows += rows
rows = sorted(allrows, key=lambda r: -r["sharpe_timing_1x"])
for r in rows:
    print(f"{r['base']:14s} {str({k:v for k,v in r['params'].items() if k in ('vol','vthr','agree')}):40s} g={r['sharpe_0x']:5.2f} 1x={r['sharpe_1x']:5.2f} tim={r['sharpe_timing_1x']:5.2f} tr={r['trades']:5d} be={r['breakeven_cost_mult']}")
