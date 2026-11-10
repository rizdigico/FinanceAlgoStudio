from runlib import run, show
# long-only benchmark, always long, sized with each estimator (pickup=True: starts as soon as the size is defined)
b = {"kind": "long", "pickup": True}
cfg = [{**b, "sizing": s, "resize": 0.25} for s in ("trail", "rv22", "ewma", "har")] + [{**b}]
rows = run("H6", 1, "f3_trend", cfg, "1h", "vol-managed long gold: sizing variants (benchmark, not an edge)")
for r in rows:
    print(f"  {str(r['params']):80s} g={r['sharpe_0x']:5.2f} 1x={r['sharpe_1x']:5.2f} tim={r['sharpe_timing_1x']:5.2f} dd={r['max_drawdown']} tr={r['trades']}")
