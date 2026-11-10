---
name: new-mission
description: Start a research mission in RizAlgoStudio. Use when the user proposes a new strategy idea, model, market or hypothesis to investigate, before any backtest is run.
---

# Start a mission (gate G0)

1. Agree a short id (`m<number>-<slug>`, e.g. `m3-fx-carry`) and a one-line title.
2. Create the card:
   ```bash
   .venv/bin/riz mission new <id> --title "<title>" --hypothesis "<idea>" --mechanism "<why it should exist, who loses>" --universe "<instruments>"
   ```
3. Open `missions/<id>/CARD.md` and fill the Scope section BEFORE the first run: instruments,
   bar size, the parameters that may be searched with their ranges, and the planned number of
   configurations. If the user cannot say why the edge should exist, record that honestly; it
   is allowed, but it is evidence against the idea.
4. Only then explore, always through `riz backtest <id> <strategy> --symbols ... --freq ...`
   or `rizalgo.lab.trial(...)`, so every configuration is counted.
5. Keep dated notes in the card's Log as you go, including abandoned variants and why.

Exploration is free and unlimited, but every configuration tried raises the bar the final
candidate must clear. Prefer few, well-reasoned variants over sweeps.
