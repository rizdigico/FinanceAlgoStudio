# Mission m3-sessions: Session, time-of-day and calendar effects on index CFDs, gold and EURUSD

Created 2026-11-10. Status: closed 2026-11-10 (no validated edge; one candidate parked).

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
- Deliberately NOT traded: the hours at or just after the daily FX/CFD roll (EURUSD and gold 23:00-24:00 London,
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
- 2026-11-10: Strategies written (`strategies.py`), entry/exit local times and truncation-causality checked (`check_strategies.py`).
  JP225 cannot be evaluated by `StoreProvider` (no USDJPY on disk): mission-local `Prov` subclass uses a constant JPY rate (return stream invariant to it).
- 2026-11-10: Discovery scans, 62 configurations (`run1.py`..`run3.py`, `results/scan_log.jsonl`, `tables/RESULTS_ALL.md`). Best gross Sharpe
  1.56 (EURUSD drift), 1.45 (pre-EU drift, L), 1.36 (Mon+Tue overnight, L). Only Mon+Tue overnight, turn of month and gold turn of month were
  profitable at 1x; the literature turn-of-month window (pre 1, post 3) was the worst of its grid.
- 2026-11-10: Confirmation, once each (`confirm.py`): weekday overnight FAILED (0.32 / 0.07 / -0.69), gold TOM FAILED (0.18 / 0.14 / 0.00),
  EURUSD drift FAILED (0.20 / -0.24 / -1.57), TOM INDEX4 pre 0 post 2 held (1.02 / 0.97 / 0.81).
- 2026-11-10: `validate` on TOM INDEX4 pre 0 post 2 over 2015-2024.06 at full costs, grid = the 6-config TOM grid: PARK, grade F, planning Sharpe 0
  (G3: deflated Sharpe about 0 after 62 trials, profit depends on best 1% of days). Lockbox not opened.

## Outcome
No edge validated. 62 configurations scanned on 2015-2020 (gross, 0.25x and 1x costs), 4 candidates confirmed on 2021-2024, 1 gauntlet run.
Confirmation: Mon+Tue index overnight (found by looking), gold turn of month (found by looking) and the EURUSD Breedon-Ranaldo European-hours drift
all FAILED; turn of month on US500/USTEC/UK100/JP225 (first two sessions of the month) held and was PARKED (grade F, planning Sharpe 0.00) by
`validate`. Everything with a short window (gold fixes, EURUSD quiet-hour reversion, post-fix and pre-open drifts, gap fade, opening-range breakout,
first-to-last half-hour momentum) is unprofitable at the lab's costs (break-even 0.0x to 0.7x) and was not confirmed. Index returns accrue overnight rather
than in the cash session in 2015-2020 (gross Sharpe 0.3 to 1.2 per index) but the lab's financing (1.5 bps/night) alone is nearly half of that edge; that
headline idea was not given a confirmation slot because it loses at 1x. Full write-up: `REPORT.md`; verdict: `verdicts/tom_INDEX4_pre0_post2.md`.
