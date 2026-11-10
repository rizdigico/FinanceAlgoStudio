# Verdict: meanrev_z-1h

**REJECT** (grade F), planning Sharpe **0.00**

- Mission: `m1-baseline-zoo`  |  Strategy: `meanrev_z`  |  Config: `dd59334c149e602e`
- Instruments: EURUSD, XAUUSD  |  Bars: 1h
- Parameters: `{"window": 48, "enter": 2.0, "exit": 0.5, "max_hold": 96, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T12:16:21Z

**Why:**

- edge does not survive realistic costs (G2)

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-1.13; placebo_max_sr=-0.4537; timing_p=0.5238; tripwire=False |  |
| G2 | fail | mean_ret_1x=-0.0002222; mean_ret_1.5x=-0.0003092; mean_ret_2x=-0.0003961; mean_ret_optimistic=-0.0002222; breakeven_cost_mult=inf | not profitable after modelled costs |
| G3 | not run | | stopped at an earlier hard gate |
| G4 | not run | | stopped at an earlier hard gate |
| G5 | not run | | stopped at an earlier hard gate |
| G6 | not run | | stopped at an earlier hard gate |

History: 2787 trading days, 2356 trades. Net annual Sharpe -1.16.
