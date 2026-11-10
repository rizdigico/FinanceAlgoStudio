# PropSim: FTMO 2-Step Challenge (Standard account) (100,000 USD)

Input: `atr_trend-1h`. Profile: **consistent**. 4,000 simulated paths per scenario, 2787 days of history resampled in blocks.

**Deploy rule (positive value at half the planning Sharpe): NOT met.**

| Scenario | Sharpe | Pass | Median days to pass | First payout | Funded breach in 180 days | Payouts in 365 days | Fees | Expected value | Value per fee unit |
|---|---|---|---|---|---|---|---|---|---|
| Planning edge | 0.00 | 29.2% | 96 | 22.2% | 84.2% | 1,842 | 420 | 1,422 | 2.63 |
| Half edge | 0.00 | 29.2% | 96 | 22.2% | 84.2% | 1,842 | 420 | 1,422 | 2.63 |
| Zero edge | 0.00 | 29.2% | 96 | 22.2% | 84.2% | 1,842 | 420 | 1,422 | 2.63 |

**Chosen sizing:**

```json
{
 "evaluation": {
  "scale": 2.8611950574510088,
  "dd_taper": 0.0,
  "dd_taper_floor": 0.25,
  "coast": 0.25,
  "coast_scale": 0.5,
  "daily_stop": 0.04000000000000001,
  "daily_cap": null,
  "lock_target": false,
  "payout_cushion": 0.0
 },
 "funded": {
  "scale": 2.9804115181781343,
  "dd_taper": 0.0,
  "dd_taper_floor": 0.25,
  "coast": 0.0,
  "coast_scale": 0.5,
  "daily_stop": 0.04000000000000001,
  "daily_cap": null,
  "lock_target": false,
  "payout_cushion": 0.0
 }
}
```

Evaluation failures at the planning edge: max drawdown 68.6%, unresolved 2.1%.
- `atr_trend-1h` has verdict REJECT, not Component or Core. Its numbers are illustrative only; it is not cleared for deployment.
- Planning Sharpe is zero: there is no validated edge, so every scenario below is the zero-edge case. Sizing cannot create an edge.
- fees are in EUR but no fx_to_account is set: treated 1:1 as USD

Days are trading days. Money is in account currency. Sizing is a multiple of each component's unit size (10% annual volatility on the account). Intraday order of highs and lows is unknown, so breaches are judged pessimistically.
