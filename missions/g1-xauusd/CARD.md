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
Dated notes: what was tried, what was learned, what was abandoned and why.

## Outcome
Verdicts are written to `verdicts/` by the gauntlet. Summarise here when the mission closes,
including what did NOT work.
