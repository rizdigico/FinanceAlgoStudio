# Mission m3-sessions: Session, time-of-day and calendar effects on index CFDs, gold and EURUSD

Created 2026-11-10. Status: open.

## Hypothesis
Returns on index CFDs, XAUUSD and EURUSD are not uniform over the clock and calendar (overnight vs cash-session drift, gold Asian/London drift and fixes, first-half-hour momentum, FX quiet-hour reversion, turn of month, weekday, post-gap reversal); some of this survives realistic costs.

## Mechanism
Why should this edge exist, and who is on the other side of the trade?

Overnight drift in equity indices: inventory/risk-premium compensation for dealers and index-futures liquidity provision when cash markets are shut, retail day-trade flow on the other side. Gold: Asian physical demand vs Western paper selling and the LBMA fixes (benchmark order flow). First/last half-hour momentum: hedging flows (gamma, leveraged ETF rebalance) concentrated near the close. FX quiet hours: thin liquidity gives bid-ask bounce and mean reversion; 4pm London fix: month-end benchmark rebalancing. Turn of month: payroll/pension inflows. Decay is expected since these are all published effects.

## Scope (fixed before the first run)
- Instruments: INDEX4 = US500, USTEC, UK100, JP225 (equal capital per symbol); US2 = US500+USTEC;
  XAUUSD; EURUSD. DE40 excluded (quarantined gap 2020-06 to 2023-12 leaves it no usable discovery
  data after 2020-06 and none in confirmation until 2023-12). GBPUSD excluded (ends 2019).
- Bar size(s): 15m for every window/session strategy (all times of interest are multiples of 15 min);
  5m for the opening-range breakout. No 1m runs.
- Data split: DISCOVERY 2015-01-01..2020-12-31 (`StoreProvider(end="2021-01-01")`), CONFIRMATION
  2021-01-01..2024-06-30 (`StoreProvider(start="2021-01-01")`), at most 4 candidates, each once. Lockbox untouched.
- Local-time clocks: NY for US500/USTEC, London for UK100/XAUUSD/EURUSD, Tokyo for JP225 (`zoneinfo`,
  computed from the bar's own timestamp, so causal). Session open/close times verified on the data
  (`verify_sessions.py`): US cash open peaks at 09:30 NY in every year 2015-2020 incl. the weeks where
  US and EU clocks disagree; UK100 08:00 London; JP225 09:00 Tokyo.
- Strategies (all in `strategies.py`; P = pre-specified by the brief/literature before the descriptive
  tables were read, L = chosen after looking at the discovery tables, so treat it as data-mined):
  1. `session_hold` (P, idea a): long overnight (cash close -> next cash open) or long cash session;
     grid window {overnight, cash} x skip_weekend {0,1}; INDEX4 basket (4 configs) + each index
     alone at the default (4 configs).
  2. `weekday_overnight` (L, idea e: found by looking at weekday x session table): long overnight
     on Mon, Tue or Mon+Tue only; INDEX4; 3 configs.
  3. `turn_of_month` (P, idea e): long sessions from `pre` last business days to `post` first business
     days; grid pre {0,1} x post {2,3,4}; INDEX4 (6) and US2 (6). Gold TOM (L) at pre=1/post=3 only (1).
  4. `intraday_momentum` (P, idea c, Gao et al. form): sign of the first-half-hour predictor (pure
     first 30 min, or previous close -> open+30 min) held through the last 30 min of the cash session;
     grid pred {first30, ovn_first30} x k {0, 0.5 sd}; INDEX4 (4 configs).
  5. `orb_local` (P, idea c): opening-range breakout in local time with a range-compression volatility
     filter; grid range_min {15,30,60} x filter {off, narrow}; INDEX4, 5m bars (6 configs).
  6. `gap_fade` (P, idea f): fade the overnight gap at the cash open when |gap| > k trailing sd, hold
     30 min, 60 min or to the cash close; grid k {0.75,1.0,1.5} x hold {30,60,close}; INDEX4 (9 configs).
  7. `gold_fix` (P, idea b): short the 30 minutes before the London AM or PM fix (2 configs);
     `gold_asia` (P): long 00:00-08:00 London, short 08:00-13:00 London, or both (3 configs); XAUUSD.
  8. `fx_intraday_drift` (P, idea d; Breedon-Ranaldo: EUR falls in European hours, rises outside them):
     grid mode {short_eu, long_off, both} x eu_end {13:00, 16:00} London; EURUSD (6 configs).
  9. `quiet_meanrev` (P, idea d): fade >k-sigma deviations from a short EMA inside a quiet window;
     grid window {00-07 London, 18-21 London} x k {1.5,2.0,2.5}; EURUSD (6 configs).
  10. `pre_eu_drift` (L): long 07:00-08:00 London on US500+USTEC+UK100 (found as a t~4 hourly cell
     in three correlated series, one effect); 1 config.
  11. `post_fix_long` (L): long EURUSD 16:00-16:30 London (found as t=3.9 cell); 1 config.
- Deliberately NOT traded: the hour that straddles the daily FX/CFD roll (EURUSD and gold hour 23 London,
  JP225 07:00 Tokyo; t 4-5 in the descriptive table). That is where real spreads are widest and quotes
  are least reliable, so a constant modelled spread would flatter any result; treated as a probable artifact.
  Month-end USD rebalancing flows (needs a cross-asset aux input) is descriptive only.
- Parameters that may be searched: only the grids listed above; nothing else is tuned. Fixed: ann_vol 0.10
  (vol_target_units default), lookbacks for filters as declared in `strategies.py`.
- Primary metric: net Sharpe after costs; scans also report gross and 0.25x-cost Sharpe.
- Planned number of configurations: about 70 scan configurations (listed above), at most 4 confirmation
  runs, and `validate` (which runs each candidate's whole grid) only for candidates that survive confirmation.

## Log
Dated notes: what was tried, what was learned, what was abandoned and why.

- 2026-11-10: Descriptive tables on DISCOVERY data only (describe.py, verify_sessions.py, no engine, no trials):
  `tables/DESCRIPTIVE.md`. Read before writing the scope above: the L-tagged ideas come from those tables.

## Outcome
Verdicts are written to `verdicts/` by the gauntlet. Summarise here when the mission closes,
including what did NOT work.
