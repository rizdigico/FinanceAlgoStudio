---
name: run-gauntlet
description: Validate a strategy configuration with the RVS-1 gauntlet and interpret the verdict. Use when the user asks whether a strategy is real, robust, ready, or should go into a portfolio.
---

# Run RVS-1 on a frozen configuration

Read `docs/VALIDATION_STANDARD.md` first if you have not this session.

1. Freeze the configuration: strategy, parameters, instruments, bar size. No further tuning.
2. Development gates (G1 to G5), lockbox untouched:
   ```bash
   .venv/bin/riz validate <mission> <strategy> --symbols A,B --freq 1h --params '{"fast": 20}'
   ```
   Add `--no-grid` only if the parameters were fixed in advance and never tuned.
3. Read the verdict in `missions/<mission>/verdicts/<name>.md`:
   - `REJECT`: stop. Record why in the mission card. Do not adjust and resubmit the same idea
     without a new hypothesis.
   - `PARK`: keep it; it may return with more history. Do not open the lockbox.
   - `ELIGIBLE`: development gates passed. Go to step 4 before the lockbox.
4. Red-team it (use the `red-team` skill or agent). Fix nothing in response except genuine
   bugs; if a bug fix changes the configuration, it is a new trial.
5. Spend the single lockbox look only with the user's explicit go-ahead:
   ```bash
   .venv/bin/riz validate <mission> <strategy> --symbols A,B --freq 1h --params '...' --open-lockbox
   ```
   The result is final for this configuration. `COMPONENT` or `CORE` makes it eligible for a
   portfolio at its planning Sharpe; `PARK` means it failed the lockbox.
6. Report to the user: verdict, grade, planning Sharpe, the weakest gate, and what was not
   tested. State failures as plainly as passes.

Never: lower costs, change thresholds, re-run the lockbox, or drop instruments after seeing
results.
