"""Shared helpers for the XAUUSD statistical atlas.

DISCOVERY DATA ONLY (2015-01-01 .. 2021-12-31). Data is loaded exclusively through
``lab.discovery_provider("g1-xauusd")``; nothing here reads Parquet, calls ``load_bars`` or passes
``unlock``. ``bars()`` asserts that no timestamp reaches 2022.

Conventions used by every script
--------------------------------
* Prices are MID prices (bid+ask)/2 of the vendor series; the lab adds a constant modelled spread.
* Gold trading day: rolls at 17:00 New York. The market is closed 17:00-18:00 NY, so a trading
  day runs 18:00 NY (previous calendar evening; Sunday evening for Monday) to 17:00 NY.
  ``tday`` is the date label of the trading day (Mon..Fri), computed with wall-clock arithmetic
  ``(NY wall time + 7h).floor(day)``, so it is DST-safe.
* Sessions (partition of the trading day, each in the clock of its own market):
    roll    18:00-20:00 New York (first two hours after the 17:00 roll / reopen)
    asia    20:00 New York to 08:00 London (about 20:00-03:00 NY, 04:00 NY in the 3-4 weeks a year
            when London is already on summer time and New York is not)
    london  08:00 London to 08:00 New York (London morning, up to the US data hour)
    overlap 08:00-12:00 New York (London afternoon / New York morning)
    nypm    12:00-17:00 New York
* Asian RANGE for level work: fixed window 20:00 -> 03:00 New York (7 hours, always before the
  London open).
* Sub-periods: 2015-17, 2018-19, 2020-21 (by trading-day date).
"""

from __future__ import annotations

import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=FutureWarning)

ATLAS = Path(__file__).resolve().parents[1]
TABLES = ATLAS / "tables"
TABLES.mkdir(parents=True, exist_ok=True)

MISSION = "g1-xauusd"
DISCOVERY_END = pd.Timestamp("2021-12-31 23:59:59", tz="UTC")
PERIODS = [
    ("2015-17", pd.Timestamp("2015-01-01"), pd.Timestamp("2017-12-31")),
    ("2018-19", pd.Timestamp("2018-01-01"), pd.Timestamp("2019-12-31")),
    ("2020-21", pd.Timestamp("2020-01-01"), pd.Timestamp("2021-12-31")),
]
PLABELS = [p[0] for p in PERIODS]
SESSIONS = ["roll", "asia", "london", "overlap", "nypm"]
COST_LAB_BPS = 4.0  # round trip, lab model (3 bps spread + commission/slippage)
COST_RAW_BPS = 2.0  # raw-spread account
MODEL_SPREAD_BPS = 3.0
SEED = 20260101

_PROV = None


def provider():
    """The only door to data: the mission's discovery provider."""
    global _PROV
    if _PROV is None:
        from rizalgo import lab

        _PROV = lab.discovery_provider(MISSION)
    return _PROV


def bars(sym: str, freq: str) -> pd.DataFrame:
    """MID OHLC + tick-count volume, index = bar OPEN time (UTC)."""
    b = provider().dev(sym, freq).bars
    idx = pd.DatetimeIndex(pd.to_datetime(np.asarray(b.ts), unit="ns", utc=True))
    df = pd.DataFrame(
        {
            "o": 0.5 * (b.bid_o + b.ask_o),
            "h": 0.5 * (b.bid_h + b.ask_h),
            "l": 0.5 * (b.bid_l + b.ask_l),
            "c": 0.5 * (b.bid_c + b.ask_c),
            "v": np.asarray(b.volume, dtype=float),
        },
        index=idx,
    )
    assert df.index.max() <= DISCOVERY_END, "data beyond discovery end: abort"
    return df


def period_labels(dates: pd.Series | pd.DatetimeIndex) -> np.ndarray:
    d = pd.DatetimeIndex(dates)
    out = np.full(len(d), "", dtype=object)
    for lab_, a, b in PERIODS:
        out[(d >= a) & (d <= b)] = lab_
    return out


def add_time(df: pd.DataFrame) -> pd.DataFrame:
    """Add NY / London clock fields, trading day, session, minutes since trading-day start."""
    idx = df.index
    ny = idx.tz_convert("America/New_York").tz_localize(None)
    ld = idx.tz_convert("Europe/London").tz_localize(None)
    out = df.copy()
    out["ny_h"] = ny.hour.values.astype(np.int16)
    out["ny_min"] = (ny.hour.values * 60 + ny.minute.values).astype(np.int16)
    out["ldn_h"] = ld.hour.values.astype(np.int16)
    out["ldn_min"] = (ld.hour.values * 60 + ld.minute.values).astype(np.int16)
    tday = (ny + pd.Timedelta(hours=7)).floor("D")
    out["tday"] = tday.values
    out["wd"] = tday.dayofweek.values.astype(np.int8)
    out["mins"] = ((ny - (tday - pd.Timedelta(hours=6))) / pd.Timedelta(minutes=1)).astype(np.int32).values
    nm = out["ny_min"].values
    lm = out["ldn_min"].values
    sess = np.empty(len(out), dtype=object)
    sess[:] = "asia"
    sess[(nm >= 8 * 60) & (nm < 12 * 60)] = "overlap"
    sess[(nm >= 12 * 60) & (nm < 17 * 60)] = "nypm"
    sess[(nm >= 17 * 60) & (nm < 18 * 60)] = "close"
    sess[(nm >= 18 * 60) & (nm < 20 * 60)] = "roll"
    sess[(nm >= 20 * 60)] = "asia"
    early = nm < 8 * 60
    sess[early & (lm >= 8 * 60)] = "london"
    sess[early & (lm < 8 * 60)] = "asia"
    out["sess"] = pd.Categorical(sess, categories=SESSIONS + ["close"])
    out["period"] = period_labels(tday)
    return out


def minute_frame() -> pd.DataFrame:
    """XAUUSD 1-minute mid bars with time fields and gap-aware 1m log return (bps*1e-4 units)."""
    m = add_time(bars("XAUUSD", "1m"))
    gap = np.diff(m.index.asi8, prepend=m.index.asi8[0] - 60 * 10**9) / (60 * 10**9)
    m["gap_min"] = gap
    lr = np.log(m["c"].values)
    r = np.diff(lr, prepend=np.nan)
    r[gap > 5] = np.nan
    m["r1"] = r
    m["lc"] = lr
    return m[m["sess"] != "close"].copy()  # 63 stray bars inside the 17:00-18:00 NY closure


def daily_table(m: pd.DataFrame) -> pd.DataFrame:
    """One row per trading day: OHLC, ticks, minutes, first/last time, gap to previous close."""
    g = m.groupby("tday", sort=True)
    d = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), n=("c", "size"))
    d["t0"] = g.apply(lambda x: x.index[0], include_groups=False)
    d["t1"] = g.apply(lambda x: x.index[-1], include_groups=False)
    d["wd"] = d.index.dayofweek
    d["period"] = period_labels(d.index)
    d["full"] = d["n"] >= 1300
    d["ret"] = np.log(d["c"] / d["c"].shift(1))  # close-to-close, includes the roll gap
    d["gap"] = np.log(d["o"] / d["c"].shift(1))  # roll / weekend gap
    d["intra"] = np.log(d["c"] / d["o"])
    d["rng"] = np.log(d["h"] / d["l"])
    tr = np.maximum(d["h"], d["c"].shift(1)) - np.minimum(d["l"], d["c"].shift(1))
    d["tr"] = tr
    d["atr14"] = d["tr"].shift(1).rolling(14, min_periods=10).mean()  # causal: completed days only
    d["atr14_bps"] = 1e4 * d["atr14"] / d["c"].shift(1)
    return d


# ----------------------------------------------------------------------------- statistics
def cluster_mean_t(x, g=None):
    """(n, mean, se, t) for a sample mean; cluster-robust when ``g`` (cluster ids) is given."""
    x = np.asarray(x, float)
    ok = np.isfinite(x)
    if g is not None:
        g = np.asarray(g)[ok]
    x = x[ok]
    n = len(x)
    if n < 3:
        return n, np.nan, np.nan, np.nan
    mu = x.mean()
    if g is None:
        se = x.std(ddof=1) / np.sqrt(n)
    else:
        codes = pd.factorize(g)[0]
        s = np.bincount(codes, weights=x - mu)
        G = len(s)
        if G < 3:
            return n, mu, np.nan, np.nan
        se = np.sqrt(G / (G - 1.0) * np.sum(s**2)) / n
    return n, mu, se, (mu / se if se > 0 else np.nan)


def weighted_cluster_mean(x, w, g):
    """Weighted mean with cluster-robust se (clusters g)."""
    x = np.asarray(x, float)
    w = np.asarray(w, float)
    ok = np.isfinite(x) & np.isfinite(w)
    x, w, g = x[ok], w[ok], np.asarray(g)[ok]
    if len(x) < 3 or w.sum() <= 0:
        return len(x), np.nan, np.nan
    mu = np.sum(w * x) / w.sum()
    codes = pd.factorize(g)[0]
    s = np.bincount(codes, weights=w * (x - mu))
    G = len(s)
    se = np.sqrt(G / max(G - 1.0, 1.0) * np.sum(s**2)) / w.sum()
    return len(x), mu, se


def expected_max_abs_t(K: int) -> float:
    """E[max_k |Z_k|] for K independent standard normals (what the biggest |t| looks like by luck)."""
    from scipy.integrate import quad
    from scipy.stats import norm

    f = lambda x: 1.0 - (2.0 * norm.cdf(x) - 1.0) ** K  # noqa: E731
    return float(quad(f, 0, 12, limit=200)[0])


def chance_p95_max_abs_t(K: int) -> float:
    from scipy.stats import norm

    return float(norm.ppf(0.5 * (1 + 0.95 ** (1.0 / K))))


def acf_robust(x: np.ndarray, k: int):
    """Lag-k autocorrelation of a (demeaned) series with a White heteroskedasticity-robust t.

    Under the martingale-difference null the se is sqrt(sum x_t^2 x_{t-k}^2)/sum x_t^2.
    NaNs are handled pairwise.  Returns (n_pairs, rho, t).
    """
    x = np.asarray(x, float)
    a, b = x[k:], x[:-k]
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = a[ok], b[ok]
    n = len(a)
    if n < 30:
        return n, np.nan, np.nan
    mu = np.nanmean(x)
    a = a - mu
    b = b - mu
    den = np.sum(a * a)
    rho = np.sum(a * b) / den
    se = np.sqrt(np.sum(a * a * b * b)) / den
    return n, rho, rho / se


# ----------------------------------------------------------------------------- tables
_INDEX_ROWS: list[dict] = []


def _fmt(v, colname: str = "") -> str:
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "-"
    if isinstance(v, (bool, np.bool_)):
        return str(bool(v))
    if isinstance(v, (int, np.integer)):
        return f"{int(v):,}"
    if isinstance(v, (float, np.floating)):
        a = abs(v)
        if colname.startswith("n") and float(v).is_integer():
            return f"{int(v):,}"
        if a >= 1000:
            return f"{v:,.0f}"
        if a >= 100:
            return f"{v:.0f}"
        if a >= 10:
            return f"{v:.1f}"
        if a >= 1:
            return f"{v:.2f}"
        if a >= 0.001 or a == 0:
            return f"{v:.3f}"
        return f"{v:.1e}"
    return str(v)


def to_md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    esc = lambda x: str(x).replace("|", "\\|")  # noqa: E731
    lines = ["| " + " | ".join(esc(c) for c in cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    cols_data = {c: df[c].tolist() for c in cols}
    for i in range(len(df)):
        lines.append("| " + " | ".join(esc(_fmt(cols_data[c][i], str(c))) for c in cols) + " |")
    return "\n".join(lines)


def save_table(df: pd.DataFrame, name: str, title: str = "", K=None, note: str = "") -> None:
    """Write tables/<name>.csv and tables/<name>.md (with a caption stating cells and chance max |t|)."""
    df = df.copy()
    df.to_csv(TABLES / f"{name}.csv", index=False)
    cap = []
    if title:
        cap.append(f"**{title}**")
    if K is not None:
        Ks = [K] if isinstance(K, (int, np.integer)) else list(K)
        parts = [
            f"K={k}: E[max|t|]={expected_max_abs_t(int(k)):.2f}, 95th pct {chance_p95_max_abs_t(int(k)):.2f}"
            for k in Ks
        ]
        cap.append("Cells tested (largest |t| expected by chance alone, independent cells): " + "; ".join(parts) + ".")
        _INDEX_ROWS.append({"table": name, "cells": "/".join(str(k) for k in Ks)})
    if note:
        cap.append(note)
    txt = "\n\n".join(cap + [to_md(df)]) + "\n"
    (TABLES / f"{name}.md").write_text(txt)


def sig_stars(t: float) -> str:
    if not np.isfinite(t):
        return ""
    a = abs(t)
    return "***" if a >= 3.3 else "**" if a >= 2.6 else "*" if a >= 2.0 else ""


def period_stats(values: pd.Series, periods: pd.Series, groups: pd.Series | None = None, scale: float = 1.0):
    """Dict {label: (n, mean*scale, t)} for each sub-period plus 'all'."""
    out = {}
    for lab_ in ["all"] + PLABELS:
        sel = np.ones(len(values), bool) if lab_ == "all" else (periods.values == lab_)
        g = None if groups is None else groups.values[sel]
        n, mu, se, t = cluster_mean_t(values.values[sel], g)
        out[lab_] = (n, mu * scale, t)
    return out


def flatten_period_stats(ps: dict, prefix: str = "") -> dict:
    row = {}
    for lab_, (n, mu, t) in ps.items():
        key = "" if lab_ == "all" else f"_{lab_}"
        row[f"n{key}"] = n
        row[f"mean{key}"] = mu
        row[f"t{key}"] = t
    return row


# ----------------------------------------------------------------------------- shared frames
def tf_frame(sym: str, freq: str) -> pd.DataFrame:
    """Lab bars of any symbol/frequency with time fields and a log return that is NaN across gaps
    (previous bar must be exactly one bar earlier) and across the 17:00 NY roll."""
    f = add_time(bars(sym, freq))
    f = f[f["sess"] != "close"].copy()
    mins = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "1d": 1440}[freq]
    dt = np.diff(f.index.asi8, prepend=f.index.asi8[0]) / (60 * 10**9)
    r = np.diff(np.log(f["c"].values), prepend=np.nan)
    r[dt != mins] = np.nan
    f["ret"] = r
    return f


def daily_rv(f5: pd.DataFrame) -> pd.Series:
    """Daily realised variance (sum of squared 5-minute log returns) per trading day, NaN for partial days."""
    rv = f5.groupby("tday")["ret"].apply(lambda x: np.nansum(x.values ** 2))
    cnt = f5.groupby("tday")["ret"].apply(lambda x: x.notna().sum())
    rv[cnt < 230] = np.nan  # a full 23h day has about 275 five-minute returns
    return rv


def causal_regime(s: pd.Series, short: int = 5, lookback: int = 250, minp: int = 60) -> pd.Series:
    """Terciles ('low','mid','high') of the trailing ``short``-day mean of s, ranked against the previous
    ``lookback`` days. Uses only days strictly before the current one (known at the day's start)."""
    x = s.rolling(short, min_periods=3).mean().shift(1)

    def rank(w):
        cur = w[-1]
        prev = w[:-1]
        prev = prev[np.isfinite(prev)]
        if len(prev) < minp or not np.isfinite(cur):
            return np.nan
        return (prev < cur).mean()

    r = x.rolling(lookback + 1, min_periods=minp + 1).apply(rank, raw=True)
    out = pd.Series(pd.NA, index=s.index, dtype=object)
    out[r <= 1 / 3] = "low"
    out[(r > 1 / 3) & (r < 2 / 3)] = "mid"
    out[r >= 2 / 3] = "high"
    return out


# ----------------------------------------------------------------------------- HAC helpers
def nw_mean_t(x, lags: int = 5):
    """(n, mean, se, t) with a Newey-West (Bartlett) long-run variance."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 20:
        return n, np.nan, np.nan, np.nan
    mu = x.mean()
    e = x - mu
    s = np.sum(e * e) / n
    for l in range(1, lags + 1):
        s += 2 * (1 - l / (lags + 1.0)) * np.sum(e[l:] * e[:-l]) / n
    se = np.sqrt(max(s, 0) / n)
    return n, mu, se, (mu / se if se > 0 else np.nan)


def ols_nw(y, X, lags: int = 5):
    """OLS with intercept; returns (beta, t_stats(NW), r2). X is (n,k) or (n,)."""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    if X.ndim == 1:
        X = X[:, None]
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    y, X = y[ok], X[ok]
    Z = np.column_stack([np.ones(len(y)), X])
    ZtZi = np.linalg.inv(Z.T @ Z)
    b = ZtZi @ Z.T @ y
    e = y - Z @ b
    G = Z * e[:, None]
    S = G.T @ G
    for l in range(1, lags + 1):
        w = 1 - l / (lags + 1.0)
        Gl = G[l:].T @ G[:-l]
        S += w * (Gl + Gl.T)
    V = ZtZi @ S @ ZtZi
    se = np.sqrt(np.diag(V))
    r2 = 1 - np.sum(e**2) / np.sum((y - y.mean()) ** 2)
    return b, b / se, r2


# ----------------------------------------------------------------------------- matched baselines
def hier_match(ev: pd.DataFrame, pool: pd.DataFrame, levels: list, valcols: list, mincnt: int = 15):
    """Baseline means for each event row from the finest stratum (list of key columns, fine -> coarse) that holds at
    least ``mincnt`` pool rows.  Returns a DataFrame indexed like ``ev`` with the baseline mean of each value column,
    the pool count used ('b_cnt') and the level index used ('lvl', -1 if unmatched)."""
    out = pd.DataFrame(np.nan, index=ev.index, columns=valcols + ["b_cnt"])
    out["lvl"] = -1
    for li, keys in enumerate(levels):
        agg = pool.groupby(keys)[valcols].mean()
        agg["b_cnt"] = pool.groupby(keys).size()
        agg = agg.reset_index()
        mg = ev[keys].reset_index(drop=True).merge(agg, on=keys, how="left")
        mg.index = ev.index
        need = (out["lvl"] < 0) & (mg["b_cnt"].fillna(0) >= mincnt)
        for cname in valcols + ["b_cnt"]:
            out.loc[need, cname] = mg.loc[need, cname]
        out.loc[need, "lvl"] = li
    return out
