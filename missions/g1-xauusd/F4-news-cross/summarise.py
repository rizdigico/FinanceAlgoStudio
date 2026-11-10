"""Builds results/ALL_RESULTS.md, results/TOP10.md and results/q2_compliance.md from all_results.jsonl."""
import sys, json
import numpy as np
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

rows = F.load_results()
seen = {}
for r in rows:  # drop exact duplicates (same strategy, bar size, full parameters): keep the last
    seen[(r["strategy"], r["freq"], json.dumps(r["full_params"], sort_keys=True))] = r
rows = list(seen.values())
for r in rows:
    # superseded by f4_release4: v1 day-before / day-after (day_window flaw), all f4_release2 and f4_release3 rows
    # (their day windows dropped about 7% of event days on summer days)
    r["superseded"] = (r["strategy"] == "f4_release" and r["overrides"].get("mode") in ("daybefore", "dayafter")) or r["strategy"] in ("f4_release2", "f4_release3")
MG = ("atr_len", "stop_atr", "target_r", "max_hold_bars", "flat_hour", "flat_tz", "max_trades_per_day", "risk_frac",
      "cooldown_bars", "breakeven_at_r", "entry_ttl", "max_leverage", "setup")


def label(r):
    o = {k: v for k, v in r["overrides"].items() if k not in MG}
    if r["strategy"] == "event" and "base" not in o:  # reference rule
        return f"reference {r['overrides'].get('setup')}"
    if r["strategy"] == "f3_break":
        return "reference f3_break " + json.dumps({k: v for k, v in o.items() if k in ("comp", "e1", "exit_h", "cthr")})
    return json.dumps(o)


good = [r for r in rows if not r["superseded"]]
print("distinct configurations scanned:", len(rows), "superseded v1 rows:", len(rows) - len(good))
top = sorted(good, key=lambda r: -r["sharpe_timing_1x"])
hdr = "| # | hyp | strategy | bars | configuration | gross | 0.5x | 1x | timing 1x | 3x | trades | break-even |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n"
def line(i, r):
    return (f"| {i} | {r['hyp']} r{r['round']} | {r['strategy']} | {r['freq']} | `{label(r)}` | {r['sharpe_0x']} | {r['sharpe_0.5x']} | {r['sharpe_1x']} | "
            f"{r['sharpe_timing_1x']} | {r.get('sharpe_3x', '')} | {r['trades']} | {r['breakeven_cost_mult']} |\n")
with open(F.RESULTS / "TOP10.md", "w") as f:
    f.write("Top rows by `sharpe_timing_1x` (discovery, in-sample, 1x costs; superseded v1 rows excluded)\n\n" + hdr)
    for i, r in enumerate(top[:25], 1):
        f.write(line(i, r))
with open(F.RESULTS / "ALL_RESULTS.md", "w") as f:
    f.write(f"All {len(rows)} distinct scanned configurations ({len(rows) - len(good)} superseded v1 rows flagged).\n\n" + hdr)
    for i, r in enumerate(sorted(rows, key=lambda r: (r['hyp'], r['strategy'], -r['sharpe_timing_1x'])), 1):
        f.write(line(i, r).replace(f"| {r['strategy']} |", f"| {r['strategy']} (SUPERSEDED) |") if r["superseded"] else line(i, r))
for r in top[:12]:
    print(f"{r['sharpe_timing_1x']:5.2f} g={r['sharpe_0x']:5.2f} tr={r['trades']:4d} be={r['breakeven_cost_mult']} {r['hyp']} {r['strategy']} {r['freq']} {label(r)[:110]}")
sh = np.array([r["sharpe_timing_1x"] for r in good])
print("N", len(good), "mean timing", round(sh.mean(), 2), "sd", round(sh.std(), 2), "share >=0.5", round((sh >= 0.5).mean(), 3), "share >= 1.0", round((sh >= 1.0).mean(), 3))
gs = np.array([r["sharpe_0x"] for r in good])
print("gross mean", round(gs.mean(), 2), "sd", round(gs.std(), 2))

# ---------------- Q2 compliance table with base 3x costs
refs = S.refs()
ov = S.STRATEGIES["f4_overlay"]
lines = ["| rule | bars | variant | trades | gross | 1x net | timing 1x | 3x net | break-even |", "|---|---|---|---|---|---|---|---|---|"]
for base, (st, pr, fq) in refs.items():
    e1, s1 = F.trial_ev(st, pr, fq, 1.0)
    e0, s0 = F.trial_ev(st, pr, fq, 0.0)
    e3, s3 = F.trial_ev(st, pr, fq, 3.0)
    tim = F.sharpe(F.timing_series(e1), e1.daily.day)
    lines.append(f"| {base} | {fq} | unmodified | {e1.n_trades} | {s0['sharpe']:.2f} | {s1['sharpe']:.2f} | {tim:.2f} | {s3['sharpe']:.2f} | |")
    for r in good:
        if r["strategy"] == "f4_overlay" and r["hyp"] == "Q2" and r["overrides"].get("base") == base:
            o = r["overrides"]
            lines.append(f"| | | N={o['blk_before']:g} min, {o['blk_tier']}, {'re-entry' if o['reentry'] else 'no re-entry'} | {r['trades']} | {r['sharpe_0x']} | {r['sharpe_1x']} | {r['sharpe_timing_1x']} | {r['sharpe_3x']} | {r['breakeven_cost_mult']} |")
open(F.RESULTS / "q2_compliance.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines[:12]))
