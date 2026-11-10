"""How many cells of each table exceed |t|>2 and |t|>3, against the count expected by chance alone (independent standard normal t)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

import common as C

T = C.TABLES
P = C.PLABELS
spec = [
    # (table, label, id columns, full-sample t columns, sub-period t columns, row filter)
    ("t01_ret_hour_ny", "1 mean 1h return by NY hour", ["hour"], ["t"], [f"t_{p}" for p in P], None),
    ("t01_ret_hour_ldn", "1 mean 1h return by London hour", ["hour"], ["t"], [f"t_{p}" for p in P], None),
    ("t01_vol_hour_ny", "1 relative range by NY hour (vs 1.0)", ["hour"], ["t_range"], [], None),
    ("t01_session", "1 session returns", ["session"], ["t"], [f"t_{p}" for p in P], None),
    ("t01_weekday", "1 weekday returns", ["wd"], ["t"], [f"t_{p}" for p in P], None),
    ("t01_day_of_month", "1 day-of-month returns", ["day"], ["t"], [f"t_{p}" for p in P], None),
    ("t01_month_of_year", "1 month-of-year returns (7 obs per cell, t has ~6 df)", ["month"], ["t"], [], None),
    ("t02_acf", "2 autocorrelations", ["horizon", "lag"], ["t"], [f"t_{p}" for p in P], None),
    ("t02_variance_ratios", "2 variance ratios (z*)", ["base", "q"], ["z"], [f"z_{p}" for p in P], None),
    ("t02_sign_persistence_15m", "2 lag-1 ACF 15m by session x regime", ["session", "regime"], ["t"], [f"t_{p}" for p in P], ("regime", "!=", "all")),
    ("t02_acf_by_session", "2 lag-1 ACF by session at 1m/5m/1h", ["tf", "session"], ["t"], [f"t_{p}" for p in P], None),
    ("t02_session_to_session", "2 session-to-session predictability", ["predictor", "target"], ["t"], [f"t_{p}" for p in P], None),
    ("t02_daily_acf", "2 daily ACF lags 1-20", ["lag_days"], ["t"], [f"t_{p}" for p in P], None),
    ("t04_level_events_compact", "4 level first-touch forward returns vs baseline", ["family", "class", "horizon"], ["t_diff"], [f"t_{p}" for p in P], None),
    ("t04_sweep_rate", "4 sweep rate vs baseline", ["family"], ["t"], [f"t_{p}" for p in P], None),
    ("t04_touch_frequency", "4 touch probability vs distance-matched placebo", ["family"], ["t"], [f"t_{p}" for p in P], None),
    ("t05_fvg_fill", "5 FVG entry/fill vs displacement-matched baseline", ["tf"], ["t vs B2", "fill t vs B2"], [f"t_enter_vs_B2_{p}" for p in P] + [f"t_fill_vs_B2_{p}" for p in P], None),
    ("t05_fvg_forward", "5 FVG forward returns vs displacement-matched baseline", ["stage", "tf", "horizon_bars"], ["t_vs_B2"], [f"t_{p}" for p in P], None),
    ("t06_large_moves", "6 large hourly moves vs ordinary moves (main variant)", ["k_sd", "move", "horizon"], ["t_diff"], [f"t_{p}" for p in P], ("variant", "==", "hour-matched sd (main)")),
    ("t06_release_reaction", "6 release reactions vs ordinary 5m windows", ["release", "days", "horizon"], ["t_diff"], [f"t_{p}" for p in P], None),
    ("t06_london_fixes", "6 London fix windows (mean return t)", ["fix", "window"], ["t_all"], [f"t_{p}" for p in P], None),
    ("t07_crosscorr", "7 cross-correlations at non-zero lags", ["pair", "tf", "lag"], ["t"], [f"t_{p}" for p in P], ("lag", "!=", 0)),
    ("t08_day_type_predictors", "8 day-type predictor bins (z for trend)", ["predictor", "bin"], ["z_trend", "z_range"], [f"z_{p}" for p in P], None),
]
rows = []
for name, label, idc, fcols, scols, flt in spec:
    df = pd.read_csv(T / f"{name}.csv")
    if flt:
        col, op, val = flt
        df = df[df[col] != val] if op == "!=" else df[df[col] == val]
    for grp, cols in (("full sample", fcols), ("sub-periods", scols)):
        if not cols:
            continue
        vals = []
        for c in cols:
            if c not in df:
                continue
            for i, v in df[c].items():
                if np.isfinite(v):
                    vals.append((abs(v), "/".join(str(df.loc[i, k]) for k in idc) + f" [{c}]"))
        if not vals:
            continue
        a = np.array([v for v, _ in vals])
        mx = int(np.argmax(a))
        rows.append({"table": label, "cells": grp, "n_cells": len(a), "|t|>2": int((a > 2).sum()), "expected_by_chance_(2)": len(a) * 2 * (1 - stats.norm.cdf(2)),
                     "|t|>3": int((a > 3).sum()), "expected_by_chance_(3)": len(a) * 2 * (1 - stats.norm.cdf(3)), "max|t|": a[mx], "where_max": vals[mx][1]})
CT = pd.DataFrame(rows)
C.save_table(CT, "t10_cells_vs_chance",
             title="Multiple testing at a glance: how many cells beat |t|>2 and |t|>3 versus the count expected if every cell were pure noise",
             note="'Expected by chance' assumes independent standard-normal t; cells within a table are correlated (overlapping horizons, shared samples), so the "
             "true spread of the counts is wider than independent cells imply and a few extra exceedances are unremarkable. Cells whose t is huge by construction "
             "(volatility profiles, lag-0 correlations) are excluded or listed separately.")
print(CT.round(2).to_string())
