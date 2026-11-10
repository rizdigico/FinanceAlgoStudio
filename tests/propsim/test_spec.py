"""Programme schema, the YAML files in configs/propfirms, and the engine on every one of them."""

from __future__ import annotations

import copy
from datetime import date
from pathlib import Path

import numpy as np
import pytest
import yaml
from pydantic import ValidationError

from rizalgo.propsim.engine import compile_spec
from rizalgo.propsim.montecarlo import simulate
from rizalgo.propsim.policy import Policy
from rizalgo.propsim.spec import (
    ProgramSpec,
    is_stale,
    list_programs,
    load_program,
    load_program_file,
    propfirms_dir,
)

from .helpers import dd, phase, spec

EXPECTED = {
    "ftmo_2step_100k",
    "ftmo_1step_100k",
    "fundingpips_2step_standard_100k",
    "the5ers_high_stakes_100k",
    "tradeify_growth_50k",
    "topstep_50k_combine_xfa",
    "hyrotrader_two_step_100k",
}
TODAY = date(2026, 11, 10)


def test_expected_programmes_are_present():
    assert EXPECTED <= set(list_programs())
    assert list_programs() == sorted(list_programs())


@pytest.mark.parametrize("pid", sorted(EXPECTED))
def test_every_yaml_loads_and_validates(pid):
    path = propfirms_dir() / f"{pid}.yaml"
    s = load_program_file(path)
    assert s is load_program(pid) or s == load_program(pid)
    assert s.id == pid
    # round trip through plain data validates again
    assert ProgramSpec.model_validate(s.model_dump()) == s
    assert s.funded.profit_target is None
    assert all(p.profit_target and 0 < p.profit_target < 1 for p in s.phases)
    for p in [*s.phases, s.funded]:
        assert 0 < p.max_drawdown.amount < 1
        if p.daily_loss is not None:
            assert 0 < p.daily_loss.amount < 1
    cs = compile_spec(s)
    assert cs.phases.shape[0] == len(s.phases) + 1
    assert s.account_size in (50_000, 100_000)


@pytest.mark.parametrize("pid", sorted(EXPECTED))
def test_source_block_is_honest(pid):
    s = load_program(pid)
    src = s.source
    assert src.notes.strip()
    if src.verified:
        assert src.urls and src.verified_on is not None
        assert src.verified_on <= TODAY
        assert all(u.startswith("https://") for u in src.urls)
        assert not is_stale(s, today=TODAY)
    else:
        assert src.verified_on is None
        # an unverified file must say so, in capitals, in its notes
        assert "NOT VERIFIED" in src.notes or "UNVERIFIED" in src.notes.upper()
        assert is_stale(s, today=TODAY)


def test_verification_status_of_the_shipped_files():
    status = {p: load_program(p).source.verified for p in EXPECTED}
    assert status == {
        "ftmo_2step_100k": True,
        "ftmo_1step_100k": True,
        "the5ers_high_stakes_100k": True,
        "topstep_50k_combine_xfa": True,
        "hyrotrader_two_step_100k": True,
        "fundingpips_2step_standard_100k": False,
        "tradeify_growth_50k": False,
    }


def test_shipped_rule_values_that_the_firms_pages_state():
    s = load_program("ftmo_2step_100k")
    assert [p.profit_target for p in s.phases] == [0.10, 0.05]
    assert s.phases[0].max_drawdown.type == "static" and s.phases[0].max_drawdown.amount == 0.10
    assert s.phases[0].daily_loss.amount == 0.05 and s.phases[0].daily_loss.includes_floating
    assert [p.min_trading_days for p in s.phases] == [4, 4]
    s = load_program("ftmo_1step_100k")
    assert s.phases[0].max_drawdown.type == "trailing_eod" and s.phases[0].daily_loss.amount == 0.03
    assert s.phases[0].consistency.max_best_day_share == 0.5
    s = load_program("topstep_50k_combine_xfa")
    assert s.phases[0].profit_target == pytest.approx(3000 / 50000)
    assert s.phases[0].max_drawdown.amount == pytest.approx(2000 / 50000)
    assert s.phases[0].max_drawdown.lock == "at_initial_balance"
    assert s.phases[0].consistency.max_best_day_share == 0.55
    assert s.funded.payout.cap == 2000 and s.funded.payout.split == 0.9
    assert s.conduct.vps_allowed is False
    s = load_program("hyrotrader_two_step_100k")
    assert [p.profit_target for p in s.phases] == [0.10, 0.05]
    assert s.phases[0].consistency.max_day_share_of_target == 0.4
    s = load_program("the5ers_high_stakes_100k")
    assert s.phases[0].min_profitable_days == 3 and s.funded.payout.cap == 4000


@pytest.mark.parametrize("pid", sorted(EXPECTED))
def test_engine_and_monte_carlo_run_on_every_programme(pid):
    s = load_program(pid)
    rng = np.random.default_rng(1)
    r = rng.normal(0.0008, 0.006, 1200)
    lo = np.minimum(r, 0) - np.abs(rng.normal(0, 0.002, r.size))
    hi = np.maximum(r, 0) + np.abs(rng.normal(0, 0.002, r.size))
    res = simulate(s, r, lo, hi, Policy.naive(1.0), n_paths=400, seed=2, horizon_days=365)
    assert 0.0 <= res.p_pass <= 1.0 and res.n_paths == 400
    assert np.isfinite(res.expected_value)
    assert res.program_id == pid
    # unverified programmes carry the staleness warning into the result
    assert any("stale or unverified" in w for w in res.warnings) == (not s.source.verified)


# -------------------------------------------------------------------------- schema rules


def _raw(**over):
    base = yaml.safe_load((propfirms_dir() / "ftmo_2step_100k.yaml").read_text())
    base.update(over)
    return base


def test_loader_errors(tmp_path: Path):
    with pytest.raises(KeyError):
        load_program("no_such_programme")
    raw = _raw(id="other")
    p = tmp_path / "ftmo_2step_100k.yaml"
    p.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="must match the file name"):
        load_program_file(p)


def test_unknown_fields_are_rejected():
    raw = _raw()
    raw["surprise"] = 1
    with pytest.raises(ValidationError):
        ProgramSpec.model_validate(raw)
    raw = _raw()
    raw["phases"][0]["max_drawdown"]["amunt"] = 0.1
    with pytest.raises(ValidationError):
        ProgramSpec.model_validate(raw)


def test_structural_validation():
    with pytest.raises(ValidationError, match="profit_target"):
        spec(phases=[phase(None)])
    with pytest.raises(ValidationError, match="profit_target"):
        spec(funded=phase(0.1, payout={"split": 0.8}))
    with pytest.raises(ValidationError, match="payout"):
        spec(phases=[phase(0.1, payout={"split": 0.8})])
    with pytest.raises(ValidationError, match="apply to 'pass'"):
        spec(phases=[phase(0.1, consistency={"max_best_day_share": 0.4, "applies_to": "payout"})])
    with pytest.raises(ValidationError, match="'payout'"):
        spec(funded=phase(None, consistency={"max_best_day_share": 0.4, "applies_to": "pass"}))
    with pytest.raises(ValidationError):
        spec(phases=[phase(0.1, dd("static", 1.5))])
    with pytest.raises(ValidationError):
        spec(phases=[phase(0.1, daily_loss={"amount": 0.0, "basis": "day_start_balance"})])
    with pytest.raises(ValidationError):
        spec(market="stocks")


def test_source_validation():
    with pytest.raises(ValidationError, match="verified"):
        spec(source={"verified": True, "urls": []})
    with pytest.raises(ValidationError, match="verified_on"):
        spec(source={"verified": False, "verified_on": "2026-11-10"})
    ok = spec(source={"verified": True, "verified_on": "2026-11-10", "urls": ["https://x.test"]})
    assert ok.source.verified_on == date(2026, 11, 10)


def test_staleness_window():
    s = spec(source={"verified": True, "verified_on": "2026-11-10", "urls": ["https://x.test"]})
    assert not is_stale(s, today=date(2026, 11, 10))
    assert not is_stale(s, today=date(2026, 12, 10))  # exactly 30 days
    assert is_stale(s, today=date(2026, 12, 11))
    assert is_stale(s, max_age_days=10, today=date(2026, 11, 25))
    assert is_stale(spec())  # never verified


def test_specs_are_immutable():
    s = load_program("ftmo_2step_100k")
    with pytest.raises(ValidationError):
        s.account_size = 1.0
    d = copy.deepcopy(s.model_dump())
    assert d["id"] == s.id
