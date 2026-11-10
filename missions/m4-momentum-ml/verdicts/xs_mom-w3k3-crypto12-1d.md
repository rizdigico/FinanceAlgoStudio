# Verdict: xs_mom-w3k3-crypto12-1d

**PARK** (grade F), planning Sharpe **0.00**

- Mission: `m4-momentum-ml`  |  Strategy: `xs_mom`  |  Config: `85cb2ce514086b11`
- Instruments: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT, DOGEUSDT, ADAUSDT, LINKUSDT, AVAXUSDT, LTCUSDT, BCHUSDT, DOTUSDT  |  Bars: 1d
- Parameters: `{"weeks": 3, "k": 3, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T13:39:43Z

**Why:**

- looks profitable alone but not after allowing for the number of trials or the length of history; needs more evidence

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=0.2555; placebo_max_sr=2.084; timing_p=0.3333; tripwire=False |  |
| G2 | pass | mean_ret_1x=0.0001162; mean_ret_1.5x=0.0001127; mean_ret_2x=0.0001092; mean_ret_optimistic=0.0001162; breakeven_cost_mult=17.53 |  |
| G3 | fail | sharpe_annual=1.479; sharpe_se_annual=0.4854; skew=0.497; kurtosis=22.72; autocorr=0.03283; trials_logged=117; trials_avg_corr=0.1121; trials_effective=11.61; deflated_sharpe=0.2562; psr_vs_zero=0.9988; trimmed_sharpe_positive=True; min_track_record_days=482.6 |  |
| G4 | fail | configs=8; pbo=0.5105; median_oos_sharpe=1.161; oos_sharpe_p10=0.1846; oos_sharpe_p90=2.023; oos_negative_share=0.07143; cpcv_splits=28 | the best in-sample configuration does not hold up out of sample |
| G5 | pass | max_year_share=0.3711; positive_years=4/6; mean_ret_delay=0.0001067; mean_ret_slippage=0.0001153; mean_ret_missed_trades=0.0001008; worst_neighbour_ratio=None; fails=0 |  |
| G6 | n/a |  | lockbox not opened |

History: 1644 trading days, 558 trades. Net annual Sharpe 1.48.
