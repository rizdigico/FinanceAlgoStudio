"""Markdown tables of every logged idea from results/*.json (discovery numbers)."""
import glob
import json
import os

order = ["A1_ts_mom_1d", "A1_ts_mom_4h", "A2_trend_ema", "A2_donchian", "A3_trend_filter", "A4_xs_mom",
         "A5_pooled", "D0_buy_hold", "D1_ts_mom_long", "D1_ts_mom_short",
         "B1_lgbm_dir_1d", "B2_logit", "B3_lgbm_vsr", "B4_lgbm_dir_4h", "B5_ml_filter"]
files = sorted(glob.glob("results/*.json"))
files = [f for f in files if not os.path.basename(f).startswith(("analysis", "CONF", "SURV"))]
def key(f):
    b = os.path.basename(f)
    for i, o in enumerate(order):
        if b.startswith(o):
            return (i, b)
    return (99, b)
files.sort(key=key)
lines = ["| id | universe | bars | strategy | parameters | gross Sharpe | 0.25x | 1x | trades/yr/instr | break-even cost x |",
         "|---|---|---|---|---|---:|---:|---:|---:|---:|"]
n = 0
for f in files:
    tag = os.path.basename(f)[:-5]
    for r in sorted(json.load(open(f)), key=lambda r: json.dumps(r["params"], sort_keys=True)):
        p = {k: v for k, v in r["params"].items() if k != "_window"}
        ps = ", ".join(f"{k}={v}" for k, v in p.items())
        be = r["breakeven_cost_mult"]
        be = "inf" if be in ("inf", float("inf")) else (f"{be:.1f}" if be < 100 else ">100")
        tr = r.get("trades_per_year_per_symbol")
        lines.append(f"| {tag.split('_')[0]} | {r['universe']} | {r['freq']} | {r['strategy']} | {ps} | {r['sharpe_0x']:.2f} | {r['sharpe_0.25x']:.2f} | {r['sharpe_1x']:.2f} | {'' if tr is None else tr} | {be} |")
        n += 1
print("\n".join(lines))
print(f"\n{n} rows")
