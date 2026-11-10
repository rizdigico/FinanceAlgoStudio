# Verdict: panel_ml-h2-crypto12-1d

**PARK** (grade F), planning Sharpe **0.00**

- Mission: `m4-momentum-ml`  |  Strategy: `panel_ml`  |  Config: `905fd31f256d9ccc`
- Instruments: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT, DOGEUSDT, ADAUSDT, LINKUSDT, AVAXUSDT, LTCUSDT, BCHUSDT, DOTUSDT  |  Bars: 1d
- Parameters: `{"horizon": 2, "retrain_days": 90, "min_train": 1500, "max_train": 60000, "threshold": 0.02, "ann_vol": 0.1, "seed": 7, "model": "lgbm", "label": "dir", "train_stride": 1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T13:42:00Z

**Why:**

- looks profitable alone but not after allowing for the number of trials or the length of history; needs more evidence

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-2.726; placebo_max_sr=-0.4044; timing_p=0.04762; tripwire=False |  |
| G2 | pass | mean_ret_1x=0.0001937; mean_ret_1.5x=0.0001821; mean_ret_2x=0.0001706; mean_ret_optimistic=0.0001937; breakeven_cost_mult=9.36 |  |
| G3 | fail | sharpe_annual=0.752; sharpe_se_annual=0.4818; skew=-0.6849; kurtosis=15.61; autocorr=0.005963; trials_logged=117; trials_avg_corr=0.1121; trials_effective=11.61; deflated_sharpe=0.01756; psr_vs_zero=0.9436; trimmed_sharpe_positive=True; min_track_record_days=1769 |  |
| G4 | fail | configs=6; pbo=0.5883; median_oos_sharpe=0.1406; oos_sharpe_p10=-0.7198; oos_sharpe_p90=1.532; oos_negative_share=0.4286; cpcv_splits=28 | the best in-sample configuration does not hold up out of sample |
| G5 | warn | max_year_share=0.6976; positive_years=4/6; mean_ret_delay=0.0001554; mean_ret_slippage=0.0001906; mean_ret_missed_trades=0.0001858; worst_neighbour_ratio=0.9763; fails=1 | one year supplies 70% of the profit |
| G6 | n/a |  | lockbox not opened |

History: 1644 trading days, 1852 trades. Net annual Sharpe 0.75.
