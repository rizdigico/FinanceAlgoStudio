# m3-sessions: session, time-of-day and calendar effects on index CFDs, gold and EURUSD

Written 2026-11-10. Development data only (2015-01-01 to 2024-06-30); the lockbox (from 2024-07-01) was never opened, never
unlocked and never read. Costs are `configs/costs.yaml` throughout; scans additionally show gross (0x) and 0.25x.

## 1. Bottom line

**No tradable edge was found.** Several session/calendar patterns show a gross edge in 2015-2020 (index returns accrued
overnight rather than in the cash session; the euro fell in European hours; gold drifted down into the 3pm London fix), but at the
lab's costs almost all of them are unprofitable: break-even cost multiples are 0.1x to 0.9x for everything except Mon+Tue overnight (1.2x),
turn of month (2.8x) and gold turn of month (3.5x). Of the four candidates sent to the 2021-2024 confirmation, three failed
(Mon+Tue overnight gross Sharpe 1.36 -> 0.32, gold turn of month 0.69 -> 0.18, EURUSD European-hours drift 1.56 -> 0.20) and one held
(turn of month, first two sessions of the month, four indices: gross 0.61 -> 1.02). That one was **PARKED, grade F, planning Sharpe 0.00**
by `validate` (deflated Sharpe about 0 after 62 logged trials; the profit depends on the best 1% of days).

## 2. What was done

* Mission registered first (`CARD.md`, scope written before the first scan). **62 configurations** are in `registry/trials.jsonl`
  under `m3-sessions` (all `explore`; the `validate` promotion run is the same trial id as the discovery scan and was not
  counted twice). Four confirmation runs and one `validate` call were made on top; the ledger de-duplicates by
  (strategy, params, symbols, bar size, data hash), and the data hash does not include the date range, so the confirmation runs are not
  separate ledger lines. They are recorded in `results/confirm_log.jsonl`.
* Split: DISCOVERY 2015-01-01 to 2020-12-31 (`StoreProvider(end="2021-01-01")`), CONFIRMATION 2021-01-01 to 2024-06-30
  (`StoreProvider(start="2021-01-01")`). Up to 4 candidates, each once, parameters frozen. Indicators warm up inside the
  confirmation window (about the first 20 trading days are flat because of the volatility-target lookback).
* Descriptive work first, no trials (`describe.py`, tables in `tables/DESCRIPTIVE.md` and CSVs): hourly returns in local market
  time, sessions, weekday, turn of month, first-vs-last half-hour and gap behaviour, per-year stability and t-statistics.
* Session clock verification (`verify_sessions.py`, `tables/session_verification.csv`): the largest mean 1-minute range near the
  nominal cash open sits at 09:30 New York (US500, USTEC), 08:00 London (UK100) and 09:00 Tokyo (JP225) in every year
  2015-2020, including the weeks in March and October/November when US and European clocks disagree; the close peaks at
  15:59/16:00 New York, 16:30 London (16:34 in 2019-20), 15:00 Tokyo. So the vendor clock correction is consistent with true
  local sessions at the 15 minute resolution used here.
* Strategies live in `strategies.py` (local time via `zoneinfo` on the bar's own timestamp, so causal; day-level statistics use
  strictly earlier days). `check_strategies.py` verified entry/exit local times and that signals computed on truncated history
  equal the full-history signals (0 mismatches for 8 strategies).
* Engineering workaround (disclosed): `USDJPY` is not on disk, so `StoreProvider` raises for JP225. `runlib.Prov` is a
  `StoreProvider` subclass that converts JPY to USD at a constant 1/110. Position size and PnL use the same factor, so the
  USD return stream is unchanged by it (indices carry no per-unit commission). GBPUSD ends in 2019, so UK100 uses a stale
  GBP rate from 2020 (same argument). The lockbox is still enforced by the inherited loader.

### Pre-specified (P) versus found by looking (L)

P (named in the brief or fixed by the literature before the tables were read): overnight vs cash session (a), gold fix windows and
Asia/London drift (b), first-half-hour momentum and opening-range breakout (c), EURUSD Breedon-Ranaldo drift and quiet-hour
reversion (d), turn of month (e), gap reversal (f). L (chosen after reading the discovery tables, so data-mined): Monday/Tuesday
overnight, gold turn of month, long 07:00-08:00 London on US/UK indices, long EURUSD 16:00-16:30 London.
Parameter grids inside P ideas were small (2 to 9 configurations); the TOM variant that survived (pre 0, post 2) was selected from a
grid of 6, and the literature's own window (pre 1, post 3) was the WORST of the six (gross Sharpe -0.05).

## 3. Descriptive findings (discovery, gross, daily observations)

With about 150 hourly cells and 60 session cells examined, a plain |t| above roughly 3.5 is needed to survive a Bonferroni
correction; most of what follows does not clear it, and nothing here is a trial.

* **Overnight vs cash session.** Mean overnight (cash close to next cash open) vs cash-session return, bps/day (t):
  US500 +3.3 (1.6) vs +1.3 (0.6); USTEC +4.9 (2.2) vs +3.2 (1.2); UK100 +2.5 (1.3) vs -2.7 (-1.3); JP225 +4.0 (1.6) vs -0.9 (-0.4).
  Overnight is positive in 5 or 6 of 6 years for every index; the cash session is small or negative (positive in 4, 4, 2 and 4 of 6 years). It is the equity drift of a
  rising market, arriving in the hours when you are not in the cash session; it is not statistically distinct from zero in 6 years.
* **First half hour vs last half hour.** The pure first-30-minute return has near-zero correlation with the last 30 minutes in all four
  indices (-0.06 to +0.03). The literature version (previous close to 10:00) has correlation 0.08 / 0.06 / 0.17 / 0.06 (US500 / USTEC / UK100 /
  JP225) with plain regression t of 3.1 / 2.1 / 6.4 / 2.1. Trading the SIGN of it earns about nothing (mean -0.3 to +0.9 bps/day;
  strategy scan below): the relationship lives in a few large-move days (2020), not in the typical day.
* **Gap vs first 30 minutes.** Strongly negative correlation (US500 -0.28, USTEC -0.23, JP225 -0.12, UK100 -0.07), but the sign flips
  in 2017 and 2019 and 2020 dominates. A gap-fade at 1.5 sd for 30 minutes earns gross Sharpe 0.56 on the basket, the other 8 of 9
  variants are at or below 0.14.
* **Hours that stand out.** UK100 07:00-08:00 London +2.7 bps (t 4.3; 5/6 years) and US500/USTEC 02:00-03:00 New York (the same
  London hour; t 3.7 and 3.8): one effect in three correlated series, in the hour before the European open. EURUSD 23:00-24:00
  London (+0.7 bps, t 4.8, 6/6 years), gold 23:00-24:00 London (+1.4 bps, t 4.3, 6/6) and JP225 07:00 Tokyo (+3.2 bps, t 5.3, only 829
  observations) all sit at or within an hour of the daily 17:00 New York roll (22:00 London; 22:00 UTC is 07:00 Tokyo), where real spreads are
  widest and quotes least reliable; **these were deliberately not traded** (a constant modelled spread would flatter them) and are treated as probable
  artifacts of thin post-roll quoting in mid/bid-only data, not as a finding.
* **EURUSD European hours.** 08:00-13:00 London averages -2.5 bps/day (t -3.7), negative in all 6 years, and 17:00-24:00 averages
  +1.8 (t 2.8, 6/6): the Breedon-Ranaldo pattern. But the yearly means shrink steadily: -5.8, -3.0, -2.4, -1.6, -1.8, -0.5 bps
  (2015 to 2020). (Confirmation below.)
* **Gold.** Mean return in the 30 minutes before the 3pm London fix -1.1 bps (t -1.9, negative in 6 of 6 years), before the 10:30
  fix -0.65 (t -2.4, 3/6). Asia (00:00-08:00 London) +0.5 bps (t 0.5), no drift to speak of in fixed UTC either (+0.7, t 0.8).
* **Weekdays.** The overnight after Monday and Tuesday closes: US500 +11.1 / +7.1 bps, USTEC +12.2 / +11.6, UK100 +12.1 / +1.3
  (t 2.5 to 3.2 for Monday); Friday overnight (the weekend) is about zero; JP225 Thursday cash session -12.1 bps (t -2.7, positive in 1 of 6
  years). This is 5 weekdays x 3 sessions x 6 symbols examined by eye: data mining.
* **Turn of month.** Window of start days -1, +1, +2, +3: US500 +11.3 bps/day (t 1.6), USTEC +14.2 (1.7), UK100 +1.3, JP225 -4.2;
  gold +13.4 (t 2.7, 5/6 years; found by looking). EURUSD days -3 and -2 +12.5 / +10.7 bps (t 2.0).
* **EURUSD 4pm fix.** 16:00-16:30 London averages +0.74 bps (t 3.4, 5/6 years) over all days (+0.88, t 3.9, excluding the last two trading days of a month) and -2.4 (t -2.1) on the last
  trading day of the month. The month-end USD rebalancing flow itself needs a cross-asset aux input and was not strategy-tested.

## 4. Every configuration scanned

Sharpe ratios are annualised and include only the trading days on the equity curve; "disc" = 2015-2020. 0x = gross, 0.25x and 1x
= costs scaled (spread, commission, slippage and financing). Break-even x is the cost multiple at which the mean return reaches zero.
Trades/yr is summed over the symbols in the basket (equal capital per symbol). Confirmation = 2021-01-01 to 2024-06-30, once per
candidate; "scan only" means no confirmation slot was spent on it. "(L)" marks found-by-looking ideas.

| idea | strategy | params | symbols | bars | disc gross | disc 0.25x | disc 1x | break-even x | trades/yr | confirm gross / 0.25x / 1x | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| (a) overnight/cash | session_hold | {'skip_weekend': 1, 'window': 'overnight'} | US500,USTEC,UK100,JP225 | 15m | 0.998 | 0.576 | -0.691 | 0.59 | 796.1 | not run | scan only |
| (a) overnight/cash | session_hold | {'skip_weekend': 0, 'window': 'overnight'} | US500,USTEC,UK100,JP225 | 15m | 0.934 | 0.535 | -0.66 | 0.59 | 986.0 | not run | scan only |
| (a) overnight/cash | session_hold | {'skip_weekend': 1, 'window': 'cash'} | US500,USTEC,UK100,JP225 | 15m | 0.248 | 0.018 | -0.672 | 0.27 | 791.4 | not run | scan only |
| (a) overnight/cash | session_hold | {'skip_weekend': 0, 'window': 'cash'} | US500,USTEC,UK100,JP225 | 15m | 0.015 | -0.243 | -1.017 | 0.01 | 985.7 | not run | scan only |
| (a) overnight/cash | session_hold | {'window': 'overnight', 'skip_weekend': 0} | US500 | 15m | 0.875 | 0.505 | -0.605 | 0.59 | 248.3 | not run | scan only |
| (a) overnight/cash | session_hold | {'window': 'overnight', 'skip_weekend': 0} | USTEC | 15m | 1.167 | 0.858 | -0.068 | 0.95 | 248.3 | not run | scan only |
| (a) overnight/cash | session_hold | {'window': 'overnight', 'skip_weekend': 0} | UK100 | 15m | 0.293 | -0.043 | -1.05 | 0.22 | 245.4 | not run | scan only |
| (a) overnight/cash | session_hold | {'window': 'overnight', 'skip_weekend': 0} | JP225 | 15m | 0.701 | 0.404 | -0.485 | 0.59 | 248.4 | not run | scan only |
| (e) weekday [L] | weekday_overnight | {'days': 'mon_tue'} | US500,USTEC,UK100,JP225 | 15m | 1.359 | 1.082 | 0.246 | 1.22 | 398.2 | 0.321 / 0.066 / -0.692 | failed confirmation |
| (e) weekday [L] | weekday_overnight | {'days': 'tue'} | US500,USTEC,UK100,JP225 | 15m | 1.064 | 0.846 | 0.191 | 1.22 | 199.7 | not run | scan only |
| (e) weekday [L] | weekday_overnight | {'days': 'mon'} | US500,USTEC,UK100,JP225 | 15m | 0.919 | 0.731 | 0.167 | 1.22 | 199.2 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 2, 'pre': 0} | US500,USTEC,UK100,JP225 | 15m | 0.613 | 0.559 | 0.397 | 2.83 | 46.5 | 1.02 / 0.967 / 0.805 | PARK (G3 fail) |
| (e) turn of month | turn_of_month | {'post': 4, 'pre': 0} | US500,USTEC,UK100,JP225 | 15m | 0.364 | 0.312 | 0.155 | 1.74 | 46.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 3, 'pre': 0} | US500,USTEC,UK100,JP225 | 15m | 0.288 | 0.237 | 0.086 | 1.43 | 46.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 2, 'pre': 1} | US500,USTEC,UK100,JP225 | 15m | 0.107 | 0.048 | -0.129 | 0.45 | 46.3 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 4, 'pre': 1} | US500,USTEC,UK100,JP225 | 15m | 0.076 | 0.019 | -0.152 | 0.33 | 46.3 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 3, 'pre': 1} | US500,USTEC,UK100,JP225 | 15m | -0.045 | -0.101 | -0.267 | 0.0 | 46.3 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 4, 'pre': 0} | US500,USTEC | 15m | 0.612 | 0.565 | 0.421 | 3.2 | 23.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 2, 'pre': 0} | US500,USTEC | 15m | 0.555 | 0.508 | 0.367 | 2.94 | 23.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 4, 'pre': 1} | US500,USTEC | 15m | 0.47 | 0.417 | 0.259 | 2.23 | 23.1 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 2, 'pre': 1} | US500,USTEC | 15m | 0.326 | 0.273 | 0.113 | 1.53 | 23.1 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 3, 'pre': 0} | US500,USTEC | 15m | 0.222 | 0.179 | 0.05 | 1.29 | 23.5 | not run | scan only |
| (e) turn of month | turn_of_month | {'post': 3, 'pre': 1} | US500,USTEC | 15m | 0.107 | 0.059 | -0.086 | 0.55 | 23.1 | not run | scan only |
| (e) TOM gold [L] | turn_of_month | {'pre': 1, 'post': 3} | XAUUSD | 15m | 0.694 | 0.644 | 0.493 | 3.45 | 11.6 | 0.18 / 0.136 / 0.003 | failed confirmation |
| (c) 1st->last 30m | intraday_momentum | {'k': 0.0, 'pred': 'first30'} | US500,USTEC,UK100,JP225 | 15m | 0.063 | -0.921 | -3.86 | 0.02 | 947.9 | not run | scan only |
| (c) 1st->last 30m | intraday_momentum | {'k': 0.0, 'pred': 'ovn_first30'} | US500,USTEC,UK100,JP225 | 15m | -0.053 | -0.982 | -3.75 | 0.0 | 960.7 | not run | scan only |
| (c) 1st->last 30m | intraday_momentum | {'k': 0.5, 'pred': 'first30'} | US500,USTEC,UK100,JP225 | 15m | -0.194 | -0.881 | -2.925 | 0.0 | 562.2 | not run | scan only |
| (c) 1st->last 30m | intraday_momentum | {'k': 0.5, 'pred': 'ovn_first30'} | US500,USTEC,UK100,JP225 | 15m | -0.216 | -0.814 | -2.594 | 0.0 | 533.5 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 30, 'k': 1.5} | US500,USTEC,UK100,JP225 | 15m | 0.562 | 0.373 | -0.197 | 0.74 | 122.6 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 60, 'k': 1.5} | US500,USTEC,UK100,JP225 | 15m | 0.142 | -0.012 | -0.474 | 0.23 | 122.6 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 30, 'k': 1.0} | US500,USTEC,UK100,JP225 | 15m | 0.103 | -0.205 | -1.125 | 0.08 | 256.7 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 30, 'k': 0.75} | US500,USTEC,UK100,JP225 | 15m | -0.228 | -0.61 | -1.749 | 0.0 | 372.0 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 60, 'k': 1.0} | US500,USTEC,UK100,JP225 | 15m | -0.252 | -0.496 | -1.226 | 0.0 | 256.7 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 0, 'k': 1.5} | US500,USTEC,UK100,JP225 | 15m | -0.32 | -0.391 | -0.603 | 0.0 | 122.6 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 0, 'k': 1.0} | US500,USTEC,UK100,JP225 | 15m | -0.419 | -0.53 | -0.865 | 0.0 | 256.7 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 60, 'k': 0.75} | US500,USTEC,UK100,JP225 | 15m | -0.601 | -0.903 | -1.801 | 0.0 | 372.0 | not run | scan only |
| (f) gap fade | gap_fade | {'hold_min': 0, 'k': 0.75} | US500,USTEC,UK100,JP225 | 15m | -0.657 | -0.802 | -1.235 | 0.0 | 372.0 | not run | scan only |
| (c) ORB | orb_local | {'filter': 0, 'range_min': 60} | US500,USTEC,UK100,JP225 | 5m | 0.568 | 0.239 | -0.767 | 0.42 | 959.9 | not run | scan only |
| (c) ORB | orb_local | {'filter': 1, 'range_min': 15} | US500,USTEC,UK100,JP225 | 5m | 0.499 | 0.213 | -0.775 | 0.39 | 569.7 | not run | scan only |
| (c) ORB | orb_local | {'filter': 0, 'range_min': 15} | US500,USTEC,UK100,JP225 | 5m | 0.39 | 0.129 | -0.921 | 0.29 | 981.8 | not run | scan only |
| (c) ORB | orb_local | {'filter': 0, 'range_min': 30} | US500,USTEC,UK100,JP225 | 5m | 0.332 | -0.009 | -1.106 | 0.23 | 979.0 | not run | scan only |
| (c) ORB | orb_local | {'filter': 1, 'range_min': 30} | US500,USTEC,UK100,JP225 | 5m | -0.044 | -0.419 | -1.519 | 0.0 | 573.3 | not run | scan only |
| (c) ORB | orb_local | {'filter': 1, 'range_min': 60} | US500,USTEC,UK100,JP225 | 5m | -0.155 | -0.531 | -1.593 | 0.0 | 568.5 | not run | scan only |
| (b) gold fix | gold_fix | {'fix': 'pm'} | XAUUSD | 15m | 0.998 | 0.09 | -2.629 | 0.27 | 248.6 | not run | scan only |
| (b) gold fix | gold_fix | {'fix': 'am'} | XAUUSD | 15m | 0.755 | -1.285 | -7.257 | 0.09 | 248.6 | not run | scan only |
| (b) gold Asia | gold_asia | {'mode': 'long'} | XAUUSD | 15m | 0.386 | -0.12 | -1.639 | 0.19 | 248.6 | not run | scan only |
| (b) gold Asia | gold_asia | {'mode': 'both'} | XAUUSD | 15m | 0.159 | -0.593 | -2.84 | 0.05 | 497.2 | not run | scan only |
| (b) gold Asia | gold_asia | {'mode': 'short'} | XAUUSD | 15m | -0.192 | -0.758 | -2.452 | 0.0 | 248.6 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 13, 'mode': 'both'} | EURUSD | 15m | 1.558 | 1.135 | -0.136 | 0.92 | 439.3 | 0.201 / -0.243 / -1.573 | failed confirmation |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 13, 'mode': 'short_eu'} | EURUSD | 15m | 1.246 | 0.897 | -0.15 | 0.89 | 219.7 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 13, 'mode': 'long_off'} | EURUSD | 15m | 1.079 | 0.792 | -0.07 | 0.94 | 219.7 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 16, 'mode': 'both'} | EURUSD | 15m | 1.077 | 0.66 | -0.589 | 0.65 | 439.2 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 16, 'mode': 'long_off'} | EURUSD | 15m | 1.067 | 0.688 | -0.449 | 0.7 | 219.5 | not run | scan only |
| (d) FX B-R drift | fx_intraday_drift | {'eu_end': 16, 'mode': 'short_eu'} | EURUSD | 15m | 0.528 | 0.295 | -0.402 | 0.57 | 219.7 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 1.5, 'window': 'asia'} | EURUSD | 15m | 1.175 | -0.324 | -4.774 | 0.2 | 463.3 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 2.5, 'window': 'asia'} | EURUSD | 15m | 1.027 | 0.215 | -2.199 | 0.32 | 155.5 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 2.0, 'window': 'asia'} | EURUSD | 15m | 0.921 | -0.199 | -3.548 | 0.21 | 286.1 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 2.5, 'window': 'late'} | EURUSD | 15m | 0.024 | -0.109 | -0.504 | 0.05 | 26.4 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 2.0, 'window': 'late'} | EURUSD | 15m | -0.085 | -0.349 | -1.13 | 0.0 | 59.9 | not run | scan only |
| (d) quiet mean-rev | quiet_meanrev | {'k': 1.5, 'window': 'late'} | EURUSD | 15m | -0.152 | -0.624 | -2.015 | 0.0 | 136.9 | not run | scan only |
| (L) pre-EU drift | pre_eu_drift | {} | US500,USTEC,UK100 | 15m | 1.454 | 0.535 | -2.196 | 0.4 | 736.3 | not run | scan only |
| (L) post-4pm-fix long | post_fix_long | {} | EURUSD | 15m | 1.169 | 0.141 | -2.927 | 0.28 | 219.2 | not run | scan only |

62 distinct configurations scanned on discovery; 4 confirmed.


Candidates sent to confirmation (chosen on discovery only): weekday overnight Mon+Tue (L), turn of month pre 0 / post 2 on
INDEX4, gold turn of month pre 1 / post 3 (L), EURUSD Breedon-Ranaldo both / eu_end 13. Chosen because they were the
only discovery configurations profitable at 1x (the first three) or within 10% of break-even with a literature mechanism (the
fourth). The headline overnight-vs-cash idea (a) was NOT confirmed: it loses at 1x on discovery (net Sharpe -0.69, break-even
0.59x), so a confirmation slot was kept for configurations that could trade.

Confirmation results (gross / 0.25x / 1x annual Sharpe, 2021-2024):

| candidate | discovery gross / 0.25x / 1x | confirmation gross / 0.25x / 1x | reading |
|---|---|---|---|
| weekday overnight Mon+Tue, INDEX4 (L) | 1.36 / 1.08 / 0.25 | 0.32 / 0.07 / -0.69 | failed; 2020 alone supplied +8.7% of a 6-year net +4.1% |
| turn of month pre 0 post 2, INDEX4 | 0.61 / 0.56 / 0.40 | 1.02 / 0.97 / 0.81 | held (42 months, about 164 trades; t of the gross estimate about 1.9) |
| turn of month pre 1 post 3, gold (L) | 0.69 / 0.64 / 0.49 | 0.18 / 0.14 / 0.00 | failed |
| EURUSD B-R drift both, eu_end 13 | 1.56 / 1.14 / -0.14 | 0.20 / -0.24 / -1.57 | failed; the effect had been decaying since 2015 |

Net returns by year on discovery (1x, % of capital): weekday overnight +1.2 -1.2 +0.8 -2.8 -2.7 +8.7; TOM INDEX4 +2.4 -2.3 +4.3 -2.7 -2.2
+6.4; gold TOM -3.6 +5.9 -2.6 +2.6 +5.2 +6.0; FX drift +5.0 -1.1 +17.1 -14.3 -9.2 -5.7. The TOM basket over the whole development period by year:
2015 +2.4, 2016 -2.3, 2017 +4.3, 2018 -2.7, 2019 -2.2, 2020 +6.4, 2021 +3.5, 2022 +1.9, 2023 +1.4, 2024 H1 +0.5; each of the four indices alone has net
Sharpe 0.40 to 0.54 over 2015-2024.06.

## 5. Gauntlet verdict (`lab.validate`, full development period, full costs, grid = the 6-configuration TOM grid)

`verdicts/tom_INDEX4_pre0_post2.md`: **PARK, grade F, planning Sharpe 0.00.**

* G1 integrity pass (causal, deterministic, placebo mean Sharpe -0.37; no surrogate market beat the real result in 20 runs, timing_p 0.048 = 1/21).
* G2 pass: net Sharpe 0.57, mean return positive at 1x, 1.5x and 2x; break-even cost multiple 3.6; 454 trades.
* G3 FAIL: deflated Sharpe about 0 (62 trials logged, effective about 14.5), PSR vs zero 0.94, kurtosis 31.6, the trimmed Sharpe
  (best 1% of days removed) is not positive ("profit depends on the best 1% of days"); the minimum track record is 2,615 days
  against 2,452 available.
* G4 pass (PBO 0.014, median out-of-sample Sharpe 0.51); G5 warn (7 of 10 positive years; the +-10% parameter move flips the sign when
  pre becomes 1, which is the literature's own window); G6 not run (lockbox untouched).

Reading: a modest, cost-robust calendar effect that fits the "equity drift is concentrated in the first days of a month" idea,
but only about 3 to 4 years of out-of-sample support, one good config out of a family of 13 TOM trials, and a skew dominated by a few large days
(March 2020 in discovery). Parked, not proven. No other candidate was submitted to `validate` because none held up in confirmation.

## 6. Where gross edge exists and what it would take to trade it

All-in cost means spread + commission + slippage per round trip, in bps of notional, per the modelled costs (US500/USTEC 2.5,
UK100 3.0, JP225 4.0, EURUSD 2.05, XAUUSD 4.4), PLUS financing per night held (index long 1.5 bps, EURUSD 0.5, gold long 1.0; triple on Wednesday).
"Needs" is break-even x times that all-in figure (so it includes financing where the idea holds overnight). Numbers are discovery-based approximations.

| effect | gross edge (discovery) | break-even x | all-in cost it would need | in 2021-24 |
|---|---|---|---|---|
| index overnight long, INDEX4 | 2.5 to 4.9 bps/night, gross Sharpe 0.3 to 1.2 per index | 0.59 (USTEC 0.95) | about 2.5 bps per night including financing (the lab charges 1.5 bps of financing alone) | not tested |
| Mon+Tue overnight (L) | 11 to 12 bps/night in 3 of 4 indices | 1.22 | about 5.4 bps incl. financing | gone (gross 0.32) |
| turn of month, first 2 sessions | gross Sharpe 0.6, about 11 bps/day on US indices | 2.8 (3.6 on the full development period) | about 19 to 25 bps per episode | held (gross 1.0); gauntlet: Park |
| gold turn of month (L) | gross Sharpe 0.7, 13 bps/day | 3.45 | about 15 bps per episode | gone (0.18) |
| EURUSD B-R drift | -2.5 / +1.8 bps by session, gross Sharpe 1.1 to 1.6 | 0.9 | about 1.9 bps per flip | gone (0.20) |
| gold short before 3pm fix | -1.1 bps per day, gross Sharpe 1.0 | 0.27 | about 1.2 bps round trip | not tested |
| gold short before 10:30 fix | -0.65 bps, gross 0.76 | 0.09 | 0.4 bps | not tested |
| EURUSD quiet-hour reversion (Asia) | gross Sharpe 0.9 to 1.2, 150 to 460 trades/yr | 0.2 to 0.3 | 0.4 to 0.7 bps | not tested |
| pre-European-open drift (L) | 1.8 to 2.7 bps/hour, gross 1.45 | 0.40 | about 1.2 bps | not tested |
| EURUSD post-4pm-fix long (L) | +0.7 to 0.9 bps per day, gross 1.17 | 0.28 | about 0.6 bps | not tested |
| gap fade 1.5 sd, 30 min | gross 0.56, 123 trades/yr | 0.74 | about 2.2 bps | not tested |
| opening-range breakout (60 min) | gross 0.57 | 0.42 | about 1.2 bps | not tested |
| first-30m to last-30m momentum | gross about 0 | 0 | none | not tested |

Context for the gross Sharpe ratios: with six years of daily data the standard error of an annual Sharpe is about 0.4, so the best of 62
noise configurations would be expected to show a gross Sharpe near 1.0. Gross figures of 1.0 to 1.5 in this table are what selection alone
produces, and the confirmation results (2 of 4 near zero, 1 at 0.32) fit that reading. Only the turn-of-month result rose in confirmation.

Everything that trades a short window needs below about 2 bps all-in, which is cheaper than the lab's constants (deliberately wide) and at the edge of
what a prop-firm raw-spread account can do in the best hours (see section 7); none of those windows has a confirmed gross edge, so there is nothing to size.

## 7. Practical notes for prop-firm use

* **Holding rules.** The lab's own firm files (`configs/propfirms/*.yaml`, FTMO rules verified 2026-11-10) say an FTMO Standard FUNDED
  account does not allow weekend holding or order execution within 2 minutes of high-impact news (evaluation phases allow both; the Swing type lifts them
  but is not offered for the 1-Step). Overnight index longs hold across the daily break and, on Fridays, the weekend; turn of month holds across
  one weekend in many months; every overnight idea here is therefore restricted or needs a firm that allows swing holding (HyroTrader and The5ers
  files show weekend holding allowed; FundingPips/Topstep/Tradeify fields are null, i.e. not read). Nothing here trades the news minutes on purpose, but
  the US cash open (09:30 New York) and the 08:30 data release sit inside several windows.
* **Financing.** The lab charges long index CFDs 1.5 bps per night (triple on the Wednesday roll), EURUSD 0.5, gold long 1.0, shorts mostly zero on indices and
  gold. For the overnight idea that single line is almost half of the gross edge. Real prop-firm swaps differ by firm and by year (near-zero base
  rates before 2022) and should be read from the firm's own contract specification; the lab's figure is a provisional constant to be replaced from measured live fills (gate G8).
* **Spreads.** Typical FTMO-style conditions (from general knowledge, NOT measured in this lab and not verified in this session): EURUSD roughly 0.1 to 0.3 pips raw plus about
  $2.5-3.5 per lot per side commission (all-in about 1.0 to 1.5 bps per round trip in the best hours); US500 and USTEC about 1 to 2 bps; UK100 about 1.5 to 3 bps;
  JP225 about 2 to 3 bps; XAUUSD about 1.5 to 3 bps. Spreads widen sharply at the 22:00 UTC roll, around 08:30 New York data, and in the Asian
  session for indices, which is exactly where several of these windows sit. The lab's constants are therefore somewhat pessimistic in liquid hours and
  optimistic at the roll and in thin hours.
* **Fit.** The only surviving shape (turn of month) trades about 12 times per symbol per year, holds 2 to 3 nights and has low turnover, which is
  friendly to prop-firm consistency rules, but its return is about 1.5% (discovery) to 2.2% (confirmation) a year gross at the 10% volatility target; it is not an evaluation-passing engine on its own.

## 8. Threats to validity

* **Vendor clocks.** HistData stamps were corrected by the lab's measured rule; I verified the open/close peaks in every year (section 2), but any
  residual shift below 15 minutes would not be visible here, and USTEC/JP225 carry warnings for weekly-open alignment in 2019-2020 and 2024.
* **Bid-only index data with a constant synthetic spread** (1.5 to 3 bps) and **mid-price FX/gold with a constant modelled spread**: there is no measured
  spread, no widening at the roll or around news, no bid/ask bounce in mid data (this flatters EURUSD mean reversion in particular).
* **Coverage gaps.** Index CFD data in 2015-2018 covers only about 50-65% of the 24-hour day (UK100 has no Asian-session bars before 2018), so overnight returns in
  those years are marked from available bars; positions are held through the missing stretch.
* **Financing** is a single provisional constant per asset class; it dominates the overnight and weekend results.
* **Short history and one bull-market regime**: the discovery period is 2015-2020 (a strong equity trend, plus the March 2020 crash and rebound, which dominates several
  results); confirmation is 3.5 years including 2022. Six years of daily data gives an annual-Sharpe standard error near 0.4 (0.5 for confirmation).
* **Selection**: 62 trials on a shared dataset, 13 of them in the TOM family; the surviving variant (pre 0, post 2) was the best of six, selected on discovery.
  The confirmation run is a single look at 42 months.
* **Ledger gap**: confirmation runs share the discovery trial id (the data hash ignores date ranges), so they are not counted separately.
* **Holidays**: the turn-of-month rule counts weekdays and ignores local holidays (it can be a day off in a few months). JP225 PnL uses a constant JPY rate (harmless to the return series, see section 2).

## 9. Not checked

DE40 (unusable gap), US30 (one month of data), GBPUSD (ends 2019), 1-minute bars (all tests at 15m, ORB at 5m), a month-end USD-rebalancing signal (needs a
cross-asset input), news-window exclusion, a holiday calendar, walk-forward, per-symbol confirmation of the overnight idea, parameter robustness beyond the declared grids and
the gauntlet's +-10% test, the intrabar-order check beyond G2's optimistic-fill figure, and a measured (not modelled) cost for any window. The sealed lockbox was not touched, so no
G6 result exists for anything. Confirmation was NOT spent on the overnight index idea, on the gold fix, on the pre-open drift, or on any of the scan-only rows.

## 10. Library and data changes I would need (not made)

1. `data/`: pull `USDJPY` (and extend `GBPUSD` beyond 2019) so `StoreProvider` can evaluate JP225 and UK100 without a workaround.
2. Ledger: include the provider's start/end in the data hash (or trial id) so a confirmation run is a separately counted look.
3. `lab.scan`: also return mean net return per trade and per-year returns (I used `lab.trial` for the latter).
4. A shared local-session helper (zoneinfo clocks, session open/close table, holiday-aware business-day index) in `rizalgo/strategies/` instead of the mission-local `strategies.py`; `OpeningRangeBreakout` uses fixed UTC hours, which is wrong for part of every year.
5. `tabulate` is not installed (pandas `to_markdown` fails); I wrote a small formatter.

## Files

`strategies.py`, `runlib.py`, `describe.py`, `verify_sessions.py`, `check_strategies.py`, `run1.py`..`run3.py`, `peryear.py`, `confirm.py`, `tom_breakdown.py`, `validate_tom.py`,
`make_tables.py`; `tables/` (descriptive CSVs, `DESCRIPTIVE.md`, `RESULTS_ALL.md`, `session_verification.csv`); `results/` (`scan_log.jsonl`, `confirm_log.jsonl`); `verdicts/`.
