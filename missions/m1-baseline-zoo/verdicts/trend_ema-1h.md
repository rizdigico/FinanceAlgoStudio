# Verdict: trend_ema-1h

**REJECT** (grade F), planning Sharpe **0.00**

- Mission: `m1-baseline-zoo`  |  Strategy: `trend_ema`  |  Config: `2d87c603278d4296`
- Instruments: EURUSD, XAUUSD  |  Bars: 1h
- Parameters: `{"fast": 20, "slow": 100, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T12:16:20Z

**Why:**

- edge does not survive realistic costs (G2)

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-0.6406; placebo_max_sr=-0.2467; timing_p=0.2857; tripwire=False |  |
| G2 | fail | mean_ret_1x=-0.0001204; mean_ret_1.5x=-0.0002008; mean_ret_2x=-0.0002812; mean_ret_optimistic=-0.0001204; breakeven_cost_mult=inf | not profitable after modelled costs |
| G3 | not run | | stopped at an earlier hard gate |
| G4 | not run | | stopped at an earlier hard gate |
| G5 | not run | | stopped at an earlier hard gate |
| G6 | not run | | stopped at an earlier hard gate |

History: 2787 trading days, 1526 trades. Net annual Sharpe -0.43.
