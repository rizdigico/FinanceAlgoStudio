# Registry

Append-only records. Do not edit or delete lines.

| File | Content |
|---|---|
| `trials.jsonl` | Every configuration ever evaluated on development data (the trial ledger) |
| `verdicts.jsonl` | One line per gauntlet verdict |
| `lockbox_unlocks.jsonl` | Every opening of the sealed holdout: when, which instruments, which configuration |
| `lockbox_results.jsonl` | The single lockbox result per configuration |
| `returns/` | Daily returns per trial (not in git; part of the data cache) |
