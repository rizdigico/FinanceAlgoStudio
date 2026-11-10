# Verdict: ts_mom-w2-crypto12-1d

**PARK** (grade F), planning Sharpe **0.00**

- Mission: `m4-momentum-ml`  |  Strategy: `ts_mom`  |  Config: `8a79d28b4be2eb41`
- Instruments: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT, DOGEUSDT, ADAUSDT, LINKUSDT, AVAXUSDT, LTCUSDT, BCHUSDT, DOTUSDT  |  Bars: 1d
- Parameters: `{"weeks": 2, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T13:39:43Z

**Why:**

- looks profitable alone but not after allowing for the number of trials or the length of history; needs more evidence

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-0.4821; placebo_max_sr=1.143; timing_p=0.04762; tripwire=False |  |
| G2 | pass | mean_ret_1x=0.0005404; mean_ret_1.5x=0.0005268; mean_ret_2x=0.0005132; mean_ret_optimistic=0.0005404; breakeven_cost_mult=20.84 |  |
| G3 | fail | sharpe_annual=1.572; sharpe_se_annual=0.4741; skew=-0.03075; kurtosis=15.27; autocorr=-0.007474; trials_logged=117; trials_avg_corr=0.1121; trials_effective=11.61; deflated_sharpe=0.3175; psr_vs_zero=0.9996; trimmed_sharpe_positive=True; min_track_record_days=394 |  |
| G4 | pass | configs=5; pbo=0.06799; median_oos_sharpe=1.559; oos_sharpe_p10=0.3425; oos_sharpe_p90=2.217; oos_negative_share=0.03571; cpcv_splits=28 |  |
| G5 | pass | max_year_share=0.4571; positive_years=5/6; mean_ret_delay=0.0004967; mean_ret_slippage=0.0005368; mean_ret_missed_trades=0.0005428; worst_neighbour_ratio=0.7736; fails=0 |  |
| G6 | n/a |  | lockbox not opened |

History: 1644 trading days, 2081 trades. Net annual Sharpe 1.57.
