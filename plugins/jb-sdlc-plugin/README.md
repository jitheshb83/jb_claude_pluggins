# jb-sdlc-plugin

A lean, gated, cost-aware AI SDLC for Claude Code. It works in any git repo
and, unlike the other plugins in this marketplace, doesn't depend on
`jb_gateway_mcp`.

- It sizes each task, writes a plan, and waits for your approval before any
  code changes.
- A council of read-only seats checks the plan and the code before each gate.
- On lite and full, hooks refuse unapproved code, commits on stale
  branches and unconfirmed pushes.
- A ledger records the tokens and cost of every agent run, checked against
  an optional budget.

The design follows AWS's AI-Driven Development Lifecycle (AI-DLC): humans
approve before any execution, and every step leaves an audit trail.

## Quick start

Install:

```
/plugin marketplace add jitheshb83/jb_claude_pluggins
/plugin install jb-sdlc-plugin@jb-claude-plugins
/reload-plugins
```

Requires `python3` (stdlib only) and `git`; `gh` is recommended.

Then ask for work as usual, for example "fix the date parsing in import.py".
The router points development prompts at the `sdlc` skill, which sizes the
task and walks it through the phases.

| Step | The kit | You |
|---|---|---|
| Size | Sizes it as quick, lite or full, citing evidence | Answer its questions |
| Plan | Writes the plan; a council checks it | Approve the plan (and the spec on full) |
| Build | Builds test-first in a subagent | Decide anything it reports BLOCKED |
| Review | Reviews the code with the council, then checks it against the plan | Approve any fix list |
| Ship | Bumps the version, writes `pr.md` with the council and cost section, commits locally | Confirm each push and PR prompt |

Pushes and PRs wait for your confirmation and the kit never merges; see the [limits](#details).

## How a task flows

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "fontSize": "14px", "lineColor": "#64748B", "edgeLabelBackground": "#F1F5F9"}}}%%
flowchart TD
    P(["implement, fix, take a task"]):::actor --> Z{"sdlc skill:<br/>size it"}:::gate
    Z -- quick --> Q["2-4 line plan in chat"]:::core
    Z -- lite --> PL["plan + acceptance criteria"]:::core
    Z -- full --> SP["spec"]:::core
    SP -- "you approve" --> PL
    Q -- "you approve" --> QD["change, test,<br/>local commit"]:::local
    PL -- "council, then you approve" --> B["build, test-first<br/>sdlc-builder"]:::core
    B -- "evidence recorded" --> RV{"review<br/>code council"}:::gate
    RV -- "FAIL: you approve fixes" --> B
    RV -- "Verdict: PASS" --> SH["ship: version, pr.md,<br/>local commit"]:::local
    SH -- "you confirm each prompt" --> PUB(["push + PR"]):::actor
    B -. "usage" .-> V[("vault + ledger")]:::store
    RV -. "usage" .-> V
    V -. "budget spent: ask" .-> B

    classDef store fill:#F3F4F6,stroke:#6B7280,color:#111827,stroke-dasharray:4 3
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef local fill:#DCFCE7,stroke:#16A34A,color:#14532D
```

| Track | When | What you approve |
|---|---|---|
| quick | One file, an obvious change, no behaviour ambiguity | A 2–4 line plan in chat |
| lite (default) | About 5 files or fewer; no new dependency, migration, auth, token or money-math change | `plan.md` with acceptance criteria, after a 2-seat plan council |
| full | Any of: ambiguous requirements, a new module, a migration, auth, tokens or MCP tool exposure, money or loan math, packaging or codesigning, cross-repo work, more than about 5 files | `spec.md`, then `plan.md`, after a 4-seat plan council |

## What's protected

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "fontSize": "14px", "lineColor": "#64748B", "edgeLabelBackground": "#F1F5F9"}}}%%
flowchart TD
    C(["Claude runs Bash or edits a file"]):::actor --> G{"gate.py<br/>before the call"}:::gate
    G -- "early code edit, state.json edit,<br/>bad commit, gh merge, hooks off,<br/>other push, PR or release forms,<br/>changes to existing releases,<br/>deleting uncommitted docs" --> X["Refused"]:::stop
    G -- "plain commit that passes checks,<br/>plain feature push,<br/>plain PR or release creation" --> A{"You confirm?"}:::gate
    A -- no --> N["Not run"]:::stop
    A -- yes --> RUN["Call runs"]:::core
    G -- otherwise --> RUN
    RUN -- "git commands" --> H{"session git hooks"}:::gate
    H -- "stale or base branch,<br/>unapproved code,<br/>unconfirmed push" --> X
    H -- pass --> OK["Done"]:::local
    RUN -- "after any Bash call" --> DR["drift.py reports code changed<br/>before plan approval"]:::core

    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef local fill:#DCFCE7,stroke:#16A34A,color:#14532D
    classDef stop fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D,stroke-width:2px
```

| Rule | How |
|---|---|
| **Ask before publishing** | A plain `git push` of a feature branch, a plain `gh pr create\|new` or `gh release create\|new`, and a plain `git commit` that passes the commit checks are not refused. The gate answers "ask", so you confirm each one in Claude Code's permission prompt. Merges, release changes, force pushes, deletes, pushes to the base branch and any compound or unclassified publish form stay refused. The exact forms are in [Details](#details). |
| **Every plan approved first** | **Lite and full:** code changes outside `docs/sdlc/` are blocked until you approve `plan.md`. That covers Edit, Write, MultiEdit and NotebookEdit, and shell writes (`>`, `tee`, `sed -i`, `cp`, `mv`, `rm`, `touch`, `patch`, `git apply`). **Quick:** a 2–4 line plan in chat needs your explicit yes. The skill requires this, since there are no files for a hook to check. Re-plans and review fix lists need approval too. |
| **Discussion, with evidence** | Spec and plan start with a discussion round: the evidence found, the approach and its alternative, and questions for you. `approve` refuses when a required section is empty, when `## Evidence` cites nothing that was actually read or run (`path:line` or a `` `command` ``), when `## Open questions` isn't `None`, or when `--note` doesn't carry your words. |
| **Approvals can't be forged** | Only `sdlc.py approve` writes `state.json`; the hook blocks edits to it. Approvals are tied to each file's sha256. Re-approving an edited spec or plan clears the build and review approvals after it. Dropping from full to lite needs `--note` with your words and re-opens the plan. |
| **Fresh branch** | Before judging, it runs `git fetch --prune` (at most once a minute) so a merge on GitHub is seen. Commits are blocked on `main`/`master`. They're also blocked on a branch whose upstream is `[gone]`, whose PR merged after the branch was created (checked with `gh`), or whose own commits, recorded in its reflog, are all in the base already. A branch that was just created and pushed counts as fresh. `new` runs `git pull --ff-only` on the base before branching. |

**Limits:** the gates stop mistakes, not a determined adversary, and some
publish commands (such as `gh repo`, `gh gist` or `npm publish`) aren't
matched. See [Details](#details) for the threat model and what the hooks
can't check.

## Everyday commands

`scripts/sdlc.py` is a stdlib CLI. The skills run it for you; these are the
subcommands you're most likely to see or run yourself.

| Command | Does |
|---|---|
| `new "<title>" --why "<evidence>"` | Starts a feature: branch plus `docs/sdlc/` dir. `--why` is required. |
| `track <lite\|full>` | Switches the active feature's track; dropping to lite needs `--note`. |
| `status` | Shows the active feature for this branch, its phase and spend. Shipped features also get a `merge` field. |
| `approve <gate> --note "<your words>"` | Records a gate approval. |
| `reopen <gate>` | Clears a gate and every later one. |
| `revert-drift <paths>` | Restores files reported as unapproved changes. |
| `abandon --note` | Drops this branch's feature; needs your words. |
| `check-diagrams`, `check-branch` | Lint Mermaid diagrams; exit non-zero if this branch is stale or the base. |
| `route <role>` | Prints `{agent, model, effort, max_turns}` for a role. |
| `vault note\|log\|show\|cost` | The context vault and activity ledger. |
| `council record\|diff\|override` | Records a council round, diffs since the last round (`diff review --write` saves it for the seats), or records your decision after `ESCALATED`. |
| `conformance [--accept "<your words>"]` | Writes `conformance.md`; `--accept` waives files the plan never mentioned. |
| `pr-body [--write]` | Prints the `## Council and cost` section; `--write` puts it into an existing, non-blank `pr.md`. |

## Council and judge

Before you see a plan, and before the review gate, a council reviews it.

- Read-only `sdlc-seat` agents (`Read`, `Grep`, `Glob`: no shell) run in
  parallel, one per lens.
- An `sdlc-judge` reconciles them when they disagree.
- Lenses, blocks and the round template are in `references/council.md`.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "ui-sans-serif, system-ui", "lineColor": "#64748B"}}}%%
flowchart LR
    C(["plan.md or code ready"]):::actor --> S["seats A-D in parallel"]:::core
    S --> U{"all APPROVE,<br/>nothing important?"}:::gate
    U -- yes --> R["council record"]:::local
    U -- no --> J["judge sees A-D only"]:::core
    J -- APPROVE --> R
    J -- "REVISE, round < 3" --> F["fix, council diff"]:::core
    F --> S
    J -- "REVISE at round 3" --> E["ESCALATED"]:::gate
    R --> H(["you approve"]):::actor
    E --> H
    classDef actor fill:#FFE4E6,stroke:#E11D48,color:#881337,stroke-width:2px
    classDef core fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px
    classDef local fill:#DCFCE7,stroke:#16A34A,color:#14532D
```

| Option | Lite | Full |
|---|---|---|
| Seats (`sdlc.py route seat` → `lenses`) | 2: correctness, security/privacy | 4: adds tests/QA, simplicity/cost |
| Seat model | sonnet, `medium` | sonnet, `high` |
| Judge model (`route judge`) | sonnet, `high` | opus, `medium` |
| Extra judge inputs | — | `code-review`, `security-review` findings (review only) |

- **Use.** The `sdlc-plan` and `sdlc-review` skills run it. Each round is
  appended to `docs/sdlc/<feature>/council-<plan|review>.md`. Then
  `sdlc.py council record <plan|review>` checks it and stores the verdict in
  `state.json`.
- **What `council record` refuses:**
  - an important finding or must-fix item without a `path:line` or
    `command`, unless the judge dropped it;
  - fewer seats than the track's lenses;
  - no judge when a seat said REVISE or raised an important finding;
  - a round above 3;
  - a ledger without that many `sdlc-seat` runs (plus an `sdlc-judge` run
    when judged) since plan.md or the code last changed. An empty ledger
    means the ledger hooks aren't active.
- **Verdict** is derived, never passed in: the judge's, or APPROVE when no
  judge was needed.
  - `approve plan` needs APPROVE, ESCALATED or OVERRIDDEN, recorded on the
    feature's current track, for the current plan.md sha.
  - `approve review` needs the same for HEAD; commits under `docs/sdlc/`
    keep it valid.
  - `sdlc.py track` clears the verdicts.
  - A new round can't be below the recorded one, and after REVISE it must be
    the next.
  - Features created before 0.5.0 keep their old gates.
- **Delta rounds.** `council diff plan` diffs plan.md against the snapshot
  from the last recorded round (kept in the local ledger dir).
  `council diff review` prints `git diff <recorded head>..HEAD`. Rounds 2
  and 3 brief the seats with only that diff and the open must-fix list.
- **Seat input files.** Seats have no shell, so for a code council the
  coordinator runs `council diff review --write`, which saves the diff as
  `review-input.diff` under the local ledger dir and prints its path, and
  redirects the test output into `review-tests.txt` beside it. Seats `Read`
  both. They live under `.git`, are never committed and are overwritten each
  round. Plan seats `Read` `plan.md`.
- **Citations.** A finding cites `path:line`, a path with a file extension,
  or a command shown in the brief. A bare `and/or` or a directory doesn't
  count. This also applies to `## Evidence` and the `--why` rationale.
- **After APPROVE at round 3.** A later change is reviewed when you re-record round 3:
  replace the `## Round 3` section with fresh seat runs, and a judge REVISE
  there escalates. There is no round 4.
- **Escalation.** A judge REVISE at round 3 records `ESCALATED`. You get the
  open must-fix list and decide:
  - accept it as it stands with `approve ... --note "<your words>"`
    (required);
  - or abandon.

  If you fix it yourself, the change invalidates the verdict and round 4 is
  over the cap. So `sdlc.py council override <plan|review> --note "<your
  words>"` records `OVERRIDDEN` for the current plan.md or HEAD; `approve`
  still needs `--note`.

## Conformance and the PR body

After the code council, `sdlc.py conformance` writes `conformance.md` in the
feature dir. The script writes it and the hook refuses edits to it. It
holds file names, AC ids, verdicts and cost figures only:

the AC-to-test and file-to-plan tables and the `## Gaps` section are in
the file's own headings.

Matching is by name, not behaviour. A Changes row matches a file by its exact
path, or a directory ending in `/` with two or more segments; there are no
globs. List one repo-root-relative path per row.

`approve review` refuses when `conformance.md` is missing, the code changed
since it was generated, or Gaps isn't `None`. Fix a gap in the code or the
plan, then regenerate. For files the plan never mentioned, you can waive them
with `sdlc.py conformance --accept "<your words>"`. That covers only the files
unplanned at that moment, never an AC with no test. Your words are stored in the committed `state.json`, so never put private data in them.
`conformance.md` and the PR body show only the file names and "accepted by
user". Features created before 0.6.0 skip this gate.

`sdlc.py pr-body` prints a `## Council and cost` section: the verdict, round,
track and short head of each council, the conformance result, then tokens and
cost per phase from the ledger (`null` where it has no figure). It never
holds prompts, outputs, finance data or your words. `pr-body --write` puts it
into an existing `pr.md`, replacing an older copy (it refuses a missing or blank file: write the
description first), and `approve ship` refuses a `pr.md`
without the current council, conformance and accepted-file lines (the cost
table isn't compared, since it changes with every agent turn) or without any
description text outside the `## Council and cost` section.

`status` adds a `merge` field once a feature has shipped: `awaiting`,
`merged #<n>` when `gh` finds the merged PR, `merged` when the branch is
already contained in the base, or `unknown` when `gh` is unavailable or
`SDLC_NO_GH` is set. Answers from `gh` are cached in the git dir
(`merged #N` for good, `awaiting` for 2 minutes), so a repeated `status`
makes no `gh` call. The phase and gates are unchanged, so `done` still means
"every gate approved".

## Cost and models

API list prices per million tokens (input / output), from the `claude-api`
reference as of 2026-11-03:

| Model | $ in / out | Used for |
|---|---|---|
| `opus` | 4 / 20 | Sizing, spec, plan and coordination, when your session runs on `opus` (set in `settings.json`) |
| `sonnet` | 2 / 10 | Build (most tokens) and review |
| `haiku` | 0.10 / 0.50 | Code search for spec and plan |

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

## Components

The model and effort shown for each agent are its defaults.
`sdlc.py route <role>` is the source of truth, and the skills spawn each
agent with whatever it returns. A test fails if an agent's frontmatter
drifts from the lite-track route.

| Component | Model / effort | Role |
|---|---|---|
| `sdlc` skill | session model | Orchestrator. Sizes the task (quick / lite / full), routes to the next phase and applies the cost rules. |
| `sdlc-spec` skill | session, `medium` | Writes the one-page spec with testable ACs (full track only). |
| `sdlc-plan` skill | session, **`high`** | Writes the plan: files, steps, AC→test map, verification commands. Runs the plan council before your approval. |
| `sdlc-build` skill | thin coordinator | Delegates to `sdlc-builder`, handles BLOCKED decisions with you, spot-checks the result and records evidence. |
| `sdlc-review` skill | thin coordinator | Runs the code council on every track, plus `code-review` (high) on the full track and `security-review` when relevant, both fed to the judge, then `sdlc.py conformance`. |
| `sdlc-ship` skill | session, `low` | Branch check, version bump, `pr.md` plus the `pr-body` section, a final **local** commit, then the push and PR commands, which Claude runs only if you confirm each one. |
| `sdlc-scout` agent | **haiku**, `low`, 30 turns, no CLAUDE.md | Read-only code locator, used instead of the built-in Explore (which runs on Opus). |
| `sdlc-builder` agent | **sonnet**, `medium` (`high` on full track), 120 turns | Test-first implementation in an isolated context. |
| `sdlc-seat` agent | **sonnet**, `medium` (`high` on full track), 40 turns | Read-only council seat: one lens, a cited findings table and `Seat verdict: APPROVE\|REVISE`. |
| `sdlc-judge` agent | **sonnet**, `high` (**opus**, `medium` on full track), 20 turns | Reconciles anonymised seats into a cited must-fix list and `Judge verdict: APPROVE\|REVISE`; drops uncited findings. |
| `hooks/route.py` | UserPromptSubmit | Adds one context line pointing development prompts at `sdlc`, and announces the active feature and phase. |
| `hooks/lean.py` | PostToolUse | Flags output-token waste as it's written: comment-heavy edits, comments that narrate code, commented-out code, and whole-file Writes that changed only a little. It sends a one-line hint back and never blocks. |
| `hooks/session.py` | SessionStart | Routes this session's git through `githooks/` (via `CLAUDE_ENV_FILE`; no repo or global config changes). |
| `githooks/` | git hooks | See the next table. All of them hand off to the repo's own hooks. |
| `hooks/drift.py` | PostToolUse (Bash) | Checks results, not command text: reports code files changed since the feature started while the plan is unapproved. |
| `hooks/gate.py` | PreToolUse | Thin early warning: patterns rather than a shell parser. See the gate table below. |
| `hooks/ledger.py` | SubagentStop, Stop | Appends one metadata-only usage record per agent run, and one per coordinator turn, to the local activity ledger. Never blocks. |
| `scripts/sdlc.py` | stdlib CLI | `new`, `track`, `status`, `approve`, `reopen`, `revert-drift`, `abandon`, `check-diagrams`, `check-branch`, `route`, `vault`, `council`. |
| `references/council.md` | — | Council lenses, the seat and judge blocks and the round-file template. |
| `references/diagrams.md` | — | Mermaid house style (muted, semantic palette that works in light and dark themes) and templates: user flow, change map, sequence, lanes, state, ER. |

The git hooks:

| Hook | Refuses |
|---|---|
| `pre-push` | Any push from a Claude session unless the gate just asked you and you confirmed (a one-shot, 60-second token bound to the branch and commit). |
| `pre-commit` | Runs the fresh-branch check, and refuses code commits before plan approval. |
| `pre-merge-commit` | Merges into the base. |
| `reference-transaction` | Moving `main`/`master` anywhere except to `origin/<base>`, so `git pull` still works. Clones in uv's git cache are exempt; see the [threat model](#details). |

What `hooks/gate.py` does:

| Call | Result |
|---|---|
| Edit/Write to code before plan approval, to `state.json` or to the vault | Refused. |
| An Agent spawn once the feature's budget is spent | Asks you. |
| A plain `git commit`, a feature-branch `git push` (both also as `git -C <dir> …`), `gh pr create\|new` or `gh release create\|new` | Asks you to confirm. |
| Other forms of the push and the creations; `gh pr merge`; `gh release delete\|delete-asset\|edit\|upload`; `gh api` writes to PRs, merges and releases | Refused. |
| Switching the hooks off (`--no-verify`, `core.hooksPath`, `CLAUDECODE`/`SDLC_*`/`GIT_CONFIG_*`) | Refused. |
| `git commit` on a stale branch or before approval, or with unquoted words the shell may expand | Refused. |
| A non-plain commit (chained or wrapped) that passes those checks | Not refused: it runs without the prompt. |

## Files it writes

The full-track `spec.md` carries a user-flow diagram. `plan.md` carries a
change map on the full track, or when it touches 3 or more files or has
lanes, plus a sequence or ER diagram where relevant.

`approve` refuses a diagram that fails the lint. That lint is a built-in
syntax check, plus a full render with `mmdc` if it is installed.

```
docs/sdlc/2026-11-20-card-import/
  spec.md      full track only: problem, ACs, non-goals
  plan.md      (lite: goal + ACs +) files, steps, AC→test map, verification
  review.md    AC table, findings, Verdict
  conformance.md  generated by `sdlc.py conformance`: AC to test, file to plan, Gaps
  pr.md        PR description used when the branch is published
  state.json   track, branch, base, approvals (written only by sdlc.py)
  vault/       context.md, decisions.md, progress.md (written only by `sdlc.py vault note`)
```

The phase is derived from the files, not stored. Approvals of spec, plan
and review are tied to the file's sha256, so editing an approved file
re-opens its gate and every gate after it.

## Switches and failure behaviour

| Switch | Effect |
|---|---|
| `SDLC_GATES=off` | Disables every gate. |
| `SDLC_ALLOW_PUSH=1` | Lets every push, PR and release command through without the prompt, including the ones that are otherwise refused. Claude can't set it inline, but **you** can: `! SDLC_ALLOW_PUSH=1 git push …`. Setting it before the session starts lets Claude push too. |
| `SDLC_AUTOROUTE=off` | Disables the router. |
| `SDLC_LEAN=off` | Disables the output-token watchdog. |
| `SDLC_NO_GH=1` | Skips the merged-PR lookup; `status` then shows `merge: unknown`. |
| `SDLC_NO_FETCH=1` | Skips the pre-check `git fetch`, for offline use. |

- If a hook hits an internal error, it allows the action.
- The commit/push gate is different: it runs with `"onFailure": "block"`
  (needs Claude Code v2.1.295 or later) and a 30-second limit.
- Its own network calls (`git fetch`, `gh`) are capped at 4 seconds each,
  so a slow network can't time the gate out and let a commit through.
- The gate needs `python3` on `PATH`. If it's missing, every Bash and edit
  call is blocked until you disable the plugin.

## Tests

```bash
python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -v
UVSMOKE=1 python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -k test_real_uv_install
```

The second line runs a real `uv tool install` against temporary cache, tool
and bin directories.

## Roadmap

Part A (0.4.0) shipped the vault, the ledger, routing and budgets, part B
(0.5.0) the council and judge, part C1 (0.6.0) conformance, the generated PR
body and the merged marker, and part C2 (0.6.1) the hardening:

- **B: council and judge** (0.5.0, shipped)
  - Before the plan and review gates, a council reviews the plan and then
    the code (there is no spec council).
  - Lite gets 2 read-only seats (correctness, security and privacy); full
    gets 4 (adding tests and QA, and simplicity and cost).
  - Seats run in parallel and are anonymised for the judge, who runs only
    when any seat says REVISE or raises an important finding.
  - Every finding must cite `path:line` or a command, and uncited ones are
    dropped.
  - Re-review rounds send only what changed, with a cap of 3 rounds before
    you decide.
  - It also adds a lock and pruning for the ledger's `marks.json`.
- **C1: conformance, PR body and merge marker** (0.6.0, shipped)
  - `conformance.md` maps each acceptance criterion to its test and each
    changed file to the plan, and is required before the review gate.
  - `pr-body` generates the council verdicts and cost summary, checked at
    ship; the push and `gh pr create` stay plain commands behind your prompt.
  - `status` shows `merge` for shipped features; `phase` is unchanged.
  - The `reviewer` and `conformance` routes and their unused review agent
    are gone.
- **C2: hardening** (0.6.1, shipped)
  - Re-reviewing after an APPROVE at round 3 re-records round 3 (no round 4).
  - `EVIDENCE_REF` needs `path:line`, a path with an extension or a command.
  - `sdlc-seat` has no Bash; `council diff review --write` gives it the diff.
  - `status` caches `gh` lookups; `approve ship` refuses a skeleton `pr.md`.
  - `conformance` refuses a symlinked `conformance.md`.

## Details

The exhaustive gate behaviour, collapsed. Nothing here changes how you use
the kit.

<details>
<summary>Threat model</summary>

The gates protect against *mistakes*: a push you didn't confirm, a commit on a
stale branch, or code written before you approved the plan. They don't
protect against a determined adversary; any process with shell access can
undo local controls. Enforcement works in layers, strongest first:

0. **Planning in native plan mode** (interactive sessions). It's read-only,
   and leaving it needs your approval through `ExitPlanMode`. In headless
   runs the `AskUserQuestion` approval is used instead.
1. **Git hooks (`githooks/`).** Git runs these however a command is spelled:
   aliases, absolute paths, wrappers, `bash -c`, heredocs, `eval`. They're
   active only while `CLAUDECODE=1` is set, so your own terminal is
   unaffected. `--no-verify` and `core.hooksPath`/`GIT_CONFIG_*` overrides
   are refused by the text gate, as are inline `CLAUDECODE`/`SDLC_*` assignments and `env -i`/`env -u`.
   Publishing is ask-before-publish: when you confirm a push in the permission
   prompt, the gate writes a token (`<git-dir>/sdlc-push-ok`: commit sha, ref,
   60-second expiry) that `pre-push` accepts once and deletes. `drift.py` also
   deletes it after every Bash call. If you deny the prompt, it stays valid
   until it expires or the next Bash call, but only for that exact ref and sha.
   A `git -C` push writes the token into the target repo and notes its path in
   the session repo (`<git-dir>/sdlc-push-elsewhere`), so `drift.py` deletes
   it the same way. Only a Bash call whose working directory is in that same
   session repo reads the note; until one runs, a denied cross-repo token
   lasts until it expires.

   To judge a `-C` command the gate runs git in the target repo before you're
   asked, so that repo is not trusted: its hooks, `core.fsmonitor`, signature
   display and every transport are switched off for those calls (no fetch, no
   lazy fetch in a partial clone, so no `core.sshCommand`, upload-pack, proxy
   or remote helper), `gh` isn't asked, and HEAD's `state.json` is read with
   `git cat-file`. The unstaged files of a `-a` commit aren't diffed there
   (that would run clean filters); the target repo's own commit hooks check
   them. The tests cover these with marker programs, including settings that
   come from `include.path` and worktree config. Remaining limit: git still
   reads that repo's config and objects, and the gate writes its token and
   state records into its git dir; a config-driven program that git 2.50
   doesn't have, or that the tests don't cover, could still run. The
   fresh-branch check there is local only, so a PR merged on GitHub shows up
   only when the commit's own git hooks run.

   `reference-transaction` skips its base-branch refusal, and nothing else,
   when the work tree, git dir and common dir all resolve inside
   `<uv cache>/git-v0/checkouts`: uv resets `main` in those clones during
   `uv tool install git+…`. The cache is `UV_CACHE_DIR`, else
   `$XDG_CACHE_HOME/uv`, else `~/.cache/uv`; relative values are ignored.
   A `git-v0` or `checkouts` that is a symlink out of the cache isn't
   exempt. The hook doesn't see uv's `--cache-dir` flag or a `cache-dir` in
   `uv.toml` or `pyproject.toml`, so such an install stays refused. `HOME`,
   `XDG_CACHE_HOME` or `UV_CACHE_DIR` set inline for a git command
   (`HOME=… git …`, `env UV_CACHE_DIR=… git …`) is refused by the gate; an
   earlier `export` in the same command isn't caught. Anyone who points `UV_CACHE_DIR` somewhere and puts a repo under
   it escapes base protection; that is deliberate evasion, outside this model.
2. **Results check (`drift.py`).** After every Bash command it compares
   `git status` against the baseline recorded by `sdlc.py new`. Claude is
   told about unapproved code changes and reverts its own with
   `sdlc.py revert-drift <paths>`, which only touches reported files. It
   asks you before reverting anything that could be your own edit. The
   pre-commit hook won't commit such changes either way.
3. **Early warning (`gate.py`).** A few patterns checked before a command
   runs. They give a clear message before git or drift would catch the
   same thing. Shell writes aren't parsed at all; layers 1, 2 and 4 cover
   them by checking results. On an internal error it blocks git/gh commands
   and allows everything else.
4. **State integrity.** `sdlc.py` records a hash of every `state.json` it
   writes. A copy changed by anything else, unless it's the committed
   version, counts as tampered and blocks code. If `state.json` is unreadable, or the feature folder
   has been deleted (whether committed or not, since the git dir keeps a
   registry), code changes are blocked rather than the gates switching off.
   `git clean` and `git stash -u` are refused while the feature docs are
   uncommitted. `sdlc.py abandon --note` drops a feature on your say-so.

</details>

<details>
<summary>Push and commit forms</summary>

- A plain `git push` of a feature branch (not forced, not to `main`/`master`), a plain `gh pr create|new` or `gh release create|new`, and a plain `git commit` (once the commit checks pass) are not refused: the gate answers "ask", so you confirm each one in Claude Code's permission prompt.
- `( ) ; & | < >` inside quotes (a title like `"feat(ci): x"`) is fine; `$`, backticks and `\` stay refused, as do unbalanced quotes.
- `git -C <dir> push` and `git -C <dir> commit` are plain too when `<dir>` is an existing git repo and nothing else precedes the verb: the same rules and commit checks run against that repo, and the prompt names its path and branch.
- `<dir>` can't contain `~ * ? [ {` or start with `=`, and `GIT_DIR`, `GIT_WORK_TREE` and `GIT_COMMON_DIR` must be unset. A `-C` push also needs the session to be in a git repo.
- Any push is refused with unquoted `~ * ? [ { # ^`, a word starting with `=`, or a lone `-` (so write `HEAD~1` in quotes).
- A commit is refused, even with `SDLC_ALLOW_PUSH=1`, with unquoted `{ * ? [ #` or `$'…'`, a word starting with `~ ^ =`, or a lone `-` other than `-F -`: the shell could turn these into other words, such as `--no-verify`. Quoted text, `HEAD~1` and `HEAD^` are fine there.
- A refused `-C` commit names the target repo, and the branch it mentions is that repo's.
- `SDLC_ALLOW_PUSH=1` (set by you) skips the commit prompt. A `deny` rule in `settings.json` pre-empts the hook's ask.
- Merges (`gh pr merge`, gh api writes to pulls/merges, `git merge` on `main`/`master`), changes to releases (`gh release delete|delete-asset|edit|upload`, gh api writes to releases), force pushes, deletes, pushes to the base branch, and any push or PR or release creation that is compound or not confidently classified (wrappers, a second `-C`, other global options such as `-c` or `--git-dir`, `bash -c`, `$(…)`, chains) stay refused.
- A non-plain commit that passes the commit checks is not refused: it runs without the prompt. Other `-C` commit forms get no prompt. With `-C` right after `git`, the gate doesn't check them either and leaves them to the target repo's git hooks; with another global option first (`git -c x=y -C <dir> commit`), the gate checks the session repo instead.
- `gh release list|view|download` and `gh api` reads (no write method or field flag) stay allowed; on PR, merge and release paths a field flag counts as a write, even with an explicit GET.
- Ship ends with a local commit, a `pr.md`, and the push and PR commands. Merging plan lanes into the feature branch is still allowed.

</details>

<details>
<summary>What the hooks can't check</summary>

- other commands that publish, such as `gh repo`, `gh gist`, `gh workflow`,
  `gh api graphql` mutations or `npm publish`: the gate doesn't match them;
- whether an approval was really typed by you (the skills require your
  words in `--note`);
- a `gh` PR or release command spelled so that no pattern matches, for
  example through a script, an alias or a variable. For a PR whose branch
  isn't pushed yet, `gh` has to push, which the git hook refuses;
- quoted verbs or flags (`gh release "delete"`, `gh api "-X" DELETE …`);
- bundled short flags (`gh api -iXDELETE …`);
- a `gh api` write with a quoted `;`, `&` or `|` in a command that also uses
  `$(…)`.

</details>
