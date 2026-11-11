# Mission g1-xauusd: XAUUSD: a focused search for a tradable gold edge

Created 2026-11-10. Status: open.

## Hypothesis
Gold has repeatable intraday and multi-day structure (session liquidity, level behaviour, imbalances, trend and volatility regimes, cross-asset links) that a rule or model can time, net of costs and net of simply being long gold.

## Mechanism
Why should this edge exist, and who is on the other side of the trade?

Candidate mechanisms, each to be tested and not assumed: stop and liquidity clustering at obvious levels (prior day, week, session highs and lows, round numbers); session hand-offs between Asia, London and New York; dealer hedging around the London fixes and US data; slow diffusion of macro information (dollar, real yields); volatility clustering. The other side is whoever provides liquidity at those moments or trades the obvious level late.

## Scope (fixed before the first run)
- Instruments: XAUUSD traded; EURUSD and US500 as inputs only
- Bar size(s): 1m to 1d, as each hypothesis needs
- Protocol: holdout (see `mission.yaml`). Discovery 2015-01 to 2021-12; confirmation
  2022-01 to 2024-06, at most 8 looks for the whole programme; lockbox 2024-07 onward
- Search: large by design (hundreds to thousands of configurations), organised by hypothesis
  family, each with a stated mechanism and its own small grids. Every configuration is logged.
  Families: levels and liquidity; imbalance and structure; sessions and time; trend, momentum
  and volatility regimes; cross-asset; machine learning on the above
- Primary metric: net Sharpe after costs of the TIMING component (net of average exposure)
  on the confirmation window, deflated for 8 looks
- Costs: `configs/costs.yaml` for verdicts; discovery scans also report gross, 0.25x and 0.5x
- Sub-folders: `research/` (literature and costs), `atlas/` (descriptive statistics on
  discovery data), `F*/` (one per hypothesis family), `candidates/` (nominations for a
  confirmation look, decided by the orchestrating session)

## Log
- 2026-11-10: Research survey, statistical atlas, market-structure toolkit and US release
  calendar built. Families F1 (levels, 372 configurations), F2 (structure, 365), F3 (trend
  and volatility, 260), F4 (calendar and cross-asset, 283) and F5 (machine learning, 112)
  run on discovery data. No family nominated anything.
- 2026-11-10: Confirmation look 1, basket E1: net Sharpe 0.45 on 2022-01 to 2024-06, Reject.
  Look 2, E2: 0.63, Reject.
- 2026-11-11: Gold 2003-2014 downloaded; pre-history window declared (judged from 2006).
  Look 3, E1 on 2006-2014: 0.64, Park. Look 4, E2 on 2006-2014: -0.22, Reject.
  Member breakdown and the London-morning pair are in `candidates/REPLICATION-2006-2014.md`.

## Outcome
Open. Four of eight looks used; lockbox unopened. No candidate has been accepted. The most
persistent finding is a modest London-morning break-continuation effect (Sharpe about 0.7
across 2006 to mid-2024 for the pair of rules that held up), which is not validated: see the
replication note for why.
