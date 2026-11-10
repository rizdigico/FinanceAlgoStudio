# Mission m4-momentum-ml: Low-frequency momentum and trend, and whether ML adds to it, on crypto perps and FX/gold/index CFDs

Created 2026-11-10. Status: open.

## Hypothesis
Slow time-series and cross-sectional momentum (weekly to quarterly lookbacks, volatility targeted, low turnover) earns a positive return after costs on crypto perpetuals and on FX/gold/index CFDs, and a walk-forward machine-learning model adds measurable value beyond what the momentum rules already capture.

## Mechanism
Why should this edge exist, and who is on the other side of the trade?

Under-reaction and slow diffusion of information, herding and flow persistence (crypto retail leverage, central-bank and macro regimes in FX/gold, equity-index risk-on/off drift). The other side of the trade is mean-reverting liquidity providers, hedgers and late capitulating holders. Slow rules turn over rarely, so the edge has to beat only a few round trips per year. ML could add value by conditioning on volatility regime, funding and cross-asset state, but with weak signals and few independent samples the default expectation is that it relearns momentum or fits noise.

## Scope (fixed before the first run)
- Instruments: Crypto perps (12): BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC BCH DOT. FX/CFD (6): EURUSD XAUUSD US500 USTEC UK100. DE40 excluded (quarantined gap); JP225 dropped (see Log).
- Bar size(s): 1d (22:00 UTC roll) for everything; 4h for time-series momentum and for one ML
  variant family. No 1m work.
- Splits (fixed now). Crypto: DISCOVERY 2020-01-01..2022-12-31, CONFIRMATION 2023-01-01..2024-06-30.
  FX/CFD: DISCOVERY 2015-01-01..2020-12-31, CONFIRMATION 2021-01-01..2024-06-30. Lockbox (2024-07-01
  on) is never touched. Selection happens on discovery only. At most 4 candidates go to
  confirmation, once each, with frozen parameters. Walk-forward ML cannot be fitted inside a
  2023-start provider, so its confirmation run uses the full development period and only the
  2023+/2021+ slice of the returns is reported (the model path is identical to the discovery
  run because refits are on a fixed calendar and use only labels completed before each refit).
- Stage A rules (own classes in `strategies.py` plus library `trend_ema` / `donchian`):
  - A1 time-series momentum, sign of trailing return over L weeks, L in {1,2,4,8,12}, vol targeted
    (library `vol_target_units`, 10% annualised), on 1d and on 4h. 10 configs per universe.
  - A2 library slow moving-average and channel rules on 1d: trend_ema (fast,slow) in
    {(10,50),(20,100),(20,200),(50,200)}, donchian (entry,exit) in {(55,20),(100,40),(20,10)}.
    7 configs per universe.
  - A3 trend with a trend-strength filter (enter when |trailing return| / (daily vol * sqrt(L))
    exceeds thr_in, exit when it falls below thr_in/3): L weeks in {2,4,8,12} x thr_in in
    {0.75,1.5,2.5}, 1d. 12 configs per universe.
  - A4 crypto cross-sectional momentum (rank of trailing return among the 12, long top k, short
    bottom k, weekly rebalance, rank through aux): lookback weeks {1,2,3,4} x k {2,3}. 8 configs.
  - A5 one pooled run of the best slow rule over all 18 instruments. 2-3 configs.
- Stage B ML (own `PanelML` in `strategies.py`, subclass of `WalkForwardML`; one model pooled
  over the instruments of a universe so that there are enough samples; refit every 90 calendar
  days on labels completed before the refit; features trailing only):
  - B1 small regularised LightGBM classifier of direction, 1d, horizon in {2,5,10} bars x
    threshold in {0.02,0.05}. 6 configs per universe.
  - B2 logistic regression baseline, 1d, horizon 5, threshold {0.02,0.05}. 2 per universe.
  - B3 alternative label: volatility-scaled forward return (LightGBM regressor), 1d, horizon 5,
    threshold {0.05,0.10}. 2 per universe.
  - B4 LightGBM direction on 4h bars, horizon in {6,18} bars, threshold 0.03. 2 per universe.
  - B5 ML as a filter on the best A1 rule (take the rule's side only when the model agrees):
    2 thresholds per universe. 
  - Optional small PyTorch model only if a tree model shows signal (not expected).
- Diagnostics added 2026-11-10 after seeing the first crypto discovery scan (not selection
  candidates; they exist to decompose the result): `buy_hold` (always long, vol targeted, re-sized
  every 4 weeks) per universe, and `ts_mom` with `side` = long / short (one leg only) for weeks
  in {1,2,4}. About 8 extra configurations per universe.
- Parameters that may be searched, and their ranges: exactly the lists above and nothing else.
  Each grid is at most 12 configurations.
- Costs: `lab.scan(cost_mults=(0.0, 0.25, 1.0))` on discovery. 0 is gross (crypto funding is
  measured cash flow and stays in, CFD financing is scaled and so is zero at 0x). Verdicts use 1x.
- Primary metric: net Sharpe after costs (1x), annualised on the combined equal-weight path.
- Planned number of configurations: about 70 rule configs, about 30 ML configs, at most 4
  confirmation runs, and at most 3 gauntlet runs with their grids (about 40 more): about 150
  logged trials. Confirmation and full-development runs carry a `_window` key in their params so
  the ledger (whose trial id ignores the data window) counts them separately.

## Log
Dated notes: what was tried, what was learned, what was abandoned and why.

- 2026-11-10: Mission registered, scope above written before any run. Read lab rules, RVS-1,
  QA report, lab/engine/ledger code. Observations that shape the work: (1) the ledger trial id
  ignores the data window, so a confirmation run of the same parameters would be silently
  deduplicated; this mission adds a `_window` param to separate them (library change needed:
  include provider start/end in the trial id). (2) `lab.scan` logs only the 1x run; per-symbol
  breakdowns are taken from `lab.trial(exec_cfg=...)` on the same configuration, which is the
  same ledger trial. (3) Crypto 1x costs are about 7 bps per side (5 commission, 1 slippage,
  1 half-spread) so 14 bps a round trip; 0.25x is about 3.5 bps. (4) JP225 cannot be loaded:
  its yen PnL needs USDJPY bars, which are not on disk (`LookupError`), so the FX/CFD universe is
  EURUSD XAUUSD US500 USTEC UK100 (5, not 6). UK100 needs GBPUSD, which stops at 2019-12-31;
  the engine then carries the last rate forward, so UK100 PnL/sizing after 2019 is scaled by a
  stale GBPUSD (1.32 against a true 1.07 to 1.42). The error is a scale factor on one of five
  streams, not a directional bias, and UK100 is reported separately. Library change needed:
  USDJPY and GBPUSD (2020-onward) history.

## Outcome
Verdicts are written to `verdicts/` by the gauntlet. Summarise here when the mission closes,
including what did NOT work.
