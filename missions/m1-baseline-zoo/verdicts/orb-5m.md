# Verdict: orb-5m

**REJECT** (grade F), planning Sharpe **0.00**

- Mission: `m1-baseline-zoo`  |  Strategy: `orb`  |  Config: `e4abc9579eaa921c`
- Instruments: EURUSD, XAUUSD  |  Bars: 5m
- Parameters: `{"open_hour": 13.5, "range_min": 30, "exit_hour": 20.0, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T12:16:30Z

**Why:**

- edge does not survive realistic costs (G2)

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-2.467; placebo_max_sr=-1.591; timing_p=0.04762; tripwire=False |  |
| G2 | fail | mean_ret_1x=-0.0001204; mean_ret_1.5x=-0.0002742; mean_ret_2x=-0.0004386; mean_ret_optimistic=-0.0001204; breakeven_cost_mult=inf | not profitable after modelled costs |
| G3 | not run | | stopped at an earlier hard gate |
| G4 | not run | | stopped at an earlier hard gate |
| G5 | not run | | stopped at an earlier hard gate |
| G6 | not run | | stopped at an earlier hard gate |

History: 2787 trading days, 4796 trades. Net annual Sharpe -1.02.
