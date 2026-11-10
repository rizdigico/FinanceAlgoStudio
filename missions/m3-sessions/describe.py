"""Descriptive statistics on DISCOVERY data only (2015-2020). No engine, no trials.

Prices at a local time T on date d = OPEN of the first 1m bar stamped at or after T (within 15 min),
i.e. what a market order sent at the close of the previous bar would receive (mid, pre-cost).
Output: tables/*.csv and tables/DESCRIPTIVE.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from common import LOCAL_TZ, frame, md_table  # noqa: E402

OUT = Path(__file__).parent / "tables"
OUT.mkdir(exist_ok=True)
TOL = 15  # minutes


class Px:
    """Price lookup by local date ordinal and local minute-of-day."""

    def __init__(self, df: pd.DataFrame, tz: str | None = None):
        loc = df.index.tz_convert(tz) if tz else df.index
        dn = (loc.normalize().tz_localize(None) - pd.Timestamp("1970-01-01")).days.values.astype(np.int64)
        mn = (loc.hour * 60 + loc.minute).values.astype(np.int64)
        self.key = dn * 1440 + mn
        self.mono = np.maximum.accumulate(self.key)
        self.o = df["o"].values
        self.dates = np.unique(dn)
        self.dates = self.dates[(self.dates + 3) % 7 < 5]  # weekdays (day 0 = Thursday)

    def at(self, minute: int, dates: np.ndarray | None = None) -> pd.Series:
        d = self.dates if dates is None else dates
        tgt = d * 1440 + minute
        idx = np.searchsorted(self.mono, tgt, side="left")
        ok = idx < len(self.key)
        idc = np.where(ok, idx, 0)
        ok &= (self.key[idc] >= tgt) & (self.key[idc] - tgt <= TOL)
        return pd.Series(np.where(ok, self.o[idc], np.nan), index=d)


def stats(x: pd.Series) -> dict:
    x = x.dropna()
    if len(x) < 30:
        return {"n": len(x)}
    m, s = x.mean(), x.std()
    yrs = pd.to_datetime(x.index.values * 86400, unit="s").year
    ym = x.groupby(yrs).mean()
    return {"n": len(x), "mean_bps": m * 1e4, "sd_bps": s * 1e4, "t": m / (s / np.sqrt(len(x))),
            "hit": (x > 0).mean(), "sharpe_ann": m / s * np.sqrt(252), "yrs_pos": f"{(ym > 0).sum()}/{len(ym)}",
            **{f"y{y}": round(v * 1e4, 2) for y, v in ym.items()}}


def interval(px: Px, a: int, b: int, nexttrade: bool = False) -> pd.Series:
    """log(P(b)/P(a)) per start date; b may exceed 1440 (next calendar day) or, with nexttrade, b is
    a minute on the NEXT AVAILABLE trading date."""
    pa = px.at(a)
    if nexttrade:
        pb_all = px.at(b)
        pb = pb_all.dropna()
        nxt = pb.reindex(pa.index.map(lambda d: _next(pb.index.values, d)))
        nxt.index = pa.index
        pb = nxt
    else:
        pb = px.at(b - 0, pa.index.values) if b < 1440 else px.at(b - 1440, pa.index.values + 1)
        pb.index = pa.index
    return np.log(pb / pa)


def _next(arr: np.ndarray, d: int):
    i = np.searchsorted(arr, d, side="right")
    return arr[i] if i < len(arr) else -1


def hhmm(h: float) -> int:
    return int(round(h * 60))


# ------------------------------------------------------------------ session definitions (local time)
SESS = {
    "US": [  # New York
        ("US cash 09:30-16:00", 570, 960, False),
        ("overnight 16:00 -> next 09:30", 960, 570, True),
        ("Asia 18:00 -> 03:00", 1080, 1440 + 180, False),
        ("Europe 03:00-09:30", 180, 570, False),
        ("first 30m 09:30-10:00", 570, 600, False),
        ("first hour 09:30-10:30", 570, 630, False),
        ("midday 10:30-15:00", 630, 900, False),
        ("last hour 15:00-16:00", 900, 960, False),
        ("last 30m 15:30-16:00", 930, 960, False),
        ("pre-open 09:00-09:30", 540, 570, False),
    ],
    "UK100": [
        ("cash 08:00-16:30", 480, 990, False),
        ("overnight 16:30 -> next 08:00", 990, 480, True),
        ("first 30m 08:00-08:30", 480, 510, False),
        ("last 30m 16:00-16:30", 960, 990, False),
        ("US open overlap 14:30-16:30", 870, 990, False),
        ("Asia 00:00-08:00", 0, 480, False),
    ],
    "JP225": [
        ("cash 09:00-15:00", 540, 900, False),
        ("overnight 15:00 -> next 09:00", 900, 540, True),
        ("first 30m 09:00-09:30", 540, 570, False),
        ("last 30m 14:30-15:00", 870, 900, False),
        ("Europe/US 16:00 -> 24:00", 960, 1440, False),
    ],
    "FXLON": [  # gold and EURUSD, London local time
        ("Asia 00:00-08:00", 0, 480, False),
        ("Europe 08:00-13:00", 480, 780, False),
        ("US overlap 13:00-17:00", 780, 1020, False),
        ("late 17:00-24:00", 1020, 1440, False),
        ("London AM fix window 10:00-10:30", 600, 630, False),
        ("after AM fix 10:30-11:00", 630, 660, False),
        ("London PM fix window 14:30-15:00", 870, 900, False),
        ("after PM fix 15:00-15:30", 900, 930, False),
        ("pre 4pm fix 15:30-16:00", 930, 960, False),
        ("post 4pm fix 16:00-16:30", 960, 990, False),
        ("NY data window 13:30-14:30", 810, 870, False),
    ],
}
GROUP = {"US500": "US", "USTEC": "US", "UK100": "UK100", "JP225": "JP225", "XAUUSD": "FXLON", "EURUSD": "FXLON"}
CLOSE_REF = {"US": 960, "UK100": 990, "JP225": 900, "FXLON": 960}  # daily-return reference minute


def main():
    md = ["# Descriptive tables (DISCOVERY 2015-01-01 to 2020-12-31, mid prices, no costs)\n",
          "t-stats are plain (daily observations, no overlap). With ~170 hourly cells and ~60 session cells, ",
          "|t| above ~3.5 is needed to survive a Bonferroni correction; 'yrs_pos' counts calendar years with positive mean.\n"]
    for sym in ["US500", "USTEC", "UK100", "JP225", "XAUUSD", "EURUSD"]:
        df = frame(sym)
        tz = LOCAL_TZ[sym]
        px = Px(df, tz)
        print(sym, len(df), flush=True)
        md.append(f"\n## {sym} (local time {tz})\n")
        # ---- hourly (local)
        rows = []
        P = {h: px.at(h * 60) for h in range(24)}
        P[24] = px.at(0, px.dates + 1)
        P[24].index = px.dates
        for h in range(24):
            r = np.log(P[h + 1] / P[h])
            s = stats(r)
            s["hour"] = h
            s["absmean_bps"] = r.abs().mean() * 1e4
            rows.append(s)
        hdf = pd.DataFrame(rows).set_index("hour")
        hdf.to_csv(OUT / f"hourly_{sym}.csv")
        md.append("### Hourly return by local hour (open of hour to open of next hour)\n")
        md.append(md_table(hdf[["n", "mean_bps", "sd_bps", "t", "hit", "yrs_pos", "absmean_bps"]].round(2)) + "\n")
        # ---- sessions
        rows = []
        g = GROUP[sym]
        for name, a, b, nt in SESS[g]:
            r = interval(px, a, b, nt)
            s = stats(r)
            s["session"] = name
            rows.append(s)
        sdf = pd.DataFrame(rows).set_index("session")
        sdf.to_csv(OUT / f"sessions_{sym}.csv")
        md.append("### Sessions (daily observations)\n")
        cols = [c for c in ["n", "mean_bps", "sd_bps", "t", "hit", "sharpe_ann", "yrs_pos"] if c in sdf]
        md.append(md_table(sdf[cols].round(2)) + "\n")
        yc = [c for c in sdf if c.startswith("y2")]
        md.append("Per-year mean (bps):\n\n" + md_table(sdf[yc]) + "\n")
        # ---- weekday of start date, for cash session and overnight and full day close->close
        ref = CLOSE_REF[g]
        full = interval(px, ref, ref, True)  # next trading date's same time -> day return (close to close)
        wd = pd.Series((full.index.values + 3) % 7, index=full.index)  # 0 = Monday (date the return STARTS)
        cash = interval(px, SESS[g][0][1], SESS[g][0][2], False)
        on = interval(px, SESS[g][1][1], SESS[g][1][2], True)
        tab = {}
        for nm, ser in (("close-to-close (start day)", full), ("cash/main session", cash), ("overnight (start day)", on)):
            for d in range(5):
                st = stats(ser[wd.reindex(ser.index) == d])
                tab[(nm, ["Mon", "Tue", "Wed", "Thu", "Fri"][d])] = {k: st.get(k) for k in ("n", "mean_bps", "t", "yrs_pos")}
        wdf = pd.DataFrame(tab).T
        wdf.to_csv(OUT / f"weekday_{sym}.csv")
        md.append("### Weekday effects (by the weekday the interval STARTS; Fri overnight includes the weekend)\n")
        md.append(md_table(wdf.round(2)) + "\n")
        # ---- turn of month: trading-day index relative to month end, on the cash-session-to-cash-session day return
        dates = full.dropna().index
        dts = pd.to_datetime(dates.values * 86400, unit="s")
        ym = pd.Series(dts.year * 100 + dts.month, index=dates)
        pos_from_end = ym.groupby(ym).cumcount(ascending=False).reindex(dates)  # 0 = last trading day of month
        pos_from_start = ym.groupby(ym).cumcount().reindex(dates)
        rows = {}
        for lab, mask in {"day -3 (3rd last)": pos_from_end == 2, "day -2": pos_from_end == 1,
                          "day -1 (last)": pos_from_end == 0, "day +1 (first)": pos_from_start == 0,
                          "day +2": pos_from_start == 1, "day +3": pos_from_start == 2,
                          "TOM window (-1..+3 start-of-return days -1,+1,+2,+3)": (pos_from_end == 0) | (pos_from_start <= 2),
                          "all other days": (pos_from_end > 2) & (pos_from_start > 2)}.items():
            rows[lab] = {k: stats(full[dates[mask.values]]).get(k) for k in ("n", "mean_bps", "t", "yrs_pos")}
        tdf = pd.DataFrame(rows).T
        tdf.to_csv(OUT / f"turnofmonth_{sym}.csv")
        md.append("### Turn of month (day return = same-time-next-trading-day; index = start day relative to month end)\n")
        md.append(md_table(tdf.round(2)) + "\n")
        # ---- predictive regressions / conditional means
        if g in ("US", "UK100", "JP225"):
            o, c = SESS[g][0][1], SESS[g][0][2]
            P_o, P_c = px.at(o), px.at(c)
            P_prev_c = px.at(c).shift(1)  # previous trading date's close price (cash)
            first30 = np.log(px.at(o + 30) / P_o)
            gap = np.log(P_o / P_prev_c)
            last30 = np.log(P_c / px.at(c - 30))
            midday = np.log(px.at(c - 30) / px.at(o + 30))
            oc = np.log(P_c / P_o)
            d = pd.DataFrame({"first30": first30, "gap": gap, "last30": last30, "midday": midday, "oc": oc,
                              "ret_prev_ret_to_o30": np.log(px.at(o + 30) / P_prev_c)}).dropna()
            d["year"] = pd.to_datetime(d.index.values * 86400, unit="s").year
            md.append("### Conditional behaviour (cash session)\n")
            lines = []
            for xcol, ycol in [("first30", "last30"), ("ret_prev_ret_to_o30", "last30"), ("gap", "oc"), ("first30", "midday"),
                               ("midday", "last30"), ("gap", "first30")]:
                x, y = d[xcol], d[ycol]
                zx = (x - x.mean()) / x.std()
                b = (zx * y).mean() / (zx.var()) if zx.var() else np.nan
                res = y - y.mean() - b * zx
                se = np.sqrt(res.var() / (len(d) * zx.var()))
                corr = np.corrcoef(x, y)[0, 1]
                byyr = d.groupby("year").apply(lambda q: np.corrcoef(q[xcol], q[ycol])[0, 1])
                lines.append(f"- corr({xcol}, {ycol}) = {corr:.3f}, slope per 1sd of x = {b * 1e4:.2f} bps (t={b / se:.2f}); "
                             f"yearly corr: {', '.join(f'{v:.2f}' for v in byyr.values)}")
            md.append("\n".join(lines) + "\n")
            # large gap buckets
            q = d["gap"].abs()
            sd = d["gap"].std()
            big = d[d.gap.abs() > 1.0 * sd]
            for nm, mask in (("gap up > 1sd", d.gap > sd), ("gap down < -1sd", d.gap < -sd), ("|gap| < 0.5sd", d.gap.abs() < 0.5 * sd)):
                s = stats(d.loc[mask, "oc"])
                s2 = stats(d.loc[mask, "first30"])
                md.append(f"- {nm}: n={s.get('n')}, open->close mean {s.get('mean_bps', float('nan')):.1f} bps (t={s.get('t', float('nan')):.2f}, yrs+ {s.get('yrs_pos')}), "
                          f"first-30m mean {s2.get('mean_bps', float('nan')):.1f} bps (t={s2.get('t', float('nan')):.2f})")
            md.append(f"\ngap sd = {sd * 1e4:.1f} bps\n")
            d.to_csv(OUT / f"cashdays_{sym}.csv")
        if sym == "EURUSD":
            # month-end 4pm fix: last 2 trading days of month vs others, windows 15:30-16:00 and 16:00-16:30
            for nm, a, b in (("15:30-16:00", 930, 960), ("16:00-16:30", 960, 990)):
                r = interval(px, a, b)
                dts = pd.to_datetime(r.index.values * 86400, unit="s")
                ym = pd.Series(dts.year * 100 + dts.month, index=r.index)
                pe = ym.groupby(ym).cumcount(ascending=False)
                me = r[(pe == 0).values]
                ot = r[(pe > 1).values]
                sm, so = stats(me), stats(ot)
                md.append(f"- EURUSD {nm} London on LAST trading day of month: n={sm['n']}, mean {sm['mean_bps']:.2f} bps (t={sm['t']:.2f}); other days (excl last 2): mean {so['mean_bps']:.2f} bps (t={so['t']:.2f})")
            md.append("")
        if sym == "XAUUSD":
            # UTC-based Asia drift
            pu = Px(df, None)
            rows = {}
            for nm, a, b in (("UTC 00:00-07:00 (Asia, fixed UTC)", 0, 420), ("UTC 07:00-13:00", 420, 780), ("UTC 13:00-22:00", 780, 1320)):
                rows[nm] = {k: stats(interval(pu, a, b)).get(k) for k in ("n", "mean_bps", "t", "yrs_pos")}
            ud = pd.DataFrame(rows).T
            ud.to_csv(OUT / "gold_utc_sessions.csv")
            md.append("### XAUUSD sessions in fixed UTC\n")
            md.append(md_table(ud.round(2)) + "\n")
    (OUT / "DESCRIPTIVE.md").write_text("\n".join(md))
    print("done")


if __name__ == "__main__":
    main()
