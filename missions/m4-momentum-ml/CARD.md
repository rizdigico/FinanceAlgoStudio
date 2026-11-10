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
- 2026-11-10: Causality checks (`check_causality.py`): signals and every aux array identical when the
  data (panel and rank tables included) is cut at random bars, 31 of 31 cases. Stage A scans on
  discovery (`run_stage_a.py`, `run_diag.py`, `run_a5.py`): crypto trend and cross-sectional
  momentum 1.0 to 1.6 net Sharpe at 1x; FX/CFD nothing above gross 0.2, negative at 1x. Always-long
  vol-targeted crypto basket scored 1.33 net, so most of the crypto number is beta (long legs
  1.0-1.6, short legs 0.3-0.5). Stage B ML on discovery (`run_stage_b.py`): crypto LightGBM best
  0.64 net (h2) and the rest 0.0-0.2, logistic negative, regressor 0.1-0.15, 4h 0.85 (h6) and
  -0.21, filter on the 2-week rule 1.41 against the rule's 1.57; FX/CFD ML 0.25 at best.
- 2026-11-10: Confirmation, once each (`run_confirm.py`): xs_mom w3 k3 1.52 net, ts_mom w2 1.32,
  crypto ML 1.00 (slice), FX/CFD ML logistic 0.015 (slice, no profit). Always-long baskets:
  crypto 1.04, FX/CFD 0.04. Gauntlet (`run_validate.py`): ts_mom, xs_mom and crypto ML all PARK
  (grade F, planning Sharpe 0), deflated Sharpe 0.32 / 0.26 / 0.02 after 117 trials; xs_mom PBO 0.51,
  ML PBO 0.59 and one year giving 70% of its profit. FX/CFD ML not validated (failed confirmation).
- 2026-11-10: Follow-ups. Regression on the always-long basket (`analyze_beta.py`): ts_mom beta 0.41,
  alpha t 2.3; xs_mom beta 0.01, alpha t 3.0; ML alpha t 0.2. Survivorship-lighter universe of 8
  coins (`run_survivor.py`, frozen parameters): xs_mom confirmation slice falls to 0.77 (k=3) and
  0.17 (k=2); ts_mom stays 1.43 against the basket's 1.41. ML diagnostics (`analyze_ml.py`): the
  model's top features are market/BTC 28-day momentum (long beta), its side agrees with own 2-week
  momentum 51% of the time. Surrogate-placebo diagnostics: the placebo is biased for long-biased
  crypto strategies (always-long basket scores Sharpe 1.38 on surrogates without funding; funding
  carry is not rescaled on the surrogate path). Ledger: 122 trials for this mission (111
  discovery, 4 confirmation, 7 full-development), against about 150 planned.

## Outcome
Closed 2026-11-10. No edge validated. Verdicts (full development period, 1x costs): `ts_mom`
2 weeks PARK, `xs_mom` 3 weeks k=3 PARK, crypto `panel_ml` horizon 2 PARK (all grade F, planning
Sharpe 0, deflated Sharpe 0.32 / 0.26 / 0.02). Nothing else reached the gauntlet.

What worked (as a gross or low-cost finding, not an edge): crypto momentum, net Sharpe 1.3 to 1.6
in discovery and in confirmation, costs almost irrelevant (break-even 16x to 100x) because of the
small volatility-targeted notional. What did NOT work: everything in FX, gold and index CFDs
(best pooled gross 0.2, negative at 1x, break-even 0.3x to 0.7x of costs); ML in both universes
(below its rule, no alpha against the long basket, worse as a filter in crypto); 4h bars (more
turnover, no gain); the trend-strength filter (a lower Sharpe than the plain rule in crypto,
still negative in FX/CFD). What undermines the crypto result: it is about the same as the
always-long basket (1.33 discovery, 1.04 to 1.55 confirmation), the 12 coins are ex-post
survivors with late listings, the cross-sectional edge halves or disappears on 8 coins in
confirmation, and two bull regimes dominate 4.5 years. Not checked: the lockbox, PropSim, a
PyTorch model, delisted coins, funding drag separated from the rest. Library changes needed: put
the data window into the ledger trial id; add USDJPY and GBPUSD (2020 on) bars; fix the
surrogate placebo for carry and drift; promote the pooled `PanelML` scaffold. `REPORT.md` was NOT
written: the harness refused the write in this session, so the full write-up is in the hand-back
message of the researcher session; every number is reproducible from `results/` (JSON per scan,
`table_discovery.md` with all 111 discovery rows) and `verdicts/`.
