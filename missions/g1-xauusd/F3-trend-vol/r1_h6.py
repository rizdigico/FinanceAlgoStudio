from runlib import run, show
allrows = []
# H6: position sizing. trail = library 20-day trailing vol (size frozen at entry, resize=0, results already in H1/H2 for A, C, B, D);
# variants re-size when the target size moves >25%: trail (library, each bar), rv22 (mean realised variance of last 22 days),
# ewma (lambda .94 on daily RV), har (HAR-RV fitted on the trailing 500 days, refit every 21 days).
bases = {"long": {"kind": "long"}, "A_ema24_240": {"kind": "ema", "fast": 24, "slow": 240}, "C_donch120_40": {"kind": "donch", "entry": 120, "exit": 40},
         "B_mom1000": {"kind": "mom", "lb": 1000, "decide_hour": 10.0}, "D_mom24": {"kind": "mom", "lb": 24, "decide_hour": 10.0}}
for nm, b in bases.items():
    cfg = [{**b, "sizing": s, "resize": 0.25} for s in ("trail", "rv22", "ewma", "har")]
    if nm == "long":
        cfg.append({**b})
    rows = run("H6", 1, "f3_trend", cfg, "1h", f"sizing variants of {nm}")
    print("==", nm)
    for r in sorted(rows, key=lambda r: r["params"].get("sizing", "frozen")):
        print(f"  {str(r['params']):90s} g={r['sharpe_0x']:5.2f} 1x={r['sharpe_1x']:5.2f} tim={r['sharpe_timing_1x']:5.2f} dd={r['max_drawdown']} tr={r['trades']}")
