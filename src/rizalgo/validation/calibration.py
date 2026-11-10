"""Mission M0: measure RVS-1's error rates on strategies whose truth is known.

Four test sets:
  null     random-entry strategies on real prices with real costs      (truth: no edge)
  mined    the best of many random strategies, as a data-miner would   (truth: fluke)
  planted  strategies following an external signal with a known edge   (truth: real edge)
  leak     strategies that use information from the future             (truth: invalid)

Real price history from the development period supplies the market; the last 20% of each
synthetic world plays the lockbox. The real lockbox is never touched.
"""

from __future__ import annotations

import itertools
import time
from dataclasses import dataclass

import numpy as np

from rizalgo.core.types import FREQ_SECONDS, BarData, CostModel, Signals
from rizalgo.features.rolling import rolling_mean, rolling_std
from rizalgo.strategies.base import (
    Context,
    Strategy,
    hold_direction,
    positions_to_signals,
    vol_target_units,
)
from rizalgo.validation.evaluate import MarketData, MemoryProvider, evaluate, surrogate_market
from rizalgo.validation.gauntlet import (
    Candidate,
    Holdout,
    decide,
    run_gauntlet,
    run_holdout_gauntlet,
)
from rizalgo.validation.ledger import Ledger

NS_DAY = 86_400_000_000_000


# ------------------------------------------------------------------------------- strategies
class RandomEntry(Strategy):
    """Enters in a random direction at random times and holds for a fixed number of bars."""

    name = "random_entry"
    defaults = {"seed": 0, "hold": 16, "per_day": 1.0, "ann_vol": 0.10}
    tunable = ["hold"]

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        hold = int(params["hold"])
        # randomness is tied to the bar's timestamp, so truncating the sample cannot change it
        bar_ns = FREQ_SECONDS[bars.freq] * 1_000_000_000
        slot = bars.ts // (hold * bar_ns)
        h = _hash64(slot.astype(np.uint64) + np.uint64(int(params["seed"]) * 1_000_003 + 17))
        u = (h >> np.uint64(11)).astype(np.float64) / 9007199254740992.0
        bars_per_day = max(1.0, 86_400e9 / bar_ns)
        p_enter = min(1.0, params["per_day"] * hold / bars_per_day)
        active = u < p_enter
        side = np.where((h & np.uint64(1)) == 0, 1.0, -1.0)
        d = np.where(active, side, 0.0)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


def _hash64(x: np.ndarray) -> np.ndarray:
    """SplitMix64 finaliser: a stateless, well-mixed hash of each element."""
    with np.errstate(over="ignore"):
        z = x + np.uint64(0x9E3779B97F4A7C15)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return z ^ (z >> np.uint64(31))


class AuxSignal(Strategy):
    """Follows an external point-in-time signal (-1/0/+1) supplied in ``ctx.aux['signal']``."""

    name = "aux_signal"
    defaults = {"ann_vol": 0.10}
    tunable = []

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        d = np.asarray(ctx.aux["signal"], dtype=np.float64)[: len(bars)]
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))


class LeakNextClose(Strategy):
    """Planted leak: trades in the direction of the NEXT bar's move."""

    name = "leak_next_close"
    defaults = {"ann_vol": 0.10, "every": 8}
    tunable = []

    def signals(self, bars, params, ctx):
        c = bars.mid_c
        fut = np.zeros(len(c))
        k = int(params["every"])
        fut[:-k] = np.sign(c[k:] - c[:-k])
        d = np.repeat(fut[::k], k)[: len(c)]
        return positions_to_signals(
            hold_direction(d, vol_target_units(bars, ctx, params["ann_vol"]))
        )


class LeakFullSampleZ(Strategy):
    """Planted leak: normalises with the mean and standard deviation of the whole sample."""

    name = "leak_fullsample_z"
    defaults = {"ann_vol": 0.10, "k": 1.0}
    tunable = []

    def signals(self, bars, params, ctx):
        c = np.log(bars.mid_c)
        z = (c - c.mean()) / c.std()
        d = np.where(z > params["k"], -1.0, np.where(z < -params["k"], 1.0, 0.0))
        return positions_to_signals(
            hold_direction(d, vol_target_units(bars, ctx, params["ann_vol"]))
        )


class LeakCenteredMA(Strategy):
    """Planted leak: a moving average centred on the current bar (half its window is future)."""

    name = "leak_centered_ma"
    defaults = {"ann_vol": 0.10, "window": 40}
    tunable = []

    def signals(self, bars, params, ctx):
        c = bars.mid_c
        w = int(params["window"])
        ma = rolling_mean(c, w)
        centred = np.full(len(c), np.nan)
        centred[: -w // 2] = ma[w // 2 :]
        d = np.nan_to_num(np.sign(centred - c))
        return positions_to_signals(
            hold_direction(d, vol_target_units(bars, ctx, params["ann_vol"]))
        )


class LeakFutureVol(Strategy):
    """Planted leak: sizes by a volatility estimate that includes future bars."""

    name = "leak_future_vol"
    defaults = {"ann_vol": 0.10, "window": 96}
    tunable = []

    def signals(self, bars, params, ctx):
        c = bars.mid_c
        r = np.zeros(len(c))
        r[1:] = np.log(c[1:] / c[:-1])
        w = int(params["window"])
        sd = rolling_std(r, w)
        fut_sd = np.full(len(c), np.nan)
        fut_sd[:-w] = sd[w:]
        d = np.nan_to_num(np.sign(rolling_mean(r, w)))
        units = vol_target_units(bars, ctx, params["ann_vol"])
        scale = np.nan_to_num(np.nanmedian(sd) / fut_sd, nan=1.0, posinf=1.0)
        return positions_to_signals(hold_direction(d, units * np.clip(scale, 0.2, 5.0)))


LEAKS = [LeakNextClose, LeakFullSampleZ, LeakCenteredMA, LeakFutureVol]


# ------------------------------------------------------------------------------- worlds
def plant_signal(bars: BarData, hold: int, noise: float, seed: int, active: float = 0.5):
    """An external signal with a controllable edge.

    Every ``hold`` bars it predicts the direction of the next holding period from the realised
    future return plus Gaussian noise. More noise means a weaker (but still real) edge. The
    signal is data handed to the strategy, exactly like a feed from outside the price series.
    """
    n = len(bars)
    rng = np.random.default_rng(seed)
    lo = np.log(bars.mid_o)
    sig = np.zeros(n)
    starts = np.arange(0, n - hold - 2, hold)
    fwd = lo[starts + 1 + hold] - lo[starts + 1]
    # Scale by LOCAL volatility so the signal is equally informative in calm and wild periods.
    # Without this the edge would be concentrated in high-volatility stretches and the "true
    # Sharpe" of a short window could be far from the long-run figure.
    r = np.zeros(n)
    r[1:] = np.diff(np.log(bars.mid_c))
    w = max(hold * 4, int(20 * 86_400 / FREQ_SECONDS[bars.freq]))
    local = rolling_std(r, w)[np.minimum(starts + hold, n - 1)] * np.sqrt(hold)
    fallback = fwd.std() if fwd.std() > 0 else 1.0
    local = np.where(np.isfinite(local) & (local > 0), local, fallback)
    z = fwd / local + noise * rng.standard_normal(len(starts))
    on = rng.random(len(starts)) < active
    val = np.where(on, np.sign(z), 0.0)
    for s, v in zip(starts, val, strict=True):
        sig[s : s + hold] = v
    return sig


def window(md: MarketData, years: float, seed: int, ppy_days: float = 365.25) -> MarketData:
    """A random contiguous slice of ``years`` length (the whole thing if it is shorter)."""
    ts = md.bars.ts
    span = int(years * ppy_days * NS_DAY)
    if ts[-1] - ts[0] <= span:
        return md
    rng = np.random.default_rng(seed)
    t0 = ts[0] + int(rng.integers(0, ts[-1] - ts[0] - span))
    a, b = np.searchsorted(ts, [t0, t0 + span])
    aux = {
        k: (v[a:b] if isinstance(v, np.ndarray) and len(v) == len(ts) else v)
        for k, v in md.aux.items()
    }
    return MarketData(md.bars.slice(int(a), int(b)), md.inst, md.costs, md.q2a[a:b], aux)


def world(md: MarketData, lockbox_frac: float = 0.2, tag: str = "cal") -> MemoryProvider:
    ts = md.bars.ts
    lb = ts[int(len(ts) * (1.0 - lockbox_frac))]
    return MemoryProvider({md.bars.symbol: md}, int(lb), tag=tag)


# ------------------------------------------------------------------------------- one case
@dataclass
class Case:
    kind: str  # null | mined | planted | leak
    symbol: str
    seed: int
    years: float = 10.0
    noise: float | None = None  # planted
    target_sr: float | None = None  # planted (label only)
    leak: int = 0  # index into LEAKS
    n_mined: int = 200
    n_trials: float | None = None  # planted: trials the researcher is assumed to have made
    costless: bool = False  # remove all trading costs, leaving only the statistical gates
    hold: int = 96  # holding period in bars for random-entry and planted strategies


def run_case(case: Case, base: MarketData, cfg: dict, hold: int | None = None) -> dict:
    """Run one calibration case through the full gauntlet, lockbox included."""
    t0 = time.time()
    hold = case.hold if hold is None else hold
    md = window(base, case.years, case.seed)
    if case.costless:
        md = MarketData(md.bars.widen_spread(0.0), md.inst, CostModel(), md.q2a, md.aux)
    sym = md.bars.symbol
    ledger = Ledger.memory()
    mission = f"cal-{case.kind}-{case.seed}"
    if case.kind in ("h_mined", "h_planted"):
        return _run_holdout_case(case, md, cfg, hold, ledger, mission, t0)
    if case.kind == "null":
        prov = world(md, tag=f"null{case.seed}")
        rng = np.random.default_rng(case.seed)
        params = {"seed": case.seed, "hold": int(rng.choice([16, 48, 96, 192, 384])),
                  "per_day": float(rng.choice([0.1, 0.25, 0.5, 1.0])), "ann_vol": 0.10}  # fmt: skip
        cand = Candidate(mission, RandomEntry(), params, [sym], md.bars.freq)
    elif case.kind == "mined":
        prov = world(md, tag=f"mined{case.seed}")
        strat = RandomEntry()
        seeds = [case.seed * 10_000 + i for i in range(case.n_mined)]
        base_p = {"hold": hold, "per_day": 1.0, "ann_vol": 0.10}
        best, best_sr = seeds[0], -np.inf
        for s in seeds:
            e = evaluate(strat, {**base_p, "seed": s}, [sym], md.bars.freq, prov)
            sd = e.ret.std()
            sr = e.ret.mean() / sd if sd > 0 else -np.inf
            if sr > best_sr:
                best, best_sr = s, sr
        cand = Candidate(mission, strat, {**base_p, "seed": best}, [sym], md.bars.freq,
                         grid={"seed": seeds})  # fmt: skip
    elif case.kind == "surrogate":
        # a real strategy, tuned on its own grid, on a market that has no predictability
        from rizalgo.strategies import library

        md = surrogate_market(md, 7_000_000 + case.seed)
        prov = world(md, tag=f"surr{case.seed}")
        pool = ["trend_ema", "donchian", "meanrev_z", "atr_trend", "time_of_day"]
        strat = library.get(pool[case.seed % len(pool)])
        keys = sorted(strat.grid)
        best_p, best_sr = strat.params(), -np.inf
        for combo in itertools.product(*(strat.grid[k] for k in keys)):
            p = strat.params(dict(zip(keys, combo, strict=True)))
            e = evaluate(strat, p, [sym], md.bars.freq, prov)
            sd = e.ret.std()
            sr = e.ret.mean() / sd if sd > 0 else -np.inf
            if sr > best_sr:
                best_p, best_sr = p, sr
        cand = Candidate(mission, strat, best_p, [sym], md.bars.freq, grid=strat.grid)
    elif case.kind == "planted":
        sig = plant_signal(md.bars, hold, float(case.noise), case.seed)
        md = MarketData(md.bars, md.inst, md.costs, md.q2a, {"signal": sig})
        prov = world(md, tag=f"planted{case.seed}")
        cand = Candidate(mission, AuxSignal(), {"ann_vol": 0.10}, [sym], md.bars.freq,
                         n_trials_override=case.n_trials)  # fmt: skip
    elif case.kind == "leak":
        prov = world(md, tag=f"leak{case.seed}")
        strat = LEAKS[case.leak]()
        cand = Candidate(mission, strat, strat.params(), [sym], md.bars.freq)
    else:
        raise ValueError(case.kind)

    rep = run_gauntlet(cand, prov, ledger, cfg, open_lockbox=False, seed=case.seed)
    S = dict(rep.stats)
    # Always collect the lockbox statistics when the development gates were survived at the
    # loosest thresholds, so thresholds can be swept afterwards without re-running anything.
    if S.get("g1_ok") and S.get("g2_ok") and not S.get("thin") and "dsr" in S:
        from rizalgo.validation import stats
        from rizalgo.validation.gauntlet import _g6_lockbox

        st = stats.sharpe_stats(evaluate(cand.strategy, cand.params, [sym], md.bars.freq, prov).ret)
        g6 = _g6_lockbox(cand, prov, ledger, "cal", S, S["ppy"], st, cfg["g6_lockbox"])
        S.update(lockbox_run=True, lockbox_ok=g6.status == "pass",
                 lockbox_sr=g6.metrics.get("lockbox_sharpe"),
                 lockbox_lower=g6.metrics.get("lower_bound"),
                 lockbox_days=g6.metrics.get("lockbox_days"))  # fmt: skip
    v = decide(S, cfg)
    S.update(kind=case.kind, symbol=sym, seed=case.seed, years=case.years, noise=case.noise,
             costless=case.costless, strategy=cand.strategy.name,
             target_sr=case.target_sr, leak=LEAKS[case.leak].name if case.kind == "leak" else None,
             n_trials=case.n_trials, label=v.label, grade=v.grade, planning=v.planning_sharpe,
             reasons="; ".join(v.reasons),
             g1_notes="; ".join(rep.gates["G1"].notes), secs=round(time.time() - t0, 2))  # fmt: skip
    return S


def _run_holdout_case(
    case: Case, md: MarketData, cfg: dict, hold: int, ledger, mission, t0
) -> dict:
    """Holdout path: select on the first 60%, confirm on the next 20%, lockbox is the last 20%."""
    sym = md.bars.symbol
    ts = md.bars.ts
    k_disc = int(len(ts) * 0.6)
    if case.kind == "h_planted":
        sig = plant_signal(md.bars, hold, float(case.noise), case.seed)
        md = MarketData(md.bars, md.inst, md.costs, md.q2a, {"signal": sig})
        cand = Candidate(mission, AuxSignal(), {"ann_vol": 0.10}, [sym], md.bars.freq)
    else:
        # the data-miner: best of many random strategies, judged on discovery data only
        disc = MemoryProvider({sym: md.truncated(k_disc)}, int(ts[k_disc - 1]) + 1, tag="disc")
        strat = RandomEntry()
        base_p = {"hold": hold, "per_day": 1.0, "ann_vol": 0.10}
        best, best_sr = case.seed * 10_000, -np.inf
        for i in range(case.n_mined):
            sd_ = case.seed * 10_000 + i
            e = evaluate(strat, {**base_p, "seed": sd_}, [sym], md.bars.freq, disc)
            sd = e.ret.std()
            sr = e.ret.mean() / sd if sd > 0 else -np.inf
            if sr > best_sr:
                best, best_sr = sd_, sr
        cand = Candidate(mission, strat, {**base_p, "seed": best}, [sym], md.bars.freq)
    prov = world(md, tag=f"{case.kind}{case.seed}")
    h = Holdout(start_ns=int(ts[k_disc]), looks=int(case.n_trials or 8))
    rep = run_holdout_gauntlet(cand, prov, ledger, h, cfg, open_lockbox=True, seed=case.seed)
    S = dict(rep.stats)
    v = rep.verdict
    S.update(kind=case.kind, symbol=sym, seed=case.seed, years=case.years, noise=case.noise,
             costless=case.costless, strategy=cand.strategy.name, target_sr=case.target_sr,
             leak=None, n_trials=case.n_trials, label=v.label, grade=v.grade,
             planning=v.planning_sharpe, reasons="; ".join(v.reasons),
             g1_notes="; ".join(rep.gates["G1"].notes), secs=round(time.time() - t0, 2))  # fmt: skip
    return S


def true_sharpe(base: MarketData, noise: float, hold: int, n_seeds: int = 12) -> float:
    """Average net annual Sharpe of the planted strategy on the full base history."""
    from rizalgo.validation import stats

    out = []
    for s in range(n_seeds):
        sig = plant_signal(base.bars, hold, noise, 90_000 + s)
        md = MarketData(base.bars, base.inst, base.costs, base.q2a, {"signal": sig})
        prov = MemoryProvider({base.bars.symbol: md}, int(base.bars.ts[-1]) + 1)
        e = evaluate(AuxSignal(), {"ann_vol": 0.10}, [base.bars.symbol], base.bars.freq, prov)
        ppy = stats.periods_per_year(e.daily.day)
        out.append(e.ret.mean() / e.ret.std(ddof=1) * np.sqrt(ppy))
    return float(np.mean(out))


def noise_for_sharpe(base: MarketData, targets: list[float], hold: int) -> dict[float, float]:
    """Find the noise level that gives each target net Sharpe (monotone interpolation)."""
    grid = np.array([1.0, 2.0, 4.0, 6.0, 9.0, 13.0, 18.0, 25.0, 35.0, 50.0, 80.0, 130.0])
    sr = np.array([true_sharpe(base, float(g), hold, 6) for g in grid])
    order = np.argsort(sr)
    out = {}
    for t in targets:
        t_c = float(np.clip(t, sr.min(), sr.max()))
        out[t] = float(np.exp(np.interp(t_c, sr[order], np.log(grid[order]))))
    return out


def summarise(rows: list[dict], cfg: dict) -> dict:
    """Error rates of the standard for a given threshold set."""
    labels = np.array([decide(r, cfg).label for r in rows])
    kinds = np.array([r["kind"] for r in rows])
    accepted = np.isin(labels, ["COMPONENT", "CORE"])
    out: dict = {}
    costless = np.array([bool(r.get("costless")) for r in rows])
    for k in ("null", "mined", "surrogate", "h_mined"):
        for cl in (False, True):
            m = (kinds == k) & (costless == cl)
            if m.any():
                out[f"{k}{'_costless' if cl else ''}"] = {
                    "n": int(m.sum()), "accepted": float(accepted[m].mean()),
                    "core": float((labels[m] == "CORE").mean()),
                    "rejected": float((labels[m] == "REJECT").mean()),
                    "parked": float((labels[m] == "PARK").mean())}  # fmt: skip
    m = kinds == "leak"
    if m.any():
        caught = np.array([not r.get("g1_ok", False) for r in rows])[m]
        out["leak"] = {"n": int(m.sum()), "caught_by_g1": float(caught.mean()),
                       "accepted": float(accepted[m].mean())}  # fmt: skip
    for pk in ("planted", "h_planted"):
        _planted_cells(rows, labels, pk, out)
    return out


def _planted_cells(rows, labels, pk: str, out: dict) -> None:
    kinds = np.array([r["kind"] for r in rows])
    m = kinds == pk
    if m.any():
        cells = {}
        for r, lab in zip(rows, labels, strict=True):
            if r["kind"] != pk:
                continue
            key = (r["target_sr"], r["years"], r.get("n_trials") or 1)
            cells.setdefault(key, []).append(lab)
        out[pk] = {
            k: {"n": len(v), "accepted": float(np.mean(np.isin(v, ["COMPONENT", "CORE"]))),
                "core": float(np.mean(np.array(v) == "CORE")),
                "parked": float(np.mean(np.array(v) == "PARK")),
                "rejected": float(np.mean(np.array(v) == "REJECT"))}
            for k, v in sorted(cells.items())
        }  # fmt: skip
