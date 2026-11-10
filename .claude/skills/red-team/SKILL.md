---
name: red-team
description: Adversarially review a strategy that passed the development gates, before the lockbox is opened or before it is added to a portfolio. Use when a candidate is ELIGIBLE, or when the user asks to stress, attack or sanity-check a result.
---

# Red-team a candidate

Goal: find the reason this result is wrong. Assume it is until shown otherwise. Do not fix or
tune the strategy; report findings. Never open the lockbox.

Work through these, reading the strategy code and the verdict JSON in
`missions/<mission>/verdicts/`:

1. **Leakage the automatic test could miss.** External inputs in `ctx.aux`: are they truly
   known at the bar they are stamped with (release lags, revisions, timezone)? Any resampling,
   joins or fills that pull later values backward? Any parameter chosen by looking at the
   whole sample (thresholds, instrument list, session hours)?
2. **Selection the ledger could miss.** Was the instrument list, bar size or date range chosen
   after seeing results? Were variants tried outside the ledger (notebooks, direct engine
   calls)? Count them and say how many.
3. **Costs.** Trades per day, average holding time, average profit per trade versus spread
   plus slippage plus commission. What is the break-even cost multiple? Does profit come from
   hours when spreads are widest (rollover, news, session opens)?
4. **Fills.** Share of profit from limit fills, from the entry bar, or from stop/target in the
   same bar. Compare the pessimistic and optimistic runs.
5. **Concentration.** Profit by year, instrument, long versus short, weekday and hour. Would it
   survive removing its best instrument or best year?
6. **Mechanism.** Is there a believable reason the edge exists and persists, and a believable
   loser on the other side? Is it a known effect that may have decayed?
7. **Prop-firm fit.** Would any conduct rule void payouts (hold time, consistency cap, news
   window, order count, automation policy)?

Output: a short list of findings ranked by severity, each with the evidence and what would
confirm or dismiss it, then one overall line: proceed to the lockbox, or not, and why.
