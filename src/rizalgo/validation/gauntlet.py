"""RVS-1: the gates and the verdict.

Each gate covers one way a backtest can mislead. Hard gates (G1 integrity, G2 costs, G6 lockbox)
are pass/fail because statistics cannot see those failures. The other gates grade the evidence,
and the output that matters downstream is the planning Sharpe: the out-of-sample estimate with
selection bias removed and an implementation haircut applied.

``run_gauntlet`` computes raw statistics; ``decide`` turns statistics plus thresholds into a
verdict. Keeping them apart lets calibration sweep thresholds without re-running backtests.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
from scipy.stats import norm

from rizalgo.core.config import validation_config
from rizalgo.core.types import Daily, ExecConfig
from rizalgo.strategies.base import Context, Strategy
from rizalgo.validation import cv, stats
from rizalgo.validation.evaluate import Evaluation, Provider, evaluate, surrogate_market
from rizalgo.validation.ledger import Ledger, config_hash

GRADES = ["F", "C", "B", "A"]


@dataclass
class Candidate:
    mission: str
    strategy: Strategy
    params: dict
    symbols: list[str]
    freq: str
    grid: dict | None = None  # the space that was searched; None = nothing was selected
    name: str = ""
    n_trials_override: float | None = None  # calibration only
    leak_audit_cleared: bool = False

    def __post_init__(self):
        if not self.name:
            self.name = f"{self.strategy.name}-{self.config_hash[:6]}"

    @property
    def config_hash(self) -> str:
        return config_hash(self.strategy.name, self.params, self.symbols, self.freq)


@dataclass
class GateResult:
    gate: str
    status: str  # pass | fail | warn | n/a
    metrics: dict = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


@dataclass
class Verdict:
    label: str  # REJECT | PARK | ELIGIBLE | COMPONENT | CORE
    grade: str
    planning_sharpe: float
    reasons: list[str]


@dataclass
class Report:
    name: str
    mission: str
    strategy: str
    params: dict
    symbols: list[str]
    freq: str
    config_hash: str
    standard_version: str
    gates: dict[str, GateResult]
    stats: dict
    verdict: Verdict
    created: str = ""
    daily: Daily | None = None  # development-period account path at unit size (for PropSim)

    def to_json(self) -> str:
        d = asdict(self)
        d.pop("daily", None)
        return json.dumps(d, default=_json_default, indent=1)


def _json_default(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def _ann_sharpe(ret: np.ndarray, ppy: float) -> float:
    if len(ret) < 2:
        return 0.0
    sd = ret.std(ddof=1)
    return float(ret.mean() / sd * np.sqrt(ppy)) if sd > 0 else 0.0


def _signals_equal(a, b, k: int) -> tuple[bool, str]:
    a, b = a.filled(), b.filled()
    for f in ("target", "stop", "take", "entry_kind", "entry_px"):
        x, y = getattr(a, f)[:k], getattr(b, f)[:k]
        if x.dtype.kind == "f":
            same = np.isclose(x, y, rtol=1e-9, atol=1e-12, equal_nan=True)
        else:
            same = x == y
        if not same.all():
            return False, f"{f} differs first at bar {int(np.argmin(same))} of {k}"
    return True, ""


def _grid_configs(base: dict, grid: dict, max_configs: int, seed: int = 0) -> list[dict]:
    keys = sorted(grid)
    combos = [dict(zip(keys, v, strict=True)) for v in itertools.product(*(grid[k] for k in keys))]
    if len(combos) > max_configs:
        rng = np.random.default_rng(seed)
        idx = rng.choice(len(combos), size=max_configs, replace=False)
        combos = [combos[i] for i in sorted(idx)]
    return [{**base, **c} for c in combos]


def _grid_id(grid: dict) -> str:
    return hashlib.sha256(json.dumps(grid, sort_keys=True, default=str).encode()).hexdigest()[:10]


def _neighbours(params: dict, keys: list[str], shift: float) -> list[tuple[str, dict]]:
    out = []
    for k in keys:
        v = params.get(k)
        if isinstance(v, bool) or not isinstance(v, int | float):
            continue
        for m in (1 - shift, 1 + shift):
            if isinstance(v, int):
                nv = int(round(v * m))
                if nv == v:
                    nv = v + (1 if m > 1 else -1)
                if nv <= 0 < v:
                    continue
            else:
                nv = v * m
            if nv != v:
                out.append((f"{k}={nv:g}", {**params, k: nv}))
    return out


# ---------------------------------------------------------------------------------------------
def run_gauntlet(
    c: Candidate,
    provider: Provider,
    ledger: Ledger,
    cfg: dict | None = None,
    *,
    open_lockbox: bool = False,
    seed: int = 0,
    max_grid: int = 200,
) -> Report:
    cfg = cfg or validation_config()
    gates: dict[str, GateResult] = {}
    S: dict = {}  # flat raw statistics, the input to decide()
    base_exec = ExecConfig()
    dh = provider.data_hash(c.symbols)

    gid = _grid_id(c.grid) if c.grid else None
    ev = evaluate(c.strategy, c.params, c.symbols, c.freq, provider, base_exec)
    ledger.log(
        mission=c.mission, strategy=c.strategy.name, params=c.params, symbols=c.symbols,
        freq=c.freq, data_hash=dh, daily=ev.daily, n_trades=ev.n_trades, kind="promotion",
        grid_id=gid,
    )  # fmt: skip
    ppy = stats.periods_per_year(ev.daily.day) if len(ev.daily.day) > 30 else 252.0
    sr_ann = _ann_sharpe(ev.ret, ppy)
    S.update(n_days=len(ev.ret), n_trades=ev.n_trades, ppy=ppy, sr_ann=sr_ann,
             mean_ret=float(ev.ret.mean()) if len(ev.ret) else 0.0)  # fmt: skip

    # ---------------------------------------------------------------- G1 integrity
    g1 = _g1_integrity(c, provider, ev, sr_ann, ppy, cfg["g1_integrity"], seed)
    gates["G1"] = g1
    S.update(g1_ok=g1.status == "pass", placebo_mean_sr=g1.metrics.get("placebo_mean_sr"),
             timing_p=g1.metrics.get("timing_p"))  # fmt: skip

    # ---------------------------------------------------------------- G2 costed economics
    g2c = cfg["g2_costs"]
    m15 = evaluate(c.strategy, c.params, c.symbols, c.freq, provider,
                   ExecConfig(cost_mult=g2c["hard_cost_mult"])).ret.mean()  # fmt: skip
    m20 = evaluate(c.strategy, c.params, c.symbols, c.freq, provider,
                   ExecConfig(cost_mult=g2c["report_cost_mult"])).ret.mean()  # fmt: skip
    mopt = evaluate(c.strategy, c.params, c.symbols, c.freq, provider,
                    ExecConfig(pessimistic=False)).ret.mean()  # fmt: skip
    m10 = S["mean_ret"]
    notes = []
    if m10 <= 0:
        notes.append("not profitable after modelled costs")
    elif m15 <= 0:
        notes.append(f"profit disappears at {g2c['hard_cost_mult']}x costs")
    if m10 <= 0 < mopt:
        notes.append("result depends on intrabar ordering; rerun on finer data")
    # break-even cost multiple by linear interpolation between the measured points
    be = 0.0  # 0 = already unprofitable at modelled costs
    if m10 > 0:
        slope = (m10 - m20) / (g2c["report_cost_mult"] - 1.0)
        be = 1.0 + m10 / slope if slope > 0 else np.inf
    g2_ok = m10 > 0 and m15 > 0
    gates["G2"] = GateResult(
        "G2", "pass" if g2_ok else "fail",
        {"mean_ret_1x": m10, "mean_ret_1.5x": float(m15), "mean_ret_2x": float(m20),
         "mean_ret_optimistic": float(mopt), "breakeven_cost_mult": float(be)}, notes,
    )  # fmt: skip
    S.update(g2_ok=g2_ok, breakeven_cost_mult=float(be), thin=ev.n_trades < g2c["min_trades"])

    if not (S["g1_ok"] and g2_ok):
        # nothing downstream can rescue a leak or a cost failure; stop here
        verdict = decide(S, cfg)
        return _report(c, cfg, gates, S, verdict, ev.daily)

    # ---------------------------------------------------------------- G4 generalisation
    # (runs before G3 so that every configuration in the search is counted as a trial)
    g4c = cfg["g4_generalisation"]
    if c.grid:
        g4, median_oos = _g4_generalisation(c, provider, ledger, dh, ppy, g4c, max_grid, seed)
        S.update(has_grid=True, pbo=g4.metrics["pbo"], median_oos_sr=median_oos,
                 oos_neg_share=g4.metrics["oos_negative_share"])  # fmt: skip
    else:
        g4 = GateResult("G4", "n/a", {}, ["no parameters were fitted or selected"])
        median_oos = sr_ann
        S.update(has_grid=False, pbo=None, median_oos_sr=sr_ann)

    # ---------------------------------------------------------------- G3 evidence strength
    # Selection benchmark: the best of N trials is expected to show a Sharpe of about
    # sqrt(V) * E[max of N standard normals], where V is the spread of Sharpe ratios across the
    # trials. Correlated trials (variants of one idea) have a small spread, which is how their
    # overlap is accounted for: the count stays honest and the spread carries the correlation.
    st = stats.sharpe_stats(ev.ret)
    n_total = ledger.count(c.mission)
    n_used = float(n_total)
    var_null = stats.sharpe_variance(0.0, st.T, st.skew, st.kurt, st.rho)
    M_led = ledger.returns_matrix(c.mission) if n_total >= 2 else None
    n_eff = float(n_total)
    avg_corr = 0.0
    if M_led is not None and M_led.shape[1] >= 2:
        n_eff = float(np.clip(stats.effective_trials(M_led), 1.0, n_total))
        C = np.corrcoef(M_led, rowvar=False)
        k = C.shape[0]
        avg_corr = float(np.clip((np.nansum(C) - k) / (k * (k - 1)), 0.0, 0.999))
    sr_vals = ledger.sharpe_values(c.mission)
    if len(sr_vals) >= 5:
        var_trials = float(np.var(sr_vals, ddof=1))
    else:
        var_trials = float(var_null * (1.0 - avg_corr))
    if c.n_trials_override is not None:
        n_used, var_trials = float(c.n_trials_override), float(var_null)
    dsr = float(stats.dsr(st, n_used, var_trials))
    psr0 = float(stats.psr(st.sr, 0.0, st.T, st.skew, st.kurt, st.rho))
    trim = float(stats.trimmed_sharpe(ev.ret, cfg["g3_evidence"]["trim_frac"]))
    mtrl = float(stats.min_trl(st.sr, 0.0, st.skew, st.kurt, st.rho))
    gates["G3"] = GateResult(
        "G3", "pass" if dsr >= cfg["g3_evidence"]["grade_c"] else "fail",
        {"sharpe_annual": sr_ann, "sharpe_se_annual": st.se * np.sqrt(ppy), "skew": st.skew,
         "kurtosis": st.kurt, "autocorr": st.rho, "trials_logged": n_total,
         "trials_avg_corr": avg_corr, "trials_effective": n_eff, "deflated_sharpe": dsr, "psr_vs_zero": psr0,
         "trimmed_sharpe_positive": trim > 0, "min_track_record_days": mtrl},
        [] if trim > 0 else ["profit depends on the best 1% of days"],
    )  # fmt: skip
    S.update(dsr=dsr, psr0=psr0, trim_ok=trim > 0, n_eff=n_eff, sr_se_ann=st.se * np.sqrt(ppy),
             skew=st.skew, kurt=st.kurt, rho=st.rho, var_trials=var_trials, n_used=n_used,
             trials_avg_corr=avg_corr)  # fmt: skip
    gates["G4"] = g4

    # ---------------------------------------------------------------- G5 stress
    g5 = _g5_stress(c, provider, ev, cfg["g5_stress"], seed)
    gates["G5"] = g5
    S.update(g5_fails=g5.metrics["fails"], max_year_share=g5.metrics.get("max_year_share"))

    # ---------------------------------------------------------------- planning Sharpe
    # With a cross-validated grid the out-of-sample median already pays for the search inside
    # the grid, so only the number of separate searches is charged. Without one, every trial is.
    if c.n_trials_override is not None:
        n_sel, v = float(c.n_trials_override), float(var_null)
    elif c.grid:
        n_sel, v = float(ledger.n_searches(c.mission)), float(var_null)
    else:
        n_sel, v = n_used, var_trials
    emax_ann = float(stats.expected_max_sharpe(n_sel, v)) * np.sqrt(ppy)
    shrunk = max(0.0, median_oos - emax_ann)
    S.update(n_selections=float(n_sel), selection_bias_sr=emax_ann, shrunk_sr=shrunk)

    verdict = decide(S, cfg)

    # ---------------------------------------------------------------- G6 lockbox (single use)
    if open_lockbox and verdict.label == "ELIGIBLE":
        g6 = _g6_lockbox(c, provider, ledger, dh, S, ppy, st, cfg["g6_lockbox"])
        gates["G6"] = g6
        S.update(lockbox_run=True, lockbox_ok=g6.status == "pass",
                 lockbox_sr=g6.metrics.get("lockbox_sharpe"),
                 lockbox_lower=g6.metrics.get("lower_bound"))  # fmt: skip
        verdict = decide(S, cfg)
    else:
        gates["G6"] = GateResult("G6", "n/a", {}, ["lockbox not opened"])
    return _report(c, cfg, gates, S, verdict, ev.daily)


def _report(c: Candidate, cfg: dict, gates, S, verdict, daily: Daily | None = None) -> Report:
    return Report(
        name=c.name, mission=c.mission, strategy=c.strategy.name, params=c.params,
        symbols=c.symbols, freq=c.freq, config_hash=c.config_hash,
        standard_version=str(cfg.get("version", "?")), gates=gates, stats=S, verdict=verdict,
        created=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        daily=daily,
    )  # fmt: skip


# ---------------------------------------------------------------------------------------------
def _g1_integrity(c, provider, ev: Evaluation, sr_ann, ppy, g1c, seed) -> GateResult:
    notes: list[str] = []
    metrics: dict = {}
    ok = True
    rng = np.random.default_rng(seed + 101)

    # (a) causality: signals up to bar k must not change when everything after k is removed
    causal = True
    members = getattr(c.strategy, "members", None)
    parts = ([(m, p, f or c.freq) for m, p, _w, f in members] if members
             else [(c.strategy, c.params, c.freq)])  # fmt: skip
    for strat, sparams, sfreq in parts:
        for sym in c.symbols[:3]:
            md = provider.dev(sym, sfreq)
            n = len(md.bars)
            if n < 200:
                continue
            ctx = Context(md.inst, md.q2a, aux=md.aux)
            full = strat.signals(md.bars, sparams, ctx)
            for k in sorted(rng.integers(n // 2, n - 1, size=g1c["causality_cuts"])):
                k = int(k)
                mdk = md.truncated(k)
                part = strat.signals(mdk.bars, sparams, Context(mdk.inst, mdk.q2a, aux=mdk.aux))
                same, why = _signals_equal(full, part, k)
                if not same:
                    causal = False
                    notes.append(f"look-ahead in {strat.name} on {sym}: {why}")
                    break
            if not causal:
                break
        if not causal:
            break
    metrics["causal"] = causal
    ok &= causal

    # (b) determinism
    ev2 = evaluate(c.strategy, c.params, c.symbols, c.freq, provider, ExecConfig())
    det = np.array_equal(ev.ret, ev2.ret)
    metrics["deterministic"] = det
    if not det:
        notes.append("two identical runs gave different results")
    ok &= det

    # (c) surrogate-market placebo: no directional predictability, so no edge should appear
    n_pl = int(g1c.get("placebo_runs", 20))
    if n_pl > 0:
        pl = np.empty(n_pl)
        for i in range(n_pl):
            s = seed * 1000 + i
            evp = evaluate(c.strategy, c.params, c.symbols, c.freq, provider, ExecConfig(),
                           transform=lambda md, s=s: surrogate_market(md, s))  # fmt: skip
            pl[i] = _ann_sharpe(evp.ret, ppy)
        metrics["placebo_mean_sr"] = float(pl.mean())
        metrics["placebo_max_sr"] = float(pl.max())
        metrics["timing_p"] = float((1 + np.sum(pl >= sr_ann)) / (1 + n_pl))
        if pl.mean() > g1c["placebo_max_sharpe"]:
            ok = False
            notes.append(
                f"earns Sharpe {pl.mean():.2f} on markets with no predictability: leak or bug"
            )

    # (d) too good to be true
    if sr_ann > g1c["leak_tripwire_sharpe"] and not c.leak_audit_cleared:
        ok = False
        notes.append(
            f"net Sharpe {sr_ann:.1f} exceeds {g1c['leak_tripwire_sharpe']}: "
            "manual leak audit required before this can pass"
        )
    metrics["tripwire"] = sr_ann > g1c["leak_tripwire_sharpe"]
    return GateResult("G1", "pass" if ok else "fail", metrics, notes)


def _g4_generalisation(c, provider, ledger, dh, ppy, g4c, max_grid, seed):
    configs = _grid_configs(c.params, c.grid, max_grid, seed)
    gid = _grid_id(c.grid)
    evs = []
    for p in configs:
        e = evaluate(c.strategy, p, c.symbols, c.freq, provider, ExecConfig())
        ledger.log(mission=c.mission, strategy=c.strategy.name, params=p, symbols=c.symbols,
                   freq=c.freq, data_hash=dh, daily=e.daily, n_trades=e.n_trades, kind="grid",
                   grid_id=gid)  # fmt: skip
        evs.append(e)
    days = np.unique(np.concatenate([e.daily.day for e in evs]))
    M = np.zeros((len(days), len(evs)))
    for j, e in enumerate(evs):
        M[np.searchsorted(days, e.daily.day), j] = e.daily.ret
    T = len(days)
    pbo = stats.pbo_cscv(M, n_splits=16)
    splits = cv.cpcv_splits(T, g4c["cpcv_groups"], g4c["cpcv_test_groups"], purge=0,
                            embargo=g4c["embargo_days"])  # fmt: skip
    oos = []
    for split in splits:
        tr, te = split[0], split[1]
        mu = M[tr].mean(axis=0)
        sd = M[tr].std(axis=0, ddof=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            sr_tr = np.where(sd > 0, mu / sd, -np.inf)
        best = int(np.argmax(sr_tr))
        oos.append(_ann_sharpe(M[te, best], ppy))
    oos = np.array(oos)
    median_oos = float(np.median(oos))
    status = "pass"
    notes = []
    if pbo.pbo > g4c["pbo_max"] or median_oos <= 0:
        status = "fail"
        notes.append("the best in-sample configuration does not hold up out of sample")
    elif pbo.pbo > g4c["pbo_good"]:
        status = "warn"
        notes.append("marginal probability of backtest overfitting")
    return (
        GateResult(
            "G4", status,
            {"configs": len(configs), "pbo": float(pbo.pbo), "median_oos_sharpe": median_oos,
             "oos_sharpe_p10": float(np.quantile(oos, 0.10)),
             "oos_sharpe_p90": float(np.quantile(oos, 0.90)),
             "oos_negative_share": float(np.mean(oos <= 0)), "cpcv_splits": len(splits)}, notes,
        ),
        median_oos,
    )  # fmt: skip


def _g5_stress(c, provider, ev: Evaluation, g5c, seed) -> GateResult:
    metrics: dict = {}
    notes: list[str] = []
    fails = 0

    # (a) concentration in time
    d = ev.daily.day.astype("datetime64[D]")
    years = d.astype("datetime64[Y]").astype(int)
    total = ev.ret.sum()
    uy = np.unique(years)
    if len(uy) >= g5c.get("min_years", 5) and total > 0:
        by = np.array([ev.ret[years == y].sum() for y in uy])
        share = float(by.max() / total)
        metrics["max_year_share"] = share
        metrics["positive_years"] = f"{int((by > 0).sum())}/{len(uy)}"
        if share > g5c["max_year_share"]:
            fails += 1
            notes.append(f"one year supplies {share:.0%} of the profit")

    # (b) execution stress
    def run(**kw) -> float:
        e = evaluate(c.strategy, c.params, c.symbols, c.freq, provider, ExecConfig(**kw))
        return float(e.ret.mean())

    stress = {
        "delay": run(delay_bars=g5c["delay_bars"]),
        "slippage": run(slippage_mult=g5c["slippage_mult"]),
        "missed_trades": run(skip_prob=g5c["skip_prob"], seed=seed + 7),
    }
    for k, m in stress.items():
        metrics[f"mean_ret_{k}"] = m
        if m <= 0:
            fails += 1
            notes.append(f"unprofitable under the {k.replace('_', ' ')} stress")

    # (c) parameter neighbourhood: diagnostic; only a sign flip counts
    if c.strategy.tunable is not None:
        keys = list(c.strategy.tunable)
    elif c.grid:
        keys = sorted(c.grid)
    else:
        keys = [k for k in sorted(c.params) if k != "ann_vol"]
    flips = []
    worst = np.inf
    base = ev.ret.mean()
    for label, p in _neighbours(c.params, keys, g5c["param_shift"]):
        try:
            m = float(evaluate(c.strategy, p, c.symbols, c.freq, provider, ExecConfig()).ret.mean())
        except Exception:  # a perturbed value can be invalid for the strategy; skip it
            continue
        worst = min(worst, m / base if base > 0 else np.inf)
        if m <= 0:
            flips.append(label)
    if flips:
        fails += 1
        notes.append("sign flips under a small parameter change: " + ", ".join(flips[:4]))
    metrics["worst_neighbour_ratio"] = None if not np.isfinite(worst) else float(worst)
    metrics["fails"] = fails
    return GateResult("G5", "pass" if fails == 0 else "warn", metrics, notes)


def _g6_lockbox(c, provider, ledger: Ledger, dh, S, ppy, st, g6c) -> GateResult:
    book = LockboxBook(ledger)
    prior = book.get(c.config_hash)
    if prior is not None:
        return GateResult("G6", prior["status"], prior["metrics"],
                          ["lockbox already used for this configuration; earlier result reused"])  # fmt: skip
    token = provider.unlock(c.symbols, c.config_hash, f"G6 for {c.name} ({c.mission})")
    ev = evaluate(c.strategy, c.params, c.symbols, c.freq, provider, ExecConfig(),
                  lockbox_token=token)  # fmt: skip
    T = len(ev.ret)
    sr_lock = _ann_sharpe(ev.ret, ppy)
    mu = S["shrunk_sr"]  # what we expect before the implementation haircut
    var_lock = stats.sharpe_variance(mu / np.sqrt(ppy), max(T, 2), st.skew, st.kurt, st.rho) * ppy
    se = float(np.sqrt(var_lock + (st.se**2) * ppy))
    z = float(norm.ppf(0.5 + g6c["interval"] / 2))
    lower = mu - z * se
    ok = T >= 20 and sr_lock > 0 and sr_lock >= lower
    notes = []
    if T < 20:
        notes.append("lockbox period too short to judge")
    elif sr_lock <= 0:
        notes.append("lost money in the lockbox period")
    elif sr_lock < lower:
        notes.append("lockbox result is below what development results predicted")
    metrics = {"lockbox_days": T, "lockbox_trades": ev.n_trades, "lockbox_sharpe": sr_lock,
               "expected_sharpe": mu, "lower_bound": float(lower),
               "uses_in_mission": book.count(c.mission) + 1}  # fmt: skip
    res = GateResult("G6", "pass" if ok else "fail", metrics, notes)
    book.put(c.config_hash, c.mission, res)
    # a look at the lockbox is itself a trial against that period
    ledger.log(mission=c.mission, strategy=c.strategy.name + "@lockbox", params=c.params,
               symbols=c.symbols, freq=c.freq, data_hash=dh, daily=ev.daily,
               n_trades=ev.n_trades, kind="lockbox")  # fmt: skip
    return res


class LockboxBook:
    """One lockbox result per frozen configuration; a second request returns the first result."""

    def __init__(self, ledger: Ledger):
        self.ledger = ledger
        self._mem: dict[str, dict] = getattr(ledger, "_lockbox_mem", {})
        ledger._lockbox_mem = self._mem
        self.path: Path | None = None if ledger.in_memory else ledger.root / "lockbox_results.jsonl"
        if self.path is not None and self.path.exists() and not self._mem:
            for line in open(self.path):
                if line.strip():
                    row = json.loads(line)
                    self._mem[row["config_hash"]] = row

    def get(self, chash: str) -> dict | None:
        return self._mem.get(chash)

    def count(self, mission: str) -> int:
        return sum(1 for r in self._mem.values() if r["mission"] == mission)

    def put(self, chash: str, mission: str, res: GateResult) -> None:
        row = {"config_hash": chash, "mission": mission, "status": res.status,
               "metrics": json.loads(json.dumps(res.metrics, default=_json_default)),
               "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}  # fmt: skip
        self._mem[chash] = row
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a") as f:
                f.write(json.dumps(row) + "\n")


# ---------------------------------------------------------------------------------------------
def decide(S: dict, cfg: dict) -> Verdict:
    """Turn raw statistics into a verdict. Pure function of (statistics, thresholds)."""
    reasons: list[str] = []
    if not S.get("g1_ok", False):
        return Verdict("REJECT", "F", 0.0, ["failed integrity checks (G1)"])
    if not S.get("g2_ok", False):
        return Verdict("REJECT", "F", 0.0, ["edge does not survive realistic costs (G2)"])
    if S.get("thin", False):
        return Verdict("PARK", "F", 0.0, ["too few trades to judge"])

    g3 = cfg["g3_evidence"]
    dsr = S["dsr"]
    level = (
        3
        if dsr >= g3["grade_a"]
        else 2
        if dsr >= g3["grade_b"]
        else 1
        if dsr >= g3["grade_c"]
        else 0
    )
    if level == 0:
        if S["psr0"] >= g3.get("park_psr", 0.90):
            return Verdict("PARK", "F", 0.0, [
                "looks profitable alone but not after allowing for the number of trials "
                "or the length of history; needs more evidence"])  # fmt: skip
        return Verdict("REJECT", "F", 0.0, ["no statistical evidence of an edge (G3)"])
    if not S.get("trim_ok", True):
        level -= 1
        reasons.append("downgraded: profit depends on a handful of best days")

    g4 = cfg["g4_generalisation"]
    if S.get("has_grid"):
        if S["pbo"] > g4["pbo_max"] or S["median_oos_sr"] <= 0:
            return Verdict("REJECT", "F", 0.0, ["selected parameters fail out of sample (G4)"])
        if S["pbo"] > g4["pbo_good"]:
            level -= 1
            reasons.append("downgraded: marginal overfitting probability")

    fails = int(S.get("g5_fails", 0))
    if fails:
        level -= fails
        reasons.append(f"downgraded: {fails} stress failure(s) (G5)")

    haircut = cfg["planning"]["implementation_haircut"]
    planning = float(S.get("shrunk_sr", 0.0) * (1.0 - haircut))
    if level <= 0:
        return Verdict("PARK", "F", planning, reasons + ["evidence too weak after downgrades"])
    if planning <= 0:
        return Verdict("PARK", GRADES[level], 0.0,
                       reasons + ["nothing left after removing selection bias"])  # fmt: skip
    grade = GRADES[level]
    if not S.get("lockbox_run"):
        return Verdict(
            "ELIGIBLE", grade, planning, reasons + ["passed development gates; lockbox not opened"]
        )
    if not S.get("lockbox_ok"):
        return Verdict("PARK", grade, planning, reasons + ["failed the lockbox (G6)"])
    return Verdict("CORE" if grade == "A" else "COMPONENT", grade, planning, reasons)


# ---------------------------------------------------------------------------------------------
def render(r: Report) -> str:
    """Markdown verdict report."""
    v = r.verdict
    L = [
        f"# Verdict: {r.name}",
        "",
        f"**{v.label}** (grade {v.grade}), planning Sharpe **{v.planning_sharpe:.2f}**",
        "",
        f"- Mission: `{r.mission}`  |  Strategy: `{r.strategy}`  |  Config: `{r.config_hash}`",
        f"- Instruments: {', '.join(r.symbols)}  |  Bars: {r.freq}",
        f"- Parameters: `{json.dumps(r.params, default=_json_default)}`",
        f"- Standard: RVS-{r.standard_version}  |  Run: {r.created}",
        "",
    ]
    if v.reasons:
        L += ["**Why:**", ""] + [f"- {x}" for x in v.reasons] + [""]
    L += ["| Gate | Result | Key numbers | Notes |", "|---|---|---|---|"]
    for g in ("G1", "G2", "G3", "G4", "G5", "G6"):
        if g not in r.gates:
            L.append(f"| {g} | not run | | stopped at an earlier hard gate |")
            continue
        gr = r.gates[g]
        nums = "; ".join(f"{k}={_fmt(val)}" for k, val in gr.metrics.items())
        L.append(f"| {g} | {gr.status} | {nums} | {'; '.join(gr.notes)} |")
    s = r.stats
    L += [
        "",
        f"History: {s.get('n_days', 0)} trading days, {s.get('n_trades', 0)} trades. "
        f"Net annual Sharpe {s.get('sr_ann', 0):.2f}.",
    ]
    return "\n".join(L) + "\n"


def _fmt(v) -> str:
    if isinstance(v, bool) or v is None:
        return str(v)
    if isinstance(v, float | np.floating):
        return f"{v:.4g}"
    return str(v)


def save_report(r: Report, root: Path | None = None) -> Path:
    from rizalgo.core.config import missions_dir, registry_dir

    d = (root or missions_dir()) / r.mission / "verdicts"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{r.name}.md"
    p.write_text(render(r))
    (d / f"{r.name}.json").write_text(r.to_json())
    if r.daily is not None:
        np.savez_compressed(d / f"{r.name}.npz", day=r.daily.day, ret=r.daily.ret,
                            low=r.daily.low, high=r.daily.high)  # fmt: skip
    if root is None:
        reg = registry_dir()
        reg.mkdir(parents=True, exist_ok=True)
        with open(reg / "verdicts.jsonl", "a") as f:
            f.write(json.dumps({"ts": r.created, "mission": r.mission, "name": r.name,
                                "config_hash": r.config_hash, "label": r.verdict.label,
                                "grade": r.verdict.grade,
                                "planning_sharpe": r.verdict.planning_sharpe,
                                "standard": r.standard_version}) + "\n")  # fmt: skip
    return p


# =============================================================================================
# Holdout path: explore freely on a discovery period, judge on a confirmation window
# =============================================================================================
@dataclass
class Holdout:
    """A confirmation window that the search never saw.

    ``looks`` is the mission's declared budget of confirmation looks. It is the multiplicity
    charged in G3, whatever the number of configurations explored on discovery data, because
    the confirmation window was untouched by that exploration.
    """

    start_ns: int
    looks: int
    # Judge the edge net of the strategy's own average exposure, so that simply being long a
    # rising asset (or short a falling one) is not counted. What remains is timing.
    net_of_exposure: bool = True


def _window(daily: Daily, start_ns: int, roll_hour: int = 22) -> np.ndarray:
    first_day = (start_ns - roll_hour * 3600 * 1_000_000_000) // 86_400_000_000_000 + 1
    return daily.day >= first_day


def _first_day(start_ns: int, roll_hour: int = 22) -> int:
    return (start_ns - roll_hour * 3600 * 1_000_000_000) // 86_400_000_000_000 + 1


def run_holdout_gauntlet(
    c: Candidate,
    provider: Provider,
    ledger: Ledger,
    holdout: Holdout,
    cfg: dict | None = None,
    *,
    open_lockbox: bool = False,
    seed: int = 0,
) -> Report:
    """RVS-1 for a candidate chosen on discovery data only.

    Integrity (G1) is checked on all development data. Costs (G2), evidence (G3) and stress
    (G5) are judged on the confirmation window alone. G4 does not apply: the confirmation
    window is the out-of-sample test. With a benchmark, G3 and the lockbox are judged on
    returns net of the strategy's average exposure, so holding the asset is not counted as an
    edge: only its timing is.
    """
    cfg = cfg or validation_config()
    gates: dict[str, GateResult] = {}
    S: dict = {"holdout": True}
    dh = provider.data_hash(c.symbols)

    def run(exec_cfg: ExecConfig | None = None, params: dict | None = None) -> Evaluation:
        return evaluate(c.strategy, params or c.params, c.symbols, c.freq, provider, exec_cfg)

    ev = run()
    ledger.log(mission=c.mission, strategy=c.strategy.name, params=c.params, symbols=c.symbols,
               freq=c.freq, data_hash=dh, daily=ev.daily, n_trades=ev.n_trades,
               kind="confirmation")  # fmt: skip
    ppy = stats.periods_per_year(ev.daily.day) if len(ev.daily.day) > 30 else 252.0
    w = _window(ev.daily, holdout.start_ns)
    r_w = ev.ret[w]
    n_tr_w = int(ev.daily.n_trades[w].sum()) if ev.daily.n_trades is not None else ev.n_trades
    sr_full = _ann_sharpe(ev.ret, ppy)
    S.update(n_days=int(w.sum()), n_trades=n_tr_w, ppy=ppy, sr_ann=_ann_sharpe(r_w, ppy),
             sr_full_dev=sr_full, mean_ret=float(r_w.mean()) if len(r_w) else 0.0)  # fmt: skip

    def wmean(e: Evaluation) -> float:
        m = _window(e.daily, holdout.start_ns)
        return float(e.ret[m].mean()) if m.any() else 0.0

    # ---- G1 on everything
    g1 = _g1_integrity(c, provider, ev, sr_full, ppy, cfg["g1_integrity"], seed)
    gates["G1"] = g1
    S.update(g1_ok=g1.status == "pass", placebo_mean_sr=g1.metrics.get("placebo_mean_sr"),
             timing_p=g1.metrics.get("timing_p"))  # fmt: skip

    # ---- G2 on the confirmation window
    g2c = cfg["g2_costs"]
    m10 = S["mean_ret"]
    m15 = wmean(run(ExecConfig(cost_mult=g2c["hard_cost_mult"])))
    m20 = wmean(run(ExecConfig(cost_mult=g2c["report_cost_mult"])))
    mopt = wmean(run(ExecConfig(pessimistic=False)))
    notes = []
    if m10 <= 0:
        notes.append("not profitable after modelled costs in the confirmation window")
    elif m15 <= 0:
        notes.append(f"profit disappears at {g2c['hard_cost_mult']}x costs")
    if m10 <= 0 < mopt:
        notes.append("result depends on intrabar ordering; rerun on finer data")
    be = 0.0
    if m10 > 0:
        slope = (m10 - m20) / (g2c["report_cost_mult"] - 1.0)
        be = 1.0 + m10 / slope if slope > 0 else np.inf
    g2_ok = m10 > 0 and m15 > 0
    gates["G2"] = GateResult(
        "G2", "pass" if g2_ok else "fail",
        {"mean_ret_1x": m10, "mean_ret_1.5x": m15, "mean_ret_2x": m20,
         "mean_ret_optimistic": mopt, "breakeven_cost_mult": float(be)}, notes,
    )  # fmt: skip
    S.update(g2_ok=g2_ok, breakeven_cost_mult=float(be), thin=n_tr_w < g2c["min_trades"])
    if not (S["g1_ok"] and g2_ok) or len(r_w) < 60:
        if len(r_w) < 60:
            S["thin"] = True
        return _report(c, cfg, gates, S, decide(S, cfg), ev.daily)

    # ---- what holding at the strategy's average exposure would have earned in the window
    fd = _first_day(holdout.start_ns)
    static_w = np.zeros(len(r_w))
    avg_expo = 0.0
    if holdout.net_of_exposure:
        static_w = ev.static_return(lambda d: d >= fd)[w]
        avg_expo = float(np.mean([e[1][e[0] >= fd].mean() for e in ev.exposure.values()
                                  if (e[0] >= fd).any()] or [0.0]))  # fmt: skip
    # Take out the AVERAGE static return, not its daily path. Netting the path leaves a
    # residual with almost no variance for a near-static strategy, and a meaningless Sharpe.
    # Removing the mean keeps the strategy's own risk in the denominator: the result is the
    # part of its Sharpe that timing contributed.
    e_w = r_w - (float(static_w.mean()) if len(static_w) else 0.0)

    # ---- G3 on the confirmation window, charged for the confirmation budget only
    st = stats.sharpe_stats(e_w)
    var_null = float(stats.sharpe_variance(0.0, st.T, st.skew, st.kurt, st.rho))
    looks = float(max(1, holdout.looks))
    dsr = float(stats.dsr(st, looks, var_null))
    psr0 = float(stats.psr(st.sr, 0.0, st.T, st.skew, st.kurt, st.rho))
    trim = float(stats.trimmed_sharpe(e_w, cfg["g3_evidence"]["trim_frac"]))
    sr_e = _ann_sharpe(e_w, ppy)
    gates["G3"] = GateResult(
        "G3", "pass" if dsr >= cfg["g3_evidence"]["grade_c"] else "fail",
        {"window_days": int(len(e_w)), "sharpe_annual_raw": S["sr_ann"],
         "average_exposure": avg_expo, "sharpe_annual_timing_only": sr_e,
         "static_return_annual": float(static_w.mean() * ppy),
         "timing_return_annual": float(e_w.mean() * ppy),
         "sharpe_se_annual": st.se * np.sqrt(ppy),
         "confirmation_looks_charged": looks, "deflated_sharpe": dsr, "psr_vs_zero": psr0,
         "trimmed_sharpe_positive": trim > 0},
        [] if trim > 0 else ["profit depends on the best 1% of days"],
    )  # fmt: skip
    S.update(dsr=dsr, psr0=psr0, trim_ok=trim > 0, n_used=looks, avg_exposure=avg_expo,
             sr_resid=sr_e,
             sr_se_ann=st.se * np.sqrt(ppy), has_grid=False, pbo=None, median_oos_sr=sr_e)  # fmt: skip
    gates["G4"] = GateResult("G4", "n/a", {}, [
        "selection used discovery data only; the confirmation window is the out-of-sample test"])  # fmt: skip

    # ---- G5 on the confirmation window
    g5c = cfg["g5_stress"]
    fails, metrics5, notes5 = 0, {}, []
    for k, kw in (("delay", {"delay_bars": g5c["delay_bars"]}),
                  ("slippage", {"slippage_mult": g5c["slippage_mult"]}),
                  ("missed_trades", {"skip_prob": g5c["skip_prob"], "seed": seed + 7})):  # fmt: skip
        m = wmean(run(ExecConfig(**kw)))
        metrics5[f"mean_ret_{k}"] = m
        if m <= 0:
            fails += 1
            notes5.append(f"unprofitable under the {k.replace('_', ' ')} stress")
    if c.strategy.tunable is not None:
        keys = list(c.strategy.tunable)
    else:
        keys = [k for k in sorted(c.params) if k != "ann_vol"]
    flips = []
    for label, p in _neighbours(c.params, keys, g5c["param_shift"]):
        try:
            if wmean(run(params=p)) <= 0:
                flips.append(label)
        except Exception:  # a perturbed value can be invalid for the strategy
            continue
    if flips:
        fails += 1
        notes5.append("sign flips under a small parameter change: " + ", ".join(flips[:4]))
    metrics5["fails"] = fails
    gates["G5"] = GateResult("G5", "pass" if fails == 0 else "warn", metrics5, notes5)
    S.update(g5_fails=fails)

    emax_ann = float(stats.expected_max_sharpe(looks, var_null)) * np.sqrt(ppy)
    S.update(n_selections=looks, selection_bias_sr=emax_ann, shrunk_sr=max(0.0, sr_e - emax_ann))
    verdict = decide(S, cfg)

    # ---- G6 lockbox, net of the same benchmark exposure
    if open_lockbox and verdict.label == "ELIGIBLE":
        book = LockboxBook(ledger)
        prior = book.get(c.config_hash)
        if prior is not None:
            g6 = GateResult("G6", prior["status"], prior["metrics"],
                            ["lockbox already used for this configuration; earlier result reused"])  # fmt: skip
        else:
            token = provider.unlock(c.symbols, c.config_hash, f"G6 for {c.name} ({c.mission})")
            lb = evaluate(c.strategy, c.params, c.symbols, c.freq, provider, lockbox_token=token)
            e_lb = lb.ret
            if holdout.net_of_exposure:
                e_lb = lb.ret - float(lb.static_return().mean())
            T = len(e_lb)
            sr_lock = _ann_sharpe(e_lb, ppy)
            mu = S["shrunk_sr"]
            var_lock = (
                stats.sharpe_variance(mu / np.sqrt(ppy), max(T, 2), st.skew, st.kurt, st.rho) * ppy
            )
            se = float(np.sqrt(var_lock + (st.se**2) * ppy))
            lower = mu - float(norm.ppf(0.5 + cfg["g6_lockbox"]["interval"] / 2)) * se
            ok = T >= 20 and sr_lock > 0 and sr_lock >= lower
            n6 = []
            if T < 20:
                n6.append("lockbox period too short to judge")
            elif sr_lock <= 0:
                n6.append("lost money in the lockbox period (net of average exposure)")
            elif sr_lock < lower:
                n6.append("lockbox result is below what the confirmation window predicted")
            g6 = GateResult("G6", "pass" if ok else "fail",
                            {"lockbox_days": T, "lockbox_trades": lb.n_trades,
                             "lockbox_sharpe": sr_lock, "lockbox_sharpe_raw": _ann_sharpe(lb.ret, ppy),
                             "expected_sharpe": mu, "lower_bound": float(lower),
                             "uses_in_mission": book.count(c.mission) + 1}, n6)  # fmt: skip
            book.put(c.config_hash, c.mission, g6)
            ledger.log(mission=c.mission, strategy=c.strategy.name + "@lockbox", params=c.params,
                       symbols=c.symbols, freq=c.freq, data_hash=dh, daily=lb.daily,
                       n_trades=lb.n_trades, kind="lockbox")  # fmt: skip
        gates["G6"] = g6
        S.update(lockbox_run=True, lockbox_ok=g6.status == "pass",
                 lockbox_sr=g6.metrics.get("lockbox_sharpe"),
                 lockbox_lower=g6.metrics.get("lower_bound"))  # fmt: skip
        verdict = decide(S, cfg)
    else:
        gates["G6"] = GateResult("G6", "n/a", {}, ["lockbox not opened"])
    return _report(c, cfg, gates, S, verdict, ev.daily)
