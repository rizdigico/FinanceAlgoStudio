import numpy as np
import pytest

from rizalgo.core.config import validation_config
from rizalgo.validation import calibration as cal
from rizalgo.validation.evaluate import MarketData, evaluate, surrogate_market
from rizalgo.validation.gauntlet import Candidate, decide, render, run_gauntlet
from rizalgo.validation.ledger import Ledger

CFG = validation_config()


def test_random_entry_is_rejected_on_costs(world_md):
    S = cal.run_case(cal.Case("null", "SYN", 1), world_md, CFG)
    assert S["g1_ok"] and not S["g2_ok"]
    assert S["label"] == "REJECT"


@pytest.mark.parametrize("leak", range(len(cal.LEAKS)))
def test_every_planted_leak_is_caught_by_g1(world_md, leak):
    S = cal.run_case(cal.Case("leak", "SYN", 10 + leak, leak=leak), world_md, CFG)
    assert not S["g1_ok"]
    assert "look-ahead" in S["g1_notes"]
    assert S["label"] == "REJECT"


def test_strong_planted_edge_is_accepted(world_md):
    # low noise = a clear, real edge held for a day at a time
    S = cal.run_case(
        cal.Case("planted", "SYN", 4, noise=3.0, target_sr=None), world_md, CFG, hold=96
    )
    assert S["g1_ok"] and S["g2_ok"]
    assert S["label"] in ("COMPONENT", "CORE")
    assert 0 < S["planning"] < S["sr_ann"]


def test_data_mined_winner_is_not_accepted(world_md):
    # zero costs, so only the statistical gates stand between a fluke and acceptance
    from dataclasses import replace

    from rizalgo.core.types import CostModel

    md = replace(world_md, costs=CostModel(), bars=world_md.bars.widen_spread(0.0))
    S = cal.run_case(cal.Case("mined", "SYN", 7, n_mined=40), md, CFG, hold=96)
    assert S["label"] in ("REJECT", "PARK")


def test_surrogate_market_keeps_volatility_and_kills_drift(world_md):
    s = surrogate_market(world_md, 1)
    r0 = np.diff(np.log(world_md.bars.mid_c))
    r1 = np.diff(np.log(s.bars.mid_c))
    assert np.allclose(np.abs(r0), np.abs(r1), atol=1e-5)  # sizes kept, up to the drift correction
    assert (s.bars.ask_l >= s.bars.bid_l).all() and (s.bars.mid_h >= s.bars.mid_l - 1e-12).all()
    assert abs(np.corrcoef(r0, r1)[0, 1]) < 0.05


def test_lockbox_is_single_use(world_md):
    sig = cal.plant_signal(world_md.bars, 96, 3.0, 4)
    md = MarketData(world_md.bars, world_md.inst, world_md.costs, world_md.q2a, {"signal": sig})
    prov = cal.world(md)
    led = Ledger.memory()
    c = Candidate("m", cal.AuxSignal(), {"ann_vol": 0.10}, ["SYN"], "15m")
    cfg = {**CFG, "g1_integrity": {**CFG["g1_integrity"], "placebo_runs": 3}}
    r1 = run_gauntlet(c, prov, led, cfg, open_lockbox=True)
    r2 = run_gauntlet(c, prov, led, cfg, open_lockbox=True)
    assert prov.unlocks == 1
    assert r1.gates["G6"].metrics["lockbox_sharpe"] == r2.gates["G6"].metrics["lockbox_sharpe"]
    assert "already used" in r2.gates["G6"].notes[0]
    assert "Verdict" in render(r1)


def test_dev_evaluation_never_sees_lockbox(world_md):
    prov = cal.world(world_md)
    ev = evaluate(cal.RandomEntry(), cal.RandomEntry().params(), ["SYN"], "15m", prov)
    roll = 22 * 3600 * 10**9
    last_day = (prov.lockbox_start - roll) // 86_400_000_000_000
    assert ev.daily.day.max() <= last_day
    lb = evaluate(
        cal.RandomEntry(), cal.RandomEntry().params(), ["SYN"], "15m", prov, lockbox_token="t"
    )
    assert lb.daily.day.min() > last_day


def base_stats(**kw):
    S = dict(
        g1_ok=True,
        g2_ok=True,
        thin=False,
        dsr=0.97,
        psr0=0.99,
        trim_ok=True,
        has_grid=False,
        pbo=None,
        median_oos_sr=1.5,
        g5_fails=0,
        shrunk_sr=1.5,
    )
    S.update(kw)
    return S


def test_decide_paths():
    assert decide(base_stats(g1_ok=False), CFG).label == "REJECT"
    assert decide(base_stats(g2_ok=False), CFG).label == "REJECT"
    assert decide(base_stats(thin=True), CFG).label == "PARK"
    v = decide(base_stats(), CFG)
    assert (v.label, v.grade) == ("ELIGIBLE", "A")
    assert v.planning_sharpe == pytest.approx(1.5 * (1 - CFG["planning"]["implementation_haircut"]))
    assert decide(base_stats(lockbox_run=True, lockbox_ok=True), CFG).label == "CORE"
    assert decide(base_stats(dsr=0.85, lockbox_run=True, lockbox_ok=True), CFG).label == "COMPONENT"
    assert decide(base_stats(lockbox_run=True, lockbox_ok=False), CFG).label == "PARK"
    # weak evidence: parked if it looks fine before deflation, rejected otherwise
    low = CFG["g3_evidence"]["grade_c"] - 0.05
    assert decide(base_stats(dsr=low, psr0=0.95), CFG).label == "PARK"
    assert decide(base_stats(dsr=low, psr0=0.60), CFG).label == "REJECT"
    # overfit grid
    assert decide(base_stats(has_grid=True, pbo=0.7), CFG).label == "REJECT"
    # stress failures downgrade instead of killing
    assert decide(base_stats(g5_fails=1), CFG).grade == "B"
    assert decide(base_stats(g5_fails=3), CFG).label == "PARK"
    # nothing left after selection-bias removal
    assert decide(base_stats(shrunk_sr=0.0), CFG).label == "PARK"


def test_ledger_counts_distinct_configs_once(tmp_path, world_md):
    prov = cal.world(world_md)
    led = Ledger(tmp_path)
    st = cal.RandomEntry()
    for seed in (1, 2, 2, 3):
        ev = evaluate(st, st.params({"seed": seed}), ["SYN"], "15m", prov)
        led.log(
            mission="m",
            strategy=st.name,
            params=st.params({"seed": seed}),
            symbols=["SYN"],
            freq="15m",
            data_hash="x",
            daily=ev.daily,
            n_trades=ev.n_trades,
        )
    assert led.count("m") == 3
    again = Ledger(tmp_path)
    assert again.count("m") == 3
    M = again.returns_matrix("m")
    assert M.shape[1] == 3


def test_surrogate_market_has_no_drift_for_a_long_only_holder():
    # crypto-like volatility: without the drift correction an always-long position earns a
    # Sharpe above 1 on surrogates, which would wrongly fail long-biased strategies at G1
    import sys

    sys.path.insert(0, "tests")
    from conftest import make_world
    from rizalgo.core.types import BarData, CostModel

    md = make_world(n=30_000, seed=11)
    b = md.bars
    rng = np.random.default_rng(3)
    r = rng.standard_t(4, len(b)) * 0.012  # about 4h bars at 70%+ annual volatility
    c = 100 * np.exp(np.cumsum(r))
    o = np.roll(c, 1)
    o[0] = c[0]
    ts = (1577836800 * 10**9 + np.arange(len(b)) * 14400 * 10**9).astype(np.int64)
    bars = BarData.from_mid(
        "SYN", "4h", ts, o, np.maximum(o, c) * 1.002, np.minimum(o, c) * 0.998, c
    )
    hi = MarketData(bars, md.inst, CostModel(), np.ones(len(bars)))
    drifts = []
    for seed in range(40):
        s2 = surrogate_market(hi, seed)
        simple = np.diff(s2.bars.mid_c) / s2.bars.mid_c[:-1]
        drifts.append(simple.mean() / simple.std() * np.sqrt(6 * 365))
    assert abs(np.mean(drifts)) < 0.25  # was about +1 before the correction


def test_holdout_path_rejects_a_mined_fluke_and_accepts_a_real_edge(world_md):
    from dataclasses import replace

    from rizalgo.core.types import CostModel

    free = replace(world_md, costs=CostModel(), bars=world_md.bars.widen_spread(0.0))
    labels = [cal.run_case(cal.Case("h_mined", "SYN", s, n_mined=25, n_trials=8.0, costless=True),
                           free, CFG, hold=96)["label"] for s in range(6)]  # fmt: skip
    assert sum(x in ("COMPONENT", "CORE") for x in labels) <= 1
    S = cal.run_case(
        cal.Case("h_planted", "SYN", 4, noise=2.0, n_trials=8.0), world_md, CFG, hold=96
    )
    assert S["g1_ok"] and S["holdout"] and S["n_used"] == 8.0
    assert S["label"] in ("COMPONENT", "CORE", "PARK")  # a short window may still park it
    assert S["sr_ann"] > 1.0


def test_holdout_judges_timing_not_exposure(world_md):
    # a market with upward drift: always-long looks good raw and is nothing once its own
    # average exposure is taken out
    import sys

    sys.path.insert(0, "tests")
    from conftest import make_world
    from rizalgo.strategies import library
    from rizalgo.validation.gauntlet import Holdout, run_holdout_gauntlet

    # constant volatility and constant drift, so a volatility-targeted long has no timing at all
    base = make_world(n=120_000, seed=21)
    rng = np.random.default_rng(21)
    r = rng.normal(0.012 * 4e-4, 4e-4, len(base.bars))
    c = 1.1 * np.exp(np.cumsum(r))
    o = np.roll(c, 1)
    o[0] = c[0]
    from rizalgo.core.types import BarData

    bars = BarData.from_mid("SYN", "15m", base.bars.ts, o, np.maximum(o, c) * 1.0001,
                            np.minimum(o, c) * 0.9999, c, spread=0.00008)  # fmt: skip
    md = MarketData(bars, base.inst, base.costs, base.q2a)
    prov = cal.world(md)
    bench = library.get("benchmark_long")
    cand = Candidate("m", bench, bench.params({"rebalance_days": 3}), ["SYN"], "15m")
    cfg = {**CFG, "g1_integrity": {**CFG["g1_integrity"], "placebo_runs": 0}}
    h = Holdout(start_ns=int(md.bars.ts[60_000]), looks=8)
    rep = run_holdout_gauntlet(cand, prov, Ledger.memory(), h, cfg)
    g3 = rep.gates["G3"].metrics
    assert g3["sharpe_annual_raw"] > 1.0 and g3["average_exposure"] > 0.5
    assert g3["sharpe_annual_timing_only"] < 0.5
    assert rep.verdict.label in ("PARK", "REJECT")
    # without the adjustment the same thing would be graded on its raw return
    raw = run_holdout_gauntlet(cand, prov, Ledger.memory(),
                               Holdout(start_ns=h.start_ns, looks=8, net_of_exposure=False), cfg)  # fmt: skip
    assert raw.gates["G3"].metrics["sharpe_annual_timing_only"] > 1.0


def test_ensemble_is_the_weighted_sum_of_its_members(world_md):
    from rizalgo.strategies import library
    from rizalgo.strategies.base import Ensemble

    prov = cal.world(world_md)
    a, b = library.get("trend_ema"), library.get("meanrev_z")
    ea = evaluate(a, a.params(), ["SYN"], "15m", prov)
    eb = evaluate(b, b.params(), ["SYN"], "15m", prov)
    ens = Ensemble([(a, {}, 0.7), (b, {}, 0.3)], name="mix")
    ee = evaluate(ens, ens.params(), ["SYN"], "15m", prov)
    assert np.allclose(ee.ret, 0.7 * ea.ret + 0.3 * eb.ret)
    assert ee.n_trades == ea.n_trades + eb.n_trades
    assert np.allclose(
        ee.exposure["SYN"][1], 0.7 * ea.exposure["SYN"][1] + 0.3 * eb.exposure["SYN"][1]
    )
    # the gauntlet checks every member for look-ahead and judges the mix as one candidate
    cfg = {**CFG, "g1_integrity": {**CFG["g1_integrity"], "placebo_runs": 2}}
    rep = run_gauntlet(
        Candidate("m", ens, ens.params(), ["SYN"], "15m"), prov, Ledger.memory(), cfg
    )
    assert rep.gates["G1"].metrics["causal"] is True
    leak = Ensemble([(a, {}, 0.5), (cal.LeakNextClose(), {}, 0.5)], name="leaky")
    rep2 = run_gauntlet(
        Candidate("m", leak, leak.params(), ["SYN"], "15m"), prov, Ledger.memory(), cfg
    )
    assert rep2.gates["G1"].status == "fail" and "leak_next_close" in " ".join(
        rep2.gates["G1"].notes
    )
