# PropSim programme files

One YAML per programme in `configs/propfirms/`, loaded with `rizalgo.propsim.load_program(id)`.
Rules were checked on **2026-11-10** against each firm's own website or help centre. A programme is marked
verified only if its rule numbers were read on the firm's own pages in that session; otherwise the file says
`verified: false` and its notes list which fields are unverified. `is_stale()` treats a file as stale when it
is unverified or was verified more than 30 days ago, and every simulation result carries that as a warning.

Percentages are fractions of the initial balance. Amounts are in account currency unless stated.
FTMO bills in EUR; the EUR/USD rate is not set in the files (`fx_to_account: null`), so the engine
treats the EUR fee 1:1 as USD and says so in the result warnings.

## Programmes

| Programme (file id) | Status | Key rules | Fees | Automation policy | Practical route for a bot |
|---|---|---|---|---|---|
| FTMO 2-Step, 100K, Standard account (`ftmo_2step_100k`) | Verified 2026-11-10 | Targets 10% then 5%. Daily loss 5% of initial capital below the 00:00 CE(S)T balance, tested on equity. Max loss 10% static. 4 minimum trading days per phase. No time limit. No consistency rule. Funded: same limits, no minimum days, Reward 80% (90% with Scaling Plan or Premium Programme), claim from day 14. | EUR 540 list (EUR 439 promotional), one-time. Refunded in full with the first Reward. | EAs and algorithmic trading allowed. Own strategy only; a third-party EA risks the maximum-capital-allocation rule. More than 2,000 server requests a day is hyperactivity. Funded Standard account: no order execution within 2 min of selected news, no holding through market breaks over 2 h (neither applies in Challenge or Verification; the Swing account type lifts both). VPN/VPS generally allowed, but not from a US geolocation. | MetaTrader 4/5 or cTrader (login guides for both on the FAQ); TradingView via OANDA. EA or cBot on a platform login. |
| FTMO 1-Step, 100K, Standard account (`ftmo_1step_100k`) | Verified 2026-11-10 | Target 10%. Daily loss 3% of initial capital below the 00:00 balance, on equity. Max loss 10% trailing on end-of-day balance (limit never decreases; no lock described). No minimum days, no time limit. Consistency: best day at most 50% of total profit for orders from 12 Oct 2026 (older orders: 50% of positive-days profit). Reward 90%; the max-loss limit resets when a Reward is withdrawn. | EUR 499 list (EUR 399 promotional). Not refundable. | Same as the 2-Step. No Swing account type for the 1-Step. | Same as the 2-Step. |
| FundingPips 2-Step Standard, 100K (`fundingpips_2step_standard_100k`) | **Not verified** (site behind a bot checkpoint) | Best-known only: targets 8% then 5%, daily loss 5% (3% option), max loss 10% static, 3 minimum days, payouts every two weeks at 80%, 35% consistency for rewards. | Unknown (null). | Not read from the firm. Starting-point note: own EA with proof of source ownership. | Starting-point note: MetaTrader 5 or cTrader. Unconfirmed. |
| The5ers High Stakes, 100K (`the5ers_high_stakes_100k`) | Verified 2026-11-10 | Targets 10% then 5%. Max loss 10% of initial balance. Daily loss 5% of the higher of the day's starting equity or balance (00:00 server time). 3 minimum profitable days of at least 0.5% each. No time limit. Pro account: payout every 14 days, 80% split, cap 4,000, minimum P&L 500. No consistency rule found for High Stakes Pro. | 405 shown on the 100K tab (list 455; a FAQ example says 545). 70% refunded with the first payout (needs 150 in rewards and 14 days active); 10% and 20% hub credits after Steps 1 and 2. | EAs allowed if the trader owns the source code and the EA does not copy signals, tick-scalp, run latency, reverse or hedge arbitrage, run high-frequency trading or use emulators; stop losses must be visible. No order execution within 2 min of high-impact news (a trade opened then is a soft breach: profit removed, loss kept). Overnight and weekend holding allowed. | MetaTrader 5 (hedge account); cTrader and TradingView logins are also described. EA on a platform login. |
| Tradeify, 50K evaluation (`tradeify_growth_50k`) | **Not verified** for account rules (Help Center behind a bot checkpoint; public pricing cards are template placeholders) | Placeholder values only: target 3,000 (starting-point list), end-of-day trailing drawdown (home page), drawdown amount 2,000 assumed, 90% split and 5-day payouts (home page marketing text). Plan identity not established. | Unknown (null). | Funded Trader Agreement (read): own bots allowed if the trader proves sole ownership and uses them only at Tradeify; no high-frequency bots; at least 50% of profit must come from trades held over 10 seconds; no hedging between opposing positions in the same product or product group; at least one trade per calendar week. | Platforms listed on the home page: Tradovate, WealthCharts, Rithmic / Tradesea. API access on prop accounts was not confirmed. |
| Topstep 50K Trading Combine + Express Funded Account, Standard payout path (`topstep_50k_combine_xfa`) | Verified 2026-11-10 | Combine: target 3,000; Maximum Loss Limit 2,000 trailing on end-of-day balance, monitored on live equity, locks at the starting balance; best day at most 55% of total profit (otherwise the target rises to best day / 0.55); no time limit; no daily loss limit unless added at purchase. XFA: balance starts at 0, MLL starts at -2,000 and locks at 0; payout needs 5 winning days of 150+, up to 50% of balance, cap 2,000, minimum 125, 90/10 split; MLL is set to 0 after a payout. | Combine 49 a month (rebilled every 30 days), reset 49, activation 149 per XFA. No Activation Fee path: 95 a month. | Automated strategies allowed "with conditions": no help or compensation for malfunctions, no high-frequency trading, no exploitation of simulator fills, no account stacking, no cross-account hedging. All order activity must come from the trader's own device; VPS, VPN and remote servers are prohibited. API not available on the Live Funded Account. | TopstepX API (ProjectX): API Access 29 a month (14.50 with the Topstep code), REST and WebSocket, no sandbox (use a Practice account). Run on your own machine. |
| HyroTrader Two-Step, 100K (`hyrotrader_two_step_100k`) | Verified 2026-11-10 | Targets 10% then 5%. Daily drawdown 5% static (from the day's starting equity, fixed share of the initial balance). Max loss 10% on equity, fixed from the initial balance. 4 minimum trading days per phase (a day counts only if a closed trade is at least 5% of the balance and moved at least 1%). No time limit. No single day counts for more than 40% of the target in the evaluation phases. Funded: split 80% (up to 90%), payout on demand, at least 25 of profit after the split, profit counted per payout capped at 5% of the initial balance. | 579 refundable deposit for 100K, returned with the first payout. | Bots, scripts and AI agents allowed if the strategy is the trader's own (agent tokens issued); copy trading, mirroring, signal services and ready-made third-party bots are not. A checkout string lists "bots or copy trading" as not allowed, which disagrees with the FAQ. Overnight, weekend and news trading allowed. | Bybit demo API (own account), BloFin demo API, or the Hyro platform; the Tealstreet and Tiger terminals use keys HyroTrader creates. |

## What could not be verified (2026-11-10)

Fetch method: the firms' pages were fetched with `curl` through the session proxy and converted to text
locally; the `WebFetch` tool could not resolve the firm hosts. No bot-protection check was bypassed.

- **FundingPips.** `fundingpips.com` returned HTTP 429 and `help.fundingpips.com` HTTP 403 with a security
  checkpoint on every attempt. Nothing was read from the firm. All values in the file are best-known (starting
  list plus a search-engine summary of the help centre), including the fee (unknown), the daily-loss variant
  and its basis, the payout cycle, the 35% consistency and 7-profitable-day payout requirements, minimum days,
  and every conduct rule.
- **Tradeify.** `help.tradeify.co` returned HTTP 403 with a security checkpoint. The Funded Trader Agreement
  and Terms of Use were read (bot, micro-scalping, hedging, VPS wording), but they defer all account
  parameters to the Help Center. Unverified: which plan the file represents, profit target, drawdown amount
  (2,000 is an assumption, not read anywhere), whether the floor locks, consistency rules, daily loss limit,
  minimum days, fees, payout timing and caps. The home page pricing cards contain "Lorem ipsum" and identical
  figures for every size.
- **FTMO.** Not stated on the pages read: the Reward cadence after the first claim (14 days assumed), whether
  the whole simulated profit is claimable, what happens to the balance after a Reward, and the EUR/USD rate.
  The legacy Best Day Rule (older 1-Step orders) is not modelled.
- **Topstep.** Not read: the flat-by / overnight rule (Permitted Products and Trading Hours article), and the
  prices of other account sizes. Not modelled: Scaling Plan, Consistency payout path, the requirement of 0.01
  profit since the last payout, Back2Funded, Live Funded Account.
- **The5ers.** The 100K price disagrees between the order page (405, list 455) and a FAQ example (545). No
  consistency rule for High Stakes Pro was found; a generic article says the percentage varies by account type.
  Not modelled: scaling plan, monthly fixed payouts, hub credits.
- **HyroTrader.** `help.hyrotrader.com` was unreachable (gateway 502); the FAQ on the main site was read
  instead. The bot wording conflicts between the FAQ and a checkout string (see table). The trading-day
  definition and the low-cap altcoin limits are not modelled.

## What the engine cannot represent

Intraday order of high and low (unknown, so breach-side pessimistic), gaps through stops, contract limits and
scaling plans, inactivity closures, per-trade rules (Hyro Instant), server-request and order-count limits,
news and weekend rules as account-balance effects (they are checked on the trade list by
`check_conduct`), firm-side discretion (split increases, account reviews), and payout processing delays.
