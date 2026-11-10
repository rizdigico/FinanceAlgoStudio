# Verdict: tom_INDEX4_pre0_post2

**PARK** (grade F), planning Sharpe **0.00**

- Mission: `m3-sessions`  |  Strategy: `turn_of_month`  |  Config: `32db38dfab0d1785`
- Instruments: US500, USTEC, UK100, JP225  |  Bars: 15m
- Parameters: `{"pre": 0, "post": 2, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T13:35:56Z

**Why:**

- looks profitable alone but not after allowing for the number of trials or the length of history; needs more evidence

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-0.3704; placebo_max_sr=0.2631; timing_p=0.04762; tripwire=False |  |
| G2 | pass | mean_ret_1x=5.415e-05; mean_ret_1.5x=4.381e-05; mean_ret_2x=3.347e-05; mean_ret_optimistic=5.415e-05; breakeven_cost_mult=3.618 |  |
| G3 | fail | sharpe_annual=0.5704; sharpe_se_annual=0.3587; skew=0.1524; kurtosis=31.62; autocorr=0.09837; trials_logged=62; trials_avg_corr=0.08712; trials_effective=14.53; deflated_sharpe=1.875e-12; psr_vs_zero=0.9444; trimmed_sharpe_positive=False; min_track_record_days=2615 | profit depends on the best 1% of days |
| G4 | pass | configs=6; pbo=0.0143; median_oos_sharpe=0.507; oos_sharpe_p10=-0.1141; oos_sharpe_p90=1.264; oos_negative_share=0.1786; cpcv_splits=28 |  |
| G5 | warn | max_year_share=0.4801; positive_years=7/10; mean_ret_delay=4.242e-05; mean_ret_slippage=5.108e-05; mean_ret_missed_trades=4.881e-05; worst_neighbour_ratio=-0.01038; fails=1 | sign flips under a small parameter change: pre=1 |
| G6 | n/a |  | lockbox not opened |

History: 2452 trading days, 454 trades. Net annual Sharpe 0.57.
