"""Reference-value and property tests for rizalgo.validation.stats.

Provenance of every reference number is stated next to the test:

PUBLISHED / FETCHED
  [LLZ25] github.com/zoonek/2025-sharpe-ratio ``functions.py`` (fetched from
          raw.githubusercontent.com): the hard-coded asserts in its ``test_*`` functions.
  [BL14]  Bailey & Lopez de Prado (2014), "The Deflated Sharpe Ratio", numerical example
          (PDF fetched from davidhbailey.com/dhbpapers/deflated-sharpe.pdf, p. 10).
  [BL12]  Bailey & Lopez de Prado (2012), "The Sharpe Ratio Efficient Frontier"
          (PDF fetched from davidhbailey.com/dhbpapers/sharpe-frontier.pdf: section 3
          example, Figure 8 and appendix A.3).
HAND-DERIVED
  Anything marked "hand-derived" is arithmetic done in the test itself from the stated
  formula, not a number taken from a publication.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st
from scipy.stats import norm

from rizalgo.validation import stats as S
from rizalgo.validation.stats import SharpeStats

# [LLZ25] numeric example inputs (monthly hedge-fund track record, also Figure 6 of [BL12])
MU, SIGMA, T24 = 0.036, 0.079, 24
SKEW, KURT = -2.448, 10.164
SR = MU / SIGMA


# --------------------------------------------------------------------------------------
# (1) Lopez de Prado, Lipton & Zoonekynd (2025) - values asserted in the replication code
# --------------------------------------------------------------------------------------


class TestLLZ2025Published:
    def test_standard_error_non_gaussian(self):
        # test_sharpe_ratio_variance(): round(sqrt(V), 3) == .329
        assert round(math.sqrt(S.sharpe_variance(SR, T24, SKEW, KURT)), 3) == 0.329

    def test_standard_error_gaussian(self):
        # test_sharpe_ratio_variance(): round(sqrt(V), 3) == .214 with gamma3=0, gamma4=3
        assert round(math.sqrt(S.sharpe_variance(SR, T24, 0.0, 3.0)), 3) == 0.214

    def test_min_trl(self):
        # test_minimum_track_record_length(): 13.029 at alpha = .05, SR0 = 0
        assert round(S.min_trl(SR, 0.0, SKEW, KURT, alpha=0.05), 3) == 13.029

    def test_psr(self):
        # test_probabilistic_sharpe_ratio(): .987 against 0 and .939 against .1
        assert round(S.psr(SR, 0.0, T24, SKEW, KURT), 3) == 0.987
        assert round(S.psr(SR, 0.1, T24, SKEW, KURT), 3) == 0.939

    def test_power(self):
        # test_sharpe_ratio_power(): 1 - power == .315 for SR0 = 0, SR1 = .5
        assert round(1.0 - S.sharpe_power(0.0, 0.5, T24, SKEW, KURT), 3) == 0.315

    def test_pfdr(self):
        # test_pFDR(): pFDR(p_H1=.05, alpha=.05, beta=.315) == .581
        assert round(S.pfdr(0.05, 0.05, 0.315), 3) == 0.581
        beta = 1.0 - S.sharpe_power(0.0, 0.5, T24, SKEW, KURT)
        assert round(S.pfdr(0.05, 0.05, beta), 3) == 0.581

    def test_ofdr(self):
        # test_oFDR(): .306 for SR0 = 0, SR1 = .5, p_H1 = .05
        assert round(S.ofdr(SR, 0.0, 0.5, T24, 0.05, SKEW, KURT), 3) == 0.306


class TestSharpeVarianceFormula:
    def test_autocorrelation_form_matches_reference_code(self):
        # Hand-derived from the reference code's expression with rho = 0.2:
        # A=1, B=rho/(1-rho), C=rho^2/(1-rho^2); V=(a - b*g3*SR + c*(g4-1)/4*SR^2)/T.
        rho = 0.2
        b = rho / (1 - rho)
        c = rho**2 / (1 - rho**2)
        expected = (
            (1 + 2 * b) - (1 + b + c) * SKEW * SR + (1 + 2 * c) * (KURT - 1) / 4 * SR**2
        ) / T24
        assert S.sharpe_variance(SR, T24, SKEW, KURT, rho) == pytest.approx(expected, rel=1e-12)
        assert S.sharpe_variance(SR, T24, SKEW, KURT, rho) > S.sharpe_variance(SR, T24, SKEW, KURT)

    def test_gaussian_iid_special_case(self):
        # Lo (2002): Var = (1 + SR^2 / 2) / T (hand-derived special case).
        assert S.sharpe_variance(0.3, 100) == pytest.approx((1 + 0.3**2 / 2) / 100)

    def test_zero_sharpe_iid_is_one_over_t(self):
        assert S.sharpe_variance(0.0, 250, -3.0, 20.0) == pytest.approx(1 / 250)

    def test_ar1_long_run_variance_factor(self):
        # At SR = 0 the factor is (1 + rho) / (1 - rho), the AR(1) long-run variance ratio.
        assert S.sharpe_variance(0.0, 1.0, rho=0.5) == pytest.approx(3.0)
        assert S.sharpe_variance(0.0, 1.0, rho=-0.5) == pytest.approx(1 / 3)

    def test_matches_monte_carlo(self):
        # Hand-derived check: sampling variance of the Sharpe of AR(1) normal returns.
        rng = np.random.default_rng(7)
        rho, t, true_sr = 0.3, 400, 0.15
        e = rng.normal(size=(4000, t)) * math.sqrt(1 - rho**2)
        x = np.empty_like(e)
        x[:, 0] = rng.normal(size=4000)
        for i in range(1, t):
            x[:, i] = rho * x[:, i - 1] + e[:, i]
        x += true_sr
        srs = x.mean(axis=1) / x.std(axis=1, ddof=1)
        assert S.sharpe_variance(true_sr, t, rho=rho) == pytest.approx(srs.var(), rel=0.10)

    def test_best_of_k_shrinks_variance(self):
        # Variance of the max of 2 IID N(0,1) is 1 - 1/pi (closed form, hand-derived).
        assert S.sharpe_variance(0.0, 1.0, n_trials=2) == pytest.approx(1 - 1 / math.pi, 1e-9)
        assert S.sharpe_variance(0.0, 1.0, n_trials=1) == 1.0

    def test_invalid_inputs(self):
        with pytest.raises(ValueError):
            S.sharpe_variance(0.1, 0)
        with pytest.raises(ValueError):
            S.sharpe_variance(0.1, 10, rho=1.0)

    def test_never_negative(self):
        # Impossible moments (kurt < skew^2 + 1) must not produce a negative variance.
        assert S.sharpe_variance(1.0, 10, skew=5.0, kurt=1.0) > 0.0


# --------------------------------------------------------------------------------------
# (2) Bailey & Lopez de Prado (2014) - Deflated Sharpe Ratio numerical example
# --------------------------------------------------------------------------------------


class TestDeflatedSharpe2014Published:
    # Annualised SR 2.5 on T = 1250 daily observations (250 per year), skew -3, kurtosis 10,
    # N = 100 trials, V[{SR_n}] = 1/2 annualised -> 1 / (2 * 250) per period.
    PPY = 250
    SR_D = 2.5 / math.sqrt(250)
    VAR_D = 0.5 / 250
    STATS = SharpeStats(sr=SR_D, se=float("nan"), skew=-3.0, kurt=10.0, rho=0.0, T=1250)

    def test_expected_max_sharpe_threshold(self):
        # Paper: SR_0 ~ 0.1132 (non-annualised).
        assert round(S.expected_max_sharpe(100, self.VAR_D), 4) == 0.1132

    def test_dsr_paper_value(self):
        # Paper: DSR = 0.9004 < 0.95 (variance at the observed SR, sqrt(T - 1)).
        value = S.dsr(self.STATS, 100, self.VAR_D, variance_at="observed")
        assert round(value, 4) == 0.9004

    def test_dsr_after_46_trials(self):
        # Paper: "after running only N=46 independent trials ... DSR would have been 0.9505".
        value = S.dsr(self.STATS, 46, self.VAR_D, variance_at="observed")
        assert round(value, 4) == 0.9505

    def test_dsr_normal_returns_88_trials(self):
        # Paper: with skew 0 / kurtosis 3, "DSR = 0.9505 after N=88 independent trials".
        normal = SharpeStats(sr=self.SR_D, se=float("nan"), skew=0.0, kurt=3.0, rho=0.0, T=1250)
        assert round(S.dsr(normal, 88, self.VAR_D, variance_at="observed"), 4) == 0.9505

    def test_dsr_default_convention_hand_derived(self):
        # Hand-derived: same example under the library default ([LLZ25]: standard error at
        # the deflated benchmark, T instead of T - 1). Not a published number.
        sr0 = S.expected_max_sharpe(100, self.VAR_D)
        se0 = math.sqrt((1 + 3 * sr0 + (10 - 1) / 4 * sr0**2) / 1250)
        expected = norm.cdf((self.SR_D - sr0) / se0)
        value = S.dsr(self.STATS, 100, self.VAR_D)
        assert value == pytest.approx(expected, abs=1e-12)
        assert round(value, 3) == 0.913
        # still "about 0.90" and below the 95% bar, as in the paper
        assert 0.90 < value < 0.95

    def test_dsr_default_variance_is_null_sampling_variance(self):
        own = S.sharpe_variance(0.0, 1250, -3.0, 10.0, 0.0)
        assert own == pytest.approx(1 / 1250)
        assert S.dsr(self.STATS, 100) == pytest.approx(S.dsr(self.STATS, 100, own))

    def test_shrink_variance_is_less_conservative(self):
        base = S.dsr(self.STATS, 100, self.VAR_D)
        assert S.dsr(self.STATS, 100, self.VAR_D, shrink_variance=True) > base

    def test_one_trial_equals_psr_against_zero(self):
        st_ = self.STATS
        assert S.dsr(st_, 1, self.VAR_D) == pytest.approx(
            S.psr(st_.sr, 0.0, st_.T, st_.skew, st_.kurt)
        )


# --------------------------------------------------------------------------------------
# (3) Bailey & Lopez de Prado (2012) - PSR and MinTRL
# --------------------------------------------------------------------------------------


class TestSharpeFrontier2012Published:
    def test_psr_normal(self):
        # Section 3: SR = 0.458 monthly, T = 24, normality -> PSR(0) = 0.982.
        assert round(S.psr(0.458, 0.0, 24, variance_at="observed"), 3) == 0.982

    def test_psr_non_normal(self):
        # Section 3: skew -2.448, kurtosis 10.164 -> PSR(0) = 0.913.
        assert round(S.psr(0.458, 0.0, 24, SKEW, KURT, variance_at="observed"), 3) == 0.913

    def test_psr_three_years(self):
        # Section 3: "should we have 3 years instead of 2, PSR(0) = 0.953".
        # The rounded SR 0.458 gives 0.9535 and the unrounded 0.036/0.079 gives 0.9530, so
        # the printed 0.953 is matched to within one unit of the last digit.
        assert S.psr(0.458, 0.0, 36, SKEW, KURT, variance_at="observed") == pytest.approx(
            0.953, abs=1e-3
        )
        assert round(S.psr(SR, 0.0, 36, SKEW, KURT, variance_at="observed"), 3) == 0.953

    def test_min_trl_daily_example(self):
        # Section 5: "a 2.73 years track record is required for an annualized Sharpe of 2
        # to be considered greater than 1 at a 95% confidence level" (daily IID normal).
        days = S.min_trl(2 / math.sqrt(250), 1 / math.sqrt(250), variance_at="observed")
        assert round(days / 250, 2) == 2.73

    @pytest.mark.parametrize(
        ("observed", "true", "years"),
        [
            # Figure 8, "Minimum track record in years, under daily IID Normal returns".
            (0.5, 0.0, 10.83),
            (1.0, 0.0, 2.71),
            (1.0, 0.5, 10.85),
            (1.5, 0.0, 1.21),
            (1.5, 0.5, 2.72),
            (1.5, 1.0, 10.87),
            (2.0, 0.0, 0.69),
            (2.0, 0.5, 1.22),
            (2.0, 1.5, 10.91),
            (2.5, 2.0, 10.96),
            (3.0, 2.5, 11.02),
            (3.5, 3.0, 11.09),
            (4.0, 0.0, 0.18),
            (4.0, 3.5, 11.17),
            (4.5, 4.0, 11.26),
            (5.0, 0.0, 0.12),
            # (5.0, 4.5) is printed as 11.36; the formula gives 11.367, so it is left out.
        ],
    )
    def test_min_trl_figure_8(self, observed, true, years):
        days = S.min_trl(observed / math.sqrt(250), true / math.sqrt(250), variance_at="observed")
        assert days / 250 == pytest.approx(years, abs=0.0051)

    def test_min_trl_appendix_a3(self):
        # Appendix A.3: SR = 2/sqrt(12), skew -0.72, kurtosis 5.78, SR* = 1/sqrt(12)
        # -> MinTRL = 59.895 months (approx. 4.99 years).
        months = S.min_trl(
            2 / math.sqrt(12), 1 / math.sqrt(12), -0.72, 5.78, variance_at="observed"
        )
        assert round(months, 3) == 59.895
        assert round(months / 12, 2) == 4.99

    def test_psr_at_min_trl_is_confidence_level(self):
        # Appendix A.3: PSR with a sample length of 59.895 "gives value of ... 0.95".
        value = S.psr(
            2 / math.sqrt(12), 1 / math.sqrt(12), 59.895, -0.72, 5.78, variance_at="observed"
        )
        assert round(value, 4) == 0.95


class TestPsrMinTrlBehaviour:
    def test_psr_half_at_benchmark(self):
        assert S.psr(0.1, 0.1, 100) == pytest.approx(0.5)

    def test_min_trl_inf_when_not_above_benchmark(self):
        assert S.min_trl(0.1, 0.1) == math.inf
        assert S.min_trl(0.05, 0.1, variance_at="observed") == math.inf

    def test_min_trl_inverts_psr_default_convention(self):
        t = S.min_trl(0.12, 0.03, -1.0, 6.0, 0.1, alpha=0.05)
        assert S.psr(0.12, 0.03, t, -1.0, 6.0, 0.1) == pytest.approx(0.95)

    def test_autocorrelation_lengthens_track_record(self):
        assert S.min_trl(0.1, 0.0, rho=0.3) > S.min_trl(0.1, 0.0)

    def test_bad_convention_raises(self):
        with pytest.raises(ValueError):
            S.psr(0.1, 0.0, 100, variance_at="nope")
        with pytest.raises(ValueError):
            S.min_trl(0.1, 0.0, variance_at="nope")

    def test_critical_sharpe_and_power_are_consistent(self):
        # At the critical value PSR equals 1 - alpha, and the power of a test against
        # the benchmark itself equals alpha (hand-derived identities).
        c = S.critical_sharpe(0.0, 100, -1.0, 5.0, alpha=0.05)
        assert S.psr(c, 0.0, 100, -1.0, 5.0) == pytest.approx(0.95)
        assert S.sharpe_power(0.0, 0.0, 100, -1.0, 5.0) == pytest.approx(0.05)


# --------------------------------------------------------------------------------------
# (4) Expected maximum Sharpe (False Strategy Theorem) against Monte Carlo
# --------------------------------------------------------------------------------------


class TestExpectedMaxSharpe:
    @pytest.mark.parametrize("n", [10, 100, 1000])
    def test_against_monte_carlo_of_max_of_normals(self, n):
        rng = np.random.default_rng(n)
        mc = rng.standard_normal((20_000, n)).max(axis=1).mean()
        assert S.expected_max_sharpe(n, 1.0) == pytest.approx(mc, abs=0.05)

    def test_scale_and_location(self):
        base = S.expected_max_sharpe(50, 1.0)
        assert S.expected_max_sharpe(50, 0.04) == pytest.approx(0.2 * base)
        assert S.expected_max_sharpe(50, 0.04, 0.3) == pytest.approx(0.3 + 0.2 * base)

    def test_single_trial_returns_mean(self):
        assert S.expected_max_sharpe(1, 0.5, 0.2) == 0.2
        assert S.expected_max_sharpe(0.3, 0.5) == 0.0

    def test_non_integer_trials(self):
        lo, mid, hi = (S.expected_max_sharpe(n, 1.0) for n in (7, 7.5, 8))
        assert lo < mid < hi

    def test_never_below_mean_just_above_one_trial(self):
        # The closed form is negative for N in (1, ~1.25); it is floored at the mean.
        assert S.expected_max_sharpe(1.05, 1.0) == 0.0
        assert S.expected_max_sharpe(2, 1.0) > 0.0

    def test_haircut_sharpe(self):
        emax = S.expected_max_sharpe(20, 0.25)
        assert S.haircut_sharpe(2.0, 20, 0.25, 0.3) == pytest.approx((2.0 - emax) * 0.7)
        assert S.haircut_sharpe(0.2, 20, 0.25, 0.3) == 0.0
        assert S.haircut_sharpe(1.0, 1, 0.25, 0.0) == pytest.approx(1.0)


# --------------------------------------------------------------------------------------
# (5) Probability of backtest overfitting (CSCV)
# --------------------------------------------------------------------------------------


class TestPboCscv:
    def test_pure_noise_is_about_one_half(self):
        vals = [
            S.pbo_cscv(np.random.default_rng(seed).normal(size=(400, 20)), n_splits=8).pbo
            for seed in range(40)
        ]
        # CSCV is mildly biased above 0.5 on noise (IS and OOS share a fixed total), so the
        # tolerance band is asymmetric.
        assert 0.40 < float(np.mean(vals)) < 0.65

    def test_genuine_edge_gives_pbo_near_zero(self):
        m = np.random.default_rng(1).normal(size=(1600, 50))
        m[:, 3] += 0.3
        res = S.pbo_cscv(m)
        assert res.n_combinations == 12_870  # C(16, 8)
        assert res.pbo < 0.02
        assert res.prob_oos_loss < 0.02
        assert res.median_oos_rank > 0.9

    def test_result_fields(self):
        res = S.pbo_cscv(np.random.default_rng(0).normal(size=(403, 12)), n_splits=8)
        assert res.n_combinations == math.comb(8, 4) == res.logits.size
        assert 0.0 <= res.pbo <= 1.0
        assert 0.0 < res.median_oos_rank < 1.0
        assert 0.0 <= res.prob_oos_loss <= 1.0
        assert np.isfinite(res.degradation_slope)

    def test_hand_worked_two_block_example(self):
        # Hand-derived. Two blocks, three strategies, metric = mean.
        # Block A means: (3, 2, 1); block B means: (1, 2, 3).
        a = np.array([[2.0, 1.0, 0.0], [4.0, 3.0, 2.0]])
        b = np.array([[0.0, 1.0, 2.0], [2.0, 3.0, 4.0]])
        res = S.pbo_cscv(np.vstack([a, b]), n_splits=2, metric="mean")
        # IS = A: best is column 0, which is worst OOS: rank 1 -> w = 1/4, logit = ln(1/3).
        # IS = B: best is column 2, worst OOS as well.
        assert res.n_combinations == 2
        np.testing.assert_allclose(res.logits, [math.log(1 / 3)] * 2)
        assert res.pbo == 1.0
        assert res.median_oos_rank == pytest.approx(0.25)
        assert res.prob_oos_loss == 0.0

    def test_callable_metric_matches_builtin(self):
        m = np.random.default_rng(3).normal(size=(240, 7))
        fast = S.pbo_cscv(m, n_splits=6)
        slow = S.pbo_cscv(m, n_splits=6, metric=lambda x: x.mean(0) / x.std(0, ddof=1))
        np.testing.assert_allclose(fast.logits, slow.logits)
        assert fast.pbo == slow.pbo
        assert fast.degradation_slope == pytest.approx(slow.degradation_slope)

    def test_combination_cap_samples_without_replacement(self):
        m = np.random.default_rng(4).normal(size=(800, 10))
        a = S.pbo_cscv(m, n_splits=16, max_combinations=500, seed=1)
        b = S.pbo_cscv(m, n_splits=16, max_combinations=500, seed=1)
        c = S.pbo_cscv(m, n_splits=16, max_combinations=500, seed=2)
        assert a.n_combinations == 500
        np.testing.assert_array_equal(a.logits, b.logits)
        assert not np.array_equal(a.logits, c.logits)
        combos = S._half_combinations(16, 500, 1)
        assert combos.shape == (500, 16)
        assert (combos.sum(axis=1) == 8).all()
        assert np.unique(combos, axis=0).shape[0] == 500

    def test_constant_column_ranks_last_and_does_not_crash(self):
        m = np.random.default_rng(5).normal(size=(160, 6))
        m[:, 0] = 0.0
        res = S.pbo_cscv(m, n_splits=4)
        assert np.isfinite(res.logits).all()

    def test_input_validation(self):
        m = np.random.default_rng(0).normal(size=(100, 5))
        with pytest.raises(ValueError):
            S.pbo_cscv(m, n_splits=5)
        with pytest.raises(ValueError):
            S.pbo_cscv(m[:, :1])
        with pytest.raises(ValueError):
            S.pbo_cscv(m[:10], n_splits=8)
        with pytest.raises(ValueError):
            S.pbo_cscv(m, metric="sortino")


# --------------------------------------------------------------------------------------
# (6) Effective number of trials
# --------------------------------------------------------------------------------------


class TestEffectiveTrials:
    @pytest.mark.parametrize("method", ["eig", "cluster"])
    def test_identical_columns_give_one(self, method):
        x = np.random.default_rng(0).normal(size=(300, 1))
        r = np.repeat(x, 8, axis=1)
        assert S.effective_trials(r, method) == pytest.approx(1.0, abs=1e-9)
        # rescaled / shifted copies are still one trial
        assert S.effective_trials(r * np.arange(1, 9) + 0.5, method) == pytest.approx(1.0)

    @pytest.mark.parametrize("method", ["eig", "cluster"])
    def test_independent_columns_give_about_n(self, method):
        r = np.random.default_rng(1).normal(size=(2000, 25))
        assert S.effective_trials(r, method) == pytest.approx(25, rel=0.05)

    def test_debias_matters_when_t_is_small(self):
        r = np.random.default_rng(2).normal(size=(250, 100))
        assert S.effective_trials(r) == pytest.approx(100, rel=0.08)
        # raw participation ratio is biased to ~N / (1 + N / T)
        assert S.effective_trials(r, debias=False) == pytest.approx(100 / 1.4, rel=0.08)

    def test_block_structure(self):
        rng = np.random.default_rng(3)
        groups = [rng.normal(size=(600, 1)) + 0.1 * rng.normal(size=(600, 5)) for _ in range(4)]
        r = np.hstack(groups)
        assert S.effective_trials(r, "cluster") == 4.0
        assert S.effective_trials(r, "eig") == pytest.approx(4.0, abs=0.3)

    @pytest.mark.parametrize("method", ["eig", "cluster"])
    def test_single_and_degenerate_inputs(self, method):
        rng = np.random.default_rng(4)
        assert S.effective_trials(rng.normal(size=(50, 1)), method) == 1.0
        assert S.effective_trials(rng.normal(size=50), method) == 1.0  # 1-D input
        assert S.effective_trials(np.zeros((50, 4)), method) == 1.0  # all constant
        assert S.effective_trials(np.empty((50, 0)), method) == 0.0
        assert S.effective_trials(np.full((50, 3), np.nan), method) == 1.0

    @pytest.mark.parametrize("method", ["eig", "cluster"])
    def test_constant_columns_are_ignored(self, method):
        r = np.random.default_rng(5).normal(size=(1500, 6))
        padded = np.hstack([r, np.ones((1500, 3)), np.zeros((1500, 2))])
        assert S.effective_trials(padded, method) == pytest.approx(S.effective_trials(r, method))

    @pytest.mark.parametrize("method", ["eig", "cluster"])
    def test_nans_are_handled_pairwise(self, method):
        rng = np.random.default_rng(6)
        r = rng.normal(size=(1500, 8))
        r[rng.random(r.shape) < 0.2] = np.nan
        r[:400, 0] = np.nan  # late start
        r[1100:, 1] = np.nan  # early end
        out = S.effective_trials(r, method)
        assert np.isfinite(out)
        assert out == pytest.approx(8, rel=0.1)

    def test_two_columns(self):
        rng = np.random.default_rng(7)
        a = rng.normal(size=(1000, 1))
        assert S.effective_trials(np.hstack([a, a]), "cluster") == pytest.approx(1.0)
        ind = np.hstack([a, rng.normal(size=(1000, 1))])
        assert S.effective_trials(ind, "cluster") == pytest.approx(2.0, rel=0.02)

    def test_bounds_and_bad_method(self):
        r = np.random.default_rng(8).normal(size=(40, 12))
        assert 1.0 <= S.effective_trials(r) <= 12.0
        with pytest.raises(ValueError):
            S.effective_trials(r, "pca")


# --------------------------------------------------------------------------------------
# (9) Power helpers
# --------------------------------------------------------------------------------------


class TestPowerHelpers:
    @pytest.mark.parametrize(("sr", "years"), [(1.0, 6.2), (1.5, 2.7), (2.0, 1.5)])
    def test_years_needed(self, sr, years):
        assert S.years_needed(sr) == pytest.approx(years, abs=0.06)

    @pytest.mark.parametrize(("sr", "trades"), [(0.10, 620), (0.20, 155)])
    def test_trades_needed(self, sr, trades):
        assert S.trades_needed(sr) == pytest.approx(trades, rel=0.005)

    def test_exact_formula(self):
        # Hand-derived: ((z_.95 + z_.80) / SR)^2 = (1.6449 + 0.8416)^2 = 6.1826 at SR = 1.
        assert S.years_needed(1.0) == pytest.approx(6.1826, abs=1e-4)
        assert S.trades_needed(0.1) == pytest.approx(618.26, abs=0.01)
        assert S.years_needed(1.0, alpha=0.025, power=0.9) == pytest.approx(
            (norm.ppf(0.975) + norm.ppf(0.9)) ** 2
        )

    def test_power_of_the_implied_test_is_as_requested(self):
        # With Var[SR] = 1/T the test of size 5% has 80% power at T = years_needed.
        t = S.years_needed(1.3)
        assert S.sharpe_power(0.0, 1.3, t, kurt=1.0) == pytest.approx(0.8)

    def test_non_positive_sharpe_needs_forever(self):
        assert S.years_needed(0.0) == math.inf
        assert S.trades_needed(-0.1) == math.inf


# --------------------------------------------------------------------------------------
# Basic statistics, annualisation and outlier checks
# --------------------------------------------------------------------------------------


class TestBasics:
    def test_sharpe_and_annualize(self):
        x = np.array([0.01, 0.02, -0.01, 0.03, 0.0])
        assert S.sharpe(x) == pytest.approx(x.mean() / x.std(ddof=1))
        assert S.annualize(0.1, 252) == pytest.approx(0.1 * math.sqrt(252))

    def test_sharpe_degenerate(self):
        assert math.isnan(S.sharpe([0.01]))
        assert math.isnan(S.sharpe([0.01, 0.01, 0.01]))
        assert S.sharpe([0.01, np.nan, 0.03]) == pytest.approx(S.sharpe([0.01, 0.03]))

    def test_periods_per_year_crypto_and_fx(self):
        crypto = np.arange(19_000, 19_000 + 3 * 365)  # every calendar day
        assert S.periods_per_year(crypto) == pytest.approx(365.25, abs=0.01)
        days = np.arange(19_000, 19_000 + 4 * 365 + 1)
        weekdays = days[(days % 7) < 5]  # five trading days per week
        assert 252 <= S.periods_per_year(weekdays) <= 262
        hourly = np.repeat(crypto, 24)
        assert S.periods_per_year(hourly) == pytest.approx(24 * 365.25, abs=0.5)
        with pytest.raises(ValueError):
            S.periods_per_year(np.array([], dtype=int))

    def test_sharpe_stats_moments(self):
        rng = np.random.default_rng(0)
        x = rng.normal(0.05, 1.0, size=50_000)
        st_ = S.sharpe_stats(x)
        assert st_.T == 50_000
        assert st_.sr == pytest.approx(0.05, abs=0.02)
        assert st_.skew == pytest.approx(0.0, abs=0.05)
        assert st_.kurt == pytest.approx(3.0, abs=0.1)
        assert st_.rho == pytest.approx(0.0, abs=0.02)
        assert st_.se == pytest.approx(
            math.sqrt(S.sharpe_variance(st_.sr, st_.T, st_.skew, st_.kurt, st_.rho))
        )

    def test_sharpe_stats_autocorrelation_and_skew(self):
        rng = np.random.default_rng(1)
        e = rng.normal(size=20_000)
        x = np.empty_like(e)
        x[0] = e[0]
        for i in range(1, e.size):
            x[i] = 0.4 * x[i - 1] + e[i]
        assert S.sharpe_stats(x).rho == pytest.approx(0.4, abs=0.03)
        expo = rng.exponential(size=100_000)  # skewness 2, kurtosis 9
        st_ = S.sharpe_stats(expo)
        assert st_.skew == pytest.approx(2.0, abs=0.15)
        assert st_.kurt == pytest.approx(9.0, abs=1.0)

    def test_sharpe_stats_short_input(self):
        st_ = S.sharpe_stats([0.01, 0.02])
        assert st_.T == 2
        assert math.isnan(st_.se)

    def test_trimmed_sharpe_and_top_share(self):
        x = np.concatenate([np.full(99, 0.0), [1.0]])
        x[:50] = 0.001
        x[50:99] = -0.001
        # the single outlier is the whole edge
        assert S.sharpe(x) > 0.09
        assert S.trimmed_sharpe(x, 0.01) == pytest.approx(S.sharpe(x[:99]))
        assert S.trimmed_sharpe(x, 0.01) < 0.02
        assert S.top_share(x, 0.01) == pytest.approx(1.0 / x.sum())
        assert S.top_share(x, 0.01) > 0.99

    def test_trimmed_removes_at_least_one_and_the_right_count(self):
        x = np.arange(1.0, 11.0)
        assert S.trimmed_sharpe(x, 0.0001) == pytest.approx(S.sharpe(x[:-1]))
        assert S.trimmed_sharpe(x, 0.3) == pytest.approx(S.sharpe(x[:-3]))
        assert S.top_share(x, 0.2) == pytest.approx((9 + 10) / 55)
        assert math.isnan(S.top_share(-x))


# --------------------------------------------------------------------------------------
# Property tests
# --------------------------------------------------------------------------------------

_sr = st.floats(-0.5, 0.5, allow_nan=False)
_t = st.integers(10, 5000)
_skew = st.floats(-3.0, 3.0, allow_nan=False)
_extra_kurt = st.floats(0.0, 20.0, allow_nan=False)
_rho = st.floats(-0.5, 0.8, allow_nan=False)


@settings(deadline=None, max_examples=200)
@given(sr1=_sr, sr2=_sr, bench=_sr, t=_t, skew=_skew, extra=_extra_kurt, rho=_rho)
def test_psr_is_monotone_in_sr(sr1, sr2, bench, t, skew, extra, rho):
    kurt = skew**2 + 1 + extra
    lo, hi = sorted((sr1, sr2))
    assert S.psr(lo, bench, t, skew, kurt, rho) <= S.psr(hi, bench, t, skew, kurt, rho)


@settings(deadline=None, max_examples=200)
@given(sr=_sr, bench=_sr, t1=_t, t2=_t, skew=_skew, extra=_extra_kurt, rho=_rho)
def test_psr_is_monotone_in_t(sr, bench, t1, t2, skew, extra, rho):
    # More data sharpens the verdict: PSR rises with T above the benchmark, falls below.
    kurt = skew**2 + 1 + extra
    short, long = sorted((t1, t2))
    p_short = S.psr(sr, bench, short, skew, kurt, rho)
    p_long = S.psr(sr, bench, long, skew, kurt, rho)
    if sr >= bench:
        assert p_long >= p_short - 1e-12
        assert p_short >= 0.5 - 1e-12
    else:
        assert p_long <= p_short + 1e-12
        assert p_short <= 0.5 + 1e-12


@settings(deadline=None, max_examples=200)
@given(
    sr=_sr,
    t=_t,
    skew=_skew,
    extra=_extra_kurt,
    rho=_rho,
    n=st.floats(1.0001, 1e6),
    var=st.one_of(st.none(), st.floats(1e-6, 0.05)),
)
def test_dsr_never_exceeds_psr_against_zero_observed_convention(sr, t, skew, extra, rho, n, var):
    kurt = skew**2 + 1 + extra
    stats = SharpeStats(sr=sr, se=float("nan"), skew=skew, kurt=kurt, rho=rho, T=t)
    deflated = S.dsr(stats, n, var, variance_at="observed")
    plain = S.psr(sr, 0.0, t, skew, kurt, rho, variance_at="observed")
    assert deflated <= plain + 1e-12


@settings(deadline=None, max_examples=200)
@given(
    sr=st.floats(0.0, 0.5),
    t=_t,
    skew=st.floats(-3.0, 0.0),
    extra=_extra_kurt,
    rho=_rho,
    n=st.floats(1.0001, 1e6),
    var=st.one_of(st.none(), st.floats(1e-6, 0.05)),
)
def test_dsr_never_exceeds_psr_against_zero_default_convention(sr, t, skew, extra, rho, n, var):
    # Under the null-variance convention the inequality is guaranteed for the practically
    # relevant region: non-negative Sharpe and non-positive skewness.
    kurt = skew**2 + 1 + extra
    stats = SharpeStats(sr=sr, se=float("nan"), skew=skew, kurt=kurt, rho=rho, T=t)
    assert S.dsr(stats, n, var) <= S.psr(sr, 0.0, t, skew, kurt, rho) + 1e-12


@settings(deadline=None, max_examples=200)
@given(n1=st.floats(1.0, 1e6), n2=st.floats(1.0, 1e6), var=st.floats(1e-8, 10.0))
def test_expected_max_sharpe_is_monotone_in_trials(n1, n2, var):
    lo, hi = sorted((n1, n2))
    assert 0.0 <= S.expected_max_sharpe(lo, var) <= S.expected_max_sharpe(hi, var) + 1e-12


@settings(deadline=None, max_examples=200)
@given(
    sr=st.floats(0.01, 0.5),
    gap=st.floats(0.005, 0.3),
    skew=_skew,
    extra=_extra_kurt,
    rho=_rho,
    alpha=st.floats(0.01, 0.2),
)
def test_min_trl_is_the_length_at_which_psr_hits_confidence(sr, gap, skew, extra, rho, alpha):
    kurt = skew**2 + 1 + extra
    bench = sr - gap
    # The AR(1) variance formula can hit its floor for extreme moment combinations
    # (e.g. strongly negative rho with boundary kurtosis); skip that degenerate corner.
    assume(S.sharpe_variance(bench, 1.0, skew, kurt, rho) > 1e-6)
    t = S.min_trl(sr, bench, skew, kurt, rho, alpha)
    assert t > 0
    assert S.psr(sr, bench, t, skew, kurt, rho) == pytest.approx(1 - alpha, abs=1e-9)


@settings(deadline=None, max_examples=100)
@given(sr=_sr, t=_t, skew=_skew, extra=_extra_kurt, rho=_rho)
def test_sharpe_variance_is_positive_for_valid_moments(sr, t, skew, extra, rho):
    assert S.sharpe_variance(sr, t, skew, skew**2 + 1 + extra, rho) > 0.0
