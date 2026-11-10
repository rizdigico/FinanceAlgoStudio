# Verdict: time_of_day-1h

**REJECT** (grade F), planning Sharpe **0.00**

- Mission: `m1-baseline-zoo`  |  Strategy: `time_of_day`  |  Config: `10d7f269dd88a0ba`
- Instruments: EURUSD, XAUUSD  |  Bars: 1h
- Parameters: `{"start_hour": 0.0, "end_hour": 7.0, "direction": 1, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T12:16:22Z

**Why:**

- edge does not survive realistic costs (G2)

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-2.822; placebo_max_sr=-1.68; timing_p=0.09524; tripwire=False |  |
| G2 | fail | mean_ret_1x=-0.0002215; mean_ret_1.5x=-0.0003613; mean_ret_2x=-0.0005011; mean_ret_optimistic=-0.0002215; breakeven_cost_mult=inf | not profitable after modelled costs |
| G3 | not run | | stopped at an earlier hard gate |
| G4 | not run | | stopped at an earlier hard gate |
| G5 | not run | | stopped at an earlier hard gate |
| G6 | not run | | stopped at an earlier hard gate |

History: 2787 trading days, 4850 trades. Net annual Sharpe -1.90.
