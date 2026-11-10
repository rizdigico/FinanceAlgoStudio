# Mission m2-crypto-funding: Crypto perpetual funding and basis

Created 2026-11-10. Status: closed (no edge; D parked).

## Hypothesis
Funding on Binance USDT perps carries information (crowding) and is a cash flow that a cross-sectional long/short can harvest; this may survive costs on some horizon.

## Mechanism
Why should this edge exist, and who is on the other side of the trade?

Longs pay shorts when perps trade rich to spot; persistent funding is a premium for leverage demand (harvestable by the short side) and extreme funding signals crowded positioning that unwinds (negative subsequent returns). Counterparties: leveraged retail longs paying for exposure.

## Scope (fixed before the first run)
- Instruments: 12 Binance USDT perps (BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC BCH DOT)
- Bar size(s): 4h (idea A, B, D; 8h is not a supported engine frequency, 4h opens/closes align with the 00/08/16 UTC settlements), 1h (idea C, and a premium-index/basis idea E only if A-D justify it).
- Split: DISCOVERY 2020-01-01..2022-12-31 (`end="2023-01-01"`, exclusive); CONFIRMATION 2023-01-01..2024-06-30, at most 3 candidates, once each. Lockbox (>= 2024-07-01) never touched; the provider wrapper raises on `full`/`unlock`.
- Parameters that may be searched, and their ranges (fixed before the first run):
  - A `m2_fundcarry_xs` (cross-sectional carry, short top-k funding / long bottom-k): k in {2,4}, rebalance in {2,6,18} 4h-bars (= 8h/24h/72h), funding smoothing in {1 settlement, 3 settlements}. 12 configs.
  - B `m2_fundz` (own-coin funding z-score crowding signal): window in {180, 540} bars (30d, 90d), threshold in {1.5, 2.5} sigma, sign in {-1 fade, +1 follow}, hold fixed 6 bars (24h). 8 configs. Both signs are searched because the descriptive pass showed a positive pooled funding/return relation in the 2020-21 bull market.
  - C `m2_settle_drift` (1h bars, long after a settlement with funding >= thr): thr in {5,10} bps, hold in {1,4} hours. 4 configs. Motivated by one conditional cell seen in the descriptive pass (post-settlement hour after very high funding); the hour-of-day table itself showed no effect beyond chance.
  - D `m2_fundmom_xs` (cross-sectional blend of low-funding rank and momentum rank): lookback L in {42,180} bars, funding/momentum blend weight w in {0.5,1,99} (99 ~ pure momentum, as a control), k=3, rebalance 24h. 6 configs.
  - A2 `m2_fundrel_xs` (added after the A scan, BEFORE it was run, see Log 2026-11-10): like A but ranks funding relative to the coin's own trailing 30-day mean: k in {2,4}, rebalance in {6,18}. 4 configs.
  - E (basis, premiumIndexKlines): only if A-D justify it; at most 8 configs, declared in the Log before the run.
- Primary metric: net Sharpe after costs (scan reports 0x / 0.25x / 1x cost multiples; a scan is a map, not a verdict)
- Planned number of configurations: 34 in A-D (+A2) on discovery (+ up to 8 for E), at most 3 confirmation runs, then `validate` on any survivor with its searched grid.

## Log
Dated notes: what was tried, what was learned, what was abandoned and why.

### 2026-11-10 (m2 researcher)
- Descriptive pass on discovery (`describe.py`, `describe2.py`; no trials). Funding is mostly the 1 bp/8h interest floor
  (41% of settlements for BTC/ETH); 2020-22 mean 0.4-2.2 bp/8h, 2021 mean 3.3 bp, 2022 mean -0.3 bp. Persistence is high
  (autocorr 0.76 at 8h, 0.46 at 3 days). BNB funding sits at ~0 (median 0) unlike the others. Pooled funding level vs forward return is
  POSITIVE in the 2020-21 bull (high funding = coin rallying), not contrarian. Cross-sectional: long lowest / short highest funding earned
  a positive price spread, 72h spread 53-83 bp (naive t 4.2-4.6, overlapping windows, effective t about 1.4-1.5), plus a funding spread of 4-7 bp/8h.
  Hour-of-day means show nothing beyond chance across 24 hours. One conditional cell stood out: the hour after a settlement with funding >= 10 bp (+26 bp).
- Scans run (discovery, `run_scan.py`): A (12), B (8), C (4), D (6). Results in `results/`.
- Diagnostics (descriptive, no trials): `decomp.py` shows A's gross is mostly PRICE spread, not funding cash flow; `diag_A.py` shows about half
  of A's price P&L is a persistent long-BNB position (BNB has the lowest funding by construction), i.e. coin identity + survivorship. Therefore A2 (funding relative
  to own trailing mean) is added as a 4-config check before anything goes to confirmation.
- A2 scan (4 configs): best k=2, rebal 18: gross 2.09, 1x 1.78.
- Confirmation (each once): A (2,18,3) gross 0.52 / 1x 0.18; A2 (2,18) gross 0.41 / 1x -0.05; D (L42, w99) gross 2.10 / 1x 1.28. Funding cash flow of A
  was unchanged in confirmation (0.59% a year) while its price component faded (2.0% to 0.29% a year).
- `lab.validate` on D (L42, w=99, grid of 6): PARK, grade F, planning Sharpe 0.20 (deflated Sharpe 0.63, PBO 0.30, 43 trials). Lockbox not opened.
- E (basis) not pursued; see REPORT.md "Not done".
- `diag_C.py`, `diag_C2.py`: the C cell is consistent across symbols and years but ALL of it (+30 bp) happens inside the first
  1-minute bar after the settlement; entering one minute later returns -4.7 bp before costs. It is not executable; C is not carried forward.

## Outcome
Verdicts are written to `verdicts/` by the gauntlet. Summarise here when the mission closes,
including what did NOT work.

**Outcome (2026-11-10): no funding or basis edge found.** Cross-sectional funding carry (A) and relative-funding crowding (A2) looked strong on discovery and
failed confirmation (net Sharpe 0.18 and -0.05); own-coin funding z-score (B) has no contrarian effect; settlement-hour drift (C) is a one-minute artefact that cannot be traded;
funding adds nothing to cross-sectional momentum (D). The funding cash flow itself is real and stable but about equal to its trading cost at the needed turnover. The only configuration that
confirmed is plain cross-sectional momentum (funding weight about zero), verdict PARK (grade F, planning Sharpe 0.20); it is not a funding idea. Untested: delta-neutral spot/perp harvest,
premium-index (basis) signals. See `REPORT.md`.
