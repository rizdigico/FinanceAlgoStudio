# M2 report: crypto perpetual funding and basis

Author: m2 researcher session, 2026-11-10. Mission card: `CARD.md`. Verdict file: `verdicts/`. Everything here is on
development data (to 2024-06-30); the lockbox (from 2024-07-01) was never opened or read, and the provider wrapper
`xsprovider.py` raises on `full()`/`unlock()`.

## Bottom line

No tradable funding or basis edge was found. The funding-based cross-sectional strategies (A carry and A2 relative-funding) looked good on
discovery (net Sharpe 1.4 and 1.8 at full costs) and collapsed on confirmation (gross Sharpe 0.5 and 0.4, net 0.18 and -0.05); the funding
cash flow itself was real and stable (about 0.6% a year on the sleeve capital) but is the size of the transaction costs at the turnover needed,
and the price component that made discovery look good disappeared. The only configuration that held up (cross-sectional momentum, funding weight about zero, confirmation net Sharpe 1.28) is not a
funding or basis effect, and the gauntlet verdict for it is **PARK (grade F, planning Sharpe 0.20)**: nothing in this mission is an edge by `validate`.

## What was done and in what order

1. Descriptive pass on discovery only (2020-01-01 to 2022-12-31), no trials: `describe.py`, `describe2.py` and their outputs.
2. Registered the mission and wrote the Scope (instruments, bar sizes, parameter ranges, planned configurations) before the first run.
3. Built `xsprovider.py` (point-in-time cross-sectional panel in `aux`) and `strategies.py`; checked that the panel is prefix-invariant
   (`check_point_in_time.py`: features computed on data ending 2022-06-01 equal those computed on data ending 2023-01-01 for all common bars).
4. Discovery scans, `lab.scan` with cost multiples 0, 0.25, 1: A (12 configs), B (8), C (4), D (6).
5. Diagnostics on A and C (descriptive, not trials), which showed A's discovery P&L was half a persistent long-BNB position and C was a
   one-minute artefact. Added A2 (4 configs, declared in the card before it was run) to separate coin identity from time-varying crowding.
6. Confirmation (2023-01-01 to 2024-06-30), once each, three candidates chosen on discovery: A top config, A2 top config, D top config.
7. `lab.validate` on the one candidate that held up, full development period, full costs, with the searched grid.
8. Not pursued: E (basis from `premiumIndexKlines`), see "Not done".

## Descriptive findings (discovery, 2020-2022)

- Funding is mostly the interest floor. 8-hourly rate of exactly 1 bp is 41-42% of settlements for BTC and ETH; mean 0.35 to 2.2 bp per 8h by symbol;
  annualised 4% (SOL, BNB) to 24% (XRP). BNB is unlike the rest: median 0, only 25% positive. By year the 12-coin mean was 1.7 bp (2020),
  3.3 bp (2021), -0.3 bp (2022); annualised, 13.8%, 36.3%, -4.8%, and 4.5% (2023), 14.3% (2024 H1) (`results/funding_yield_by_year.txt`).
- Persistence is high: autocorrelation 0.76 at 8h, 0.61 at 1 day, 0.46 at 3 days, 0.34 at 1 week. Cross-sectional rank autocorrelation 0.57, 0.45, 0.33, 0.27.
  Cross-sectional dispersion of funding fell every year (std 3.0, 2.5, 1.5 bp).
- Funding level versus subsequent return of the same coin is not contrarian. Pooled over 2020-22, high funding was followed by HIGHER returns
  (>10 bp: +24 bp over 8h, +79 bp over 24h, +216 bp over 72h): high funding marks a rallying market. Correlations are about 0.01 to 0.02.
- Cross-sectionally the sign flips. Long lowest / short highest funding had a positive price spread (72h: 83 bp for k=2, 65 bp for k=3, 53 bp for k=4; naive t 4.2 to 4.6 on overlapping windows,
  effective t roughly 1.4 to 1.5), plus a funding spread of 4.3 to 7.3 bp per 8h between the extremes.
- Settlement-hour timing (idea c): the 24 hour-of-day means (pooled over 12 coins) show nothing beyond chance (max |t| 2.35 of 24 cells, signs flip across years).
  The hour before settlement is +2.2 bp (t 1.2) and the hour after +1.4 bp (t 0.7). One conditional cell stood out and was tested as idea C (below).

## Every idea tried (discovery, 3 years, equal-weight 12 sleeves, 4h bars except C at 1h)

Sharpe columns are annualised net of costs at 0x (gross, including real funding cash flows), 0.25x and 1x of `configs/costs.yaml`. Break-even bps per side converts the
break-even cost multiple using the average per-side cost of the 12 symbols at 1x, 6.8 bps (commission 5 + slippage 0.5 to 1 + half the modelled spread; BTC 5.75, ETH 5.9, others 7.0).
Trades are flat-to-flat episodes summed over symbols. 0.25x is about 1.7 bps per side.

| idea | params | gross Sharpe | 0.25x Sharpe | 1x Sharpe | break-even x | break-even bps/side | trades (3y) |
|---|---|---|---|---|---|---|---|
| A carry XS | `{'k': 2, 'rebal': 18, 'smooth': 3}` | 1.655 | 1.593 | 1.408 | 6.69 | 46 | 737 |
| A carry XS | `{'k': 4, 'rebal': 2, 'smooth': 1}` | 1.62 | 1.163 | -0.208 | 0.89 | 6 | 6790 |
| A carry XS | `{'k': 2, 'rebal': 2, 'smooth': 3}` | 1.601 | 1.348 | 0.591 | 1.59 | 11 | 2646 |
| A carry XS | `{'k': 2, 'rebal': 2, 'smooth': 1}` | 1.235 | 0.791 | -0.539 | 0.7 | 5 | 4735 |
| A carry XS | `{'k': 2, 'rebal': 18, 'smooth': 1}` | 1.224 | 1.163 | 0.978 | 4.97 | 34 | 743 |
| A carry XS | `{'k': 2, 'rebal': 6, 'smooth': 3}` | 1.203 | 1.057 | 0.621 | 2.07 | 14 | 1753 |
| A carry XS | `{'k': 4, 'rebal': 18, 'smooth': 1}` | 1.175 | 1.119 | 0.951 | 5.24 | 36 | 1068 |
| A carry XS | `{'k': 4, 'rebal': 18, 'smooth': 3}` | 1.164 | 1.111 | 0.952 | 5.49 | 37 | 1010 |
| A carry XS | `{'k': 4, 'rebal': 2, 'smooth': 3}` | 1.095 | 0.839 | 0.072 | 1.07 | 7 | 3679 |
| A carry XS | `{'k': 4, 'rebal': 6, 'smooth': 3}` | 0.949 | 0.787 | 0.302 | 1.47 | 10 | 2477 |
| A carry XS | `{'k': 2, 'rebal': 6, 'smooth': 1}` | 0.792 | 0.636 | 0.168 | 1.27 | 9 | 1923 |
| A carry XS | `{'k': 4, 'rebal': 6, 'smooth': 1}` | 0.685 | 0.505 | -0.035 | 0.95 | 6 | 2773 |
| A2 relative-funding XS | `{'k': 2, 'rebal': 18}` | 2.086 | 2.009 | 1.779 | 6.78 | 46 | 843 |
| A2 relative-funding XS | `{'k': 4, 'rebal': 6}` | 1.539 | 1.348 | 0.775 | 2.01 | 14 | 2913 |
| A2 relative-funding XS | `{'k': 2, 'rebal': 6}` | 1.516 | 1.348 | 0.842 | 2.25 | 15 | 1971 |
| A2 relative-funding XS | `{'k': 4, 'rebal': 18}` | 1.323 | 1.253 | 1.045 | 4.75 | 32 | 1281 |
| B own-coin z | `{'sign': 1, 'thr': 1.5, 'window': 180}` | 0.262 | 0.225 | 0.114 | 1.76 | 12 | 1369 |
| B own-coin z | `{'sign': 1, 'thr': 1.5, 'window': 540}` | 0.2 | 0.171 | 0.085 | 1.73 | 12 | 1059 |
| B own-coin z | `{'sign': 1, 'thr': 2.5, 'window': 180}` | 0.167 | 0.138 | 0.05 | 1.43 | 10 | 799 |
| B own-coin z | `{'sign': 1, 'thr': 2.5, 'window': 540}` | 0.147 | 0.127 | 0.068 | 1.85 | 13 | 517 |
| B own-coin z | `{'sign': -1, 'thr': 2.5, 'window': 540}` | -0.147 | -0.167 | -0.227 | 0.0 | 0 (gross <= 0) | 517 |
| B own-coin z | `{'sign': -1, 'thr': 2.5, 'window': 180}` | -0.167 | -0.196 | -0.284 | 0.0 | 0 (gross <= 0) | 799 |
| B own-coin z | `{'sign': -1, 'thr': 1.5, 'window': 540}` | -0.2 | -0.229 | -0.316 | 0.0 | 0 (gross <= 0) | 1059 |
| B own-coin z | `{'sign': -1, 'thr': 1.5, 'window': 180}` | -0.262 | -0.3 | -0.411 | 0.0 | 0 (gross <= 0) | 1369 |
| C settlement drift | `{'hold': 1, 'thr_bps': 5.0}` | 2.118 | 1.733 | 0.503 | 1.29 | 9 | 4148 |
| C settlement drift | `{'hold': 1, 'thr_bps': 10.0}` | 2.03 | 1.826 | 1.145 | 2.09 | 14 | 1622 |
| C settlement drift | `{'hold': 4, 'thr_bps': 5.0}` | 0.92 | 0.697 | 0.012 | 1.01 | 7 | 4148 |
| C settlement drift | `{'hold': 4, 'thr_bps': 10.0}` | 0.85 | 0.715 | 0.294 | 1.5 | 10 | 1622 |
| D funding+momentum XS | `{'L': 42, 'w': 99.0}` | 2.398 | 2.271 | 1.889 | 4.72 | 32 | 1791 |
| D funding+momentum XS | `{'L': 42, 'w': 1.0}` | 2.154 | 1.962 | 1.385 | 2.8 | 19 | 2438 |
| D funding+momentum XS | `{'L': 180, 'w': 99.0}` | 1.965 | 1.903 | 1.719 | 7.99 | 54 | 841 |
| D funding+momentum XS | `{'L': 180, 'w': 1.0}` | 1.893 | 1.741 | 1.286 | 3.11 | 21 | 2051 |
| D funding+momentum XS | `{'L': 42, 'w': 0.5}` | 1.677 | 1.473 | 0.864 | 2.06 | 14 | 2597 |
| D funding+momentum XS | `{'L': 180, 'w': 0.5}` | 1.497 | 1.335 | 0.849 | 2.31 | 16 | 2370 |

Confirmation (2023-01-01 to 2024-06-30, one run each, parameters frozen from discovery; 547 days, about 30 days of which are indicator warm-up with no positions):

| candidate | gross Sharpe | 0.25x Sharpe | 1x Sharpe | break-even x | break-even bps/side | trades | verdict |
|---|---|---|---|---|---|---|---|
| A `{'k':2,'rebal':18,'smooth':3}` | 0.52 | 0.44 | 0.18 | 1.55 | 10.5 | 340 | failed (no gauntlet run) |
| A2 `{'k':2,'rebal':18}` | 0.41 | 0.29 | -0.05 | 0.89 | 6.1 | 451 | failed (no gauntlet run) |
| D `{'L':42,'w':99.0}` (funding weight about 0) | 2.10 | 1.89 | 1.28 | 2.58 | 17.6 | 941 | gauntlet: PARK, grade F, planning Sharpe 0.20 |

The standard error of an annual Sharpe over 1.5 years is about 0.8, so the confirmation of D is consistent with discovery and A and A2 are statistically indistinguishable from zero (and from their discovery values only at the
edge, given they were the best of 12 and 4 configs).

Gauntlet for D (`verdicts/`), full development period 2020 to 2024-06-30, full costs, grid = D's 6 configs: G1 pass (causal, deterministic, placebo mean Sharpe -0.84); G2 pass (break-even 3.7x); G3 Sharpe 1.62 (SE 0.47),
deflated Sharpe 0.63 with 43 mission trials logged at that point; G4 warn (PBO 0.30, median out-of-sample Sharpe 1.34); G5 pass. Selection bias charged 1.06 Sharpe over 38 selections, leaving a shrunk Sharpe of 0.28 and planning Sharpe 0.20.
Verdict PARK (marginal overfitting probability, evidence too weak after downgrades). The lockbox was not opened.

## What the results mean

**A, carry (short highest funding, long lowest).** Decomposition (`decomp.py`, descriptive, reproduces the engine's gross Sharpe to two decimals) shows the discovery gross was mostly price, not funding:
for the best config funding cash flow was 0.62% a year (Sharpe 8.8 on its own) and price 2.0% a year (Sharpe 1.3). About half of the price P&L was a persistent long BNB position (BNB funding sits near zero, so it ranks lowest almost always, and BNB
rose through 2020-21): coin identity plus survivorship, not a carry harvest. On confirmation the funding cash flow was unchanged (0.59% a year) while the price component fell to 0.29% a year; total gross Sharpe 0.52.
The funding income alone is real but small: turnover is 6 to 8 times capital a year, which at 6.8 bps per side costs about 0.4 to 0.6% a year, roughly all of the income. At low-fee accounts (0.25x) about three quarters of it would be left, an edge of roughly 0.45% a year on sleeve capital, with price noise 5 times larger than that.

**A2, relative funding (rank funding minus the coin's own 30-day mean).** Added to separate time-varying crowding from coin identity. Discovery looked best of all (gross Sharpe 2.09, 1x 1.78 for k=2, 72h) with the P&L spread over coins and years, funding cash flow only 0.3% a year. On confirmation gross 0.41, net -0.05. Discovery looks like a
2020-22 effect (a bull market, a crash and a bear market in one sample) that did not persist. I cannot tell from this data whether the discovery effect was real and decayed, or noise selected from 16 configs of a correlated family.

**B, own-coin z-score.** The contrarian version (fade high funding) has negative gross Sharpe in all four configs (-0.15 to -0.26). The momentum version is slightly positive (0.15 to 0.26 gross, 0.05 to 0.11 at 1x), which is just the bull-market relation above. No edge.
Both signs were searched, so the positive side is a selected result and is anyway too small to trade.

**C, post-settlement drift.** Looks excellent on 1h bars (gross Sharpe 2.0 to 2.1 for the 1-hour hold, 1.15 at 1x for threshold 10 bp) and is consistent across symbols, years and settlement hours (settlement-level t 2.6 on 404 settlements over 193 days). But the entire effect, about +30 bp, occurs inside the first
1-minute bar after the settlement; entering at minute 1 gives -4.7 bp, at minute 5 -1.7 bp, at minute 15 -6.4 bp before any cost (`diag_C2.py`). It cannot be captured with a decision made on the settled rate, so the 1h backtest overstates what is executable. Not confirmed and not carried forward. (An implementable version would have to enter before the settlement on the estimated rate, which needs sub-minute premium data and pays the funding being forecast; not tested.)

**D, funding plus momentum.** Pure cross-sectional momentum (w=99, funding weight about 0) is the best D config on discovery (1x Sharpe 1.89 for 7-day lookback, 1.72 for 30-day), and every blend with funding is worse (w=1: 1.39 and 1.29; w=0.5: 0.86 and 0.85). Funding adds nothing to momentum here and subtracts from it.
Momentum itself held up in confirmation (1x Sharpe 1.28) and got PARK from the gauntlet. It is a different mission's idea (cross-sectional crypto momentum); it is reported here because it was the best result of the funding-adjusted-momentum idea and because it
is a control showing where the signal was. It carries heavy survivorship risk (12 coins that are today's liquid survivors, with winners over-represented by construction) and I have not tested that.

## Where gross edge exists and what it would take

- Gross edge on discovery existed in A (Sharpe 0.7 to 1.7), A2 (1.3 to 2.1), C (0.85 to 2.1) and D (1.5 to 2.4). After confirmation only D survives.
- Break-even all-in cost per side for the discovery-selected A configs: 34 to 46 bps at 72h rebalance, 5 to 14 bps at 8h to 24h rebalance. Funding strategies need the 72h horizon: at 8h to 24h rebalancing the costs eat them (1x Sharpe -0.5 to 0.6).
  On confirmation the break-even for A falls to 10.5 bps and A2 to 6.1 bps per side, i.e. at or below a taker round trip on a standard account; only maker execution or VIP tiers would give a positive net, and the gross itself is statistically zero there.
- D: break-even 32 bps per side on discovery, 17.6 on confirmation, 25 bps on the full development period. It is robust to costs; the problem is statistical evidence and selection (PARK), not cost.

## Capacity and practical notes

- Venue: these are Binance USDT perpetuals. None of the crypto prop programmes in `configs/propfirms` was checked for whether it offers these perps with real funding, which is the first thing to settle for any trade here.
- Hold times and turnover: A and A2 at 72h rebalance hold positions for days to weeks (about 250 episodes a year across 12 symbols for A); annual turnover 6 to 8 times sleeve capital (A) and 7 to 11 (A2); D at 7-day lookback and 24h rebalance turns over about 22 times capital a year.
- Funding is paid on notional and prices swing much more than funding: the funding stream alone has a high Sharpe (4 to 17) but its return is 0.2 to 1% a year on sleeve capital. A clean funding harvest needs a delta-neutral pair (long spot, short perp) so price noise is hedged; that was not tested here (no spot data in the store).
- Funding yield by year (descriptive): annualised 12-coin mean 13.8% (2020), 36.3% (2021), -4.8% (2022), 4.5% (2023), 14.3% (2024 H1); BTC alone 17%, 31%, 4%, 8%, 16%. The yield is regime-dependent, was negative in 2022 and a spot-hedged version would face spot fees, borrowing/margin limits and a regime that turns negative.

## Threats to validity

- Look-ahead: the gauntlet's truncation test cannot see inside `aux`. Each aux array is point-in-time by construction (see `xsprovider.py` docstring): funding comes only from `funding_series` clipped before the lockbox and the value at bar i is the last rate with settlement time <= bar close; ranks compare only values existing at that close; momentum uses closes up to bar i;
  rebalance decisions are taken at fixed absolute-time bars (not index-relative). Empirically, features computed on data ending 2022-06-01 equal those on data ending 2023-01-01 for every common bar, for two symbols and all keys (`check_point_in_time.py`).
  The engine charges funding to the position carried into a bar, before that bar's new orders fill, so a trade cannot receive a settlement it saw.
- Survivorship: the 12 coins are today's liquid survivors; SOL and AVAX enter in Sep 2020 as small coins that later succeeded. This biases long-side results upward (D, and A's long-BNB leg). Not quantified.
- Selection: A/A2 discovery numbers are the best of 12 and 4 configs; D's of 6; the mission ledger holds 43 trials (49 rows including other missions) at the time of the gauntlet.
  C's cell was found in the descriptive pass and then tested on the same data, so its discovery numbers are in-sample by construction.
- Sample: three regime-heavy years (2021 bull, 2022 bear) for discovery and 18 months for confirmation; an annual Sharpe SE of 0.8 over the confirmation period. Funding signals may behave differently in a quiet or mature market (funding dispersion fell each year).
- Data: equal-weight 12 sleeves each vol-targeted to 10% (low absolute returns, Sharpe is scale-free); trade counts are flat-to-flat episodes; mid/trade-bar prices with a modelled spread, so real slippage on small alts in stress is probably worse than modelled; SOL has 101 funding gaps shorter than 8h in the data, not investigated.
- Confirmation window includes about 30 days of warm-up (rolling vol, momentum 30-day) during which no positions are held, which slightly lowers its Sharpe; the same warm-up applies to all three.
- The funding series ends 2024-06-30 16:00 (lockbox); 2023 and 2024 H1 yields shown above are descriptive and were used only after confirmation decisions were fixed.

## Not done

- E, basis from `premiumIndexKlines`: not pursued. Funding is the 8h average of that premium plus the interest term, so the premium carries mostly the same information at higher resolution; A-D gave no durable funding edge, and the three confirmation slots were used. A faster, premium-based predicted-funding signal remains an untested way to anticipate the next settlement (and would be the only route to an implementable version of C).
- Spot-hedged (delta-neutral) funding harvest: needs spot klines and spot costs; not tested. This is the most likely place for a real, if small and regime-dependent, funding yield.
- Gauntlet on A and A2: not run, they failed confirmation. D was validated; its lockbox was not opened and no one should open it for a PARK without a new decision.
- No check of prop-firm eligibility, borrowing limits, or exchange-specific funding-cap and interval changes after 2024.
- No survivorship-corrected universe (delisted or since-failed perps) and no per-coin liquidity capacity estimate.
- The gross decomposition and diagnostics are descriptive and use my own vectorised arithmetic of the strategies' positions; they are not trials.

## Library changes needed (I did not make them)

1. `FREQ_SECONDS` has no 8h; the funding period is 8h. I used 4h bars, whose closes coincide with settlements; native 8h bars would remove the rebalance-phase bookkeeping.
2. `trial_id` uses a data hash that does not include the provider's `start`/`end` clip or aux inputs, so a discovery run and a confirmation or full-period run of the same configuration collide and the later one is silently not logged (and the stored daily returns would be the discovery ones).
   I worked around it in my provider (`data_hash` includes version, start and end); `StoreProvider.data_hash` should include them.
3. The G1 truncation test cannot detect look-ahead in `aux`. A provider-level test (rebuild the provider on end-clipped data and compare aux on the common prefix, as `check_point_in_time.py` does) would cover cross-sectional inputs.
4. `evaluate` equal-weights symbols by capital, so a cross-sectional strategy that holds only 4 to 6 of 12 symbols reports small absolute returns and the engine's `trades` counts per-symbol episodes; a book-level turnover and gross-exposure statistic would help judge cross-sectional strategies.

## Files

`describe.py`, `describe2.py` (+ outputs), `diag_A.py`, `diag_C.py`, `diag_C2.py`, `decomp.py`, `run_decomp*.py`, `yield_table.py`, `check_point_in_time.py`,
`xsprovider.py`, `strategies.py`, `run_scan.py`, `run_confirm.py`, `run_validate.py`, `results/` (scan tables, confirmation, decompositions, funding yields), `verdicts/`.
