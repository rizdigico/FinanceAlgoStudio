"""Tests for rizalgo.validation.monitor (CUSUM on the Sharpe ratio, drawdown alerts).

No published tables are used. The average run length is checked against an independent
simulation and against Siegmund's (1985) closed-form approximation (formula quoted from
memory, not fetched); everything else is hand-derived from Page's recursion.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest

from rizalgo.validation import monitor as M
from rizalgo.validation.bootstrap import drawdown_envelope

SR_GOOD, SR_BAD, TARGET = 0.2, -0.1, 1000


@pytest.fixture(scope="module")
def threshold() -> float:
    return M.cusum_threshold_for_arl(SR_GOOD, SR_BAD, TARGET, n_sim=2000, seed=0)


# --------------------------------------------------------------------------------------
# the statistic
# --------------------------------------------------------------------------------------


class TestCusumPath:
    def test_hand_worked_path(self):
        # sr_good = 0.2, sr_bad = 0, vol = 1: increment = -0.2 * (z - 0.1).
        z = np.array([0.1, -0.9, -1.9, 2.1, -4.9])
        path, alarm = M.cusum_sharpe(z, 0.2, 0.0, threshold=0.5, vol=1.0)
        np.testing.assert_allclose(path, [0.0, 0.2, 0.6, 0.2, 1.2], atol=1e-12)
        assert alarm == 2

    def test_no_alarm_returns_minus_one(self):
        path, alarm = M.cusum_sharpe(np.full(50, 1.0), 0.2, 0.0, threshold=1.0, vol=1.0)
        assert alarm == -1
        assert (path == 0.0).all()

    def test_statistic_is_non_negative_and_scale_free(self):
        rng = np.random.default_rng(0)
        r = rng.normal(0.0005, 0.01, size=500)
        p1, a1 = M.cusum_sharpe(r, 0.1, 0.0, 2.0, vol=0.01)
        p2, a2 = M.cusum_sharpe(100 * r, 0.1, 0.0, 2.0, vol=1.0)
        assert (p1 >= 0).all()
        np.testing.assert_allclose(p1, p2)
        assert a1 == a2

    def test_per_period_vol_array(self):
        rng = np.random.default_rng(1)
        vol = np.linspace(0.01, 0.03, 300)
        z = rng.normal(0.1, 1.0, size=300)
        p1, _ = M.cusum_sharpe(z * vol, 0.1, 0.0, 5.0, vol=vol)
        p2, _ = M.cusum_sharpe(z, 0.1, 0.0, 5.0, vol=1.0)
        np.testing.assert_allclose(p1, p2)

    def test_expanding_vol_has_no_lookahead_and_a_warmup(self):
        rng = np.random.default_rng(2)
        r = rng.normal(0.0, 0.01, size=400)
        path, _ = M.cusum_sharpe(r, 0.1, 0.0, 10.0)
        assert (path[:20] == 0.0).all()  # default warm-up of 20 observations
        changed = r.copy()
        changed[250:] *= 5.0
        path2, _ = M.cusum_sharpe(changed, 0.1, 0.0, 10.0)
        np.testing.assert_allclose(path[:250], path2[:250])
        # the increment at t uses the std of r[:t] only
        t = 100
        z = r[t] / r[:t].std(ddof=1)
        inc = -0.1 * (z - 0.05)
        assert path[t] == pytest.approx(max(0.0, path[t - 1] + inc))

    def test_expanding_vol_is_close_to_known_vol_after_warmup(self):
        rng = np.random.default_rng(3)
        r = np.concatenate([rng.normal(0.002, 0.01, 500), rng.normal(-0.001, 0.01, 500)])
        _, known = M.cusum_sharpe(r, 0.2, -0.1, 4.0, vol=0.01)
        _, expanding = M.cusum_sharpe(r, 0.2, -0.1, 4.0)
        assert known > 500
        assert expanding > 500
        assert abs(known - expanding) < 40

    def test_non_finite_returns_do_not_break_the_path(self):
        r = np.array([0.01, np.nan, -0.02, np.inf, -0.02])
        path, _ = M.cusum_sharpe(r, 0.2, 0.0, 10.0, vol=0.01)
        assert np.isfinite(path).all()
        assert path[1] == path[0]

    def test_validation(self):
        with pytest.raises(ValueError):
            M.cusum_sharpe(np.zeros(5), 0.0, 0.1, 1.0)
        with pytest.raises(ValueError):
            M.cusum_threshold_for_arl(0.0, 0.1, 100)
        with pytest.raises(ValueError):
            M.cusum_threshold_for_arl(0.1, 0.0, 0.5)


# --------------------------------------------------------------------------------------
# (10) calibration and detection
# --------------------------------------------------------------------------------------


class TestCalibration:
    def test_false_alarm_arl_is_near_the_target(self, threshold):
        # Independent check with numpy's generator (the calibration uses numba's).
        rng = np.random.default_rng(2024)
        runs = []
        for _ in range(1500):
            z = rng.normal(SR_GOOD, 1.0, size=20 * TARGET)
            _, alarm = M.cusum_sharpe(z, SR_GOOD, SR_BAD, threshold, vol=1.0)
            assert alarm >= 0
            runs.append(alarm + 1)
        runs = np.asarray(runs, dtype=float)
        # standard error of the mean run length is ~ TARGET / sqrt(1500) ~ 2.6%
        assert runs.mean() == pytest.approx(TARGET, rel=0.12)
        # run lengths are roughly geometric: median ~ ln(2) * mean
        assert np.median(runs) == pytest.approx(math.log(2) * TARGET, rel=0.2)

    def test_threshold_agrees_with_siegmund_approximation(self, threshold):
        delta = SR_GOOD - SR_BAD
        h = threshold + 1.166 * delta
        arl = (math.exp(h) - h - 1) / (delta**2 / 2)
        assert arl == pytest.approx(TARGET, rel=0.15)

    def test_threshold_is_deterministic_and_monotone_in_target(self):
        a = M.cusum_threshold_for_arl(0.15, 0.0, 200, n_sim=500, seed=1)
        b = M.cusum_threshold_for_arl(0.15, 0.0, 200, n_sim=500, seed=1)
        c = M.cusum_threshold_for_arl(0.15, 0.0, 800, n_sim=500, seed=1)
        assert a == b
        assert 0 < a < c

    def test_alarm_soon_after_edge_loss(self, threshold):
        # 250 good periods, then the edge is gone (Sharpe drops to sr_bad).
        rng = np.random.default_rng(7)
        change = 250
        delays = []
        false_alarms = 0
        n_paths = 600
        for _ in range(n_paths):
            z = np.concatenate([rng.normal(SR_GOOD, 1.0, change), rng.normal(SR_BAD, 1.0, 3000)])
            _, alarm = M.cusum_sharpe(z, SR_GOOD, SR_BAD, threshold, vol=1.0)
            assert alarm >= 0, "edge loss was never detected"
            if alarm < change:
                false_alarms += 1
            else:
                delays.append(alarm - change)
        delays = np.asarray(delays)
        # Under the bad regime the statistic drifts up by delta^2 / 2 per period, so the
        # expected delay is about threshold / (delta^2 / 2) (~80 periods here), far
        # shorter than the false-alarm run length of 1000.
        expected_delay = threshold / ((SR_GOOD - SR_BAD) ** 2 / 2)
        assert np.median(delays) < 1.25 * expected_delay
        assert delays.mean() < 1.5 * expected_delay
        assert np.quantile(delays, 0.95) < 4 * expected_delay
        assert delays.mean() < TARGET / 5
        # false alarms before the change are as rare as the ARL implies: 1 - exp(-250/1000)
        assert false_alarms / n_paths == pytest.approx(1 - math.exp(-change / TARGET), abs=0.07)

    def test_bigger_edge_loss_is_detected_faster(self, threshold):
        rng = np.random.default_rng(8)

        def mean_delay(sr_after):
            out = []
            for _ in range(300):
                z = rng.normal(sr_after, 1.0, 5000)
                _, alarm = M.cusum_sharpe(z, SR_GOOD, SR_BAD, threshold, vol=1.0)
                out.append(alarm if alarm >= 0 else 5000)
            return float(np.mean(out))

        assert mean_delay(-0.3) < mean_delay(-0.1) < mean_delay(0.05)


# --------------------------------------------------------------------------------------
# drawdown alerts
# --------------------------------------------------------------------------------------


class TestDrawdownAlert:
    ENV = {0.5: 0.05, 0.95: 0.10, 0.99: 0.15}

    def test_levels(self):
        assert M.drawdown_alert(np.cumsum([0.01, -0.02, 0.03]), self.ENV) == "ok"
        assert M.drawdown_alert(np.cumsum([0.05, -0.06, -0.06]), self.ENV) == "reduce"
        assert M.drawdown_alert(np.cumsum([0.05, -0.10, -0.06]), self.ENV) == "stop"

    def test_band_edges_are_not_breaches(self):
        assert M.drawdown_alert([-0.10], self.ENV) == "ok"
        assert M.drawdown_alert([-0.15], self.ENV) == "reduce"
        assert M.drawdown_alert([-0.1500001], self.ENV) == "stop"

    def test_loss_from_the_start_counts(self):
        assert M.drawdown_alert(np.cumsum([-0.08, -0.08]), self.ENV) == "stop"

    def test_alert_persists_after_recovery(self):
        # The envelope is for the MAXIMUM drawdown, so a breach is not forgotten.
        assert M.drawdown_alert(np.cumsum([-0.12, 0.2]), self.ENV) == "reduce"

    def test_empty_live_record_is_ok(self):
        assert M.drawdown_alert([], self.ENV) == "ok"

    def test_accepts_json_round_tripped_envelope(self):
        env = json.loads(json.dumps(self.ENV))
        assert set(env) == {"0.5", "0.95", "0.99"}
        assert M.drawdown_alert([-0.12], env) == "reduce"

    def test_missing_band_raises(self):
        with pytest.raises(KeyError):
            M.drawdown_alert([-0.5], {0.5: 0.1})

    def test_with_bootstrap_envelope(self):
        rng = np.random.default_rng(0)
        backtest = rng.normal(0.001, 0.01, size=1500)
        env = drawdown_envelope(backtest, 250, n_paths=3000, seed=1)
        # live returns from the same distribution are rarely flagged ...
        flags = [
            M.drawdown_alert(np.cumsum(rng.normal(0.001, 0.01, size=250)), env) for _ in range(400)
        ]
        assert flags.count("ok") / 400 == pytest.approx(0.95, abs=0.04)
        assert flags.count("stop") / 400 < 0.04
        # ... while a strategy that lost its edge and doubled its vol is stopped
        broken = np.cumsum(rng.normal(-0.002, 0.02, size=250))
        assert M.drawdown_alert(broken, env) == "stop"
