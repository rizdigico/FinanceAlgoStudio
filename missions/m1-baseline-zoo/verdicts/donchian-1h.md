# Verdict: donchian-1h

**REJECT** (grade F), planning Sharpe **0.00**

- Mission: `m1-baseline-zoo`  |  Strategy: `donchian`  |  Config: `7d5ecd7f4a6835f0`
- Instruments: EURUSD, XAUUSD  |  Bars: 1h
- Parameters: `{"entry": 55, "exit": 20, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T12:16:20Z

**Why:**

- edge does not survive realistic costs (G2)

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-0.6852; placebo_max_sr=-0.2558; timing_p=0.7143; tripwire=False |  |
| G2 | fail | mean_ret_1x=-0.00016; mean_ret_1.5x=-0.0002274; mean_ret_2x=-0.0002948; mean_ret_optimistic=-0.00016; breakeven_cost_mult=inf | not profitable after modelled costs |
| G3 | not run | | stopped at an earlier hard gate |
| G4 | not run | | stopped at an earlier hard gate |
| G5 | not run | | stopped at an earlier hard gate |
| G6 | not run | | stopped at an earlier hard gate |

History: 2787 trading days, 1548 trades. Net annual Sharpe -0.72.
