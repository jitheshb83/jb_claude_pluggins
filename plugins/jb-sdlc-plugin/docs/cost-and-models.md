# Cost reference

Part of the [jb-sdlc-plugin README](../README.md).

## Cost and models

API list prices per million tokens (input / output), from the `claude-api`
reference as of 2026-11-03:

| Model | $ in / out | Used for |
|---|---|---|
| `opus` | 4 / 20 | Sizing, spec, plan and coordination, when your session runs on `opus` (set in `settings.json`) |
| `sonnet` | 2 / 10 | Build (most tokens) and review |
| `haiku` | 0.10 / 0.50 | Code search for spec and plan |

Source: claude-api reference, cached 2026-11-03. The Haiku price holds for prompts up to 100K tokens; beyond that it is 0.50 / 2.50.

The levers, by impact. They follow Anthropic's Claude Code cost guidance:
Sonnet for most coding, Opus for architecture and reasoning, Haiku for
simple subagents, verbose work kept in subagents, and small contexts.

1. **Right-size the ceremony.** Most work is quick or lite. Full-track
   overhead (separate spec, extra review passes) only applies where an error
   is expensive: money math, auth, migrations, packaging.
2. **Put bulk tokens on Sonnet.** The build phase, with its file reads,
   edits and test output, runs in `sdlc-builder` at half Opus's per-token
   price, in a fresh context. Only a short status block returns to the main
   session.
3. **Search on Haiku.** At these prices, `sdlc-scout` reads code at about
   1/40 of Opus's input cost and skips loading CLAUDE.md.
4. **Spend thinking on judgment, not typing.** The plan runs at `high`
   effort, while build and ship run at `medium` and `low`. Nothing uses
   `max` unless you ask.
5. **Keep the cache warm.** Each phase stays on one model; switching
   models drops the prompt cache, since it is per model. Separate models
   live in separate subagent contexts.
6. **Make resuming cheap.** State lives on disk and the router re-announces
   the phase, so `/clear` between features costs nothing.
7. **Don't generate what nobody reads.** Output tokens cost 5× input.
   - Code comments carry only the non-obvious why, with no narration,
     banners or commented-out code.
   - Edits are minimal diffs, not file rewrites.
   - Chat replies don't echo code or tool output.
   - Agents return fixed blocks.
   - `lean.py` and, on the full track, the council's simplicity/cost seat
     check for this.
8. **Cap runaway work.** `maxTurns` limits every agent. Re-review rounds
   send the seats only the diff and the open must-fix list, not the whole
   subject.
9. **Measure it.** The ledger records real usage from transcripts: the
   coordinator and every subagent, deduplicated by `message.id`.
   `vault cost` and `status` show spend by phase and by agent. With a
   budget in `~/.claude/sdlc.json`, the next Agent spawn asks before it
   overspends. Opus is kept to a minimum: only the full-track judge routes
   to it, at `medium` effort, and a test enforces that.

### Modes

You pick a mode for each feature when it starts; it is stored in `state.json`.

| | economy | auto |
|---|---|---|
| Plan council | none | as the track says |
| Review council | one `correctness` seat, no judge | full seats and judge |
| Conformance run | skipped | on |
| Builder, seat | `sonnet`, `low` | per track |
| After the plan is approved | you confirm as usual | build, review, up to 2 fix rounds and ship-prep run without pauses |

Economy on the full track or on risky work (money, loan, auth, token,
secret, migration, schema, codesign, IBAN) needs your recorded OK
(`--ack`). Both modes keep the plan approval and the push and PR prompts.

### Parallelism

Parallel subagents cut wall-clock time, not tokens, so the kit fans out only
where jobs are independent:

| Phase | Runs concurrently |
|---|---|
| spec / plan | one `sdlc-scout` per code area |
| build | one `sdlc-builder` per **plan lane**, each in its own git worktree (`isolation: worktree`), merged in lane order, then one integration test run |
| review | council seats, alongside `code-review` (full track) and `security-review` (when relevant) |
| several tasks | one worktree + feature branch + builder per task, with approvals batched into one question |

- Lanes need disjoint file sets, and at most 3 run at once.
- A merge conflict falls back to a sequential rebuild of that lane, never a
  hand-merge.
- Sequential is the default.

To measure, `/usage` in Claude Code attributes your plan usage to skills,
subagents and plugins. The session model stays whatever
`~/.claude/settings.json` sets.

If you'd rather Claude Code switch models itself, `opusplan` (Opus in plan
mode, Sonnet otherwise) is the built-in equivalent. This plugin already
routes per phase, so you don't need it.
