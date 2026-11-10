"""Round 3 for the release-day premium rows (post-hoc, in-sample): sub-periods and years, without the best
days, CPI vs FOMC, 3x costs, break-even, and the random-day baseline: net Sharpe of holding the same clock
window on 123 random weekdays (from the 'alldays' placebo run), 20,000 draws."""
import sys, json
import numpy as np
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import f4_strats as S

rel = S.STRATEGIES["f4_release4"]
rows = []
def cfg(ev, sl=19.0, el=40.5):
    return rel.params({"mode": "evday", "ev": ev, "start_L": sl, "end_L": el, "side": 1})
ev_all, _ = F.trial_ev(rel, cfg("alldays"), "15m")
trade_days = ev_all.daily.n_trades > 0
for name, p in (("CPI+FOMC, 19:00 -> 16:30", cfg("cpi_fomc")), ("CPI only", cfg("cpi")), ("FOMC only", cfg("fomc")),
                ("CPI+FOMC, start 03:00", cfg("cpi_fomc", 27.0)), ("CPI+FOMC, start 00:00", cfg("cpi_fomc", 24.0)),
                ("CPI+FOMC, 19:00 -> 12:00", cfg("cpi_fomc", 19.0, 36.0)), ("all tier 1 (incl NFP)", cfg("t1"))):
    ev1, st1 = F.trial_ev(rel, p, "15m", 1.0)
    ev0, st0 = F.trial_ev(rel, p, "15m", 0.0)
    ev3, st3 = F.trial_ev(rel, p, "15m", 3.0)
    tim = F.timing_series(ev1)
    day = ev1.daily.day
    pm = F.period_masks(day)
    sub = {k: round(F.sharpe(tim[m], day[m]), 2) for k, m in pm.items()}
    yrs = {}
    dates = day.astype("datetime64[D]")
    for y in range(2015, 2022):
        m = (dates >= np.datetime64(f"{y}-01-01")) & (dates <= np.datetime64(f"{y}-12-31"))
        yrs[y] = {"pnl_pct": round(float(ev1.ret[m].sum() * 100), 2), "trades": int(ev1.daily.n_trades[m].sum())}
    srt = np.argsort(-tim)
    ex5 = np.delete(tim, srt[:5]); d5 = np.delete(day, srt[:5])
    k1 = max(1, int(round(0.01 * len(tim)))); ex1 = np.delete(tim, srt[:k1]); d1 = np.delete(day, srt[:k1])
    n_keep = int((ev1.daily.n_trades > 0).sum())
    dist = F.random_split_baseline(ev_all.ret, trade_days, n_keep, ev_all.daily.day, n_draw=20000, seed=3)
    obs = F.sharpe(ev1.ret, day)
    rec = {"name": name, "trades": int(ev1.n_trades), "gross": round(st0["sharpe"], 2), "net_1x": round(st1["sharpe"], 2),
           "net_3x": round(st3["sharpe"], 2), "timing_1x": round(F.sharpe(tim, day), 2), "sub": sub,
           "timing_ex_best5_days": round(F.sharpe(ex5, d5), 2), "timing_ex_best1pct": round(F.sharpe(ex1, d1), 2),
           "years_pnl_pct": yrs, "avg_trade_bps_of_capital": round(float(ev1.trade_ret.mean() * 1e4), 1),
           "win_rate": round(float((ev1.trade_ret > 0).mean()), 3),
           "random_days_null_mean": round(float(dist.mean()), 2), "random_days_null_sd": round(float(dist.std()), 2),
           "pct_vs_random_days": round(float((dist < obs).mean()), 5), "max_dd": round(float(st1["max_drawdown"]), 4)}
    rows.append(rec)
    print(json.dumps(rec), flush=True)
json.dump(rows, open(F.RESULTS / "r3_evday.json", "w"), indent=1)
