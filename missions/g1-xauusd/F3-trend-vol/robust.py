"""Round-3 robustness profile of an ALREADY SCANNED configuration (lab.trial on a scanned config is not a new trial)."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rizalgo import lab
from rizalgo.engine.metrics import summary
from rizalgo.core.types import FREQ_SECONDS
from rizalgo.strategies.base import Context
from rizalgo.features.sessions import local_clock
import strategies as S
from runlib import PROV, MISSION

PERIODS = {"2015-17": ("2015-01-01", "2017-12-31"), "2018-19": ("2018-01-01", "2019-12-31"), "2020-21": ("2020-01-01", "2021-12-31")}


def _mask(day, a, b):
    d = day.astype("datetime64[D]") if day.dtype.kind != "M" else day
    dd = np.array(day, dtype="int64").astype("datetime64[D]")
    return (dd >= np.datetime64(a)) & (dd <= np.datetime64(b))


def profile(name, over, freq, label=""):
    strat = S.STRATEGIES[name]
    ev, st = lab.trial(MISSION, strat, over, ["XAUUSD"], freq, provider=PROV)
    day = ev.daily.day
    ret = ev.ret
    stat = ev.static_return()
    tim = ret - stat
    out = {"label": label, "strategy": name, "freq": freq, "overrides": over,
           "sharpe_net": round(st["sharpe"], 3), "sharpe_timing": round(summary(tim, day)["sharpe"], 3),
           "ann_return_net": round(st["ann_return"], 4), "max_dd": round(st["max_drawdown"], 4), "trades": st["trades"],
           "win_rate": round(st.get("win_rate", 0), 3), "profit_factor": round(st.get("profit_factor", 0), 3)}
    for k, (a, b) in PERIODS.items():
        m = _mask(day, a, b)
        out[f"timing_{k}"] = round(summary(tim[m], day[m])["sharpe"], 3)
        out[f"net_{k}"] = round(summary(ret[m], day[m])["sharpe"], 3)
    yrs = {}
    dd = np.array(day, dtype="int64").astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    for y in range(2015, 2022):
        m = dd == y
        if m.sum() > 20:
            yrs[y] = round(summary(tim[m], day[m])["sharpe"], 2)
    out["timing_by_year"] = yrs
    # dependence on a few days (timing return)
    o = np.sort(tim)[::-1]
    tot = tim.sum()
    out["share_top10_days"] = round(float(o[:10].sum() / tot), 2) if tot > 0 else None
    keep = tim.copy(); keep[np.argsort(tim)[::-1][:10]] = 0.0
    out["timing_ex_top10_days"] = round(summary(keep, day)["sharpe"], 3)
    # exposure and holding, from the desired-position path
    md = PROV.dev("XAUUSD", freq)
    sg = strat.signals(md.bars, strat.params(over), Context(md.inst, md.q2a))
    t = sg.target
    pos = np.zeros(len(t)); cur = 0.0
    for i in range(len(t)):
        if not np.isnan(t[i]): cur = t[i]
        pos[i] = cur
    nz = pos != 0
    out["avg_exposure_notional_frac"] = round(float(np.mean(np.sign(pos) * np.abs(pos) * md.bars.mid_c / 1e5)), 3)
    out["share_time_long"] = round(float((pos > 0).mean()), 3); out["share_time_short"] = round(float((pos < 0).mean()), 3)
    ch = np.where(~np.isnan(t))[0]
    entries = [i for i in ch if t[i] != 0 and (i == 0 or pos[i - 1] == 0 or np.sign(pos[i - 1]) != np.sign(t[i]))]
    holds = []; start = None
    for i in range(len(pos)):
        if nz[i] and start is None: start = i
        if (not nz[i]) and start is not None: holds.append(i - start); start = None
    bar_h = FREQ_SECONDS[freq] / 3600
    out["avg_hold_hours"] = round(float(np.mean(holds)) * bar_h, 1) if holds else None
    h, _, _ = local_clock(md.bars.ts, "America/New_York")
    ent_h = h[np.minimum(np.array(entries, dtype=int) + 1, len(h) - 1)]
    cnt = np.bincount(np.floor(ent_h).astype(int), minlength=24) if len(entries) else np.zeros(24, int)
    out["entry_hour_ny_hist"] = {int(k): int(v) for k, v in enumerate(cnt) if v}
    out["n_position_changes"] = int(np.isfinite(t).sum())
    return out


def pretty(o):
    print(f"{o['label'] or o['strategy']}  {json.dumps(o['overrides'])[:110]}")
    print(f"  net {o['sharpe_net']:5.2f} timing {o['sharpe_timing']:5.2f} | timing by period 15-17 {o['timing_2015-17']:5.2f} 18-19 {o['timing_2018-19']:5.2f} 20-21 {o['timing_2020-21']:5.2f} | by year {o['timing_by_year']}")
    print(f"  trades {o['trades']} changes {o['n_position_changes']} hold {o['avg_hold_hours']}h dd {o['max_dd']} PF {o['profit_factor']} win {o['win_rate']} | top10 days share {o['share_top10_days']} timing ex top10 {o['timing_ex_top10_days']} | avg expo {o['avg_exposure_notional_frac']} long {o['share_time_long']} short {o['share_time_short']}")
    print(f"  entry hours NY {o['entry_hour_ny_hist']}")
