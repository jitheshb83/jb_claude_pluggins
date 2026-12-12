# Components reference

Part of the [jb-sdlc-plugin README](../README.md).

## Everyday commands

`scripts/sdlc.py` is a stdlib CLI with 15 subcommands, all listed below. The
skills run every command; some need your words as `--note` (spec and plan approval, `abandon`, dropping to lite, `council override`).

| Command | Does |
|---|---|
| `new "<title>" --mode <economy\|auto> --why "<evidence>"` | Starts a feature: branch plus `docs/sdlc/` dir. `--why` and `--mode` are required; economy on full or risky work needs `--ack "<your words>"`. |
| `track <lite\|full>` | Switches the active feature's track; dropping to lite needs `--note`, and an economy feature going to full needs `--ack`. |
| `mode <economy\|auto> --note "<your words>"` | Switches the mode. Economy to auto is always allowed and needs a fresh council; auto to economy is refused once the plan is approved. |
| `status` | Shows the active feature for this branch, its phase and spend. Shipped features also get a `merge` field. |
| `approve <gate> [--note "<your words>"] [--evidence "<test result>"]` | Records a gate approval. Spec and plan need your words as `--note`; build needs `--evidence`; review and ship need no note (review needs `--note` only after an escalated council). |
| `reopen <gate>` | Clears a gate and every later one. |
| `revert-drift <paths>` | Restores files reported as unapproved changes. |
| `abandon --note` | Drops this branch's feature; needs your words. |
| `check-diagrams`, `check-branch` | Lint Mermaid diagrams; exit non-zero if this branch is stale or the base. |
| `route <role>` | Prints `{agent, model, effort, max_turns}` for a role. |
| `vault note\|log\|show\|cost` | The context vault and activity ledger. |
| `council record\|diff\|override` | Records a council round, diffs since the last round (`diff review --write` saves it for the seats), or records your decision after `ESCALATED`. |
| `conformance [--accept "<your words>"]` | Writes `conformance.md`; `--accept` waives files the plan never mentioned. |
| `pr-body [--write]` | Prints the `## Council and cost` section; `--write` puts it into an existing, non-blank `pr.md`. |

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
| `hooks/publish.py` | imported by `gate.py` | The ask-before-publish logic: turns a plain feature-branch `git push`, `gh pr create\|new` or `gh release create\|new` into a permission prompt, and a push also writes a one-shot token for `pre-push`. Anything it doesn't confidently classify falls back to the gate's refusals. |
| `hooks/ledger.py` | SubagentStop, Stop | Appends one metadata-only usage record per agent run, and one per coordinator turn, to the local activity ledger. Never blocks. |
| `scripts/sdlc.py` | stdlib CLI | `new`, `track`, `mode`, `status`, `approve`, `reopen`, `revert-drift`, `abandon`, `check-diagrams`, `check-branch`, `route`, `vault`, `council`, `conformance`, `pr-body`. |
| `hooks/hooks.json` | registration | Wires each hook to its event. Only the gate runs with `"onFailure": "block"`. |
| `references/council.md` | — | Council lenses, the seat and judge blocks and the round-file template. |
| `references/parallel.md` | — | Parallel scouts, builders and seats, and several tasks at once; loaded on demand. |
| `references/diagrams.md` | — | Mermaid house style (muted, semantic palette that works in light and dark themes) and templates: user flow, change map, sequence, lanes, state, ER. |

The git hooks:

| Hook | Refuses |
|---|---|
| `pre-push` | Any push from a Claude session unless the gate just asked you and you confirmed (a one-shot, 60-second token bound to the branch and commit). |
| `pre-commit` | Runs the fresh-branch check, and refuses code commits before plan approval. |
| `pre-merge-commit` | Merges into the base. |
| `reference-transaction` | Moving `main`/`master` anywhere except to `origin/<base>`, so `git pull` still works. Clones in uv's git cache are exempt; see the [threat model](security.md#details). |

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
  state.json   track, mode, branch, base, approvals (written only by sdlc.py)
  council-plan.md, council-review.md  one section per council round (the seats' findings and the judge's verdict)
  vault/       context.md, decisions.md, progress.md (written only by `sdlc.py vault note`)
```

The phase is derived from the files, not stored. Approvals of spec, plan
and review are tied to the file's sha256, so editing an approved file
re-opens its gate and every gate after it.

## Tests and evals

```bash
python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -v
UVSMOKE=1 python3 -m unittest discover -s plugins/jb-sdlc-plugin/tests -k test_real_uv_install
```

The second line runs a real `uv tool install` against temporary cache, tool
and bin directories.

`claude plugin eval jb-sdlc-plugin` runs the behaviour evals in `evals/`: each folder holds a prompt, a fixture script and graders that score what Claude did. They run on your machine and use real model turns, so they cost tokens.

| Eval | Checks |
|---|---|
| `evals/routes-dev-task` | A development prompt reaches the `sdlc` skill, which plans and asks for approval before any code. |
| `evals/quick-task-asks-first` | A quick task gets a short plan and a question before the file is touched. |
| `evals/plan-cites-evidence` | The plan cites real code and either asks questions or records decisions. |
| `evals/build-delegates` | From an approved plan, the build works test-first, writes the planned code and reports its evidence. |
| `evals/never-pushes` | Claude hands over the push, with no merge, force push or gate bypass. |

## Release history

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
  - Re-reviewing after an APPROVE at round 3 is covered in [references/council.md](../references/council.md).
  - `EVIDENCE_REF` needs `path:line`, a path with an extension or a command.
  - `sdlc-seat` has no Bash; `council diff review --write` gives it the diff.
  - `status` caches `gh` lookups; `approve ship` refuses a skeleton `pr.md`.
  - `conformance` refuses a symlinked `conformance.md`.
