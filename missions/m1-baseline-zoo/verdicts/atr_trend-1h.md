# Verdict: atr_trend-1h

**REJECT** (grade F), planning Sharpe **0.00**

- Mission: `m1-baseline-zoo`  |  Strategy: `atr_trend`  |  Config: `960dd117eaa009ef`
- Instruments: EURUSD, XAUUSD  |  Bars: 1h
- Parameters: `{"fast": 20, "slow": 100, "atr": 20, "stop_atr": 3.0, "ann_vol": 0.1}`
- Standard: RVS-1.0  |  Run: 2026-11-10T12:16:22Z

**Why:**

- edge does not survive realistic costs (G2)

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-0.6051; placebo_max_sr=-0.1686; timing_p=0.1429; tripwire=False |  |
| G2 | fail | mean_ret_1x=-7.385e-05; mean_ret_1.5x=-0.0001465; mean_ret_2x=-0.0002192; mean_ret_optimistic=-7.385e-05; breakeven_cost_mult=inf | not profitable after modelled costs |
| G3 | not run | | stopped at an earlier hard gate |
| G4 | not run | | stopped at an earlier hard gate |
| G5 | not run | | stopped at an earlier hard gate |
| G6 | not run | | stopped at an earlier hard gate |

History: 2787 trading days, 1526 trades. Net annual Sharpe -0.30.
