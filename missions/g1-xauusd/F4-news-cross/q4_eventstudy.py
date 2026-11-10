"""Questions 4 and 6 (descriptive, before any strategy is run): do dollar confirmation, equity
risk state, the gold/US500 correlation regime or EURUSD volatility separate good break
continuations from bad ones?

Events = the trades of the six reference rules (shadow.py: the rule's own simulated trades, with
stops and exits). Outcome = mid-to-mid gross return of the trade in bps of price (the trade's
own management, held to 16:30 New York); net = gross minus the $0.38 an ounce cost in bps.
Features are evaluated at the DECISION bar (close of the bar before the entry), using only aux
arrays that are causal (check_causality.py).

Measures declared before looking (all thresholds fixed):
    z_eur(W)  log change of EURUSD over the last W hours / (trailing 20-day sd of 1-bar changes *
              sqrt(bars)), W in 1, 2, 4 hours; dollar-confirmed = z_eur * dir >= +0.5, opposed =
              <= -0.5, flat = |z_eur| < 0.5   (gold and EURUSD correlate +0.35, so "confirmed"
              means a dollar move)
    z_us(W)   same for US500: agree / flat / against the break direction; risk-off z_us <= -0.5,
              risk-on z_us >= +0.5
    rho       20-trading-day rolling correlation of 1-bar gold and US500 returns: negative / >= 0
    evol      EURUSD 20-day realised volatility, rank among the previous 250 days (known at the
              day's start): low third / middle / high third
Every group is compared with 10,000 RANDOM subsets of the same rule's trades of the same size:
the percentile of the observed mean outcome in that distribution is reported.
"""

import json
import sys
import types

import numpy as np

sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F
import shadow as SH
from f4_strats import refs
from f4feat import bars_per_day, clock, log_ret, nan_roll_corr_beta, nan_roll_std, prior_day_rank, xz
from rizalgo.strategies.base import Context

prov = F.provider()
RNG = np.random.default_rng(2026)
NDRAW = 10_000
THR = 0.5

out = {}
rows_md = []
for label, (strat, params, freq) in refs().items():
    md = prov.dev("XAUUSD", freq)
    b = md.bars
    tr = SH.shadow_trades(strat, params, md)
    e = tr["e"].astype(int)
    keep = e >= 1
    e = e[keep]
    side = tr["side"][keep]
    spread = md.costs.spread_abs
    gbps = 1e4 * side * (tr["exit_px"][keep] - tr["entry_px"][keep] + spread) / tr["entry_px"][keep]
    cost_bps = 1e4 * 0.38 / tr["entry_px"][keep]
    nbps = gbps - cost_bps
    ok = np.isfinite(gbps)
    dec = e - 1  # decision bar
    aux = md.aux
    ck = clock(b)
    feats = {}
    for W in (1.0, 2.0, 4.0):
        ze = xz(aux["eur_c"], b.ts, freq, W)[dec]
        zu = xz(aux["us_c"], b.ts, freq, W)[dec]
        feats[f"eur{W:g}h"] = ze * side
        feats[f"us{W:g}h"] = zu * side
        feats[f"_us_raw{W:g}h"] = zu
    g1 = log_ret(b.mid_c, 1)
    u1 = log_ret(aux["us_c"], 1)
    rho, _ = nan_roll_corr_beta(u1, g1, 20 * bars_per_day(freq))
    rho_d = rho[dec]
    sdE = nan_roll_std(log_ret(aux["eur_c"], 1), 20 * bars_per_day(freq))
    ervk = prior_day_rank(sdE, ck)[dec]
    groups = {}
    for W in (1.0, 2.0, 4.0):
        z = feats[f"eur{W:g}h"]
        groups[f"eur{W:g}h:confirmed"] = z >= THR
        groups[f"eur{W:g}h:flat"] = np.abs(z) < THR
        groups[f"eur{W:g}h:opposed"] = z <= -THR
        z = feats[f"us{W:g}h"]
        groups[f"us{W:g}h:agree"] = z >= THR
        groups[f"us{W:g}h:flat"] = np.abs(z) < THR
        groups[f"us{W:g}h:against"] = z <= -THR
        zr = feats[f"_us_raw{W:g}h"]
        groups[f"us{W:g}h:riskoff"] = zr <= -THR
        groups[f"us{W:g}h:riskon"] = zr >= THR
    groups["rho20d:negative"] = rho_d < 0
    groups["rho20d:nonneg"] = rho_d >= 0
    groups["eurvol:low"] = ervk <= 1 / 3
    groups["eurvol:mid"] = (ervk > 1 / 3) & (ervk < 2 / 3)
    groups["eurvol:high"] = ervk >= 2 / 3
    valid_all = ok & np.isfinite(gbps)
    res = {"n_trades": int(valid_all.sum()), "mean_gross_bps_all": float(gbps[valid_all].mean()),
           "mean_net_bps_all": float(nbps[valid_all].mean()), "groups": {}}  # fmt: skip
    for gname, m in groups.items():
        mm = m & valid_all
        n = int(mm.sum())
        if n < 8:
            res["groups"][gname] = {"n": n}
            continue
        # random subsets of the same rule's trades (all valid trades)
        pool = np.flatnonzero(valid_all)
        mean_g = float(gbps[mm].mean())
        draws = np.array([gbps[RNG.choice(pool, n, replace=False)].mean() for _ in range(NDRAW)])
        pct = float((draws < mean_g).mean())
        zsc = float((mean_g - draws.mean()) / draws.std())
        res["groups"][gname] = {"n": n, "mean_gross_bps": round(mean_g, 2),
                                "mean_net_bps": round(float(nbps[mm].mean()), 2),
                                "win_rate": round(float((nbps[mm] > 0).mean()), 3),
                                "pct_vs_random": round(pct, 3), "z_vs_random": round(zsc, 2)}  # fmt: skip
    out[label] = res
    print(f"== {label} ({freq}) trades {res['n_trades']} mean gross {res['mean_gross_bps_all']:.2f} bps, net {res['mean_net_bps_all']:.2f}")
    for gname, g in res["groups"].items():
        if g["n"] >= 8:
            flag = " <==" if abs(g["z_vs_random"]) >= 2.0 else ""
            print(f"   {gname:20s} n={g['n']:4d} gross {g['mean_gross_bps']:7.2f} net {g['mean_net_bps']:7.2f} "
                  f"pct {g['pct_vs_random']:.3f} z {g['z_vs_random']:5.2f}{flag}", flush=True)  # fmt: skip

json.dump(out, open(F.RESULTS / "q4_eventstudy.json", "w"), indent=1)

# summary: how many group tests exceed |z|>=2 / 3 against the random-split null, vs expected
zs = [g["z_vs_random"] for r in out.values() for g in r["groups"].values() if g.get("n", 0) >= 8]
zs = np.array(zs)
print("group tests:", len(zs), " |z|>=2:", int((np.abs(zs) >= 2).sum()), "(expected about", round(0.0455 * len(zs), 1), ")",
      " |z|>=3:", int((np.abs(zs) >= 3).sum()), "(expected about", round(0.0027 * len(zs), 1), ")")
