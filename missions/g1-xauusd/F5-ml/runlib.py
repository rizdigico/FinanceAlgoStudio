"""Runner utilities for F5.  Every evaluated configuration goes through ``lab.scan`` (ledgered);
``lab.trial`` is then called on the SAME configuration (same trial id, so the ledger does not count
it twice) only to obtain the daily path for sub-period statistics.

Offline diagnostics (not trading-rule evaluations): Spearman / AUC of walk-forward scores against
the event outcome, the random-selection null on the event table, the event-level P&L proxy.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import f5lib as F  # noqa: E402

from rizalgo import lab  # noqa: E402
from rizalgo.strategies.events import EventStrategy  # noqa: E402

MISSION = F.MISSION
RESULTS = HERE / "results" / "all_runs.jsonl"
RESULTS.parent.mkdir(exist_ok=True)
D2017 = int(np.datetime64("2017-01-01").astype(int))
D2019 = int(np.datetime64("2019-01-01").astype(int))
D2020 = int(np.datetime64("2020-01-01").astype(int))


def sharpe(x: np.ndarray) -> float:
    x = np.asarray(x, float)
    if len(x) < 20 or x.std(ddof=1) == 0:
        return 0.0
    return float(x.mean() / x.std(ddof=1) * np.sqrt(252))


def _period_stats(ev, pred_start: str = "2017-01-01") -> dict:
    day = ev.daily.day
    d0 = min(D2017, int(np.datetime64(pred_start).astype(int)))
    m = day >= D2017
    static = ev.static_return(lambda d: d >= d0)
    timing = ev.daily.ret - static
    out = {
        "wf_net": round(sharpe(ev.daily.ret[m]), 3),
        "wf_timing": round(sharpe(timing[m]), 3),
        "p1718": round(sharpe(timing[(day >= D2017) & (day < D2019)]), 3),
        "p19": round(sharpe(timing[(day >= D2019) & (day < D2020)]), 3),
        "p2021": round(sharpe(timing[day >= D2020]), 3),
    }
    if d0 < D2017:  # pseudo-holdout: events before 2017 (the rule has no fitted parameters)
        out["p_pre2017"] = round(sharpe(timing[(day >= d0) & (day < D2017)]), 3)
        out["wf_all_from_pred_start"] = round(sharpe(timing[day >= d0]), 3)
    for _, (d, expo, *_rest) in ev.exposure.items():
        mm = d >= D2017
        out["avg_expo"] = round(float(expo[mm].mean()), 4)
        out["avg_abs_expo"] = round(float(np.abs(expo[mm]).mean()), 4)
    return out


def _sig(overrides: dict, freq: str, strat: str = "f5_meta2") -> str:
    return json.dumps([strat, freq, overrides], sort_keys=True, default=str)


def load_rows() -> list[dict]:
    if not RESULTS.exists():
        return []
    return [json.loads(x) for x in RESULTS.read_text().splitlines() if x.strip()]


def n_configs(prefix: str | None = None) -> int:
    rows = load_rows()
    return len({_sig(r["overrides"], r["freq"], r["setup"]) for r in rows
                if prefix is None or r["tag"].startswith(prefix)})


def run_configs(tag: str, configs: list[dict], setup: str = "f5_meta2", freq: str = "15m",
                note: str = "", quiet: bool = False, strategy=None, symbols=None) -> list[dict]:
    """Scan configs (list of override dicts) at cost multiples (0, 0.5, 1); append to results."""
    prov = F.provider()
    strat = strategy if strategy is not None else EventStrategy(setup)
    symbols = symbols or ["XAUUSD"]
    done = {_sig(r["overrides"], r["freq"], r["setup"]): r for r in load_rows()}
    todo = [c for c in configs if _sig(c, freq, setup) not in done]
    t0 = time.time()
    new_rows = []
    if todo:
        rows = lab.scan(MISSION, strat, todo, symbols, freq, cost_mults=(0.0, 0.5, 1.0),
                        provider=prov)
        by = {json.dumps(r["params"], sort_keys=True, default=str): r for r in rows}
        for c in todo:
            r = by[json.dumps(c, sort_keys=True, default=str)]
            ev, _ = lab.trial(MISSION, strat, c, symbols, freq, provider=prov)
            rec = {"tag": tag, "setup": setup, "freq": freq, "note": note, "overrides": c}
            rec.update({k: v for k, v in r.items() if k != "params"})
            rec.update(_period_stats(ev, c.get("pred_start", "2017-01-01")))
            with open(RESULTS, "a") as f:
                f.write(json.dumps(rec, default=float) + "\n")
            new_rows.append(rec)
    out = [done.get(_sig(c, freq, setup)) or next(r for r in new_rows if r["overrides"] == c)
           for c in configs]
    if not quiet:
        print(f"[{tag}] {len(todo)} new / {len(configs)} configs in {time.time() - t0:.0f}s; "
              f"total distinct so far {n_configs()}", flush=True)
        show(out)
    return out


def show(rows):
    for r in rows:
        print(f"{json.dumps(r['overrides'], sort_keys=True, default=str)[:110]:110s} "
              f"g={r['sharpe_0x']:5.2f} 1x={r['sharpe_1x']:5.2f} tim={r['sharpe_timing_1x']:5.2f} "
              f"| wf tim={r['wf_timing']:5.2f} [{r['p1718']:5.2f} {r['p19']:5.2f} {r['p2021']:5.2f}] "
              f"tr={r['trades']:4d} be={r['breakeven_cost_mult']} ex={r.get('avg_expo', 0):.3f}")


# ------------------------------------------------------------------------------ offline stats
def get_event_set(p_over: dict | None = None):
    prov = F.provider()
    md = prov.dev("XAUUSD", "15m")
    p = {**F.META_DEFAULTS, **(p_over or {})}
    return F.get_events(md.bars, md.aux, p), md, p


def proxy_daily(E, take: np.ndarray, md, max_per_day: int = 2, risk: float = 0.005,
                start: str = "2017-01-01", flat: float = 16.5):
    """Event-level P&L proxy of the one-position-at-a-time rule: fraction-of-capital P&L per
    trading day (risk * R booked on the exit day).  Returns (daily returns over 2017+ trading days,
    n_trades, list of (event index))."""
    td = F.trading_day(md.bars.ts)
    days_all = np.unique(td)
    days_all = days_all[days_all >= int(np.datetime64(start).astype(int))]
    k_day = {d: i for i, d in enumerate(days_all)}
    out = np.zeros(len(days_all))
    busy_until = -1
    cnt: dict = {}
    taken = []
    for k in np.flatnonzero(take & (E.hc < flat)):  # the engine takes no entry after the flat hour
        if not np.isfinite(E.R[k]):
            continue
        i0 = E.idx[k]
        if i0 + 1 <= busy_until:
            continue
        d_entry = td[min(i0 + 1, len(td) - 1)]
        if cnt.get(d_entry, 0) >= max_per_day:
            continue
        cnt[d_entry] = cnt.get(d_entry, 0) + 1
        busy_until = E.exit_j[k]
        d_exit = td[E.exit_j[k]]
        if d_exit in k_day:
            out[k_day[d_exit]] += risk * E.R[k]
        taken.append(k)
    return out, len(taken), taken


def random_null(E, take: np.ndarray, md, n_draws: int = 1000, seed: int = 0, max_per_day: int = 2,
                start: str = "2017-01-01", flat: float = 16.5):
    """Distribution of the proxy Sharpe / mean-R-per-trade when the SAME number of events is
    chosen at random inside each calendar quarter (the ML selection's per-quarter counts)."""
    rng = np.random.default_rng(seed)
    pid = F._period_id(E.ts, 3)
    t0 = int(np.datetime64(start, "ns").astype(np.int64))
    okev = E.hc < flat  # events the engine could actually enter
    cand = np.flatnonzero((E.ts >= t0) & okev)
    groups = [(np.flatnonzero((pid == q) & (E.ts >= t0) & okev), int((take & okev)[(pid == q)].sum()))
              for q in np.unique(pid[cand])]
    sh, mr, nt = [], [], []
    for _ in range(n_draws):
        m = np.zeros(len(E.idx), bool)
        for g, k in groups:
            if k > 0:
                m[rng.choice(g, size=min(k, len(g)), replace=False)] = True
        d, n, tk = proxy_daily(E, m, md, max_per_day, start=start, flat=flat)
        sh.append(sharpe(d))
        mr.append(float(np.mean(E.R[tk])) if tk else 0.0)
        nt.append(n)
    return np.array(sh), np.array(mr), np.array(nt)


def score_diag(E, scores: np.ndarray, start="2017-01-01") -> dict:
    """Spearman correlation and top-third lift of walk-forward scores against R, by sub-period."""
    from scipy.stats import spearmanr

    ts = E.ts.astype("datetime64[ns]")
    yr = ts.astype("datetime64[Y]").astype(int) + 1970
    ok = np.isfinite(scores) & np.isfinite(E.R) & (yr >= 2017)
    res = {}
    for name, sel in (("all", ok), ("17-18", ok & (yr <= 2018)), ("19", ok & (yr == 2019)),
                      ("20-21", ok & (yr >= 2020))):
        if sel.sum() < 30:
            continue
        rho = spearmanr(scores[sel], E.R[sel])[0]
        cut = np.quantile(scores[sel], 2 / 3)
        top = sel & (scores >= cut)
        res[name] = {"n": int(sel.sum()), "rho": round(float(rho), 4),
                     "meanR_all": round(float(E.R[sel].mean()), 4),
                     "meanR_top3rd": round(float(E.R[top].mean()), 4)}
    return res
