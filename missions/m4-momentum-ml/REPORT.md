# Mission m4: low-frequency momentum and machine learning

10 November 2026. Development data only (to 2024-06-30); the lockbox was never opened.
Written by the orchestrating session from the researcher's hand-back (the researcher could not
write this file). Per-configuration numbers are in `results/table_discovery.md` and
`results/*.json`; gauntlet output is in `verdicts/`.

## Bottom line

**No edge validated.**

- Crypto momentum earned a net Sharpe of 1.3 to 1.6 at full costs in both discovery and
  confirmation, but that is barely above an always-long, volatility-targeted basket of the same
  coins (1.33 in discovery, 1.04 to 1.55 in confirmation). All three gauntlet runs ended PARK
  (grade F, planning Sharpe 0).
- FX, gold and index CFDs showed nothing: best pooled gross Sharpe about 0.2, negative at
  standard costs.
- Machine learning added nothing beyond momentum and market beta: below its own rule, alpha
  against the long basket t = 0.2, and as a filter it cut crypto Sharpe from 1.57 to 1.41.

## What was run

122 trials (111 discovery, 4 confirmation, 7 full development).

- **Universe.** Crypto: 12 perps. FX/CFD: EURUSD, XAUUSD, US500, USTEC, UK100. JP225 could not
  load (no USDJPY on disk); UK100 uses a stale GBPUSD rate after 2019; DE40 excluded.
- **Splits.** Crypto discovery 2020-2022, confirmation 2023 to mid-2024. FX/CFD discovery
  2015-2020, confirmation 2021 to mid-2024. All selection on discovery.
- **Stage A, rules** (10% volatility target per instrument, equal weight):
  A1 sign of the trailing 1/2/4/8/12-week return on 1d and 4h bars; A2 library `trend_ema` and
  `donchian` at slow settings; A3 trend with a strength filter; A4 crypto cross-sectional
  momentum, weekly rebalance; A5 one pooled run over 17 instruments. Diagnostics, not used for
  selection: an always-long basket, and long-only and short-only legs.
- **Stage B, machine learning** (`PanelML`, a pooled walk-forward model refit every 90 days on
  purged labels; 25 trailing features including funding, BTC or US500 momentum and market
  momentum): B1 LightGBM direction; B2 logistic regression; B3 volatility-scaled-return
  regressor; B4 4h bars; B5 the model as a filter on the best rule. No PyTorch model, since no
  tree model showed signal beyond beta.
- **Causality.** Signals and every aux array were rebuilt from data cut at random bars and
  matched on the common prefix in 31 of 31 cases; G1 causality passed on all three gauntlet
  runs.

## Discovery results (net Sharpe at standard costs unless stated)

| Family | Crypto (12) | FX/CFD (5) |
|---|---|---|
| A1 momentum 1d, 1/2/4/8/12 weeks | 1.55 / 1.57 / 1.07 / 0.82 / 0.34 (gross 1.65 and 1.63 at 1 and 2 weeks) | -0.37 / -0.44 / -0.42 / -0.48 / -0.24 (best gross 0.21) |
| A1 momentum 4h | 1.38 / 1.33 / 1.23 / 0.73 / 0.28 | -0.61 to -0.76 |
| A2 `trend_ema` / `donchian` | 0.27 to 0.48 / 0.41 to 0.97 | -0.14 to -0.72 / -0.52 to -0.85 |
| A3 trend with strength filter (12 configs) | best 1.32, worst 0.24 | best -0.02, worst -0.55 |
| A4 cross-sectional momentum (8 configs) | 0.43 to 1.52; plateau 1.39 to 1.52 at 2-3 weeks | n/a |
| A5 pooled, 2/4/12 weeks | 0.77 / 0.60 / 0.20 over all days | |
| Always-long basket | 1.33 | 0.16 (gross 0.68) |
| Long-only legs, 1/2/4 weeks | 1.53 / 1.46 / 1.00 | 0.03 / -0.04 / -0.06 |
| Short-only legs, 1/2/4 weeks | 0.26 / 0.34 / 0.39 | about -0.5 |
| B1 LightGBM, horizon 2/5/10 | 0.64 / 0.06 / 0.23 | 0.18 / -0.27 / 0.05 |
| B2 logistic, horizon 5 | -0.76, -1.05 | 0.25, -0.01 |
| B3 regressor, horizon 5 | 0.15, 0.09 | 0.01, -0.29 |
| B4 LightGBM 4h | 0.85 / -0.21 | -0.11 / -0.09 |
| B5 model as filter on the best rule | 1.41 / 1.00 (rule alone 1.57) | -0.10 / -0.18 (rule alone -0.24) |

- **Costs barely matter in crypto here.** A 10% volatility target on a 70%-volatility coin is a
  small notional, so standard costs remove only 0.05 to 0.1 of Sharpe; break-even is 16 to 100
  times modelled costs.
- **In FX/CFD no rule survives standard costs.** Long-held index and gold positions lose to
  financing: buy-and-hold falls from 0.68 gross to 0.16.

## Where the crypto number comes from

Long legs earn 1.0 to 1.6 and short legs 0.3 to 0.4, so most of it is long exposure.

Regression on the always-long basket (full development period, standard costs):

| Strategy | Beta | Alpha, % a year | t(alpha) |
|---|---:|---:|---:|
| Momentum, 2 weeks | 0.41 | 12.1 | 2.3 |
| Cross-sectional momentum, 3 weeks, k=3 | 0.01 | 4.0 | 3.0 |
| ML, horizon 2 | 0.34 | 0.7 | 0.2 |

Sharpe by year:

| Year | Basket | Momentum | Cross-sectional | ML |
|---|---:|---:|---:|---:|
| 2020 | 1.71 | 1.38 | 2.09 | 1.61 |
| 2021 | 3.14 | 2.46 | 1.75 | 1.99 |
| 2022 | -1.20 | 0.57 | 0.46 | -0.84 |
| 2023 | 1.80 | 1.65 | 2.01 | 0.46 |
| 2024 H1 | 1.01 | 1.45 | -0.23 | 2.12 |

Momentum's real contribution is 2022, the bear year. In bull years it is below the basket.

## Confirmation and gauntlet

| Candidate | Discovery gross / 0.25x / 1x | Confirmation gross / 0.25x / 1x | Benchmark basket | Gauntlet |
|---|---|---|---|---|
| Cross-sectional momentum, 3 weeks, k=3 | 1.60 / 1.58 / 1.52 | 1.62 / 1.60 / 1.52 | 1.04 to 1.55 | PARK, F |
| Momentum, 2 weeks | 1.63 / 1.61 / 1.57 | 1.45 / 1.42 / 1.32 | same | PARK, F |
| Crypto ML (LightGBM, horizon 2) | 0.70 / 0.68 / 0.63 | 1.15 / 1.11 / 1.00 | same | PARK, F |
| FX/CFD ML (logistic, horizon 5) | 0.54 / 0.47 / 0.25 | 0.40 / 0.30 / 0.015 | 0.04 | not run |

Gauntlet runs (1,644 days, 12 coins, daily bars, standard costs):

| Run | Net Sharpe | Break-even | Deflated Sharpe | PBO / median OOS Sharpe | G5 | Verdict |
|---|---:|---:|---:|---|---|---|
| Momentum, 2 weeks | 1.57 | 20.8x | 0.32 (fail) | 0.07 / 1.56 (pass) | pass | PARK F |
| Cross-sectional, 3 weeks, k=3 | 1.48 | 17.5x | 0.26 (fail) | 0.51 / 1.16 (fail) | pass | PARK F |
| Panel ML, horizon 2 | 0.75 | 9.4x | 0.02 (fail) | 0.59 / 0.14 (fail) | warn | PARK F |

The reason in all three: profitable alone, but not after allowing for the 117 configurations
tried in the mission and the 4.5-year history.

**Universe robustness** (8 coins listed by February 2020, frozen parameters, standard costs):

| Strategy | Sharpe 2020-22 | Sharpe 2023 to mid-2024 |
|---|---:|---:|
| Cross-sectional, k=3 | 1.49 | 0.77 |
| Cross-sectional, k=2 | 1.68 | 0.17 |
| Momentum, 2 weeks | 1.19 | 1.43 |
| Always-long basket | 1.01 | 1.41 |

The cross-sectional result is not stable to the choice of coins. Time-series momentum is
stable but equals the basket in 2023-24.

## Machine learning versus the rule

Same instruments and period, standard costs:

| | Crypto | FX/CFD |
|---|---:|---:|
| Best rule | 1.76 | -0.13 |
| ML alone | 0.74 | 0.28 |
| ML as a filter on the rule | 1.63 | -0.11 |
| Always-long basket | 1.44 | 0.32 |

- The model did not relearn own-asset momentum (it agrees with the 2-week momentum sign about
  half the time). It learned market beta: the top features by gain are market and BTC momentum,
  and its returns correlate 0.56 to 0.58 with the long basket.
- The spread across horizons (0.64 down to 0.06) says the best variant is mostly selection.
- Crypto ML trades only from October 2020, so its discovery sample is 2.25 years of one regime.

## Threats to validity

1. **Survivorship.** The 12 coins are today's liquid names; four entered after their runs.
2. **Regime.** One cycle in 4.5 years; the basket itself earned 1.3 to 1.6.
3. **Selection.** 117 trials before the gauntlet; the candidates share coins and regime, so two
   good confirmations are one piece of evidence.
4. **Effective sample.** Coins move together, so the ML sample is far smaller than its row count.
5. **Costs and capacity.** Binance-like costs; small-alt slippage and capacity not modelled.
6. **Data.** Index CFDs are bid-only with a modelled spread; UK100 uses a stale currency rate.

## Not checked

No evidence after June 2024 (lockbox closed). PropSim not run. No PyTorch model, per-symbol
model, hyper-parameter search or order-flow features. No 4h cross-sectional momentum, stops,
volatility-managed leverage or regime-conditioned rules. Delisted coins are not on disk.

## Library issues raised

1. The surrogate-market placebo paid long-biased strategies on high-volatility assets a
   positive drift. **Fixed** in the standard as version 1.0.1 (see
   `docs/VALIDATION_STANDARD.md`); no verdict depended on it.
2. The trial ledger does not distinguish the data window, so a confirmation run of a scanned
   configuration is not a separate ledger line, and a mission's whole exploration is charged
   against any candidate promoted from it. Open: whether mixed-family missions over-deflate.
3. USDJPY and post-2019 GBPUSD are needed for JP225 and UK100 (download in progress).
4. `PanelML` (a pooled walk-forward model) is a candidate for promotion into the library.
