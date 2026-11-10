"""Question 1: where does the continuation effect live with respect to scheduled releases?

Decomposes the five reference rules (four basket members + plain London-morning previous-day
first break) by day type (tier-1 release day, tier-2 release day, no tier-1/2 release) and by
whether the position is open across a release, and checks whether the best 1% of days are
release days. The runs are lab.trial calls of configurations already counted by lab.scan in
q1_refs.py (identical configurations are not new trials); the per-trade accounting uses the
strategy's own simulation (shadow.py) and is reconciled with the engine's daily returns.
"""

import json
import sys

import numpy as np

sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import shadow as SH
from rizalgo import lab
from rizalgo.core.types import ExecConfig
from rizalgo.features.sessions import local_clock, trading_day

prov = F.provider()
refs = F.reference_rules()
CAP = 100_000.0
NSD = 86_400 * 10**9
ROLL = 22 * 3600 * 10**9


def engine_day_types(days):
    """Per engine day id: 1 tier-1 release in the day's window, 2 tier 2 only, 0 none."""
    start = days * NSD + ROLL
    end = start + NSD
    out = np.zeros(len(days), np.int8)
    for code, grp in ((2, "t2"), (1, "t1")):  # tier 1 overrides
        ev = F.event_ns(grp)
        i = np.searchsorted(ev, start, side="left")
        ok = i < len(ev)
        hit = np.zeros(len(days), bool)
        hit[ok] = ev[i[ok]] < end[ok]
        out[hit] = code
    return out


def summarize_group(mask, gross, net, gbps, total_gross, total_net):
    n = int(mask.sum())
    if n == 0:
        return {"n": 0}
    g, nt, b = gross[mask], net[mask], gbps[mask]
    se = b.std(ddof=1) / np.sqrt(n) if n > 1 else float("nan")
    return {"n": n, "gross_sum_pct": round(float(g.sum() * 100), 3),
            "gross_share": round(float(g.sum() / total_gross), 3) if total_gross else None,
            "net_sum_pct": round(float(nt.sum() * 100), 3),
            "net_share": round(float(nt.sum() / total_net), 3) if total_net else None,
            "gross_bps_per_trade": round(float(b.mean()), 2), "se_bps": round(float(se), 2),
            "t_gross": round(float(b.mean() / se), 2) if se and se > 0 else None,
            "win_rate": round(float((nt > 0).mean()), 3)}  # fmt: skip


out = {}
for label, (strat, params, freq) in refs.items():
    md = prov.dev("XAUUSD", freq)
    b = md.bars
    bns = F.bar_ns(freq)
    ev1, st1 = lab.trial(F.MISSION, strat, params, ["XAUUSD"], freq, provider=prov,
                         exec_cfg=ExecConfig(cost_mult=1.0))  # fmt: skip
    ev0, st0 = lab.trial(F.MISSION, strat, params, ["XAUUSD"], freq, provider=prov,
                         exec_cfg=ExecConfig(cost_mult=0.0))  # fmt: skip
    tr = SH.shadow_trades(strat, params, md)
    gross_raw, net = SH.trade_pnl(tr, md, CAP, 1.0)
    e = tr["e"].astype(int)
    q = tr["qty"]
    # mid-to-mid gross: add the modelled spread back (constant $0.25 per ounce round trip)
    spread = md.costs.spread_abs
    gross0 = gross_raw + q * spread / CAP
    gbps = 1e4 * (tr["side"] * (tr["exit_px"] - tr["entry_px"] + spread) / tr["entry_px"])
    recon = {"sum_net_trades_pct": round(float(np.nansum(net) * 100), 3),
             "sum_engine_daily_pct": round(float(ev1.ret.sum() * 100), 3),
             "sum_gross_trades_pct": round(float(np.nansum(gross0) * 100), 3),
             "sum_engine_gross_pct": round(float(ev0.ret.sum() * 100), 3),
             "n_trades_shadow": int(len(e)), "n_trades_engine": int(ev1.n_trades)}  # fmt: skip
    ok = np.isfinite(gross0)
    te = b.ts[e]
    tl = b.ts[tr["t_last"].astype(int)] + bns  # end of the last held bar
    td = trading_day(te)
    dtype = F.day_type_of_td(td)
    t1, t12 = F.event_ns("t1"), F.event_ns("t12")

    def crossed(ev):
        i = np.searchsorted(ev, te, side="right")  # first release strictly after the entry open
        ok_ = i < len(ev)
        r = np.zeros(len(te), bool)
        r[ok_] = ev[i[ok_]] < tl[ok_]
        return r

    def released_before(ev):  # a release earlier the same trading day (entry after it)
        tdev = trading_day(ev)
        r = np.zeros(len(te), bool)
        for k in range(len(te)):
            m = (tdev == td[k]) & (ev <= te[k])
            r[k] = m.any()
        return r

    cross1, cross12 = crossed(t1), crossed(t12)
    after1, after12 = released_before(t1), released_before(t12)
    tot_g, tot_n = float(np.nansum(gross0)), float(np.nansum(net))
    groups = {}
    for name, m in {
        "all": np.ones(len(e), bool),
        "tier1_day": dtype == 1,
        "tier2_day": dtype == 2,
        "no_t1t2_day": dtype == 0,
        "open_across_t1": cross1,
        "open_across_t12": cross12,
        "open_across_t2_only": cross12 & ~cross1,
        "entered_after_t1_same_day": after1 & ~cross1,
        "entered_after_t12_same_day": after12 & ~cross12,
        "t1_day_not_crossed_not_after": (dtype == 1) & ~cross1 & ~after1,
        "t12_day_not_crossed_not_after": (dtype > 0) & ~cross12 & ~after12,
    }.items():
        groups[name] = summarize_group(m & ok, gross0, net, gbps, tot_g, tot_n)

    # release timing known AT ENTRY (no survivorship): is a tier-1 / tier-2 release scheduled
    # later on the entry's trading day before 16:30 New York? (a stop-based rule's "open across the
    # release" is conditioned on surviving until it, which flatters it)
    hr_ny = local_clock(te, F.NY)[0]
    ahead = {}
    for nm, ev in (("t1", t1), ("t2", F.event_ns("t2"))):
        tdev = trading_day(ev)
        h_ev = local_clock(ev, F.NY)[0]
        a = np.zeros(len(te), bool)
        for k in range(len(te)):
            m = (tdev == td[k]) & (ev > te[k]) & (h_ev < 16.5) & (h_ev > 0)
            a[k] = m.any()
        ahead[nm] = a
    cls = np.where(ahead["t1"], "ahead_t1", np.where(ahead["t2"], "ahead_t2_only",
                   np.where(dtype > 0, "release_day_already_out", "no_release_day")))  # fmt: skip
    for nm in ("ahead_t1", "ahead_t2_only", "release_day_already_out", "no_release_day"):
        groups["AT_ENTRY_" + nm] = summarize_group((cls == nm) & ok, gross0, net, gbps, tot_g, tot_n)

    # profit earned inside the release window (E-, E+15m] by trades that are open across it,
    # against the same clock window on days without any tier-1/2 release (control)
    midc = b.mid_c
    win = 15 * F.NS_M
    close_ts = b.ts + bns
    def px_at(t):  # mid close of the bar that closes exactly at t (NaN if no such bar)
        i = np.searchsorted(close_ts, t)
        okk = (i < len(close_ts)) & (close_ts[np.minimum(i, len(close_ts) - 1)] == t)
        r = np.full(len(t), np.nan)
        r[okk] = midc[i[okk]]
        return r
    win_res = {}
    if bns <= 15 * F.NS_M:
        t12ev = F.event_ns("t12")
        day_has = set(trading_day(t12ev).tolist())
        for slot_name, hh in (("08:30", 8.5), ("14:00", 14.0)):
            rel, ctl = [], []
            for k in range(len(te)):
                tdk = td[k]
                # instant of this clock time on the trading day of the entry (NY date = tdk)
                day_start = np.datetime64(int(tdk), "D").astype("datetime64[ns]").astype(np.int64)
                # NY local midnight of that date in UTC via local_clock inversion (search the 24h window)
                cand = day_start + np.arange(0, 48 * 4) * 15 * F.NS_M
                hh_c, _, ld_c = local_clock(cand, F.NY)
                sel = np.flatnonzero((ld_c == tdk) & (np.abs(hh_c - hh) < 1e-9))
                if len(sel) == 0:
                    continue
                E = int(cand[sel[0]])
                if not (te[k] < E and E + win <= tl[k]):  # must be open across the whole window
                    continue
                p0, p1 = px_at(np.array([E]))[0], px_at(np.array([E + win]))[0]
                if not (np.isfinite(p0) and np.isfinite(p1)):
                    continue
                r_ = 1e4 * tr["side"][k] * (p1 - p0) / p0
                is_rel = (tdk in day_has) and (E in set(t12ev.tolist()))
                is_ctl = tdk not in day_has
                if is_rel:
                    rel.append(r_)
                elif is_ctl:
                    ctl.append(r_)
            rel, ctl = np.array(rel), np.array(ctl)
            def mt(x):
                return {"n": int(len(x)), "mean_bps": round(float(x.mean()), 2) if len(x) else None,
                        "mean_abs_bps": round(float(np.abs(x).mean()), 2) if len(x) else None,
                        "t": round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 2) if len(x) > 2 else None}  # fmt: skip
            win_res[slot_name] = {"release_window": mt(rel), "same_clock_window_no_release_day": mt(ctl)}
    # best 1% of days (by net daily return) and release days; day-level Sharpe splits
    d = ev1.daily.day
    r1 = ev1.ret
    r0 = ev0.ret
    dt_eng = engine_day_types(d)
    n_days = len(d)
    k1 = max(1, int(round(0.01 * n_days)))
    order = np.argsort(-r1)
    top = order[:k1]
    top_types = np.bincount(dt_eng[top], minlength=3)
    bottom = order[::-1][:k1]
    bottom_types = np.bincount(dt_eng[bottom], minlength=3)
    sd_by_type = [round(float(r1[dt_eng == c].std() * 1e4), 2) for c in (0, 1, 2)]
    base_rate = np.bincount(dt_eng, minlength=3) / n_days
    # hypergeometric-style p of seeing >= this many release days among the top k1 by chance
    rng = np.random.default_rng(3)
    sims = np.array([(dt_eng[rng.choice(n_days, k1, replace=False)] > 0).sum() for _ in range(5000)])
    p_rel = float((sims >= top_types[1:].sum()).mean())
    keep = np.ones(n_days, bool)
    keep[top] = False
    tim = F.timing_series(ev1)
    day_split = {}
    for nm, code in (("tier1", 1), ("tier2", 2), ("none", 0)):
        m = dt_eng == code
        day_split[nm] = {"days": int(m.sum()), "days_with_trades": int((ev1.daily.n_trades[m] > 0).sum()),
                         "net_sum_pct": round(float(r1[m].sum() * 100), 3),
                         "gross_sum_pct": round(float(r0[m].sum() * 100), 3),
                         "net_mean_bps_per_day": round(float(r1[m].mean() * 1e4), 2),
                         "gross_mean_bps_per_day": round(float(r0[m].mean() * 1e4), 2)}  # fmt: skip
    fat = {"k_top_days": int(k1), "top_days_by_type_t0_t1_t2": top_types.tolist(),
           "worst_days_by_type_t0_t1_t2": bottom_types.tolist(), "daily_sd_bps_t0_t1_t2": sd_by_type,
           "base_rate_t0_t1_t2": [round(float(x), 3) for x in base_rate],
           "p_release_days_in_top_by_chance": round(p_rel, 3),
           "top_share_of_total_net": round(float(r1[top].sum() / r1.sum()), 2) if r1.sum() > 0 else None,
           "sharpe_net": round(F.sharpe(r1, d), 3), "sharpe_net_ex_top1pct": round(F.sharpe(r1[keep], d[keep]), 3),
           "sharpe_timing": round(F.sharpe(tim, d), 3), "sharpe_timing_ex_top1pct": round(F.sharpe(tim[keep], d[keep]), 3),
           "sharpe_gross": round(F.sharpe(r0, d), 3)}  # fmt: skip
    # gross Sharpe of the day-type pieces (other days zeroed)
    pieces = {}
    for nm, code in (("tier1", 1), ("tier2", 2), ("none", 0)):
        m = dt_eng == code
        pieces[nm] = {"gross_sharpe_if_only_these_days": round(F.sharpe(np.where(m, r0, 0.0), d), 3),
                      "net_sharpe_if_only_these_days": round(F.sharpe(np.where(m, r1, 0.0), d), 3)}  # fmt: skip
    # entry within 15 min after a release
    near_after = F.blocked_bars(te, 0, F.event_ns("t12"), 0, 15 * F.NS_M)
    out[label] = {"freq": freq, "sharpe_net": st1["sharpe"], "sharpe_gross": st0["sharpe"],
                  "trades": int(ev1.n_trades), "recon": recon, "groups": groups,
                  "day_split": day_split, "pieces": pieces, "fat_tail": fat,
                  "release_window_profit": win_res,
                  "entries_within_15min_after_t12_release": int((near_after & ok).sum())}  # fmt: skip
    print(f"== {label} ({freq}) trades {ev1.n_trades} net {st1['sharpe']:.2f} gross {st0['sharpe']:.2f}")
    print("  recon", recon)
    for g_, v in groups.items():
        print(f"  {g_:32s}", v)
    print("  window", json.dumps(win_res))
    print("  day_split", json.dumps(day_split))
    print("  pieces", json.dumps(pieces))
    print("  fat", json.dumps(fat), flush=True)

json.dump(out, open(F.RESULTS / "q1_decomposition.json", "w"), indent=1)
