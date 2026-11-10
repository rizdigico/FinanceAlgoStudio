# Verdict: m2 XS momentum L42 (w=99, funding weight ~0)

**PARK** (grade F), planning Sharpe **0.20**

- Mission: `m2-crypto-funding`  |  Strategy: `m2_fundmom_xs`  |  Config: `47ddc3ed3d4093bb`
- Instruments: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT, DOGEUSDT, ADAUSDT, LINKUSDT, AVAXUSDT, LTCUSDT, BCHUSDT, DOTUSDT  |  Bars: 4h
- Parameters: `{"k": 3, "rebal": 6, "L": 42, "w": 99.0, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T13:31:03Z

**Why:**

- downgraded: marginal overfitting probability
- evidence too weak after downgrades

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-0.8366; placebo_max_sr=0.4385; timing_p=0.04762; tripwire=False |  |
| G2 | pass | mean_ret_1x=8.653e-05; mean_ret_1.5x=7.032e-05; mean_ret_2x=5.411e-05; mean_ret_optimistic=8.653e-05; breakeven_cost_mult=3.669 |  |
| G3 | pass | sharpe_annual=1.616; sharpe_se_annual=0.4688; skew=1.253; kurtosis=14.99; autocorr=0.03545; trials_logged=43; trials_avg_corr=0.1446; trials_effective=7.16; deflated_sharpe=0.6321; psr_vs_zero=0.9995; trimmed_sharpe_positive=True; min_track_record_days=406 |  |
| G4 | warn | configs=6; pbo=0.302; median_oos_sharpe=1.341; oos_sharpe_p10=0.307; oos_sharpe_p90=2.076; oos_negative_share=0.03571; cpcv_splits=28 | marginal probability of backtest overfitting |
| G5 | pass | max_year_share=0.3764; positive_years=5/6; mean_ret_delay=8.209e-05; mean_ret_slippage=8.221e-05; mean_ret_missed_trades=7.904e-05; worst_neighbour_ratio=None; fails=0 |  |
| G6 | n/a |  | lockbox not opened |

History: 1643 trading days, 2757 trades. Net annual Sharpe 1.62.
