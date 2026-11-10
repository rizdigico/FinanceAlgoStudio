---
name: propsim
description: Simulate a validated strategy or portfolio through a prop-firm programme's rules and choose position sizing. Use when the user asks about passing an evaluation, pass probability, payouts, which firm or account to pick, or how much to risk.
---

# PropSim: prop-firm fitness (gate G7)

1. List programmes and their verification status: `.venv/bin/riz programs`.
   If the programme's file is unverified or stale (older than 30 days), re-read the firm's own
   rules page and update `configs/propfirms/<id>.yaml` (set `source.verified_on`) first.
2. Run it for a candidate that has a verdict:
   ```bash
   .venv/bin/riz propsim <program_id> --mission <mission> --name <verdict name> --profile consistent
   ```
   Profiles: `fast` (maximise the chance of passing within a set number of days),
   `consistent` (maximise expected payout per month net of fees), `safe` (minimise funded
   breach probability while still meeting payout requirements).
3. Always read three scenarios together: planning Sharpe, half of it, and zero edge.
   **Deploy rule:** expected value must be positive at half the planning Sharpe.
4. Check conduct rules against the strategy's actual trades (minimum hold time, consistency
   caps, news windows, order counts, automation policy). A rule breach voids a payout no matter
   how good the statistics are.
5. Report pass probability, median days to pass, breach probability by rule, expected payouts
   at 6 and 12 months, fees, and value per fee dollar. Say plainly when the zero-edge scenario
   shows the result is driven by leverage and not by edge.

With no edge, sizing cannot raise pass probability; fees and payout gates make the expected
value negative. Never present an aggressive sizing as an edge.
