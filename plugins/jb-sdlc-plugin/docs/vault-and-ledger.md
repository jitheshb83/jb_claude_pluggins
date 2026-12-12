# Vault and ledger reference

Part of the [jb-sdlc-plugin README](../README.md).

## Vault, ledger and budgets

- **Track rationale.** `sdlc.py new` needs `--why`, citing the file count and
  risk triggers as `path:line` or a `command`. It goes into `history` and
  `vault/progress.md`, and `status` flags a feature without one.
- **Vault.** `vault note <context|decisions|progress> "<text>"` appends a
  timestamped bullet, and `vault show` prints the notes. Older features get
  the vault on their first note.
- **Ledger.** `hooks/ledger.py` appends records to
  `<git-dir>/sdlc-vault/<feature>/activity.jsonl`, which is never committed.
  - Each record holds only the time, phase, agent, model, duration, status,
    the four token counts and the cost. `phase` is the phase when the hook
    ran (turn end).
  - Usage is counted once per `message.id`. Usage missing from a transcript
    is `null`, never estimated.
  - `vault log "<event>"` adds an event, and `vault cost` prints totals
    overall, per phase and per agent.
  - `tokens` is the sum of all four counts. `budget_tokens_used` is input +
    output + cache-write, without cache reads, and is what `budget_tokens`
    is compared against. `status` shows both.
- **Routing.** `sdlc.py route <role> [--track]` prints `{agent, model, effort,
  max_turns}` (plus `lenses` for `seat`) from the `ROUTES` table in `sdlc.py`.
  Models are aliases only. Only the full-track judge runs on `opus`, at
  `medium` effort.
- **Config.** `~/.claude/sdlc.json` (or the path in `SDLC_CONFIG`) is
  optional.
  - A `price_per_mtok` key prices every model id that contains it
    (case-insensitive, longest key wins).
  - A model without a price makes the record's cost `null`, never
    estimated. Messages with no usage at all (`<synthetic>`) are skipped.
  - Without a budget, nothing asks.

  Example, with made-up numbers:

```json
{"price_per_mtok": {"sonnet": {"input": 2, "output": 10, "cache_creation": 2.5, "cache_read": 0.2}},
 "budget_tokens": {"lite": 500000, "full": 2000000},
 "budget_usd": {"lite": 5, "full": 20}}
```

  When the ledger reaches a track's budget, the gate asks before the next
  Agent spawn, showing the spend against the budget.
- **Privacy.** The ledger stores metadata only, never prompts or outputs.
  `vault note` is free text, so the rule is on the writer: notes must never
  contain balances, transactions, loan or employer figures, prompts or
  outputs. The gate refuses edit tools on vault and ledger files. Bash is
  not gated, since deliberate evasion is outside the threat model. The one
  exception is the seat input files (the review diff and the test output):
  code and test output, local under `.git`, overwritten each round and never
  committed. Keep finance figures out of test output.
