---
name: sdlc
description: The user's default workflow for ALL development work. It sizes each task as quick, lite or full, picks economy or auto mode, runs it through Spec → Plan → Build (test-first) → Review → Ship with committed artifacts and hook-enforced gates, and routes each phase to the cheapest suitable model. Use whenever the user asks to develop, implement, build, add, fix, refactor or migrate something, or to take or work on a task, ticket or issue. Also for /sdlc, "what phase is this in", or resuming SDLC work on a branch.
when_to_use: "implement X", "add a feature/command", "fix this bug", "take this task", "work on issue #12", "refactor Y", "ship it", "continue the feature". Not for pure questions or throwaway scripts outside a repo.
argument-hint: "[what to build | status]"
---

# AI SDLC orchestrator

Five gated phases, one skill each. This skill picks the **track**, the
**mode** and the **next phase**, and keeps cost proportional to risk.

| Phase | Skill | Runs on | Produces | Gate |
|---|---|---|---|---|
| spec (full only) | `sdlc-spec` | session model; `sdlc-scout` to locate code | `spec.md` | **User** approves |
| plan | `sdlc-plan` | session model at `effort: high`; `sdlc-scout`; plan council (`sdlc-seat` + `sdlc-judge`; auto only) | `plan.md`, `council-plan.md` | Council verdict (auto), then **user** approves |
| build | `sdlc-build` | `sdlc-builder` (per `sdlc.py route builder`), isolated context | code, tests, commits | Tests green, evidence recorded |
| review | `sdlc-review` | code council: `sdlc-seat` per lens + `sdlc-judge` (economy: one seat, no judge), plus `code-review` on the full track | `review.md`, `council-review.md` | Council verdict at HEAD, `Verdict: PASS` |
| ship | `sdlc-ship` | session model at `effort: low` | local commit + `pr.md` | **User** confirms each push and PR; the SDLC never merges |

## 1. Size the task first: this is the biggest cost lever

| Track | Use when | Ceremony |
|---|---|---|
| **quick** | One file, an obvious change, no ambiguity: a typo, a config value, a rename, a dependency bump. | No SDLC files, but **still a plan and an approval**: state the change in 2–4 lines (file, edit, verification, evidence), get an explicit yes, then do it, test it and commit locally on a fresh branch. |
| **lite** (default) | A clear request: about 5 files or fewer, no new dependency, no schema or data migration, no auth, token or money-math change. | One `plan.md` with the acceptance criteria, one user approval, one build, 2-seat councils (auto). |
| **full** | Any one of: ambiguous requirements, a new module or subsystem, a schema or data migration, auth/tokens/MCP tool exposure, **money, loan or amortization calculations**, packaging/codesigning, cross-repo work, or more than about 5 files. | Separate spec and plan approvals, 4-seat councils (Opus judge at medium), `code-review` (high), `security-review` when relevant. |

State the track with one line of reasoning; if the user disagrees, switch.
A lite task that grows escalates with `sdlc.py track full` (adds a spec,
re-opens the gates).

### Mode: asked with the track

For lite and full tasks, ask the mode and the track together in **one**
`AskUserQuestion` (two questions). Quick tasks stay economy without asking.

| Mode | Flow |
|---|---|
| **economy** | No plan council. Builder at `low` effort. Review is one `correctness` seat, no judge, no conformance run. Short PR body. On full or risky work (money, loan, auth, token, secret, migration, schema, codesign, IBAN) it needs `--ack`: warn, then record the user's OK. |
| **auto** | Full councils. Chains build, review, up to 2 fix rounds and ship-prep without pausing. Still stops for plan approval, push/PR confirmation, an escalated council and a BLOCKED builder. |

Switch with `$SDLC mode <economy|auto> --note "<user's words>"`: economy to
auto any time (a fresh council runs); auto to economy only before plan approval.

## 2. Route

```bash
SDLC="python3 ${CLAUDE_PLUGIN_ROOT}/scripts/sdlc.py"
$SDLC status                            # active feature for this branch?
$SDLC new "<short title>" --track lite --mode auto --why "<evidence>"  # or full / economy; branches off main
```

`--why` is the track rationale (file count, risk triggers) cited as
`path:line` or a `command`. `new` refuses without it. Economy on full or
risky work adds `--ack "<user's words>"`.

### Coordinator

The main session coordinates; subagents do the phase work they can.
- Before each spawn, run `$SDLC route <scout|builder|seat|judge>`
  and pass its `model` and `effort` to the Agent call. Don't hard-code models.
- Before the plan and review gates, run the council (`references/council.md`):
  seats in parallel, anonymised as A–D, a judge unless all are clean, then
  `$SDLC council record <plan|review>`. Economy: review only, one seat.
- After the code council (auto), run `$SDLC conformance`; before `approve ship`, run `$SDLC pr-body --write`.
  `$SDLC status` shows `merge` once a feature has shipped.
- Parallel scouts, builders and several tasks at once: `references/parallel.md`.
- Record findings with `$SDLC vault note <context|decisions|progress> "<one line>"`;
  `$SDLC vault show` reloads them after `/clear`. Metadata only: never balances,
  transactions, loan or employer figures, prompts or outputs.
- `$SDLC vault cost` and `status` show the ledgered spend. If the gate asks
  before a spawn, the budget in `~/.claude/sdlc.json` is spent: tell the user
  the figure and let them decide.

- **No active feature:** size the task. For quick, follow the quick row of
  the sizing table (chat plan, then yes, then do it). For lite or full, ask
  track and mode, run `new` and continue with `sdlc-plan` (lite) or `sdlc-spec` (full).
- **Active feature:** invoke the skill for its `phase`. A `stale` gate means
  the artifact changed after approval: return to that phase.
- **`done`:** handed off. Publishing needs the user's confirmation (`sdlc-ship` step 6); the next feature starts from a fresh `main`.

State lives on disk (`docs/sdlc/<date>-<slug>/state.json`), so after `/clear`
the router hook re-announces the active phase and mode. `/clear` between features.

## 3. Plan by discussion and evidence, never by imagination

These rules hold for every track, quick included:

1. **Evidence first.** Every claim about existing code, config or tooling
   comes from something read or run this session, cited as `path:line` or a
   `command` with its result. Unverified means an open question. Never
   invent a file, function, flag, API or number.
2. **Discuss before you write the plan.** Present the evidence, the approach
   with one alternative, then the questions only the user can answer, in one
   `AskUserQuestion` round.
3. **Record the outcome.** Answers go under `## Decisions` as "question →
   user's answer"; the rest stays under `## Open questions`, which `approve`
   needs to be `None`.
4. **Ask before every implementation.** Nothing is implemented without the
   user's explicit approval of the plan as written, quick tasks and
   re-plans after BLOCKED included; so do review fix lists, except auto's 2
   chained fix rounds. `approve` needs `--note` with the user's words.
5. **Publishing is the user's call.** The SDLC commits locally. A plain
   feature-branch `git push`, `gh pr create` or `gh release create` goes
   through the permission prompt, which the user confirms. It never merges a
   PR, changes a release, or pushes to or merges into the base. Hooks enforce this.

## 4. Cost rules (all phases)

- **One model per phase**: the prompt cache is per model. Heavy phases run
  in subagents with small, cached contexts.
- **Locate code with `sdlc-scout`**, never the built-in Explore (Opus).
- **Keep bulky output out of the main context.** Tests run inside
  `sdlc-builder` and return a summary; elsewhere use quiet flags and `tail`.
- **Spend on judgment.** Plan and review at high effort; `max` only when asked.

## 5. Output discipline: output tokens cost 5× input

For you and every subagent you brief:

- **Comments: the non-obvious *why* only.** No restating comments, banners,
  commented-out code, or docstrings on trivial private functions.
- **Edit, don't rewrite**: minimal diffs, Write only for new files, no
  re-reading a file after editing it.
- **Don't echo work back**: no pasted code, diffs or tool output, no
  narration. Give the result, file links and verification status.
- **Short reports**: a phase summary is 5 lines or fewer, a final one about
  10. Artifacts are tables and bullets. Subagent briefs: task, paths, return format.

The `lean.py` hook flags comment-heavy edits and whole-file rewrites: take the hint.

## 6. Rules that hold in every phase

- **Never approve a user gate yourself.** Run `approve spec` or `approve plan`
  only after the user says yes to that exact artifact, asked with one
  `AskUserQuestion`, their words in `--note`. You record build and review
  gates from evidence.
- **Hooks are guardrails.** If one blocks you, fix the cause. Suggest
  `SDLC_GATES=off` only when the user asks to bypass. Never edit `state.json`.
  Before the plan is approved, don't write code through the shell or an
  interpreter (`python -c`, `node -e`) either.
- **Private data stays local.** Artifacts, fixtures and PR text never
  contain real balances, transactions, IBANs, employer or loan figures.
- Commit `docs/sdlc/...` with the code, so the PR carries its plan and review.
