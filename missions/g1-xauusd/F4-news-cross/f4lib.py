"""F4 (news calendar and cross-asset conditioning) shared library for mission g1-xauusd.

Everything here is discovery-period only (2015-01-01 .. 2021-12-31). Nothing loads a price bar
except through ``lab.discovery_provider`` (wrapped by ``AuxProvider`` below).

Contents
    AuxProvider      provider wrapper that adds causal EURUSD / US500 arrays to XAUUSD market data
                     (``aux["eur_c"]``, ``aux["us_c"]``: the last bar CLOSED by the gold bar's
                     close; NaN where the other series has no recent bar, e.g. the EURUSD gap
                     2020-10-23 .. 2020-11-15) and exposes the same ``.end`` as the base provider.
    calendar helpers event times by group, day type per trading day, window masks
    stats helpers    sub-period Sharpe, random-split baseline, run logging
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent  # missions/g1-xauusd
MISSION = "g1-xauusd"
NY = "America/New_York"
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)

SUBPERIODS = {
    "2015-17": ("2015-01-01", "2017-12-31"),
    "2018-19": ("2018-01-01", "2019-12-31"),
    "2020-21": ("2020-01-01", "2021-12-31"),
}
DISCOVERY_END = "2021-12-31"

from rizalgo import lab  # noqa: E402
from rizalgo.core.types import FREQ_SECONDS, BarData  # noqa: E402
from rizalgo.data.calendar import load_events  # noqa: E402
from rizalgo.engine.metrics import periods_per_year, summary  # noqa: E402
from rizalgo.features.sessions import local_clock, trading_day  # noqa: E402
from rizalgo.validation.evaluate import MarketData  # noqa: E402

NS_H = 3_600_000_000_000
NS_M = 60_000_000_000


def bar_ns(freq: str) -> int:
    return FREQ_SECONDS[freq] * 1_000_000_000


# --------------------------------------------------------------------------- aux alignment


def align_last_closed(g_ts, g_bar_ns, o_ts, o_bar_ns, o_vals, max_stale_ns):
    """Value of another series at each gold bar's CLOSE: the last bar of that series whose own
    close is <= the gold bar's close. NaN when it is older than ``max_stale_ns`` (a data gap) or
    when the value itself is NaN. Prefix-invariant: depends only on bars closed by then."""
    g_ts = np.asarray(g_ts, dtype=np.int64)
    gc = g_ts + int(g_bar_ns)
    oc = np.asarray(o_ts, dtype=np.int64) + int(o_bar_ns)
    out = np.full(len(g_ts), np.nan)
    if len(oc) == 0:
        return out
    idx = np.searchsorted(oc, gc, side="right") - 1
    ok = idx >= 0
    ok[ok] &= (gc[ok] - oc[idx[ok]]) <= max_stale_ns
    out[ok] = np.asarray(o_vals, dtype=np.float64)[idx[ok]]
    return out


MAX_STALE_NS = 4 * NS_H


class AuxProvider:
    """Wraps a provider and adds causal cross-asset arrays to the XAUUSD market data.

    aux["eur_c"]  EURUSD mid close at the same bar size (last bar closed by the gold bar's close)
    aux["us_c"]   US500 mid close, built on bars of at least 15 minutes (the vendor clock is only
                  trustworthy at 15m and coarser): for 5m gold bars it is the last closed 15m bar
    NaN where the other series has no bar within ``MAX_STALE_NS`` (EURUSD gap 2020-10-23 to
    2020-11-15 and a few holidays), so strategies see missing data, never a stale value.
    """

    def __init__(self, base):
        self.base = base
        self.end = base.end
        self.start = getattr(base, "start", None)
        self._cache: dict = {}

    def dev(self, symbol: str, freq: str) -> MarketData:
        md = self.base.dev(symbol, freq)
        if symbol != "XAUUSD":
            return md
        key = (symbol, freq)
        if key not in self._cache:
            b = md.bars
            gb = bar_ns(freq)
            e = self.base.dev("EURUSD", freq).bars
            ufreq = freq if FREQ_SECONDS[freq] >= 900 else "15m"
            u = self.base.dev("US500", ufreq).bars
            aux = dict(md.aux)
            aux["eur_c"] = align_last_closed(b.ts, gb, e.ts, bar_ns(freq), e.mid_c, MAX_STALE_NS)
            aux["us_c"] = align_last_closed(b.ts, gb, u.ts, bar_ns(ufreq), u.mid_c, MAX_STALE_NS)
            self._cache[key] = MarketData(b, md.inst, md.costs, md.q2a, aux, md.carry)
        return self._cache[key]

    def full(self, symbol, freq, token):  # never: this wrapper is for discovery only
        raise RuntimeError("AuxProvider is discovery-only; the lockbox is not reachable here")

    def data_hash(self, symbols):
        extra = [s for s in ("EURUSD", "US500") if s not in symbols]
        return self.base.data_hash(list(symbols) + extra)

    def unlock(self, symbols, chash, reason):
        raise RuntimeError("AuxProvider is discovery-only; the lockbox is not reachable here")


_PROV = None


def provider() -> AuxProvider:
    global _PROV
    if _PROV is None:
        base = lab.discovery_provider(MISSION)
        assert str(base.end) <= DISCOVERY_END, base.end
        _PROV = AuxProvider(base)
    return _PROV


# --------------------------------------------------------------------------- calendar helpers

# release groups. Tier 1 = NFP, CPI, FOMC decisions; tier 2 = the rest listed in docs/data/CALENDAR.md
T1_EVENTS = ("NFP", "CPI", "FOMC", "FOMC_UNSCHED")
T2_EVENTS = ("FOMC_MINUTES", "PPI", "RETAIL_SALES", "GDP_ADV", "GDP_2ND", "GDP_3RD", "PCE",
             "ISM_MFG", "ISM_SVC")  # fmt: skip
EVENT_GROUPS = {
    "t1": T1_EVENTS,
    "t12": T1_EVENTS + T2_EVENTS,
    "nfp": ("NFP",),
    "cpi": ("CPI",),
    "fomc": ("FOMC",),
    "nfp_cpi": ("NFP", "CPI"),
    "cpi_fomc": ("CPI", "FOMC"),
    "t2": T2_EVENTS,
    "t2_0830": ("PPI", "RETAIL_SALES", "GDP_ADV", "GDP_2ND", "GDP_3RD", "PCE"),
    "claims": ("CLAIMS",),
}


def _alldays_ns() -> np.ndarray:
    """08:30 New York on every weekday 2015-01-01 .. 2021-12-31 (a PLACEBO 'event' series used to
    build random-day baselines; it is not a release calendar)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    tz = ZoneInfo(NY)
    out = []
    d = np.datetime64("2015-01-01")
    while d <= np.datetime64("2021-12-31"):
        dt = d.astype(datetime)
        if dt.weekday() < 5:
            out.append(int(datetime(dt.year, dt.month, dt.day, 8, 30, tzinfo=tz).timestamp()) * 10**9)
        d += 1
    return np.array(out, dtype=np.int64)


def event_ns(group: str = "t1", lo_ns: int | None = None, hi_ns: int | None = None) -> np.ndarray:
    """Sorted unique release instants (int64 ns UTC) of an event group, restricted (optionally) to
    [lo_ns, hi_ns). The schedule is public in advance, so using it is causal."""
    if group == "alldays":
        ts = _alldays_ns()
    else:
        names = EVENT_GROUPS[group]
        df = load_events(3)
        ts = df.filter(df["event"].is_in(list(names)))["ts_utc"].dt.epoch("ns").to_numpy()
        ts = np.unique(ts.astype(np.int64))
    if lo_ns is not None:
        ts = ts[ts >= lo_ns]
    if hi_ns is not None:
        ts = ts[ts < hi_ns]
    return ts


def blocked_bars(ts, bar_ns_, ev_ns, before_ns, after_ns):
    """True for bars [ts, ts+bar) that overlap [E - before, E + after] for some event E."""
    ts = np.asarray(ts, dtype=np.int64)
    out = np.zeros(len(ts), dtype=bool)
    if len(ev_ns) == 0:
        return out
    # earliest event whose window end (E + after) is strictly after the bar's open
    idx = np.searchsorted(ev_ns + int(after_ns), ts, side="right")
    ok = idx < len(ev_ns)
    out[ok] = (ev_ns[idx[ok]] - int(before_ns)) < (ts[ok] + int(bar_ns_))
    return out


def day_type_of_td(td_ids: np.ndarray) -> np.ndarray:
    """Per trading-day id: 1 = a tier-1 release that trading day, 2 = tier 2 (and no tier 1),
    0 = neither (weekly claims days count as 0)."""
    td_ids = np.asarray(td_ids)
    t1 = np.isin(td_ids, trading_day(event_ns("t1")))
    t2 = np.isin(td_ids, trading_day(event_ns("t2"))) & ~t1
    return np.where(t1, 1, np.where(t2, 2, 0)).astype(np.int8)


def lag_valid(ts, k: int, bar_ns_: int, tol_ns: int = 2 * NS_H) -> np.ndarray:
    """True where the bar k bars back is at most ``k*bar + tol`` earlier in time (no weekend or
    data-gap inside the look-back)."""
    ts = np.asarray(ts, dtype=np.int64)
    ok = np.zeros(len(ts), dtype=bool)
    if k < len(ts):
        ok[k:] = (ts[k:] - ts[:-k]) <= k * int(bar_ns_) + tol_ns
    return ok


# --------------------------------------------------------------------------- stats helpers


def sharpe(r: np.ndarray, day: np.ndarray) -> float:
    if len(r) < 20:
        return float("nan")
    return float(summary(np.asarray(r, float), day)["sharpe"])


def period_masks(day: np.ndarray) -> dict:
    d = day.astype("datetime64[D]")
    out = {}
    for name, (a, b) in SUBPERIODS.items():
        out[name] = (d >= np.datetime64(a)) & (d <= np.datetime64(b))
    return out


def day_to_date(day: np.ndarray) -> np.ndarray:
    return day.astype("datetime64[D]")


def timing_series(ev) -> np.ndarray:
    """Daily return minus the average daily return of holding gold at the strategy's own average
    exposure (the same definition as ``sharpe_timing_1x`` in lab.scan)."""
    return ev.ret - float(ev.static_return().mean())


def random_split_baseline(daily_ret, trade_days_mask, n_keep, day, n_draw=2000, seed=11):
    """Distribution of the daily Sharpe when ``n_keep`` of the unfiltered strategy's trade days
    are kept at random (all other days set to zero). Returns an array of Sharpe values."""
    rng = np.random.default_rng(seed)
    idx = np.flatnonzero(trade_days_mask)
    out = np.empty(n_draw)
    n_keep = int(min(n_keep, len(idx)))
    for k in range(n_draw):
        pick = rng.choice(idx, size=n_keep, replace=False)
        r = np.zeros_like(daily_ret)
        r[pick] = daily_ret[pick]
        out[k] = sharpe(r, day)
    return out


# --------------------------------------------------------------------------- logging

ALL_RESULTS = RESULTS / "all_results.jsonl"


def run_scan(hyp, rnd, strat, configs, freq, cost_mults=(0.0, 0.5, 1.0), note="", prov=None):
    """lab.scan wrapper: every row is counted in the ledger by lab.scan itself and appended to
    results/all_results.jsonl (with the full parameter dict)."""
    prov = prov or provider()
    t = time.time()
    rows = lab.scan(MISSION, strat, configs, ["XAUUSD"], freq, cost_mults=cost_mults, provider=prov)
    with open(ALL_RESULTS, "a") as f:
        for r in rows:
            rec = {"hyp": hyp, "round": rnd, "strategy": strat.name, "freq": freq, "note": note,
                   "overrides": r["params"], "full_params": strat.params(r["params"])}  # fmt: skip
            rec.update({k: v for k, v in r.items() if k != "params"})
            f.write(json.dumps(rec, default=str) + "\n")
    print(f"[{hyp} r{rnd}] {strat.name} {freq}: {len(rows)} configs in {time.time() - t:.0f}s",
          flush=True)  # fmt: skip
    return rows


def show(rows, n=None, key="sharpe_timing_1x"):
    rows = sorted(rows, key=lambda r: -r[key])
    for r in rows[:n]:
        extra = f" 3x={r['sharpe_3x']:6.2f}" if "sharpe_3x" in r else ""
        print(f"{str(r['params'])[:110]:110s} g={r['sharpe_0x']:5.2f} 0.5x={r['sharpe_0.5x']:5.2f} "
              f"1x={r['sharpe_1x']:5.2f} tim={r['sharpe_timing_1x']:5.2f} tr={r['trades']:5d} "
              f"be={r['breakeven_cost_mult']}{extra}", flush=True)  # fmt: skip


def load_results():
    if not ALL_RESULTS.exists():
        return []
    return [json.loads(x) for x in ALL_RESULTS.read_text().splitlines() if x.strip()]


# --------------------------------------------------------------------------- reference rules


def _load_module(name: str, path: Path):
    import importlib.util

    if name in sys.modules:
        return sys.modules[name]
    if str(path.parent) not in sys.path:
        sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_reference_modules():
    """Import the F1/F2/F3 setup modules (registers their setups) the way basket.py does."""
    _load_module("g1_f1_setups", ROOT / "F1-levels" / "setups.py")
    _load_module("g1_f2_setups", ROOT / "F2-structure" / "setups.py")
    f3 = _load_module("g1_f3_strategies", ROOT / "F3-trend-vol" / "strategies.py")
    return f3


def reference_rules() -> dict:
    """label -> (strategy, params, freq). The four near-miss rules of candidates/basket.py plus
    the plain 'first break of the previous day's range in the London morning, held to 16:30 NY'
    (f3_break, no volatility condition)."""
    f3 = load_reference_modules()
    basket = _load_module("g1_basket", ROOT / "candidates" / "basket.py")
    out = {}
    for label, strat, params, freq in basket.members():
        out[label] = (strat, params, freq)
    brk = f3.STRATEGIES["f3_break"]
    # London morning = 03:00-08:00 NY (linear hours 27..32), first break of the previous day's
    # range in the direction of the break, exit at 16:30 NY (linear hour 40.5; needs bars of
    # 30 minutes or finer, the 1h version exits at 16:00), no volatility condition
    out["plain_pd_break_london_15m"] = (
        brk,
        brk.params({"ref": "prevday", "comp": "none", "dirmode": 1, "e0": 27.0, "e1": 32.0,
                    "exit_h": 40.5}),
        "15m",
    )  # fmt: skip
    out["plain_pd_break_london_1h"] = (
        brk,
        brk.params({"ref": "prevday", "comp": "none", "dirmode": 1, "e0": 27.0, "e1": 32.0}),
        "1h",
    )  # fmt: skip
    return out


if __name__ == "__main__":
    print(provider().end)


# --------------------------------------------------------------------------- evaluation helpers


def trial_ev(strat, params, freq, cost_mult=1.0, prov=None):
    """One logged evaluation (lab.trial) returning the Evaluation; an identical configuration
    already scanned is not a new trial in the ledger."""
    from rizalgo.core.types import ExecConfig

    prov = prov or provider()
    ev, st = lab.trial(MISSION, strat, params, ["XAUUSD"], freq, provider=prov,
                       exec_cfg=ExecConfig(cost_mult=cost_mult))  # fmt: skip
    return ev, st


def split_test(ev_base, ev_cand, n_draw=2000, seed=11):
    """Net Sharpe of a filtered variant against random subsets of the unfiltered rule's trade days
    of the same size (all other days zero). Returns (observed, percentile, null mean, null sd)."""
    r = ev_base.ret
    tdays = ev_base.daily.n_trades > 0
    n_keep = int((ev_cand.daily.n_trades > 0).sum())
    dist = random_split_baseline(r, tdays, n_keep, ev_base.daily.day, n_draw, seed)
    obs = sharpe(ev_cand.ret, ev_cand.daily.day)
    return obs, float((dist < obs).mean()), float(dist.mean()), float(dist.std())


def subperiod_timing(ev):
    tim = timing_series(ev)
    day = ev.daily.day
    pm = period_masks(day)
    return {k: round(sharpe(tim[m], day[m]), 2) for k, m in pm.items()}


def best_pct_removed(ev, frac=0.01):
    tim = timing_series(ev)
    day = ev.daily.day
    k = max(1, int(round(frac * len(tim))))
    keep = np.ones(len(tim), bool)
    keep[np.argsort(-tim)[:k]] = False
    return sharpe(tim[keep], day[keep])
